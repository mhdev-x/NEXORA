"""Configuration des fournisseurs d'IA pour l'application de bureau.

L'utilisateur choisit un fournisseur, un modèle, puis saisit sa clé. Les clés
ne sont jamais embarquées dans l'application et ne sont jamais renvoyées vers
la fenêtre après enregistrement. Chaque fournisseur garde sa propre clé et son
propre choix de modèle dans le fichier .env du dossier de données personnel.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from dotenv import dotenv_values, set_key, unset_key

import llm
from nexora_chemins import fichier_configuration


class ErreurConfigurationBureau(ValueError):
    """Erreur lisible à afficher dans les paramètres de l'application."""


FOURNISSEURS_BUREAU: dict[str, dict] = {
    "groq": {
        "libelle": "Groq",
        "description": "Rapide, avec un quota gratuit. La clé Groq sert aussi à la dictée vocale.",
        "modele_variable": "MODELE_GROQ",
        "modele_defaut": llm.MODELE_GROQ_DEFAUT,
        "modeles": ["openai/gpt-oss-20b", "llama-3.3-70b-versatile", "qwen/qwen3-32b"],
        "console_url": "https://console.groq.com/keys",
        "exemple_cle": "gsk_...",
        "cle_variable": "GROQ_API_KEY",
        "local": False,
    },
    "gemini": {
        "libelle": "Google Gemini",
        "description": "Clé à créer dans Google AI Studio.",
        "modele_variable": "MODELE_GEMINI",
        "modele_defaut": "gemini-flash-lite-latest",
        "modeles": ["gemini-flash-lite-latest", "gemini-flash-latest", "gemini-pro-latest"],
        "console_url": "https://aistudio.google.com/apikey",
        "exemple_cle": "AIza...",
        "cle_variable": "GEMINI_API_KEY",
        "local": False,
    },
    "openrouter": {
        "libelle": "OpenRouter",
        "description": "Un seul accès pour de nombreux modèles.",
        "modele_variable": "MODELE_OPENROUTER",
        "modele_defaut": "openrouter/auto",
        "modeles": ["openrouter/auto"],
        "console_url": "https://openrouter.ai/keys",
        "exemple_cle": "sk-or-v1-...",
        "cle_variable": "OPENROUTER_API_KEY",
        "local": False,
    },
    "mistral": {
        "libelle": "Mistral AI",
        "description": "Fournisseur français de modèles Mistral.",
        "modele_variable": "MODELE_MISTRAL",
        "modele_defaut": "mistral-small-latest",
        "modeles": ["mistral-small-latest", "mistral-medium-latest", "mistral-large-latest"],
        "console_url": "https://console.mistral.ai/api-keys",
        "exemple_cle": "ta clé Mistral",
        "cle_variable": "MISTRAL_API_KEY",
        "local": False,
    },
    "deepseek": {
        "libelle": "DeepSeek",
        "description": "Modèles DeepSeek, dont la version de raisonnement.",
        "modele_variable": "MODELE_DEEPSEEK",
        "modele_defaut": "deepseek-chat",
        "modeles": ["deepseek-chat", "deepseek-reasoner"],
        "console_url": "https://platform.deepseek.com/api_keys",
        "exemple_cle": "sk-...",
        "cle_variable": "DEEPSEEK_API_KEY",
        "local": False,
    },
    "openai": {
        "libelle": "OpenAI",
        "description": "Modèles GPT d'OpenAI.",
        "modele_variable": "MODELE_OPENAI",
        "modele_defaut": "gpt-4o-mini",
        "modeles": ["gpt-4o-mini", "gpt-4.1-mini", "gpt-4o"],
        "console_url": "https://platform.openai.com/api-keys",
        "exemple_cle": "sk-...",
        "cle_variable": "OPENAI_API_KEY",
        "local": False,
    },
    "ollama": {
        "libelle": "Ollama local",
        "description": "Fonctionne sur cet ordinateur, sans clé cloud.",
        "modele_variable": "MODELE_OLLAMA",
        "modele_defaut": llm.MODELE_OLLAMA_DEFAUT,
        "modeles": [],
        "console_url": "https://ollama.com/download",
        "exemple_cle": "",
        "cle_variable": None,
        "local": True,
    },
}

ORDRE_FOURNISSEURS = tuple(FOURNISSEURS_BUREAU)


def _chemin() -> Path:
    return fichier_configuration()


def _lire_valeurs() -> dict[str, str]:
    chemin = _chemin()
    if not chemin.is_file():
        return {}
    try:
        brut = dotenv_values(chemin)
    except (OSError, UnicodeError):
        return {}
    return {cle: str(valeur or "") for cle, valeur in brut.items() if cle}


def _protéger_fichier(chemin: Path) -> None:
    """La configuration contient des clés API : elle reste privée à l'utilisateur."""
    try:
        os.chmod(chemin, 0o600)
    except OSError:
        # Sous Windows, les droits sont gérés par le dossier du profil.
        pass


def _enregistrer(modifications: dict[str, str], suppressions: tuple[str, ...] = ()) -> None:
    chemin = _chemin()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if not chemin.exists():
        chemin.touch(mode=0o600, exist_ok=True)
    for cle in suppressions:
        unset_key(str(chemin), cle)
    for cle, valeur in modifications.items():
        set_key(str(chemin), cle, valeur, quote_mode="always")
    _protéger_fichier(chemin)
    for cle in suppressions:
        os.environ.pop(cle, None)
    for cle, valeur in modifications.items():
        os.environ[cle] = valeur


def _valeur(nom: str, valeurs: dict[str, str]) -> str:
    return os.environ.get(nom, "").strip() or valeurs.get(nom, "").strip()


def _fournisseur_force(valeurs: dict[str, str]) -> str:
    return _valeur("FOURNISSEUR", valeurs).lower()


def _modele_du_fournisseur(
    identifiant: str, meta: dict, valeurs: dict[str, str], actif: str
) -> str:
    modele = _valeur(meta["modele_variable"], valeurs)
    if not modele and identifiant == "groq" and actif in ("", "groq"):
        # Compatibilité avec les anciens .env qui n'avaient que MODELE pour Groq.
        modele = _valeur("MODELE", valeurs)
    if not modele and identifiant == actif:
        modele = _valeur("MODELE", valeurs)
    return modele or meta["modele_defaut"]


def _active(valeurs: dict[str, str]) -> str:
    force = _fournisseur_force(valeurs)
    if force in FOURNISSEURS_BUREAU:
        return force
    if force:
        return ""
    noms = []
    try:
        noms = [f.get("nom") for f in llm.lister_fournisseurs()]
    except Exception:
        pass
    choisi = llm.DERNIER_FOURNISSEUR or (noms[0] if noms else "")
    return choisi if choisi in FOURNISSEURS_BUREAU else ""


def _etat_fournisseur(identifiant: str, meta: dict, valeurs: dict[str, str], actif: str) -> dict:
    local = bool(meta.get("local"))
    cle_configuree = None
    if not local:
        cle_configuree = bool(_valeur(meta["cle_variable"], valeurs))
    return {
        "id": identifiant,
        "libelle": meta["libelle"],
        "description": meta["description"],
        "local": local,
        "cle_requise": not local,
        "cle_configuree": cle_configuree,
        "modele": _modele_du_fournisseur(identifiant, meta, valeurs, actif),
        "modele_par_defaut": meta["modele_defaut"],
        "modeles": list(meta.get("modeles") or []),
        "console_url": meta["console_url"],
        "exemple_cle": meta["exemple_cle"],
        "actif": identifiant == actif,
    }


def etat() -> dict:
    """État affichable, sans aucune valeur secrète."""
    valeurs = _lire_valeurs()
    actif = _active(valeurs)
    fournisseurs = [
        _etat_fournisseur(identifiant, FOURNISSEURS_BUREAU[identifiant], valeurs, actif)
        for identifiant in ORDRE_FOURNISSEURS
    ]
    force = _fournisseur_force(valeurs)
    ollama = next(f for f in fournisseurs if f["id"] == "ollama")
    groq = next(f for f in fournisseurs if f["id"] == "groq")
    dictee_configuree = bool(groq["cle_configuree"])
    return {
        "fournisseur": force or "auto",
        "fournisseur_actif": actif,
        "fournisseur_propose": force if force in FOURNISSEURS_BUREAU else "groq",
        "modele_ollama": ollama["modele"],
        "groq_configure": dictee_configuree,
        "dictee_configuree": dictee_configuree,
        "fichier_existe": _chemin().is_file(),
        "fournisseurs": fournisseurs,
    }


def _nettoyer_modele(modele: str) -> str:
    modele = (modele or "").strip()
    if not modele:
        return ""
    if len(modele) > 200 or re.search(r"\s", modele):
        raise ErreurConfigurationBureau(
            "Le nom du modèle doit être le nom exact fourni par le fournisseur, sans espace."
        )
    return modele


def _nettoyer_cle(cle: str, meta: dict) -> str:
    cle = (cle or "").strip()
    if cle.lower().startswith("bearer "):
        cle = cle[7:].strip()
    if not cle:
        return ""
    if len(cle) < 16 or re.search(r"\s", cle) or "votre_cle" in cle.lower():
        raise ErreurConfigurationBureau(
            "La clé API de " + meta["libelle"] + " semble incomplète. Colle la clé complète, sans espace."
        )
    return cle


def enregistrer_modele(fournisseur: str, modele: str = "", cle: str = "") -> dict:
    """Enregistre le fournisseur, son modèle et sa clé, puis les active.

    Les clés des autres fournisseurs restent dans le fichier : un utilisateur
    peut passer de DeepSeek à Gemini puis revenir sans ressaisir ses clés.
    """
    identifiant = (fournisseur or "").strip().lower()
    if identifiant not in FOURNISSEURS_BUREAU:
        raise ErreurConfigurationBureau("Choisis un fournisseur proposé dans la liste.")
    meta = FOURNISSEURS_BUREAU[identifiant]
    valeurs = _lire_valeurs()
    actif = _active(valeurs)
    modele_choisi = _nettoyer_modele(modele) or _modele_du_fournisseur(
        identifiant, meta, valeurs, actif
    )

    modifications: dict[str, str] = {}
    suppressions: tuple[str, ...] = ()
    if meta.get("local"):
        modifications = {
            meta["modele_variable"]: modele_choisi,
            "FOURNISSEUR": identifiant,
        }
        suppressions = ("MODELE",)
    else:
        cle_choisie = _nettoyer_cle(cle, meta)
        if not cle_choisie:
            cle_choisie = _valeur(meta["cle_variable"], valeurs)
        if not cle_choisie:
            raise ErreurConfigurationBureau(
                "Entre la clé API de " + meta["libelle"] + " pour continuer."
            )
        modifications = {
            meta["cle_variable"]: cle_choisie,
            meta["modele_variable"]: modele_choisi,
            "MODELE": modele_choisi,
            "FOURNISSEUR": identifiant,
        }

    _enregistrer(modifications, suppressions=suppressions)
    llm.reinitialiser()
    return etat()


def enregistrer_cle_dictee(cle: str) -> dict:
    """Enregistre une clé Groq pour la dictée, sans changer le fournisseur actif."""
    meta = FOURNISSEURS_BUREAU["groq"]
    cle_choisie = _nettoyer_cle(cle, meta)
    if not cle_choisie:
        valeurs = _lire_valeurs()
        cle_choisie = _valeur("GROQ_API_KEY", valeurs)
    if not cle_choisie:
        raise ErreurConfigurationBureau(
            "Entre la clé API Groq pour activer la dictée vocale."
        )
    _enregistrer({"GROQ_API_KEY": cle_choisie})
    return etat()


def enregistrer_groq(cle: str) -> dict:
    """Ancien nom conservé pour les appelants qui ne choisissaient que Groq."""
    return enregistrer_modele("groq", "", cle)


def utiliser_ollama(modele: str) -> dict:
    """Active un modèle Ollama déjà installé, sans clé cloud."""
    return enregistrer_modele("ollama", modele)
