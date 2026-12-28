"""Serveur web NEXORA : l'interface du prototype branchée sur le moteur Python.

Le module ne remplace pas les fonctions Gradio de `app.py` ; il ajoute une
interface HTTP (FastAPI) qui appelle exactement les mêmes fonctions agent,
règles et outils. Les sessions restent en mémoire le temps du processus.

Lancer : python app.py  (ou : python -m uvicorn web_server:app --port 7860)
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import requests
from markdown_it import MarkdownIt

import agent
import configuration_bureau
import llm
import outils
from nexora_chemins import dossier_ressources
from prompts import MODELE_PROMPT_DETAILLE, MODELES_PROMPTS_DETAILLES

ROOT = dossier_ressources()
WEB_DIR = ROOT / "web"
HTML_PATH = WEB_DIR / "nexora.html"

app = FastAPI(title="NEXORA - Agent Mentor de Conception", version="1.0")
app.mount("/assets", StaticFiles(directory=str(ROOT / "assets")), name="assets")
app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")

_MD = MarkdownIt("commonmark", {"html": False, "linkify": True}).enable("table")
_LOCK = threading.RLock()
_SESSIONS: dict[str, dict] = {}
_JOBS: dict[str, dict] = {}

LIBELLES_TYPES = {
    "classes": "Diagramme de classes",
    "cas_utilisation": "Diagramme de cas d'utilisation",
    "sequence": "Diagramme de séquence",
    "etats": "Diagramme d'états-transitions",
    "activite": "Diagramme d'activité",
    "objets": "Diagramme d'objets",
    "communication": "Diagramme de communication",
    "composants": "Diagramme de composants",
    "deploiement": "Diagramme de déploiement",
}


def _nid(prefix: str = "s") -> str:
    return f"{prefix}_{uuid.uuid4().hex}"


def _html(texte: str) -> str:
    """Convertit le Markdown du rapport en HTML, sans autoriser le HTML brut."""
    try:
        return _MD.render(texte or "")
    except Exception:
        return ""


def _retour_mentor(reponse: str) -> str:
    """Classe le retour pédagogique pour que l'interface le colore correctement.

    Le texte reste la source de vérité historique du moteur. Ce libellé
    d'interface évite au JavaScript de deviner un verdict à partir d'une phrase.
    """
    texte = (reponse or "").lstrip()
    if texte.startswith(("Bien, cette erreur a disparu.", "Bien, tu as compris.")):
        return "correct"
    if texte.startswith((
        "Ce n'est pas encore corrigé.",
        "Pas tout à fait encore.",
        "Je ne peux pas accepter cette correction",
        "Je n'ai pas réussi à transformer ta réponse",
    )):
        return "incorrect"
    if texte.startswith((
        "Je ne peux pas évaluer cette explication",
        "Je ne peux pas vérifier cette explication",
    )):
        return "uncertain"
    return "neutral"


def _methode(valeur: Any) -> str:
    m = agent._normaliser_methode(valeur)
    if m not in {"uml", "merise"}:
        raise HTTPException(status_code=400, detail="Méthode inconnue.")
    return m


def _niveau(valeur: Any) -> str:
    n = agent._normaliser_niveau(valeur)
    if n not in {"L1", "L2", "L3"}:
        raise HTTPException(status_code=400, detail="Niveau inconnu.")
    return n


def _type_uml(valeur: Any) -> str:
    t = outils._normaliser_type_uml(valeur or "classes")
    if t not in LIBELLES_TYPES:
        raise HTTPException(status_code=400, detail="Type de diagramme UML inconnu.")
    return t


def _type_incoherent(description: str, type_uml: str) -> bool:
    bas = (description or "").lower()
    return type_uml != "classes" and any(
        mot in bas for mot in ("multiplicité", "multiplicites", "multiplicités")
    )


def _session(sid: Any) -> dict:
    session = _SESSIONS.get(str(sid or ""))
    if not isinstance(session, dict):
        raise HTTPException(status_code=404, detail="Session introuvable : relance l'audit ou une nouvelle session.")
    return session


def _snapshot(session: dict) -> dict:
    """Copie JSON de la session complète, pour restaurer l'historique local."""
    try:
        return json.loads(json.dumps(session, ensure_ascii=False, default=str))
    except Exception:
        return {}


def _public(sid: str, session: dict) -> dict:
    modele = session.get("modele")
    modele = modele if isinstance(modele, dict) else None
    erreurs = list(session.get("erreurs") or [])
    rapport = session.get("_rapport_audit") or ""
    bilan = session.get("_bilan") or ""
    diagramme = ""
    textuel = ""
    if modele and not agent._modele_est_vide(modele):
        try:
            diagramme = outils.dessiner_diagramme(modele)
        except Exception:
            diagramme = ""
        try:
            textuel = outils.diagramme_textuel(modele)
        except Exception:
            textuel = ""
    vrai_modele = bool(modele) and not agent._modele_est_vide(modele)
    corrige = bool(
        vrai_modele and session.get("etat") == "BILAN"
        and not any(e.get("gravite") == "erreur" for e in erreurs)
    )
    return {
        "sessionId": sid,
        "methode": session.get("methode") or "uml",
        "niveau": session.get("niveau_etudiant") or "L2",
        "type_diagramme": session.get("type_diagramme") or "classes",
        "etat": session.get("etat") or "CLARIFIER",
        "modele": modele,
        "modeleJson": json.dumps(modele, ensure_ascii=False, indent=2) if modele else "",
        "modelePret": vrai_modele,
        "diagramme": diagramme,
        "diagrammeTextuel": textuel,
        "diagrammePret": bool(diagramme),
        "diagrammeCorrige": corrige,
        "erreurs": erreurs,
        "rapport": rapport,
        "rapportHtml": _html(rapport),
        "bilan": bilan,
        "bilanHtml": _html(bilan),
        "journal": list(session.get("journal") or []),
        "auditFait": bool(rapport),
        "notionsMaitrisees": list(session.get("notions_maitrisees") or []),
        "notionsARevoir": list(session.get("notions_a_revoir") or []),
        "nbIndicesUtilises": int(session.get("nb_indices_utilises") or 0),
        "modeleIA": llm.modele_qui_repond() or "",
        "snapshot": _snapshot(session),
    }


def _ensure_session(payload: dict) -> tuple[str, dict]:
    sid = str(payload.get("sessionId") or "")
    session = _SESSIONS.get(sid) if sid else None
    if isinstance(session, dict):
        return sid, session
    try:
        session = agent.nouvelle_session(
            _methode(payload.get("method") or "uml"),
            _niveau(payload.get("level") or "L2"),
            _type_uml(payload.get("type") or payload.get("type_diagramme") or "classes"),
        )
    except ValueError as erreur:
        raise HTTPException(status_code=400, detail=str(erreur))
    sid = sid or _nid()
    _SESSIONS[sid] = session
    return sid, session


def _new_session(payload: dict) -> dict:
    methode = _methode(payload.get("method") or payload.get("methode") or "uml")
    niveau = _niveau(payload.get("level") or payload.get("niveau") or "L2")
    type_uml = _type_uml(payload.get("type") or payload.get("type_diagramme") or "classes")
    try:
        session = agent.nouvelle_session(methode, niveau, type_uml)
    except ValueError as erreur:
        raise HTTPException(status_code=400, detail=str(erreur))
    sid = _nid()
    with _LOCK:
        _SESSIONS[sid] = session
    return _public(sid, session)


def _lire_modeles_ollama() -> list[dict] | None:
    """Rend la liste des modèles installés dans Ollama, ou None si le service ne répond pas."""
    base = llm.BASE_OLLAMA.removesuffix("/v1")
    try:
        reponse = requests.get(base + "/api/tags", timeout=0.8)
        if not reponse.ok:
            return None
        brut = reponse.json().get("models") or []
    except Exception:
        return None
    modeles = []
    for element in brut:
        if not isinstance(element, dict):
            continue
        nom = str(element.get("name") or element.get("model") or "").strip()
        if not nom:
            continue
        details = element.get("details") or {}
        try:
            taille_go = round(int(element.get("size") or 0) / 1_000_000_000, 1)
        except (TypeError, ValueError):
            taille_go = 0
        modeles.append({
            "nom": nom,
            "parametres": str(details.get("parameter_size") or ""),
            "quantisation": str(details.get("quantization_level") or ""),
            "taille_go": taille_go,
            "capacites": [str(c) for c in (element.get("capabilities") or [])],
        })
    return sorted(modeles, key=lambda m: m["nom"].lower())


def _etat_ollama(modele: str) -> tuple[bool, bool]:
    """Vérifie que le service Ollama local répond et que le modèle demandé existe."""
    modeles = _lire_modeles_ollama()
    if modeles is None:
        return False, False
    noms = {m["nom"] for m in modeles}
    return True, modele in noms or any(n.startswith(modele + ":") for n in noms)


LIBELLES_FOURNISSEURS = {
    "groq": "Groq",
    "gemini": "Google Gemini",
    "openrouter": "OpenRouter",
    "mistral": "Mistral AI",
    "deepseek": "DeepSeek",
    "openai": "OpenAI",
    "ollama": "Ollama local",
}


def _options_modeles(modeles_ollama: list[dict] | None) -> list[dict]:
    """Liste ce que l'utilisateur peut choisir : modèles Ollama installés et modèles cloud configurés."""
    options = []
    noms_ollama = {m["nom"] for m in (modeles_ollama or [])}
    # Groq utilise historiquement MODELE. Cette variable devient le modèle du
    # fournisseur forcé après un choix dans l'interface : on ne propose pas à
    # Groq le nom d'un modèle local ou le modèle d'un autre fournisseur.
    force = os.getenv("FOURNISSEUR", "").strip().lower()
    modele_groq = ""
    if force in ("", "groq"):
        modele_groq = os.getenv("MODELE", "").strip()
    if not modele_groq or modele_groq in noms_ollama:
        modele_groq = llm.MODELE_GROQ_DEFAUT
    candidats_cloud = [
        ("groq", "GROQ_API_KEY", modele_groq),
        ("gemini", "GEMINI_API_KEY", os.getenv("MODELE_GEMINI", "").strip()),
        ("openrouter", "OPENROUTER_API_KEY", os.getenv("MODELE_OPENROUTER", "").strip()),
        ("mistral", "MISTRAL_API_KEY", os.getenv("MODELE_MISTRAL", "").strip()),
        ("deepseek", "DEEPSEEK_API_KEY", os.getenv("MODELE_DEEPSEEK", "").strip()),
        ("openai", "OPENAI_API_KEY", os.getenv("MODELE_OPENAI", "").strip()),
    ]
    for nom, variable_cle, modele in candidats_cloud:
        if (os.getenv(variable_cle, "") or "").strip() and modele:
            options.append({
                "fournisseur": nom,
                "libelle": LIBELLES_FOURNISSEURS[nom],
                "modele": modele,
                "local": False,
                "parametres": "",
                "quantisation": "",
                "taille_go": 0,
                "capacites": [],
            })
    for m in modeles_ollama or []:
        options.append({
            "fournisseur": "ollama",
            "libelle": LIBELLES_FOURNISSEURS["ollama"],
            "modele": m["nom"],
            "local": True,
            "parametres": m.get("parametres", ""),
            "quantisation": m.get("quantisation", ""),
            "taille_go": m.get("taille_go", 0),
            "capacites": m.get("capacites", []),
        })
    return options


def _config() -> dict:
    bureau = os.environ.get("NEXORA_DESKTOP", "").strip() == "1"
    fournisseurs_bureau: list[dict] = []
    if bureau:
        try:
            fournisseurs_bureau = configuration_bureau.etat()["fournisseurs"]
        except Exception:
            fournisseurs_bureau = []
    try:
        fournisseurs = llm.lister_fournisseurs()
        noms = [f.get("nom") for f in fournisseurs]
        modele = llm.modele_qui_repond() or ""
        if not modele and fournisseurs:
            modele = str(fournisseurs[0].get("modele") or "")
        cloud = [n for n in noms if n != "ollama"]
        alerte = ""
        message_local = ""
        mode_local = not cloud and noms == ["ollama"]
        ollama_pret = None
        modeles_ollama = _lire_modeles_ollama()
        service_ok = modeles_ollama is not None
        if mode_local:
            modele_local = str(fournisseurs[0].get("modele") or modele or "")
            modele_ok = any(
                m["nom"] == modele_local or m["nom"].startswith(modele_local + ":")
                for m in (modeles_ollama or [])
            )
            ollama_pret = service_ok and modele_ok
            if ollama_pret:
                message_local = (
                    "Mode local Ollama actif : " + modele_local +
                    ". Aucune requête cloud ne sera envoyée."
                )
            elif service_ok:
                alerte = (
                    "Ollama répond sur localhost:11434, mais le modèle « " + modele_local +
                    " » n'est pas installé. Lance : ollama pull " + modele_local
                )
            else:
                alerte = (
                    "Mode local Ollama sélectionné, mais le service ne répond pas sur "
                    "http://localhost:11434. Lance l'application Ollama ou « ollama serve », "
                    "puis recharge la page."
                )
        fournisseur_actif = llm.DERNIER_FOURNISSEUR or (noms[0] if noms else "")
        modele_actif = llm.DERNIER_MODELE or (
            str(fournisseurs[0].get("modele") or "") if fournisseurs else ""
        )
        options = _options_modeles(modeles_ollama)
        for option in options:
            option["actif"] = (
                option["fournisseur"] == fournisseur_actif and option["modele"] == modele_actif
            )
        return {
            "fournisseurs": noms,
            "modele": modele,
            "alerte": alerte,
            "mode_local": mode_local,
            "ollama_pret": ollama_pret,
            "message_local": message_local,
            "ollama_joignable": service_ok,
            "modeles_ollama": modeles_ollama or [],
            "options_modeles": options,
            "fournisseur_actif": fournisseur_actif,
            "modele_actif": modele_actif,
            "bureau": bureau,
            "fournisseurs_bureau": fournisseurs_bureau,
        }
    except Exception as erreur:
        return {
            "fournisseurs": [], "modele": "",
            "alerte": "Configuration .env invalide : " + str(erreur),
            "mode_local": False, "ollama_pret": None, "message_local": "",
            "ollama_joignable": False, "modeles_ollama": [],
            "options_modeles": [], "fournisseur_actif": "", "modele_actif": "",
            "bureau": bureau,
            "fournisseurs_bureau": fournisseurs_bureau,
        }


@app.get("/")
def index():
    return FileResponse(HTML_PATH, media_type="text/html; charset=utf-8")


@app.get("/api/config")
def config():
    return _config()


@app.post("/api/model/select")
def select_model(payload: dict):
    """Bascule NEXORA sur un modèle local ou cloud configuré, pour ce processus."""
    fournisseur = str(payload.get("fournisseur") or "ollama").strip().lower()
    modele = str(payload.get("modele") or "").strip()
    if fournisseur not in LIBELLES_FOURNISSEURS:
        raise HTTPException(status_code=400, detail="Fournisseur inconnu.")
    modeles_ollama = _lire_modeles_ollama()
    if fournisseur == "ollama" and modeles_ollama is None:
        raise HTTPException(status_code=503, detail="Ollama ne répond pas sur localhost:11434.")
    options = _options_modeles(modeles_ollama)
    option = next((o for o in options if o["fournisseur"] == fournisseur and o["modele"] == modele), None)
    if option is None:
        raise HTTPException(status_code=404, detail="Ce modèle n'est pas disponible dans la configuration actuelle.")
    variable = {
        "groq": "MODELE", "gemini": "MODELE_GEMINI", "openrouter": "MODELE_OPENROUTER",
        "mistral": "MODELE_MISTRAL", "deepseek": "MODELE_DEEPSEEK", "openai": "MODELE_OPENAI",
        "ollama": "MODELE_OLLAMA",
    }[fournisseur]
    with _LOCK:
        os.environ["FOURNISSEUR"] = fournisseur
        os.environ["MODELE"] = modele
        os.environ[variable] = modele
        llm.reinitialiser()
    return {
        "ok": True,
        "message": "Modèle activé : " + option["libelle"] + " · " + modele,
        "config": _config(),
    }


def _exiger_bureau() -> None:
    """Ces routes ne servent qu'à la fenêtre locale de l'application de bureau."""
    if os.environ.get("NEXORA_DESKTOP", "").strip() != "1":
        raise HTTPException(status_code=404, detail="Route réservée à l'application de bureau.")


@app.get("/api/desktop/config")
def desktop_config():
    _exiger_bureau()
    modeles = _lire_modeles_ollama()
    return {
        "bureau": True,
        **configuration_bureau.etat(),
        "modeles_ollama": modeles or [],
        "ollama_joignable": modeles is not None,
    }


@app.post("/api/desktop/config")
def desktop_config_enregistrer(payload: dict):
    """Enregistre un fournisseur, son modèle et sa clé, sans renvoyer la clé."""
    _exiger_bureau()
    fournisseur = str(payload.get("fournisseur") or "").strip().lower()
    modele = str(payload.get("modele") or "").strip()
    if fournisseur not in configuration_bureau.FOURNISSEURS_BUREAU:
        raise HTTPException(status_code=400, detail="Choisis un fournisseur proposé dans la liste.")
    if fournisseur == "ollama":
        modeles = _lire_modeles_ollama()
        if modeles is None:
            raise HTTPException(
                status_code=503,
                detail="Ollama ne répond pas sur localhost:11434. Installe Ollama, lance-le puis réessaie.",
            )
        noms = [m["nom"] for m in modeles]
        if not noms:
            raise HTTPException(
                status_code=503,
                detail="Aucun modèle Ollama installé. Lance par exemple : ollama pull qwen2.5:3b",
            )
        if modele not in noms:
            raise HTTPException(
                status_code=404,
                detail="Ce modèle Ollama n'est pas installé. Choisis-en un dans la liste.",
            )
    try:
        etat = configuration_bureau.enregistrer_modele(
            fournisseur,
            modele,
            str(payload.get("cle") or ""),
        )
    except configuration_bureau.ErreurConfigurationBureau as erreur:
        raise HTTPException(status_code=400, detail=str(erreur))

    fiche = next(f for f in etat["fournisseurs"] if f["id"] == fournisseur)
    if fournisseur == "ollama":
        message = "Ollama local activé : " + fiche["modele"] + ". Aucune clé cloud n'est nécessaire."
    else:
        message = (
            fiche["libelle"] + " activé avec le modèle " + fiche["modele"] +
            ". La clé est enregistrée sur cet ordinateur."
        )
    return {
        "ok": True,
        "message": message,
        "config": _config(),
        "etat": etat,
    }


@app.post("/api/desktop/dictation")
def desktop_dictee_enregistrer(payload: dict):
    """Enregistre une clé Groq pour la dictée sans changer le fournisseur actif."""
    _exiger_bureau()
    try:
        etat = configuration_bureau.enregistrer_cle_dictee(str(payload.get("cle") or ""))
    except configuration_bureau.ErreurConfigurationBureau as erreur:
        raise HTTPException(status_code=400, detail=str(erreur))
    return {
        "ok": True,
        "message": "La dictée vocale est prête.",
        "etat": etat,
    }


@app.get("/api/sample")
def sample(method: str = "uml", type: str = "classes"):
    methode = _methode(method)
    if methode == "merise":
        return {"texte": MODELE_PROMPT_DETAILLE}
    type_uml = _type_uml(type)
    return {"texte": MODELES_PROMPTS_DETAILLES.get(type_uml, MODELE_PROMPT_DETAILLE)}


@app.post("/api/session")
def new_session(payload: dict):
    public = _new_session(payload)
    return {"sessionId": public["sessionId"], "state": public}


@app.post("/api/session/restore")
def restore_session(payload: dict):
    sid = str(payload.get("sessionId") or "") or _nid()
    snapshot = payload.get("snapshot")
    if isinstance(snapshot, dict) and snapshot.get("methode"):
        _SESSIONS[sid] = snapshot
    elif sid not in _SESSIONS:
        raise HTTPException(status_code=404, detail="Session expirée.")
    return {"sessionId": sid, "state": _public(sid, _SESSIONS[sid])}


@app.get("/api/session/{sid}")
def get_session(sid: str):
    session = _session(sid)
    return {"sessionId": sid, "state": _public(sid, session)}


@app.post("/api/audit/start")
def start_audit(payload: dict):
    description = str(payload.get("description") or "").strip()
    if not description:
        raise HTTPException(status_code=400, detail="Écris d'abord une description (ou choisis un exemple), puis relance l'audit.")
    methode = _methode(payload.get("method") or "uml")
    niveau = _niveau(payload.get("level") or "L2")
    type_uml = _type_uml(payload.get("type") or "classes")
    mode = str(payload.get("mode") or "fast")
    if methode == "uml" and niveau == "L1":
        raise HTTPException(status_code=400, detail="UML est réservé aux L2 et L3. Choisis Merise - MCD en L1.")
    if methode == "uml" and _type_incoherent(description, type_uml):
        message = ("Ton énoncé décrit des classes (il parle de multiplicités), mais le type "
                   "sélectionné est « " + LIBELLES_TYPES.get(type_uml, type_uml) + " ». "
                   "Choisis « Diagramme de classes » puis relance.")
        raise HTTPException(status_code=400, detail=message)

    try:
        session = agent.nouvelle_session(methode, niveau, type_uml)
    except ValueError as erreur:
        raise HTTPException(status_code=400, detail=str(erreur))
    session["_enonce"] = description
    sid = str(payload.get("sessionId") or "") or _nid()
    with _LOCK:
        _SESSIONS[sid] = session
        job_id = _nid("job")
        job = {"status": "running", "journal": [], "error": "", "sid": sid, "state": None}
        _JOBS[job_id] = job

    def on_etape(phrase: str):
        with _LOCK:
            job["journal"].append(str(phrase))

    def travail():
        try:
            if mode == "agent":
                result = agent.audit_avec_boucle_agent(
                    description, methode, niveau, on_etape=on_etape,
                    type_diagramme=type_uml,
                )
            else:
                result = agent.audit_automatique(
                    description, methode, niveau, on_etape=on_etape,
                    type_diagramme=type_uml, redaction_ia=False,
                )
            session_finale = agent.session_depuis_audit(result, methode, niveau)
            session_finale["_enonce"] = description
            session_finale["_rapport_audit"] = result.get("rapport", "")
            session_finale["_bilan"] = ""
            session_finale["_hypotheses"] = list(result.get("hypotheses") or [])
            if agent._modele_est_vide(result.get("modele") or {}):
                session_finale["etat"] = "CLARIFIER"
            with _LOCK:
                _SESSIONS[sid] = session_finale
                job["journal"] = list(result.get("journal") or job["journal"])
                job["state"] = _public(sid, session_finale)
                job["status"] = "done"
        except Exception as erreur:
            with _LOCK:
                job["status"] = "error"
                job["error"] = agent._message_erreur_extraction(erreur)

    threading.Thread(target=travail, daemon=True).start()
    return {"jobId": job_id, "sessionId": sid}


@app.get("/api/audit/status/{job_id}")
def audit_status(job_id: str):
    job = _JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Travail d'audit introuvable.")
    with _LOCK:
        reponse = {"status": job["status"], "journal": list(job["journal"]),
                   "error": job.get("error") or "", "sessionId": job.get("sid")}
        if job.get("state") is not None:
            reponse["state"] = job["state"]
    return reponse


@app.post("/api/validate")
def validate(payload: dict):
    sid, session = _ensure_session(payload)
    texte = payload.get("json")
    if texte is None:
        raise HTTPException(status_code=400, detail="Aucun JSON reçu.")
    if not isinstance(texte, str):
        texte = json.dumps(texte, ensure_ascii=False, indent=2)
    try:
        reponse = agent.valider_modele(session, texte)
    except Exception as erreur:
        reponse = "Je n'ai pas pu vérifier ce modèle : " + str(erreur)
    if session.get("etat") == "BILAN":
        session["_bilan"] = reponse
    return {"reply": reponse, "replyHtml": _html(reponse), "state": _public(sid, session)}


@app.post("/api/mentor/start")
def mentor_start(payload: dict):
    sid, session = _ensure_session(payload)
    if not session.get("modele"):
        reponse = ("Lance d'abord un audit (ou décris ton sujet en mode mentor) "
                   "pour que nous ayons un modèle à corriger.")
    else:
        try:
            reponse = agent.demarrer_mentor(session)
        except Exception as erreur:
            reponse = "Le mentor n'a pas pu démarrer : " + str(erreur)
        if session.get("etat") == "BILAN":
            session["_bilan"] = reponse
    return {"reply": reponse, "replyHtml": _html(reponse), "state": _public(sid, session)}


@app.post("/api/mentor/message")
def mentor_message(payload: dict):
    sid, session = _ensure_session(payload)
    message = str(payload.get("message") or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Écris un message pour le mentor.")
    try:
        reponse = agent.envoyer_message(session, message)
    except Exception as erreur:
        reponse = "Désolé, je n'ai pas pu répondre : " + str(erreur)
    if session.get("etat") == "BILAN":
        session["_bilan"] = reponse
    return {
        "reply": reponse,
        "replyHtml": _html(reponse),
        "feedback": _retour_mentor(reponse),
        "state": _public(sid, session),
    }


@app.post("/api/jury/start")
def jury_start(payload: dict):
    sid, session = _ensure_session(payload)
    try:
        reponse = agent.demarrer_jury_virtuel(session)
    except Exception as erreur:
        reponse = "Le jury virtuel n'a pas pu démarrer : " + str(erreur)
    return {"reply": reponse, "replyHtml": _html(reponse), "state": _public(sid, session)}


@app.post("/api/sql")
def sql(payload: dict):
    sid, session = _ensure_session(payload)
    modele = session.get("modele")
    if not isinstance(modele, dict) or agent._modele_est_vide(modele):
        raise HTTPException(status_code=400, detail="Lance d'abord un audit pour obtenir un modèle.")
    try:
        resultat = outils.proposer_tables(modele)
    except Exception as erreur:
        raise HTTPException(status_code=400, detail=str(erreur))
    session["_module_b_md"] = ""
    session["_module_b_sql"] = resultat.get("sql", "")
    return {"result": resultat, "state": _public(sid, session)}


@app.post("/api/chat")
def chat(payload: dict):
    sid, session = _ensure_session(payload)
    message = str(payload.get("message") or "").strip()
    if not message:
        raise HTTPException(status_code=400, detail="Écris une question.")
    historique = session.setdefault("_chat_history", [])
    try:
        reponse, utilises = agent.repondre(message, historique)
    except Exception as erreur:
        reponse, utilises = "Désolé, je n'ai pas pu répondre : " + str(erreur), []
    historique.append({"role": "user", "content": message})
    historique.append({"role": "assistant", "content": reponse})
    session["_chat_history"] = historique[-12:]
    return {"reply": reponse, "replyHtml": _html(reponse), "tools": list(utilises or []),
            "state": _public(sid, session)}

@app.post("/api/extract")
def extract(payload: dict):
    """Extrait le texte d'un PDF, DOCX ou fichier texte envoyé par le navigateur."""
    nom = str(payload.get("filename") or "fichier")
    extension = nom.rsplit(".", 1)[-1].lower() if "." in nom else ""
    brut = payload.get("data") or ""
    try:
        donnees = base64.b64decode(brut)
    except Exception:
        raise HTTPException(status_code=400, detail="Fichier illisible (base64 invalide).")
    if len(donnees) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Fichier trop volumineux (maximum 15 Mo).")
    texte = ""
    try:
        if extension in {"txt", "md", "markdown", "json", "csv", "xml", "yml", "yaml", "py", "js", "html", "htm"}:
            texte = donnees.decode("utf-8")
        elif extension == "docx":
            from docx import Document
            document = Document(io.BytesIO(donnees))
            morceaux = [p.text for p in document.paragraphs if p.text.strip()]
            for table in document.tables:
                for ligne in table.rows:
                    cellules = [c.text.strip() for c in ligne.cells]
                    if any(cellules):
                        morceaux.append(" | ".join(cellules))
            texte = "\n".join(morceaux)
        elif extension == "pdf":
            from pypdf import PdfReader
            lecteur = PdfReader(io.BytesIO(donnees))
            texte = "\n".join((page.extract_text() or "") for page in lecteur.pages)
        elif extension == "doc":
            raise HTTPException(status_code=400, detail="Le format .doc ancien n'est pas pris en charge. Enregistre le document en .docx ou colle son texte.")
        else:
            raise HTTPException(status_code=400, detail="Extraction automatique non disponible pour ce format. Formats acceptés : TXT, Markdown, JSON, CSV, PDF, DOCX.")
    except HTTPException:
        raise
    except Exception as erreur:
        raise HTTPException(status_code=400, detail="Extraction impossible dans ce fichier : " + str(erreur))
    texte = re.sub(r"[ \t]+", " ", texte or "")
    texte = re.sub(r"\n{3,}", "\n\n", texte).strip()
    if not texte:
        raise HTTPException(status_code=400, detail="Le fichier ne contient aucun texte lisible.")
    tronque = len(texte) > 30000
    return {"texte": texte[:30000], "tronque": tronque, "filename": nom}


@app.post("/api/chat/reset")
def chat_reset(payload: dict):
    sid, session = _ensure_session(payload)
    session["_chat_history"] = []
    return {"state": _public(sid, session)}

def _erreur_transcription(reponse) -> str:
    """Message lisible sans jamais exposer la clé utilisée."""
    try:
        data = reponse.json()
        erreur = data.get("error") if isinstance(data, dict) else None
        if isinstance(erreur, dict):
            return str(erreur.get("message") or erreur.get("code") or "erreur du fournisseur")
        if isinstance(erreur, str):
            return erreur
    except Exception:
        pass
    return "erreur HTTP " + str(reponse.status_code)


def _transcrire_audio(donnees: bytes, mime: str = "audio/webm", langue: str = "fr") -> str:
    """Transcrit une dictée avec Whisper via l'API compatible OpenAI de Groq.

    Le navigateur enregistre l'audio en WebM/Opus avec MediaRecorder et envoie
    le blob ici. On garde Whisper large v3 (meilleur en français que la version
    turbo dans nos essais). Si le modèle principal échoue, on tente le modèle
    de repli configurable avant de remonter une erreur lisible.
    """
    cle = os.getenv("GROQ_API_KEY", "").strip()
    if not cle:
        if os.environ.get("NEXORA_DESKTOP", "").strip() == "1":
            detail = (
                "La dictée n'est pas configurée. Ouvre Paramètres IA dans la barre latérale "
                "et enregistre une clé Groq."
            )
        else:
            detail = "La transcription vocale n'est pas configurée. Ajoute GROQ_API_KEY dans le fichier .env."
        raise HTTPException(
            status_code=503,
            detail=detail,
        )
    extension = "webm" if "webm" in mime else ("mp4" if "mp4" in mime else ("ogg" if "ogg" in mime else "wav"))
    principal = os.getenv("NEXORA_STT_MODEL", "whisper-large-v3").strip() or "whisper-large-v3"
    modeles = [principal]
    secours = os.getenv("NEXORA_STT_MODEL_SECOURS", "whisper-large-v3-turbo").strip()
    if secours and secours not in modeles:
        modeles.append(secours)
    invite = ("Énoncé de génie logiciel en français : UML, Merise, diagramme de classes, "
              "cardinalité, multiplicité, association, entité, attribut, clé primaire, "
              "clé étrangère, date d'emprunt, date de retour.")
    derniere_erreur = "service indisponible"
    for modele in modeles:
        try:
            reponse = requests.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": "Bearer " + cle},
                files={"file": ("dictee." + extension, donnees, mime or "audio/webm")},
                data={"model": modele, "language": langue or "fr", "response_format": "json",
                      "temperature": "0", "prompt": invite},
                timeout=60,
            )
        except requests.RequestException as erreur:
            derniere_erreur = str(erreur)[:300]
            continue
        if reponse.status_code == 200:
            try:
                texte = str(reponse.json().get("text") or "").strip()
            except ValueError:
                texte = ""
            if texte:
                return texte
            derniere_erreur = "transcription vide"
            continue
        if reponse.status_code == 429:
            # Ne pas réessayer avec un autre modèle : cela consommerait un second
            # quota et est trompeur pour l'utilisateur. L'aperçu est déjà limité
            # côté navigateur pour respecter les 10 requêtes par minute.
            raise HTTPException(
                status_code=429,
                detail="Limite de transcription Groq atteinte (10 requêtes par minute). "
                       "Patiente quelques secondes puis réessaie.",
            )
        derniere_erreur = _erreur_transcription(reponse)
        if reponse.status_code not in (400, 404, 500, 502, 503):
            break
    raise HTTPException(status_code=502, detail=derniere_erreur)


@app.post("/api/transcribe")
def transcribe(payload: dict):
    """Reçoit une dictée (blob audio en base64) et renvoie son texte."""
    brut = payload.get("data") or ""
    if not brut:
        raise HTTPException(status_code=400, detail="Aucun enregistrement audio reçu.")
    try:
        donnees = base64.b64decode(brut)
    except Exception:
        raise HTTPException(status_code=400, detail="Enregistrement audio illisible.")
    if len(donnees) < 100:
        raise HTTPException(status_code=400, detail="L'enregistrement est trop court. Réessaie en parlant plus longtemps.")
    if len(donnees) > 25 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Enregistrement trop long (maximum 25 Mo).")
    mime = str(payload.get("mime") or "audio/webm")
    texte = _transcrire_audio(donnees, mime, str(payload.get("language") or "fr"))
    return {"texte": texte}
