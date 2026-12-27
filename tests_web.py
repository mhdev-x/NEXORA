"""Tests de l'interface web NEXORA branchée sur le vrai moteur Python.

Aucun appel réseau : les fonctions qui appellent le LLM sont remplacées par
des réponses déterministes. Les règles, les modèles, le diagramme Mermaid,
le SQL et les fonctions de session restent les vraies fonctions du projet.
"""

import base64
import io
import json
import os
import sys
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import agent
import llm
import outils
import web_server

MODELES = json.loads((ROOT / "tests_data" / "modeles_tests.json").read_text())


@pytest.fixture(autouse=True)
def vider_sessions():
    web_server._SESSIONS.clear()
    web_server._JOBS.clear()
    yield
    web_server._SESSIONS.clear()
    web_server._JOBS.clear()


@pytest.fixture
def client():
    with TestClient(web_server.app) as c:
        yield c


def _modele_uml():
    return outils.normaliser_modele(MODELES["uml"]["correct"])


def _faux_audit(journal=None, avec_erreur=True):
    modele = _modele_uml()
    erreurs = []
    if avec_erreur:
        erreurs = [{"code": "U4", "gravite": "erreur", "elements": ["LigneCommande"],
                    "message_technique": "Multiplicité absente sur une extrémité"}]

    def faux(description, methode, niveau="L2", on_etape=None, type_diagramme="classes",
             redaction_ia=True):
        phrases = journal or ["Lecture de la description.", "Modèle extrait.",
                              "Vérification avec les règles UML.", "Rapport rédigé."]
        if on_etape:
            for p in phrases:
                on_etape(p)
        return {
            "modele": modele,
            "erreurs": erreurs,
            "diagramme": outils.dessiner_diagramme(modele),
            "rapport": "# Rapport d'audit - UML\n\nUn texte **réel**.",
            "journal": list(phrases),
            "hypotheses": [],
            "regles_gestion": [],
        }

    return faux


def _lancer_audit(client, monkeypatch, avec_erreur=True):
    monkeypatch.setattr(agent, "audit_automatique", _faux_audit(avec_erreur=avec_erreur))
    r = client.post("/api/audit/start", json={
        "method": "uml", "level": "L2", "type": "classes", "mode": "fast",
        "description": "Une bibliothèque prête des livres aux étudiants.",
    })
    assert r.status_code == 200, r.text
    job = r.json()["jobId"]
    statut = {}
    for _ in range(200):
        statut = client.get(f"/api/audit/status/{job}").json()
        if statut["status"] != "running":
            break
        time.sleep(0.02)
    assert statut["status"] == "done"
    return r.json()["sessionId"], statut


def test_la_page_sert_le_prototype_et_la_bridge_api(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.text
    assert 'id="nx-root"' in html
    assert "/web/nexora_api.js" in html
    assert "/assets/mermaid.min.js" in html
    assert 'href="/web/nexora.css"' in html
    assert "tailwind" not in html.lower()
    assert 'id="previewBar"' not in html  # la barre de simulation n'est plus dans la production
    assert "connecter" not in html.lower()  # pas de texte de consigne dans la page
    assert '<textarea' in html and 'nx-champ-message-extensible' in html and 'nx-champ-dialogue-extensible' in html
    assert 'id="backToTopBtn"' in html and 'nx-bouton-haut-de-page' in html
    assert 'id="ollamaNotice"' in html and 'nx-encart-local' in html
    assert 'id="modelPickerDialog"' in html and 'id="modelPickerBtn"' in html
    js=client.get('/web/nexora_api.js').text
    assert 'nxAjusterChampMessage' in js and 'window.scrollTo({ top: 0' in js
    assert '!e.shiftKey' in html
    assert (ROOT / 'Dockerfile').is_file() and (ROOT / 'docker-compose.production.yml').is_file()
    assert 'uvicorn web_server:app' in (ROOT / 'Dockerfile').read_text()
    assert 'USER nexora' in (ROOT / 'Dockerfile').read_text()
    assert '.env.production' in (ROOT / '.gitignore').read_text()
    assert 'embellirRapportAudit' in js and 'nx-rapport-constat' in js and 'nx-rapport-pli' in js
    assert 'nx-retour-mentor' in html and 'data-verdict' in html and 'feedback' in js
    assert 'nx-rich nx-rich--message' in html


def test_les_scripts_statiques_sont_servis(client):
    r = client.get("/web/nexora_api.js")
    assert r.status_code == 200
    assert "function runAudit" in r.text
    assert client.get("/assets/mermaid.min.js").status_code == 200


def test_la_configuration_indique_le_modele_et_les_fournisseurs(client, monkeypatch):
    for variable in ("FOURNISSEUR", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY",
                     "MISTRAL_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY", "MODELE",
                     "MODELE_GEMINI", "MODELE_OPENROUTER", "MODELE_MISTRAL",
                     "MODELE_DEEPSEEK", "MODELE_OPENAI", "MODELE_OLLAMA"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("FOURNISSEUR", "ollama")
    monkeypatch.setenv("GROQ_API_KEY", "cle-test")
    monkeypatch.setenv("MODELE", "qwen2.5:3b")
    monkeypatch.setenv("MODELE_OLLAMA", "qwen2.5:3b")
    monkeypatch.setenv("GEMINI_API_KEY", "cle-test")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    monkeypatch.setattr(llm, "modele_qui_repond", lambda: "")
    modeles = [
        {"nom": "qwen2.5:3b", "parametres": "3.1B", "quantisation": "Q4_K_M",
         "taille_go": 1.9, "capacites": ["completion", "tools"]},
        {"nom": "llama3.2:3b", "parametres": "3.2B", "quantisation": "Q4_K_M",
         "taille_go": 2.0, "capacites": ["completion", "tools"]},
    ]
    monkeypatch.setattr(web_server, "_lire_modeles_ollama", lambda: modeles)
    data = client.get("/api/config").json()
    assert "fournisseurs" in data and "modele" in data and "alerte" in data
    assert data["fournisseurs"] == ["ollama"]
    assert data["mode_local"] is True and data["ollama_pret"] is True
    assert data["alerte"] == ""
    assert "Mode local Ollama actif" in data["message_local"]
    assert [m["nom"] for m in data["modeles_ollama"]] == ["qwen2.5:3b", "llama3.2:3b"]
    assert data["ollama_joignable"] is True
    options = data["options_modeles"]
    assert any(o["fournisseur"] == "ollama" and o["modele"] == "qwen2.5:3b" and o["actif"] for o in options)
    assert any(o["fournisseur"] == "groq" and o["modele"] == "openai/gpt-oss-20b" and not o["local"] for o in options)
    assert any(o["fournisseur"] == "gemini" and o["modele"] == "gemini-test" for o in options)
    assert sum(1 for o in options if o["local"]) == 2

    monkeypatch.setattr(web_server, "_lire_modeles_ollama", lambda: None)
    data = client.get("/api/config").json()
    assert data["mode_local"] is True and data["ollama_pret"] is False
    assert "service ne répond pas" in data["alerte"]
    assert data["modeles_ollama"] == []
    assert any(o["fournisseur"] == "groq" for o in data["options_modeles"])

    monkeypatch.setattr(web_server, "_lire_modeles_ollama", lambda: modeles)
    r = client.post("/api/model/select", json={"fournisseur": "ollama", "modele": "absent:1b"})
    assert r.status_code == 404
    r = client.post("/api/model/select", json={"fournisseur": "ollama", "modele": "llama3.2:3b"})
    assert r.status_code == 200
    assert r.json()["config"]["modele"] == "llama3.2:3b"
    assert r.json()["config"]["mode_local"] is True
    assert os.environ["MODELE"] == "llama3.2:3b"

    r = client.post("/api/model/select", json={"fournisseur": "groq", "modele": "openai/gpt-oss-20b"})
    assert r.status_code == 200
    assert r.json()["config"]["fournisseurs"] == ["groq"]
    assert r.json()["config"]["mode_local"] is False
    assert r.json()["config"]["modele_actif"] == "openai/gpt-oss-20b"
    assert os.environ["FOURNISSEUR"] == "groq"

    r = client.post("/api/model/select", json={"fournisseur": "ollama", "modele": "qwen2.5:3b"})
    assert r.status_code == 200
    assert r.json()["config"]["fournisseurs"] == ["ollama"]

    r = client.post("/api/model/select", json={"fournisseur": "gemini", "modele": "gemini-test"})
    assert r.status_code == 200
    options = r.json()["config"]["options_modeles"]
    assert any(o["fournisseur"] == "groq" and o["modele"] == "openai/gpt-oss-20b" and not o["actif"] for o in options)
    assert any(o["fournisseur"] == "gemini" and o["modele"] == "gemini-test" and o["actif"] for o in options)


def test_nouvelle_session_respecte_les_regles_de_niveau(client):
    r = client.post("/api/session", json={"method": "merise", "level": "L1", "type": "classes"})
    assert r.status_code == 200
    etat = r.json()["state"]
    assert etat["methode"] == "merise"
    assert etat["type_diagramme"] == "mcd"
    assert etat["etat"] == "CLARIFIER"
    assert etat["auditFait"] is False

    r = client.post("/api/session", json={"method": "uml", "level": "L1", "type": "classes"})
    assert r.status_code == 400


def test_un_audit_reel_remplit_journal_rapport_diagramme_et_sql(client, monkeypatch):
    sid, statut = _lancer_audit(client, monkeypatch)
    etat = statut["state"]
    assert etat["auditFait"] is True
    assert etat["diagrammePret"] is True
    assert "classDiagram" in etat["diagramme"]
    assert "<h1>Rapport d'audit" in etat["rapportHtml"]
    assert etat["auditFait"] is True and etat["etat"] == "MENTORER"
    assert len(etat["journal"]) == 4
    assert etat["erreurs"][0]["code"] == "U4"
    assert etat["snapshot"]["methode"] == "uml"

    r = client.post("/api/sql", json={"sessionId": sid})
    assert r.status_code == 200
    sql = r.json()["result"]
    assert sql["tables"] and "CREATE TABLE" in sql["sql"]
    assert "remarques" in sql


def test_audit_refuse_un_enonce_vide_et_un_type_incoherent(client):
    r = client.post("/api/audit/start", json={"description": "   ", "method": "uml", "level": "L2"})
    assert r.status_code == 400
    r = client.post("/api/audit/start", json={
        "description": "Les multiplicités de la classe Client...", "method": "uml",
        "level": "L2", "type": "sequence",
    })
    assert r.status_code == 400
    assert "Type de diagramme" in r.text or "séquence" in r.text or "classes" in r.text


def test_le_mentor_demarre_sur_la_premiere_erreur_puis_accepte_un_message(client, monkeypatch):
    sid, _ = _lancer_audit(client, monkeypatch)
    r = client.post("/api/mentor/start", json={"sessionId": sid})
    assert r.status_code == 200
    assert "U4" in r.json()["reply"]

    appele = {}
    def faux_envoyer(session, message):
        appele["message"] = message
        return "Message mentor simulé"
    monkeypatch.setattr(agent, "envoyer_message", faux_envoyer)
    r = client.post("/api/mentor/message", json={"sessionId": sid, "message": "Ma correction"})
    assert r.status_code == 200
    assert r.json()["reply"] == "Message mentor simulé"
    assert r.json()["feedback"] == "neutral"
    assert appele["message"] == "Ma correction"
    assert "<p>" in r.json()["replyHtml"]

    for reponse_mentor, attendu in [
        ("Bien, tu as compris. Explique encore avec tes mots.", "correct"),
        ("Bien, cette erreur a disparu. Explique-moi pourquoi.", "correct"),
        ("Pas tout à fait encore. Je te réexplique autrement.", "incorrect"),
        ("Ce n'est pas encore corrigé. Relis l'indice.", "incorrect"),
        ("Je ne peux pas évaluer cette explication sans le modèle d'IA.", "uncertain"),
    ]:
        monkeypatch.setattr(agent, "envoyer_message", lambda session, message, r=reponse_mentor: r)
        r = client.post("/api/mentor/message", json={"sessionId": sid, "message": "Ma réponse"})
        assert r.status_code == 200
        assert r.json()["feedback"] == attendu


def test_validation_json_invalide_repond_sans_planter(client, monkeypatch):
    sid, _ = _lancer_audit(client, monkeypatch)
    r = client.post("/api/validate", json={"sessionId": sid, "json": "{ ceci n'est pas du json"})
    assert r.status_code == 200
    assert "pas lisible" in r.json()["reply"]
    assert "state" in r.json()


def test_le_chat_libre_appelle_agent_repondre(client, monkeypatch):
    sid = client.post("/api/session", json={"method": "uml", "level": "L2", "type": "classes"}).json()["sessionId"]
    monkeypatch.setattr(agent, "repondre", lambda q, h=None: ("Réponse libre test", ["chercher_dans_documents"]))
    r = client.post("/api/chat", json={"sessionId": sid, "message": "Qu'est-ce que l'agrégation ?"})
    assert r.status_code == 200
    assert r.json()["reply"] == "Réponse libre test"
    assert r.json()["tools"] == ["chercher_dans_documents"]
    r = client.post("/api/chat/reset", json={"sessionId": sid})
    assert r.status_code == 200


def test_extraction_d_un_document_word_et_d_un_texte(client):
    from docx import Document
    document = Document()
    document.add_paragraph("Un client passe une ou plusieurs commandes.")
    flux = io.BytesIO()
    document.save(flux)
    r = client.post("/api/extract", json={
        "filename": "commande.docx", "data": base64.b64encode(flux.getvalue()).decode(),
    })
    assert r.status_code == 200
    assert "Un client passe" in r.json()["texte"]

    r = client.post("/api/extract", json={
        "filename": "note.txt", "data": base64.b64encode("Un texte simple.".encode()).decode(),
    })
    assert r.status_code == 200
    assert r.json()["texte"] == "Un texte simple."


def test_restaurer_une_session_sauvegardee(client):
    sid = client.post("/api/session", json={"method": "merise", "level": "L2", "type": "classes"}).json()["sessionId"]
    avant = client.get(f"/api/session/{sid}").json()["state"]
    copie = avant["snapshot"]

    # On simule un redémarrage du serveur : la session en mémoire disparaît.
    web_server._SESSIONS.clear()
    r = client.post("/api/session/restore", json={"sessionId": sid, "snapshot": copie})
    assert r.status_code == 200
    assert r.json()["state"]["methode"] == "merise"
    assert r.json()["state"]["type_diagramme"] == "mcd"


def test_le_css_classique_semantique_est_servi_localement(client):
    r = client.get("/web/nexora.css")
    assert r.status_code == 200
    assert "text/css" in r.headers.get("content-type", "")
    css = r.text
    assert "tailwind" not in css.lower()
    assert "@apply" not in css
    assert ".nx-page" in css and ".nx-masque" in css
    assert "@media (min-width:" in css
    assert ".nx-icone-taille-14" in css
    assert ".nx-champ-message-extensible" in css and ".nx-bouton-haut-de-page" in css
    assert "position: sticky" in css and "overflow-x: clip" in css
    assert ".nx-rapport-constat" in css and ".nx-rapport-pli" in css and ".nx-rapport-cours-titre" in css
    assert ".nx-encart-local" in css and ".nx-dialogue-modele" in css and ".nx-carte-modele" in css
    assert '.nx-retour-mentor--correct' in css and '.nx-retour-mentor--incorrect' in css


def test_l_interface_utilise_media_recorder_et_le_serveur_de_transcription(client):
    js = client.get("/web/nexora_api.js").text
    html = client.get("/").text
    assert "MediaRecorder" in js
    assert "/api/transcribe" in js
    assert "SpeechRecognition" not in js
    assert "envoyerApercuLive" in js
    assert "STT_APERCUS_MAX = 8" in js and "STT_INTERVALLE_MS = 6500" in js
    assert 'id="voiceLive"' in html and 'id="chatVoiceLive"' in html


def test_transcription_vocale_recoit_l_audio_et_renvoie_le_texte(client, monkeypatch):
    vu = {}

    def faux_transcrire(donnees, mime="audio/webm", langue="fr"):
        vu.update(donnees=donnees, mime=mime, langue=langue)
        return "Un étudiant peut emprunter plusieurs livres."

    monkeypatch.setattr(web_server, "_transcrire_audio", faux_transcrire)
    audio = b"audio-test-" * 20
    r = client.post("/api/transcribe", json={
        "data": base64.b64encode(audio).decode(), "mime": "audio/webm;codecs=opus", "language": "fr",
    })
    assert r.status_code == 200
    assert r.json()["texte"].startswith("Un étudiant")
    assert vu["donnees"] == audio and vu["mime"].startswith("audio/webm")

    r = client.post("/api/transcribe", json={"data": ""})
    assert r.status_code == 400


def test_une_limite_groq_renvoie_un_message_clair_sans_second_essai(client, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "cle-de-test")
    appels = []

    class Reponse429:
        status_code = 429
        headers = {}

        @staticmethod
        def json():
            return {"error": {"message": "Rate limit reached. Please try again in 6s."}}

    def faux_post(*args, **kwargs):
        appels.append(kwargs)
        return Reponse429()

    monkeypatch.setattr(web_server.requests, "post", faux_post)
    audio = b"a" * 250
    r = client.post("/api/transcribe", json={
        "data": base64.b64encode(audio).decode(), "mime": "audio/webm",
    })
    assert r.status_code == 429
    assert "10 requêtes par minute" in r.text
    assert len(appels) == 1  # pas de second appel inutile avec whisper-large-v3-turbo
