"""Tests de la bascule automatique entre fournisseurs (llm.py).

    python -m pytest tests_llm.py -q

Aucun réseau : `_appeler_un_fournisseur` est remplacé par une fonction de test.
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import llm


@pytest.fixture(autouse=True)
def environnement_propre(monkeypatch):
    for nom in ("FOURNISSEUR", "GROQ_API_KEY", "GEMINI_API_KEY", "MODELE",
                "MODELE_GEMINI", "MODELE_OLLAMA"):
        monkeypatch.delenv(nom, raising=False)
    llm.reinitialiser()
    yield
    llm.reinitialiser()


def test_sans_cle_il_ne_restera_qu_ollama():
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["ollama"]


def test_ordre_groq_gemini_ollama_avec_les_cles(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["groq", "gemini", "ollama"]


def test_gemini_sans_modele_n_est_pas_essaye(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert "gemini" not in noms


def test_fournisseur_force_utilise_un_seul_fournisseur(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    noms = [f["nom"] for f in llm.lister_fournisseurs()]
    assert noms == ["groq"]


def test_fournisseur_inconnu_leve_une_erreur_de_configuration(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "sql")
    with pytest.raises(llm.ErreurConfiguration):
        llm.lister_fournisseurs()


def test_le_modele_du_fournisseur_force_est_lu_dans_modele(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "ollama")
    monkeypatch.setenv("MODELE", "mon-modele")
    fournisseurs = llm.lister_fournisseurs()
    assert fournisseurs[0]["modele"] == "mon-modele"


def test_bascule_au_fournisseur_suivant(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    appels = []

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        if fournisseur["nom"] == "groq":
            raise RuntimeError("quota dépassé")
        return "bonjour depuis " + fournisseur["nom"]

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    texte, modele = llm.appeler_llm([{"role": "user", "content": "salut"}])
    assert texte == "bonjour depuis gemini"
    assert modele == "gemini-test"
    assert appels == ["groq", "gemini"]
    assert llm.DERNIER_FOURNISSEUR == "gemini"
    assert "gemini-test" in llm.modele_qui_repond()


def test_fournisseur_force_ne_bascule_pas(monkeypatch):
    monkeypatch.setenv("FOURNISSEUR", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    appels = []

    def faux(fournisseur, messages, json_mode):
        appels.append(fournisseur["nom"])
        raise RuntimeError("panne")

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    with pytest.raises(llm.ErreurLLM):
        llm.appeler_llm([{"role": "user", "content": "salut"}])
    assert appels == ["groq"]


def test_si_tout_echoue_le_message_est_clair(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")

    def faux(fournisseur, messages, json_mode):
        raise RuntimeError("panne réseau")

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    with pytest.raises(llm.ErreurLLM) as erreur:
        llm.appeler_llm([{"role": "user", "content": "salut"}])
    texte = str(erreur.value)
    assert "groq" in texte.lower()
    assert "FOURNISSEUR" in texte or "Ollama" in texte


def test_json_mode_est_transmis(monkeypatch):
    vus = {}

    class Reponse:
        choices = [type("C", (), {"message": type("M", (), {"content": "{}"})()})()]

    class Completions:
        def create(self, **kwargs):
            vus.update(kwargs)
            return Reponse()

    class Client:
        chat = type("Chat", (), {"completions": Completions()})()

    monkeypatch.setattr(llm, "_appeler_un_fournisseur",
                        lambda f, m, j: (vus.update(json_mode=j) or "{}"))
    texte, _modele = llm.appeler_llm([{"role": "user", "content": "x"}], json_mode=True)
    assert vus["json_mode"] is True
    assert texte == "{}"


def test_json_mode_retente_sans_response_format_apres_validation_json(monkeypatch):
    """Le 400 « Failed to validate JSON » de Groq : second essai sans JSON mode."""
    import types
    import openai

    appels = []

    class CompletionsFactices:
        def create(self, **parametres):
            appels.append(parametres)
            if len(appels) == 1:
                raise RuntimeError("Error code: 400 - Failed to validate JSON.")
            return types.SimpleNamespace(choices=[types.SimpleNamespace(
                message=types.SimpleNamespace(content='{"methode": "uml"}'))])

    class ClientFactice:
        def __init__(self, **kwargs):
            self.chat = types.SimpleNamespace(completions=CompletionsFactices())

    monkeypatch.setattr(openai, "OpenAI", ClientFactice)
    fournisseur = {"nom": "groq", "base_url": "https://exemple.invalid/v1",
                   "cle": "test", "modele": "modele-test"}
    texte = llm._appeler_un_fournisseur(
        fournisseur, [{"role": "user", "content": "Réponds en JSON"}], True
    )
    assert texte == '{"methode": "uml"}'
    assert len(appels) == 2
    assert "response_format" in appels[0]
    assert "response_format" not in appels[1]
