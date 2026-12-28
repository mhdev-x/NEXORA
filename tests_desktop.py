"""Tests du lanceur de bureau et de sa configuration locale.

Aucun appel réseau réel : Ollama et la liste des modèles sont simulés.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import socket
import sys
import types

from dotenv import dotenv_values
from fastapi.testclient import TestClient
import pytest

import configuration_bureau
import desktop
import llm
import nexora_chemins
import web_server


VARIABLES_IA = (
    "FOURNISSEUR", "GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY",
    "MISTRAL_API_KEY", "DEEPSEEK_API_KEY", "OPENAI_API_KEY", "MODELE",
    "MODELE_GEMINI", "MODELE_OPENROUTER", "MODELE_MISTRAL", "MODELE_DEEPSEEK",
    "MODELE_OPENAI", "MODELE_OLLAMA",
)

MODELES_OLLAMA = [
    {
        "nom": "qwen2.5:3b",
        "parametres": "3.1B",
        "quantisation": "Q4_K_M",
        "taille_go": 1.9,
        "capacites": ["completion", "tools"],
    },
]


@pytest.fixture
def client():
    with TestClient(web_server.app) as c:
        yield c


@pytest.fixture
def bureau(tmp_path, monkeypatch):
    donnees = tmp_path / "donnees-nexora"
    for variable in VARIABLES_IA:
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("NEXORA_DATA_DIR", str(donnees))
    monkeypatch.setenv("NEXORA_DESKTOP", "1")
    monkeypatch.setattr(web_server, "_lire_modeles_ollama", lambda: [])
    monkeypatch.setattr(llm, "modele_qui_repond", lambda: "")
    llm.reinitialiser()
    try:
        yield donnees
    finally:
        llm.reinitialiser()
        for variable in VARIABLES_IA:
            os.environ.pop(variable, None)


def test_les_routes_bureau_sont_fermees_hors_application_de_bureau(client, monkeypatch):
    monkeypatch.delenv("NEXORA_DESKTOP", raising=False)
    assert client.get("/api/desktop/config").status_code == 404
    r = client.post("/api/desktop/config", json={"fournisseur": "groq", "cle": "gsk_test_0123456789abcdef"})
    assert r.status_code == 404


def test_tous_les_fournisseurs_sont_proposes_sans_cle(client, bureau):
    r = client.get("/api/desktop/config")
    assert r.status_code == 200
    data = r.json()
    identifiants = [f["id"] for f in data["fournisseurs"]]
    assert identifiants == ["groq", "gemini", "openrouter", "mistral", "deepseek", "openai", "ollama"]
    assert data["fournisseur_propose"] == "groq"
    assert data["dictee_configuree"] is False
    for fiche in data["fournisseurs"]:
        assert fiche["libelle"]
        assert fiche["modele"]
        assert fiche["console_url"].startswith("https://")
        if fiche["local"]:
            assert fiche["cle_requise"] is False and fiche["cle_configuree"] is None
        else:
            assert fiche["cle_requise"] is True and fiche["cle_configuree"] is False
            assert "cle" not in fiche


def test_le_selecteur_de_modele_expose_les_fournisseurs_a_configurer(client, bureau):
    data = client.get("/api/config").json()
    assert data["bureau"] is True
    fiches = data["fournisseurs_bureau"]
    assert [f["id"] for f in fiches] == [
        "groq", "gemini", "openrouter", "mistral", "deepseek", "openai", "ollama",
    ]
    for fiche in fiches:
        assert "cle" not in fiche
        if fiche["local"]:
            assert fiche["cle_configuree"] is None
        else:
            assert fiche["cle_configuree"] is False
            assert fiche["console_url"].startswith("https://")


def test_le_serveur_web_n_expose_pas_les_fournisseurs_du_bureau(client, monkeypatch):
    monkeypatch.delenv("NEXORA_DESKTOP", raising=False)
    data = client.get("/api/config").json()
    assert data["bureau"] is False
    assert data["fournisseurs_bureau"] == []


def test_choisir_deepseek_puis_gemini_conserve_les_cles_et_les_modeles(client, bureau):
    cle_deepseek = "sk-test-deepseek-0123456789"
    cle_gemini = "AIza-test-gemini-0123456789"
    r = client.post("/api/desktop/config", json={
        "fournisseur": "deepseek",
        "modele": "deepseek-reasoner",
        "cle": cle_deepseek,
    })
    assert r.status_code == 200, r.text
    assert cle_deepseek not in r.text
    assert r.json()["config"]["fournisseurs"] == ["deepseek"]
    assert r.json()["config"]["modele"] == "deepseek-reasoner"
    assert os.environ["DEEPSEEK_API_KEY"] == cle_deepseek

    r = client.post("/api/desktop/config", json={
        "fournisseur": "gemini",
        "modele": "gemini-2.5-pro",
        "cle": cle_gemini,
    })
    assert r.status_code == 200, r.text
    assert cle_gemini not in r.text
    assert r.json()["config"]["fournisseurs"] == ["gemini"]
    assert r.json()["config"]["modele"] == "gemini-2.5-pro"
    assert os.environ["DEEPSEEK_API_KEY"] == cle_deepseek
    assert os.environ["GEMINI_API_KEY"] == cle_gemini

    valeurs = dotenv_values(bureau / ".env")
    assert valeurs["DEEPSEEK_API_KEY"] == cle_deepseek
    assert valeurs["GEMINI_API_KEY"] == cle_gemini
    assert valeurs["MODELE_DEEPSEEK"] == "deepseek-reasoner"
    assert valeurs["MODELE_GEMINI"] == "gemini-2.5-pro"

    data = client.get("/api/desktop/config").json()
    assert data["fournisseur_actif"] == "gemini"
    fiches = {f["id"]: f for f in data["fournisseurs"]}
    assert fiches["gemini"]["actif"] is True
    assert fiches["gemini"]["cle_configuree"] is True
    assert fiches["deepseek"]["cle_configuree"] is True
    assert fiches["deepseek"]["modele"] == "deepseek-reasoner"
    assert fiches["gemini"]["modele"] == "gemini-2.5-pro"
    assert cle_deepseek not in str(data) and cle_gemini not in str(data)

    # Un modèle qui n'est pas dans les suggestions reste accepté.
    r = client.post("/api/desktop/config", json={
        "fournisseur": "deepseek",
        "modele": "mon-modele-deepseek",
        "cle": "",
    })
    assert r.status_code == 200, r.text
    assert r.json()["config"]["modele"] == "mon-modele-deepseek"
    assert dotenv_values(bureau / ".env")["DEEPSEEK_API_KEY"] == cle_deepseek


def test_une_cle_absente_est_refusee_sans_changer_le_fournisseur(client, bureau):
    r = client.post("/api/desktop/config", json={
        "fournisseur": "gemini",
        "modele": "gemini-flash-lite-latest",
        "cle": "",
    })
    assert r.status_code == 400
    assert "clé API" in r.json()["detail"]
    assert not (bureau / ".env").exists()
    assert os.environ.get("FOURNISSEUR") is None


def test_la_cle_de_dictee_groq_est_independante_du_fournisseur(client, bureau):
    cle_deepseek = "sk-test-deepseek-0123456789"
    cle_groq = "gsk_test_0123456789abcdefghij"
    r = client.post("/api/desktop/config", json={
        "fournisseur": "deepseek",
        "modele": "deepseek-chat",
        "cle": cle_deepseek,
    })
    assert r.status_code == 200
    r = client.post("/api/desktop/dictation", json={"cle": cle_groq})
    assert r.status_code == 200, r.text
    assert cle_groq not in r.text
    assert os.environ["FOURNISSEUR"] == "deepseek"
    assert os.environ["DEEPSEEK_API_KEY"] == cle_deepseek
    assert os.environ["GROQ_API_KEY"] == cle_groq
    assert r.json()["etat"]["dictee_configuree"] is True

    r = client.get("/api/config")
    assert r.json()["fournisseurs"] == ["deepseek"]
    assert r.json()["modele"] == "deepseek-chat"
    r = client.get("/api/desktop/config")
    fiches = {f["id"]: f for f in r.json()["fournisseurs"]}
    assert fiches["deepseek"]["actif"] is True
    assert fiches["groq"]["cle_configuree"] is True
    assert r.json()["dictee_configuree"] is True

    r = client.post("/api/desktop/dictation", json={"cle": ""})
    assert r.status_code == 200
    assert dotenv_values(bureau / ".env")["GROQ_API_KEY"] == cle_groq


def test_les_chemins_de_donnees_suivent_le_systeme(tmp_path, monkeypatch):
    monkeypatch.delenv("NEXORA_DATA_DIR", raising=False)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    monkeypatch.setattr(sys, "platform", "linux")
    assert nexora_chemins.dossier_donnees() == tmp_path / "xdg" / "NEXORA"

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    assert nexora_chemins.dossier_donnees() == (
        tmp_path / "Library" / "Application Support" / "NEXORA"
    )

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    assert nexora_chemins.dossier_donnees() == tmp_path / "appdata" / "NEXORA"

    monkeypatch.setenv("NEXORA_DATA_DIR", str(tmp_path / "force"))
    assert nexora_chemins.dossier_donnees() == tmp_path / "force"


def test_la_cle_groq_est_enregistree_sans_etre_renvoyee(client, bureau):
    cle = "gsk_test_0123456789abcdefghij"
    r = client.post("/api/desktop/config", json={"fournisseur": "groq", "cle": cle})
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert cle not in r.text
    assert data["config"]["fournisseurs"] == ["groq"]
    assert data["config"]["bureau"] is True
    assert data["etat"]["groq_configure"] is True
    assert os.environ["GROQ_API_KEY"] == cle
    assert os.environ["FOURNISSEUR"] == "groq"
    fichier = bureau / ".env"
    assert fichier.is_file()
    assert dotenv_values(fichier)["GROQ_API_KEY"] == cle
    if os.name != "nt":
        assert fichier.stat().st_mode & 0o777 == 0o600

    r = client.get("/api/desktop/config")
    assert r.status_code == 200
    assert r.json()["groq_configure"] is True
    assert cle not in r.text

    r = client.get("/api/config")
    assert r.json()["bureau"] is True
    options = r.json()["options_modeles"]
    assert any(o["fournisseur"] == "groq" and o["actif"] for o in options)

    # Un champ vide conserve la clé déjà enregistrée, sans la réafficher.
    r = client.post("/api/desktop/config", json={"fournisseur": "groq", "cle": ""})
    assert r.status_code == 200
    assert dotenv_values(fichier)["GROQ_API_KEY"] == cle


def test_une_cle_groq_invalide_est_refusee_sans_ecrire_de_fichier(client, bureau):
    for cle in ("", "pas-une-cle", "gsk_courte", "gsk_test avec espace 0123456789"):
        r = client.post("/api/desktop/config", json={"fournisseur": "groq", "cle": cle})
        assert r.status_code == 400
    assert not (bureau / ".env").exists()


def test_ollama_est_active_avec_un_modele_installe(client, bureau, monkeypatch):
    monkeypatch.setattr(web_server, "_lire_modeles_ollama", lambda: MODELES_OLLAMA)
    r = client.post(
        "/api/desktop/config",
        json={"fournisseur": "ollama", "modele": "qwen2.5:3b"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["config"]["fournisseurs"] == ["ollama"]
    assert data["config"]["mode_local"] is True
    assert data["config"]["bureau"] is True
    assert os.environ["FOURNISSEUR"] == "ollama"
    assert os.environ.get("MODELE") is None
    valeurs = dotenv_values(bureau / ".env")
    assert valeurs["FOURNISSEUR"] == "ollama"
    assert valeurs["MODELE_OLLAMA"] == "qwen2.5:3b"
    assert "MODELE" not in valeurs

    r = client.post(
        "/api/desktop/config",
        json={"fournisseur": "ollama", "modele": "absent:1b"},
    )
    assert r.status_code == 404


def test_ollama_indisponible_ou_sans_modele_donne_un_message_clair(client, bureau, monkeypatch):
    monkeypatch.setattr(web_server, "_lire_modeles_ollama", lambda: None)
    r = client.post(
        "/api/desktop/config",
        json={"fournisseur": "ollama", "modele": "qwen2.5:3b"},
    )
    assert r.status_code == 503
    assert "ne répond pas" in r.json()["detail"]

    monkeypatch.setattr(web_server, "_lire_modeles_ollama", lambda: [])
    r = client.post(
        "/api/desktop/config",
        json={"fournisseur": "ollama", "modele": "qwen2.5:3b"},
    )
    assert r.status_code == 503
    assert "ollama pull" in r.json()["detail"]


def test_le_serveur_local_de_bureau_demarre_et_s_arrete():
    sock = desktop._ouvrir_socket(0)
    port = sock.getsockname()[1]
    journal = logging.getLogger("test-nexora-bureau")
    serveur, fil, etat = desktop._demarrer_serveur(port, sock, journal)
    try:
        desktop._attendre_serveur(
            f"http://127.0.0.1:{port}/api/config", fil, etat, delai=20
        )
        assert etat["erreur"] is None
        assert fil.is_alive()
    finally:
        desktop._arreter_serveur(serveur, fil, journal)
        sock.close()
    assert not fil.is_alive()


def test_un_port_deja_pris_donne_un_message_comprehensible():
    occupe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    occupe.bind(("127.0.0.1", 0))
    occupe.listen(1)
    port = occupe.getsockname()[1]
    try:
        with pytest.raises(OSError):
            desktop._ouvrir_socket(port)
    finally:
        occupe.close()


def test_la_fenetre_conserve_les_donnees_et_autorise_les_exports(tmp_path, monkeypatch):
    appels = {}
    faux = types.ModuleType("webview")
    faux.settings = {}

    def create_window(*args, **kwargs):
        appels["fenetre"] = (args, kwargs)
        return object()

    def start(**kwargs):
        appels["start"] = kwargs

    faux.create_window = create_window
    faux.start = start
    monkeypatch.setitem(sys.modules, "webview", faux)
    monkeypatch.setattr(desktop, "_installer_permission_micro_macos", lambda journal: None)
    monkeypatch.setenv("NEXORA_DATA_DIR", str(tmp_path))
    journal = logging.getLogger("test-nexora-fenetre")

    desktop._lancer_fenetre("http://127.0.0.1:17860/", journal)

    args, kwargs = appels["fenetre"]
    assert args[0] == desktop.TITRE
    assert kwargs["url"] == "http://127.0.0.1:17860/"
    assert kwargs["text_select"] is True
    assert faux.settings["ALLOW_DOWNLOADS"] is True
    assert faux.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] is True
    assert appels["start"]["private_mode"] is False
    assert appels["start"]["storage_path"] == str(tmp_path / "webview")
    assert appels["start"]["debug"] is False
