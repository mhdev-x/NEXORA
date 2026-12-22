"""Tests de la lecture de photo (lecture image -> JSON -> règles -> verdict)."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import agent
import llm
import outils
import prompts


UML_U9 = {
    "methode": "uml", "type_diagramme": "classes",
    "classes": [
        {"nom": "Client", "abstraite": False, "parent": None,
         "attributs": [{"nom": "id_client", "type": "Integer"},
                       {"nom": "nom", "type": "String"}]},
        {"nom": "Commande", "abstraite": False, "parent": None,
         "attributs": [{"nom": "id_commande", "type": "Integer"},
                       {"nom": "id_client", "type": "Integer"}]},
    ],
    "associations": [
        {"nom": "passe", "type": "association",
         "extremites": [
             {"classe": "Client", "multiplicite": "1", "role": "client"},
             {"classe": "Commande", "multiplicite": "0..*", "role": "commandes"}],
         "classe_association": None},
    ],
}


@pytest.fixture(autouse=True)
def environnement_propre(monkeypatch):
    for nom in ("FOURNISSEUR", "GROQ_API_KEY", "GEMINI_API_KEY", "MODELE",
                "MODELE_GEMINI", "MODELE_OLLAMA", "OPENROUTER_API_KEY",
                "MODELE_OPENROUTER", "MISTRAL_API_KEY", "MODELE_MISTRAL",
                "DEEPSEEK_API_KEY", "MODELE_DEEPSEEK", "OPENAI_API_KEY",
                "MODELE_OPENAI"):
        monkeypatch.delenv(nom, raising=False)
    llm.reinitialiser()
    yield
    llm.reinitialiser()


def _image_png(tmp_path):
    from PIL import Image
    chemin = tmp_path / "diagramme.png"
    Image.new("RGB", (24, 24), "white").save(chemin)
    return str(chemin)


def test_prompt_image_transcrit_sans_inventer():
    prompt = prompts.prompt_extraction("uml", "classes", depuis_image=True)
    assert prompts.CONSIGNE_IMAGE in prompt
    assert "TRANSCRIRE" in prompt
    assert prompts.CONSIGNE_SOLUTION_EXERCICE not in prompt


def test_image_en_data_url_refuse_un_fichier_non_image(tmp_path):
    faux = tmp_path / "texte.png"
    faux.write_text("ceci n'est pas une image", encoding="utf-8")
    with pytest.raises(outils.ErreurExtraction):
        outils._image_en_data_url(str(faux))


def test_extraire_modele_image_envoie_l_image_au_vision(monkeypatch, tmp_path):
    chemin = _image_png(tmp_path)
    appels = []

    def faux(messages, json_mode=False):
        appels.append(messages)
        return json.dumps(UML_U9), "modele-vision"

    monkeypatch.setattr(llm, "appeler_llm_vision", faux)
    modele = outils.extraire_modele_image(
        chemin, "Exercice : gérer les commandes d'un client.", "uml", "classes")
    assert modele["classes"][0]["nom"] == "Client"
    assert modele["hypotheses"][0].startswith("Lecture automatique d'une image")
    contenu = appels[0][1]["content"]
    assert contenu[1]["type"] == "image_url"
    assert contenu[1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert appels[0][0]["role"] == "system"


def test_vision_ne_prend_que_gemini_et_openai(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-test")
    monkeypatch.setenv("OPENAI_API_KEY", "o")
    monkeypatch.setenv("MODELE_OPENAI", "openai-test")
    appeles = []

    def faux(fournisseur, messages, json_mode):
        appeles.append(fournisseur["nom"])
        return "texte"

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    llm.appeler_llm_vision([{"role": "user", "content": "image"}])
    assert appeles == ["gemini"]


def test_vision_sans_fournisseur_vision_explique_quoi_configurer(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    with pytest.raises(llm.ErreurLLM) as erreur:
        llm.appeler_llm_vision([{"role": "user", "content": "image"}])
    assert "GEMINI_API_KEY" in str(erreur.value)
    assert "OPENAI_API_KEY" in str(erreur.value)


def test_audit_automatique_accepte_une_image_et_rend_le_verdict(monkeypatch, tmp_path):
    monkeypatch.setattr(outils, "extraire_modele_image",
                        lambda *a, **k: json.loads(json.dumps(UML_U9)))

    def panne(messages, json_mode=False):
        raise llm.ErreurLLM("test hors ligne")

    monkeypatch.setattr(llm, "appeler_llm", panne)
    resultat = agent.audit_automatique(
        "Exercice : commandes d'un client.", "uml", "L2",
        type_diagramme="classes", image="image.png")
    assert set(resultat) == {"modele", "erreurs", "diagramme", "rapport",
                             "journal", "hypotheses"}
    assert [e["code"] for e in resultat["erreurs"]] == ["U9"]
    assert any("photo" in p.lower() for p in resultat["journal"])
    assert "**Verdict :**" in resultat["rapport"]
    assert "**Ce qui est correct selon les règles :**" in resultat["rapport"]
    assert "10 contrôle(s) sur 11" in resultat["rapport"]


def test_verdict_positif_quand_aucun_constat():
    rapport = agent.composer_rapport(UML_U9, [], "classDiagram", [], "L2")
    assert "Verdict" in rapport
    assert "aucune anomalie" in rapport.lower()
    assert "11 contrôle(s) sur 11" in rapport


def test_vision_bascule_sur_gemini_lite_si_503(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "m")
    monkeypatch.setenv("MODELE_GEMINI", "gemini-flash-test")
    appeles = []

    def faux(fournisseur, messages, json_mode):
        appeles.append(fournisseur["modele"])
        if fournisseur["modele"] == "gemini-flash-test":
            raise RuntimeError("503 service unavailable")
        return "texte de secours"

    monkeypatch.setattr(llm, "_appeler_un_fournisseur", faux)
    texte, modele = llm.appeler_llm_vision([{"role": "user", "content": "image"}])
    assert texte == "texte de secours"
    assert appeles == ["gemini-flash-test", "gemini-flash-lite-latest"]
    assert modele == "gemini-flash-lite-latest"


def test_erreur_photo_parle_du_diagramme_et_non_de_la_description(monkeypatch):
    def panne(*a, **k):
        raise outils.ErreurExtraction("Le modèle ne répond pas.")

    monkeypatch.setattr(outils, "extraire_modele_image", panne)
    r = agent.audit_automatique("Énoncé.", "uml", "L2",
                                type_diagramme="classes", image="photo.png")
    assert "lire le diagramme sur la photo" in r["rapport"]
    assert "Vérifie ta clé Gemini ou OpenAI" in r["rapport"]
