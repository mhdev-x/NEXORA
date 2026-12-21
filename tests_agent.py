"""Tests de la boucle d'états et du mode autonome (sans clé d'API).

    python -m pytest tests_agent.py -q

Le modèle d'IA est remplacé par une fonction de test : on vérifie le code
d'orchestration, pas la qualité du modèle.
"""

import copy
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
from outils import ErreurExtraction

DONNEES = json.loads((ROOT / "tests_data" / "modeles_tests.json").read_text(encoding="utf-8"))
UML_CORRECT = DONNEES["uml"]["correct"]
UML_U9 = DONNEES["uml"]["faux"][1]["modele"]
MERISE_CORRECT = DONNEES["merise"]["correct"]

CLES_SESSION = {
    "methode", "niveau_etudiant", "etat", "modele", "erreurs", "niveau_indice",
    "essais", "notions_maitrisees", "notions_a_revoir", "nb_indices_utilises",
    "historique", "journal",
}

CLES_AUDIT = {"modele", "erreurs", "diagramme", "rapport", "journal", "hypotheses"}


@pytest.fixture(autouse=True)
def pas_de_vrai_modele(monkeypatch):
    """Par défaut, aucun appel réseau : le modèle d'IA lève une erreur."""
    def refus(*args, **kwargs):
        raise llm.ErreurLLM("test : pas de modèle d'IA")

    monkeypatch.setattr(llm, "appeler_llm", refus)


# ---------------------------------------------------------------------------
# Mémoire de session
# ---------------------------------------------------------------------------

def test_nouvelle_session_a_les_cles_figees():
    session = agent.nouvelle_session("uml", "L2")
    assert CLES_SESSION <= set(session)
    assert session["etat"] == "CLARIFIER"
    assert session["methode"] == "uml"
    assert session["niveau_etudiant"] == "L2"
    assert session["historique"] == [] and session["journal"] == []


def test_nouvelle_session_refuse_une_methode_inconnue():
    with pytest.raises(ValueError):
        agent.nouvelle_session("sql", "L2")


def test_les_etats_sont_ceux_du_cahier():
    assert set(agent.ETATS) == {"CLARIFIER", "MODELISER", "VERIFIER", "MENTORER", "BILAN"}


# ---------------------------------------------------------------------------
# Mode autonome : audit_automatique
# ---------------------------------------------------------------------------

def test_audit_automatique_json_colle_modele_correct():
    resultat = agent.audit_automatique(json.dumps(UML_CORRECT), "uml", "L2")
    assert set(resultat) == CLES_AUDIT
    assert resultat["erreurs"] == []
    assert resultat["diagramme"].startswith("classDiagram")
    assert "# Rapport d'audit" in resultat["rapport"]
    assert isinstance(resultat["journal"], list) and resultat["journal"]
    assert isinstance(resultat["hypotheses"], list)


def test_audit_automatique_modele_faux():
    resultat = agent.audit_automatique(json.dumps(UML_U9), "uml", "L3")
    assert [e["code"] for e in resultat["erreurs"]] == ["U9"]
    rapport = resultat["rapport"]
    assert "U9" in rapport
    assert "Question (niveau 1)" in rapport
    assert "Indice (niveau 2)" in rapport
    assert "mode mentor" in rapport
    # Ordre imposé : modèle, diagramme, erreurs, extraits, hypothèses, mentor
    positions = [rapport.index(x) for x in (
        "1. Le modèle compris", "2. Le diagramme", "3. Les erreurs",
        "4. Extraits utiles", "5. Hypothèses", "6. Et maintenant")]
    assert positions == sorted(positions)


def test_audit_automatique_appelle_on_etape_pour_chaque_phrase():
    phrases = []
    resultat = agent.audit_automatique(json.dumps(UML_U9), "uml", "L2",
                                       on_etape=phrases.append)
    assert phrases == resultat["journal"]
    assert any("Modèle extrait" in p for p in phrases)
    assert any("Diagramme Mermaid dessiné" in p for p in phrases)
    assert phrases[-1] == "Rapport rédigé."


def test_audit_automatique_merise():
    resultat = agent.audit_automatique(json.dumps(MERISE_CORRECT), "merise", "L1")
    assert resultat["erreurs"] == []
    assert resultat["diagramme"].startswith("flowchart LR")


def test_audit_automatique_plan_de_depart_si_modele_vide(monkeypatch):
    modele_vide = {"methode": "uml", "classes": [], "associations": []}
    resultat = agent.audit_automatique(json.dumps(modele_vide), "uml", "L2")
    assert resultat["erreurs"] == []
    assert "Plan de départ" in resultat["rapport"]
    assert "Quels sont les objets importants" in resultat["rapport"]
    assert "Client" not in resultat["rapport"]


def test_audit_automatique_signale_un_echec_d_extraction(monkeypatch):
    def echec(*args, **kwargs):
        raise ErreurExtraction("pas de modèle")

    monkeypatch.setattr(outils, "extraire_modele", echec)
    resultat = agent.audit_automatique("bla bla", "uml", "L2")
    assert set(resultat) == CLES_AUDIT
    assert "Audit impossible" in resultat["rapport"]
    assert "pas réussi" in resultat["journal"][-1]


def test_audit_automatique_ne_donne_pas_le_niveau_4_par_defaut():
    resultat = agent.audit_automatique(json.dumps(UML_U9), "uml", "L2")
    assert "Explication complète" not in resultat["rapport"]
    assert outils.donner_indice("U9", 4) not in resultat["rapport"]


def test_audit_automatique_donne_le_niveau_4_si_demande_explicitement():
    description = json.dumps(UML_U9) + "\nDonne-moi la correction complète."
    resultat = agent.audit_automatique(description, "uml", "L2")
    assert "Explication complète" in resultat["rapport"]
    assert outils.donner_indice("U9", 4) in resultat["rapport"]


def test_audit_automatique_donne_une_hypothese_si_type_absent():
    modele = copy.deepcopy(UML_CORRECT)
    modele["classes"][0]["attributs"][0]["type"] = ""
    resultat = agent.audit_automatique(json.dumps(modele), "uml", "L2")
    assert any("n'était pas précisé" in h for h in resultat["hypotheses"])


# ---------------------------------------------------------------------------
# Mode mentor : CLARIFIER -> MODELISER -> VERIFIER -> MENTORER -> BILAN
# ---------------------------------------------------------------------------

def test_clarifier_pose_des_questions_puis_passe_a_modeliser(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")

    appels = []
    monkeypatch.setattr(llm, "appeler_llm",
                        lambda messages, json_mode=False: (
                            appels.append(messages) or
                            ("1. Quels objets ?\n2. Quelles informations ?\n3. Quels liens ?", "faux")
                        ))

    reponse = agent.envoyer_message(session, "Je veux gérer une bibliothèque.")
    assert "Quels objets" in reponse
    assert session["etat"] == "CLARIFIER"
    assert session["_questions_posees"] is True

    monkeypatch.setattr(outils, "extraire_modele",
                        lambda texte, methode, modele_courant=None: copy.deepcopy(UML_CORRECT))
    reponse = agent.envoyer_message(session, "Des adhérents et des livres, des emprunts.")
    assert session["etat"] == "MODELISER"
    assert session["modele"] is not None
    assert "Valider le modèle" in reponse


def test_valider_modele_correct_passe_au_bilan():
    session = agent.nouvelle_session("uml", "L2")
    session["etat"] = "MODELISER"
    reponse = agent.valider_modele(session, json.dumps(UML_CORRECT))
    assert session["etat"] == "BILAN"
    assert "Bilan" in reponse
    assert "Notions maîtrisées" in reponse


def test_valider_modele_faux_passe_a_mentorer():
    session = agent.nouvelle_session("uml", "L2")
    session["etat"] = "MODELISER"
    reponse = agent.valider_modele(session, json.dumps(UML_U9))
    assert session["etat"] == "MENTORER"
    assert [e["code"] for e in session["erreurs"]] == ["U9"]
    assert session["niveau_indice"] == {"U9|Commande|id_client": 1}
    assert "Question" in reponse


def test_valider_modele_json_invalide_ne_plante_pas():
    session = agent.nouvelle_session("uml", "L2")
    reponse = agent.valider_modele(session, "{ce n'est pas du json")
    assert "pas lisible" in reponse
    assert session["etat"] == "CLARIFIER"


def test_le_modele_corrige_disparait_puis_question_de_comprehension(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    agent.valider_modele(session, json.dumps(UML_U9))

    corrige = copy.deepcopy(UML_U9)
    corrige["classes"][1]["attributs"] = [
        a for a in corrige["classes"][1]["attributs"] if a["nom"] != "id_client"
    ]
    monkeypatch.setattr(outils, "extraire_modele",
                        lambda *a, **k: copy.deepcopy(corrige))
    reponse = agent.envoyer_message(session, "J'ai enlevé id_client de Commande.")
    assert "Explique-moi avec tes mots" in reponse
    assert session["_comprehension"] is not None
    assert session["erreurs"] == []

    # Réponse longue : le repli (sans modèle) la considère comme une compréhension.
    reponse = agent.envoyer_message(
        session, "Parce que le lien entre Client et Commande passe par l'association."
    )
    assert session["etat"] == "BILAN"
    assert session["notions_maitrisees"] == ["Clé étrangère déguisée dans une classe UML"]
    assert "Bilan" in reponse


def test_une_mauvaise_correction_monte_le_niveau_d_indice(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    agent.valider_modele(session, json.dumps(UML_U9))
    monkeypatch.setattr(outils, "extraire_modele",
                        lambda *a, **k: copy.deepcopy(UML_U9))
    reponse = agent.envoyer_message(session, "J'ai renommé l'attribut en num_client.")
    cle = "U9|Commande|id_client"
    assert session["niveau_indice"][cle] == 2
    assert session["essais"][cle] == 1
    assert session["nb_indices_utilises"] == 2
    assert "niveau 2" in reponse


def test_demande_explicite_de_solution_donne_le_niveau_4(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    agent.valider_modele(session, json.dumps(UML_U9))
    reponse = agent.envoyer_message(session, "Donne-moi la solution.")
    assert outils.donner_indice("U9", 4) in reponse
    assert session["niveau_indice"]["U9|Commande|id_client"] == 4


def test_session_depuis_audit_repend_le_modele_et_les_erreurs():
    resultat = agent.audit_automatique(json.dumps(UML_U9), "uml", "L2")
    session = agent.session_depuis_audit(resultat, "uml", "L2")
    assert session["etat"] == "MENTORER"
    assert session["erreurs"] == resultat["erreurs"]
    assert session["modele"] == resultat["modele"]
    assert session["journal"] == resultat["journal"]
    assert "Question" in agent.demarrer_mentor(session)


def test_historique_garde_les_dix_derniers_messages():
    session = agent.nouvelle_session("uml", "L2")
    for i in range(12):
        agent._ajouter_historique(session, "user", f"message {i}")
    assert len(session["historique"]) == 10
    assert session["historique"][0]["content"] == "message 2"


def test_repondre_renvoie_toujours_un_tuple():
    reponse, utilises = agent.repondre("Quelle est la différence entre UML et Merise ?")
    assert isinstance(reponse, str) and reponse
    assert isinstance(utilises, list)


# ---------------------------------------------------------------------------
# Outils : normalisation, extraction simulée
# ---------------------------------------------------------------------------

def test_normaliser_modele_remplit_les_champs_manquants():
    propre = outils.normaliser_modele({
        "methode": "uml",
        "classes": [{"nom": "Client"}],
    })
    assert propre["classes"][0]["abstraite"] is False
    assert propre["classes"][0]["parent"] is None
    assert propre["classes"][0]["attributs"] == []
    assert propre["associations"] == []


def test_extraction_accepte_un_json_colle_sans_appel_au_modele(monkeypatch):
    monkeypatch.setattr(llm, "appeler_llm", lambda *a, **k: (_ for _ in ()).throw(
        AssertionError("le modèle d'IA ne doit pas être appelé")))
    modele = outils.extraire_modele(json.dumps(UML_CORRECT), "uml")
    assert modele["methode"] == "uml"
    assert len(modele["classes"]) == len(UML_CORRECT["classes"])


def test_extraction_redemande_apres_un_texte_non_json(monkeypatch):
    reponses = iter(["désolé, pas de JSON", json.dumps(UML_CORRECT)])
    appels = []

    def faux(messages, json_mode=False):
        appels.append(messages)
        return next(reponses), "modele-test"

    monkeypatch.setattr(llm, "appeler_llm", faux)
    modele = outils.extraire_modele("Une description.", "uml")
    assert len(appels) == 2
    assert modele["methode"] == "uml"
    assert "JSON" in appels[1][-1]["content"]


def test_extraction_echoue_apres_trois_essais(monkeypatch):
    monkeypatch.setattr(llm, "appeler_llm", lambda *a, **k: ("pas du json", "modele"))
    with pytest.raises(ErreurExtraction):
        outils.extraire_modele("n'importe quoi", "uml")


def test_extraction_avec_modele_courant_envoie_le_modele(monkeypatch):
    appels = []

    def faux(messages, json_mode=False):
        appels.append(messages)
        return json.dumps(UML_U9), "modele"

    monkeypatch.setattr(llm, "appeler_llm", faux)
    outils.extraire_modele("enlève id_client", "uml", modele_courant=UML_U9)
    assert "MODÈLE COURANT" in appels[0][1]["content"]
    assert "id_client" in appels[0][1]["content"]


def test_extraction_reessaie_apres_une_erreur_passagere_du_fournisseur(monkeypatch):
    """Un 400 « Failed to validate JSON » de Groq ne doit pas tuer l'extraction."""
    appels = []

    def faux(messages, json_mode=False):
        appels.append(messages)
        if len(appels) == 1:
            raise llm.ErreurLLM(
                "groq (openai/gpt-oss-20b) : BadRequestError - Error code: 400 - "
                "Failed to validate JSON. Please adjust your prompt."
            )
        return json.dumps(UML_CORRECT), "modele-test"

    monkeypatch.setattr(llm, "appeler_llm", faux)
    modele = outils.extraire_modele("Une description.", "uml")
    assert len(appels) == 2
    assert modele["methode"] == "uml"


def test_bilan_sans_erreur_ne_dit_pas_qu_elles_ont_ete_corrigees():
    session = agent.nouvelle_session("uml", "L2")
    session["modele"] = UML_CORRECT
    bilan = agent._generer_bilan(session)
    assert "Aucune erreur détectée" in bilan
    assert "Toutes les erreurs détectées ont été corrigées" not in bilan


def test_bilan_apres_une_erreur_resolue_dit_bravo():
    session = agent.nouvelle_session("uml", "L2")
    session["modele"] = UML_CORRECT
    session["essais"] = {"U9|Commande|id_client": 1}  # une erreur a existé et disparu
    bilan = agent._generer_bilan(session)
    assert "Toutes les erreurs détectées ont été corrigées. Bravo !" in bilan


def test_apres_bilan_une_question_recoit_une_vraie_explication(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    session["modele"] = UML_CORRECT
    session["etat"] = "BILAN"
    vus = []

    def faux(messages, json_mode=False):
        vus.append(messages)
        return "Voici comment lire le modèle : Client passe Commande.", "modele-test"

    monkeypatch.setattr(llm, "appeler_llm", faux)
    reponse = agent.envoyer_message(session, "Explique-moi comment résoudre l'exercice.")
    assert "Voici comment lire le modèle" in reponse
    assert "Le bilan est terminé" not in reponse
    assert "MODÈLE FINAL" in vus[-1][0]["content"]
    assert "Explique-moi comment résoudre" in vus[-1][-1]["content"]
    assert session["etat"] == "BILAN"


def test_apres_bilan_si_le_modele_ia_tombe_ne_boucle_pas(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    session["modele"] = UML_CORRECT
    session["etat"] = "BILAN"
    reponse = agent.envoyer_message(session, "Explique-moi.")
    assert "Le bilan est terminé" not in reponse
    assert "modèle d'IA" in reponse


def test_le_rapport_ne_laisse_pas_gradio_redessiner_mermaid_11():
    rapport = agent.composer_rapport(UML_CORRECT, [], "usecase\nactor A", [], "L2")
    assert "```mermaid" not in rapport
    assert "```text" in rapport
    assert "onglet **Diagramme**" in rapport
    assert agent._sans_bloc_mermaid_rendu("```mermaid\nx\n```") == "```text\nx\n```"


def test_le_bilan_utilise_un_bloc_texte_et_non_un_bloc_mermaid():
    session = agent.nouvelle_session("uml", "L2")
    session["modele"] = UML_CORRECT
    bilan = agent._generer_bilan(session)
    assert "```mermaid" not in bilan
    assert "```text" in bilan
    assert "onglet **Diagramme**" in bilan


def test_la_sanitisation_ne_touche_pas_les_autres_blocs():
    texte = "```json\n{}\n```\n```mermaid\nusecase\n```\n"
    propre = agent._sans_bloc_mermaid_rendu(texte)
    assert "```json" in propre
    assert "```text" in propre
    assert "```mermaid" not in propre
