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

CLES_AUDIT = {"modele", "erreurs", "diagramme", "rapport", "journal",
              "hypotheses", "regles_gestion"}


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

    # Sans modèle d'IA, une réponse longue ne vaut plus compréhension : à revoir.
    reponse = agent.envoyer_message(
        session, "Parce que le lien entre Client et Commande passe par l'association."
    )
    assert session["etat"] == "BILAN"
    assert session["notions_maitrisees"] == []
    assert session["notions_a_revoir"] == ["Clé étrangère déguisée dans une classe UML"]
    assert "à revoir" in reponse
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


def test_extraction_echoue_apres_deux_essais(monkeypatch):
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


def test_trois_questions_ne_font_pas_monter_le_niveau_d_indice(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    agent.valider_modele(session, json.dumps(UML_U9))
    cle = "U9|Commande|id_client"
    avant_niveau = session["niveau_indice"][cle]
    avant_indices = session["nb_indices_utilises"]

    def faux(messages, json_mode=False):
        systeme = messages[0]["content"]
        if "Réponds seulement OUI ou NON" in systeme:
            return "OUI", "modele-test"
        return "Une clé étrangère est une colonne qui référence une autre table.", "modele-test"

    monkeypatch.setattr(llm, "appeler_llm", faux)
    for question in ("C'est quoi une clé étrangère ?",
                     "Pourquoi une clé étrangère pose-t-elle problème en UML ?",
                     "Comment choisir le côté où la clé doit migrer ?"):
        reponse = agent.envoyer_message(session, question)
        assert "clé étrangère" in reponse.lower()
        assert session["etat"] == "MENTORER"
        assert session["niveau_indice"][cle] == avant_niveau
        assert session["essais"][cle] == 0
        assert session["nb_indices_utilises"] == avant_indices


def test_une_question_hors_sujet_ne_touche_pas_au_niveau(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    agent.valider_modele(session, json.dumps(UML_U9))
    monkeypatch.setattr(llm, "appeler_llm", lambda messages, json_mode=False: ("NON", "modele-test"))
    reponse = agent.envoyer_message(session, "Quelle est la capitale de la France ?")
    assert "sort de ce cadre" in reponse
    assert session["niveau_indice"]["U9|Commande|id_client"] == 1
    assert session["essais"]["U9|Commande|id_client"] == 0


def test_supprimer_la_classe_ne_compte_pas_comme_une_correction(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    agent.valider_modele(session, json.dumps(UML_U9))
    sans_commande = copy.deepcopy(UML_U9)
    sans_commande["classes"] = [c for c in sans_commande["classes"] if c["nom"] != "Commande"]
    monkeypatch.setattr(outils, "extraire_modele", lambda *a, **k: copy.deepcopy(sans_commande))
    reponse = agent.envoyer_message(session, "J'ai supprimé la classe Commande.")
    assert "supprimé du modèle" in reponse
    assert session["niveau_indice"]["U9|Commande|id_client"] == 1
    assert session["essais"]["U9|Commande|id_client"] == 0
    assert "Commande" in session["modele"]["classes"][1]["nom"]


# --- Comparaison du modèle à l'énoncé --------------------------------------

def _mcd_boutique_inverse():
    def entite(nom, cle):
        return {"nom": nom, "attributs": [{"nom": cle, "identifiant": True}]}
    return {"methode": "merise",
            "entites": [entite("Client", "id_client"), entite("Commande", "id_commande")],
            "associations": [{"nom": "passer", "pattes": [
                {"entite": "Client", "cardinalite": "1,1"},
                {"entite": "Commande", "cardinalite": "0,N"}]}]}


def test_comparer_enonce_signale_l_ancien_exemple_boutique():
    regles = [{"phrase": "un client passe plusieurs commandes",
               "sujet": "Client", "objet": "Commande", "max": "N"}]
    constats = outils.comparer_modele_enonce(_mcd_boutique_inverse(), regles)
    assert len(constats) == 1
    c = constats[0]
    assert c["code"] == "S1"
    assert "un client passe plusieurs commandes" in c["question"]
    assert "Client (1,1)" in c["question"]


def test_comparer_enonce_ne_signale_pas_le_mcd_corrige():
    corrige = _mcd_boutique_inverse()
    corrige["associations"][0]["pattes"][0]["cardinalite"] = "0,N"
    corrige["associations"][0]["pattes"][1]["cardinalite"] = "1,1"
    regles = [{"phrase": "un client passe plusieurs commandes",
               "sujet": "Client", "objet": "Commande", "max": "N"}]
    assert outils.comparer_modele_enonce(corrige, regles) == []


def test_extraire_regles_refuse_une_phrase_absente_de_l_enonce(monkeypatch):
    reponse = {"regles": [
        {"phrase": "un client passe plusieurs commandes", "sujet": "Client",
         "objet": "Commande", "max": "N"},
        {"phrase": "un client aime les pizzas", "sujet": "Client",
         "objet": "Pizza", "max": "N"},
    ]}
    monkeypatch.setattr(llm, "appeler_llm",
                        lambda messages, json_mode=False: (json.dumps(reponse), "modele-test"))
    regles = outils.extraire_regles_gestion("Un client passe plusieurs commandes.")
    assert len(regles) == 1
    assert regles[0]["phrase"] == "un client passe plusieurs commandes"


def test_audit_met_la_contradiction_en_tete_avant_le_bloc_json(monkeypatch):
    monkeypatch.setattr(outils, "extraire_modele", lambda *a, **k: _mcd_boutique_inverse())
    monkeypatch.setattr(outils, "extraire_regles_gestion", lambda texte: [{
        "phrase": "un client passe plusieurs commandes", "sujet": "Client",
        "objet": "Commande", "max": "N"}])
    resultat = agent.audit_automatique("Un client passe plusieurs commandes.", "merise", "L2")
    assert resultat["erreurs"][0]["code"] == "S1"
    rapport = resultat["rapport"]
    assert rapport.index("## Contradiction avec l'énoncé") < rapport.index("```json")
    assert "Client (1,1)" in rapport


# --- Boucle d'agent : le LLM choisit ses outils -----------------------------

def _reponse_outil(nom, arguments, identifiant, contenu=""):
    return {"role": "assistant", "content": contenu, "tool_calls": [{
        "id": identifiant, "type": "function",
        "function": {"name": nom, "arguments": json.dumps(arguments)}}]}


def _faux_parcours_agent(messages, schemas):
    """Simule deux parcours: avec ou sans recherche documentaire."""
    nb_outils = sum(1 for m in messages if m.get("role") == "tool")
    enonce = messages[1]["content"]
    if nb_outils == 0:
        return _reponse_outil("extraire_modele", {"texte": "énoncé", "methode": "uml"},
                              "a1", "Je vais extraire le modèle."), "modele-test"
    if nb_outils == 1:
        return _reponse_outil("verifier_modele", {"modele": copy.deepcopy(UML_CORRECT)},
                              "a2", "Je vais vérifier le modèle."), "modele-test"
    if nb_outils == 2 and "bibliothèque" in enonce:
        return _reponse_outil("chercher_dans_documents", {"mots": "cardinalité"},
                              "a3", "Je cherche un cours sur les cardinalités."), "modele-test"
    if nb_outils == (3 if "bibliothèque" in enonce else 2):
        return _reponse_outil("verifier_modele", {"modele": copy.deepcopy(UML_CORRECT)},
                              "a4", "Je vérifie le modèle final."), "modele-test"
    return {"role": "assistant", "content": "Terminé.", "tool_calls": []}, "modele-test"


def test_boucle_agent_journalise_les_outils_choisis(monkeypatch):
    monkeypatch.setitem(outils.FONCTIONS, "extraire_modele",
                        lambda **kwargs: copy.deepcopy(UML_CORRECT))
    monkeypatch.setattr(llm, "appeler_llm_outils", _faux_parcours_agent)
    resultat = agent.audit_avec_boucle_agent(
        "Une bibliothèque prête des livres et des adhérents.", "uml", "L2")
    journal = "\n".join(resultat["journal"])
    assert "l'agent choisit extraire_modele" in journal
    assert "l'agent choisit chercher_dans_documents" in journal
    assert "l'agent choisit verifier_modele" in journal
    assert "Raison : Je cherche un cours sur les cardinalités." in journal
    assert resultat["modele"]["methode"] == "uml"
    assert set(resultat) == CLES_AUDIT


def test_deux_enonces_donnent_deux_parcours_differents_dans_le_journal(monkeypatch):
    monkeypatch.setitem(outils.FONCTIONS, "extraire_modele",
                        lambda **kwargs: copy.deepcopy(UML_CORRECT))
    monkeypatch.setattr(llm, "appeler_llm_outils", _faux_parcours_agent)
    a = agent.audit_avec_boucle_agent("Un site de vente.", "uml", "L2")
    b = agent.audit_avec_boucle_agent("Une bibliothèque prête des livres.", "uml", "L2")
    ja, jb = "\n".join(a["journal"]), "\n".join(b["journal"])
    assert "chercher_dans_documents" not in ja
    assert "chercher_dans_documents" in jb
    assert ja != jb


def test_appeler_llm_outils_transmet_les_schemas_au_fournisseur(monkeypatch):
    vus = {}

    def faux(fournisseur, messages, schemas):
        vus["schemas"] = schemas
        vus["messages"] = messages
        return {"role": "assistant", "content": "",
                "tool_calls": [{"id": "x", "type": "function",
                                "function": {"name": "verifier_modele",
                                             "arguments": "{}"}}]}

    monkeypatch.setattr(llm, "lister_fournisseurs", lambda: [{
        "nom": "test", "modele": "modele-test", "cle": "x",
        "base_url": "https://example.invalid/v1"}])
    monkeypatch.setattr(llm, "_appeler_un_fournisseur_outils", faux)
    message, modele = llm.appeler_llm_outils([{"role": "user", "content": "x"}], agent.SCHEMAS_OUTILS)
    assert vus["schemas"] is agent.SCHEMAS_OUTILS
    assert message["tool_calls"][0]["function"]["name"] == "verifier_modele"
    assert modele == "modele-test"


# --- Jury virtuel -----------------------------------------------------------

def _faux_jury(messages, json_mode=False):
    systeme = messages[0]["content"]
    if "Prépare exactement trois questions" in systeme:
        return json.dumps({"questions": [
            {"question": "Pourquoi la classe Client a-t-elle cet identifiant ?", "element": "Client"},
            {"question": "Que garantit la multiplicité de Commande ?", "element": "Commande"},
            {"question": "Pourquoi id_client est-il dans Commande ?", "element": "id_client"},
        ]}), "modele-test"
    if "Évalue la réponse de l'étudiant" in systeme:
        bas = messages[-1]["content"].lower()
        if "je ne sais pas" in bas:
            return json.dumps({"precise": False,
                               "feedback": "Explique le lien avec le modèle, pas seulement le nom."}), "modele-test"
        return json.dumps({"precise": True, "feedback": "Bonne justification."}), "modele-test"
    return "réponse libre", "modele-test"


def test_jury_virtuel_pose_trois_questions_liees_au_modele(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    session["modele"] = copy.deepcopy(UML_CORRECT)
    session["etat"] = "BILAN"
    monkeypatch.setattr(llm, "appeler_llm", _faux_jury)
    reponse = agent.demarrer_jury_virtuel(session)
    assert "question 1 sur 3" in reponse
    questions = session["_jury"]["questions"]
    assert len(questions) == 3
    noms = set(agent._noms_presents(UML_CORRECT))
    assert all(q["element"] in noms for q in questions)


def test_jury_virtuel_relance_une_reponse_vague_puis_donne_le_bilan(monkeypatch):
    session = agent.nouvelle_session("uml", "L2")
    session["modele"] = copy.deepcopy(UML_CORRECT)
    session["etat"] = "BILAN"
    monkeypatch.setattr(llm, "appeler_llm", _faux_jury)
    agent.demarrer_jury_virtuel(session)
    vague = agent.envoyer_message(session, "Je ne sais pas.")
    assert "Réponse encore vague" in vague
    assert session["_jury"]["index"] == 0
    encore_vague = agent.envoyer_message(session, "Je ne sais pas.")
    assert "question 2 sur 3" in encore_vague
    agent.envoyer_message(session, "Commande a une multiplicité 0..* car un client passe plusieurs commandes.")
    fin = agent.envoyer_message(session, "Id_client référence le client de la commande.")
    assert "Bilan du jury virtuel" in fin
    assert session["_jury"]["actif"] is False
    assert "Client" in session["_jury"]["notions_fragiles"]


def test_boucle_agent_ne_laisse_pas_le_llm_corriger_le_modele(monkeypatch):
    modele_eleve = copy.deepcopy(UML_U9)
    monkeypatch.setitem(outils.FONCTIONS, "extraire_modele",
                        lambda **kwargs: copy.deepcopy(modele_eleve))

    def faux(messages, schemas):
        nb = sum(1 for m in messages if m.get("role") == "tool")
        if nb == 0:
            return _reponse_outil("extraire_modele", {"texte": "x", "methode": "uml"}, "x1"), "m"
        if nb == 1:
            modele_corrige = copy.deepcopy(modele_eleve)
            modele_corrige["classes"][1]["attributs"] = [
                a for a in modele_corrige["classes"][1]["attributs"] if a["nom"] != "id_client"]
            return _reponse_outil("verifier_modele", {"modele": modele_corrige}, "x2"), "m"
        return {"role": "assistant", "content": "Fin.", "tool_calls": []}, "m"

    monkeypatch.setattr(llm, "appeler_llm_outils", faux)
    resultat = agent.audit_avec_boucle_agent("Un modèle à vérifier.", "uml", "L2")
    assert [e["code"] for e in resultat["erreurs"]] == ["U9"]


def test_comparer_enonce_uml_lit_la_multiplicite_du_cote_objet():
    modele = copy.deepcopy(UML_CORRECT)
    for association in modele["associations"]:
        if association.get("nom") == "passe":
            for extremite in association["extremites"]:
                if extremite.get("classe") == "Commande":
                    extremite["multiplicite"] = "1"
    regles = [{"phrase": "un client passe plusieurs commandes",
               "sujet": "Client", "objet": "Commande", "max": "N"}]
    constats = outils.comparer_modele_enonce(modele, regles)
    assert constats and constats[0]["code"] == "S1"
    assert "Commande (1)" in constats[0]["question"]


def test_chaque_schema_d_outil_correspond_a_une_fonction():
    noms_schemas = {s["function"]["name"] for s in agent.SCHEMAS_OUTILS}
    assert noms_schemas <= set(outils.FONCTIONS)


def test_lancer_audit_previent_si_le_type_et_l_enonce_ne_correspondent_pas():
    import app
    texte = open('exemples/uml_bibliotheque.txt', encoding='utf-8').read()
    session = agent.nouvelle_session('uml', 'L2', 'cas_utilisation')
    sorties = list(app.lancer_audit(texte, 'uml', 'L2', session, [], 'cas_utilisation'))
    assert len(sorties) == 1
    message = sorties[-1][1][-1]['content']
    assert 'Diagramme de classes' in message
    assert 'multiplicités' in message


def test_audit_rapide_ne_demande_pas_de_reformulation_ia(monkeypatch):
    def refus(*args, **kwargs):
        raise AssertionError("aucun appel LLM ne doit être fait sur un JSON déjà fourni en mode rapide")

    monkeypatch.setattr(llm, "appeler_llm", refus)
    resultat = agent.audit_automatique(
        json.dumps(UML_CORRECT), "uml", "L2", redaction_ia=False)
    assert resultat["erreurs"] == []
    assert "# Rapport d'audit" in resultat["rapport"]


def test_lancer_audit_par_defaut_utilise_le_parcours_rapide(monkeypatch):
    import app
    appels = []
    original = agent.audit_automatique

    def faux(description, methode, niveau, on_etape=None,
             type_diagramme="classes", redaction_ia=True):
        appels.append(("rapide", redaction_ia))
        return original(json.dumps(UML_CORRECT), methode, niveau,
                        on_etape=on_etape, type_diagramme=type_diagramme,
                        redaction_ia=False)

    def interdit(*args, **kwargs):
        raise AssertionError("le mode rapide ne doit pas lancer la boucle complète")

    monkeypatch.setattr(agent, "audit_automatique", faux)
    monkeypatch.setattr(agent, "audit_avec_boucle_agent", interdit)
    session = agent.nouvelle_session("uml", "L2", "classes")
    sorties = list(app.lancer_audit("Une description.", "uml", "L2", session, [], "classes"))
    assert appels == [("rapide", False)]
    assert sorties

def test_boucle_agent_repli_si_appeler_llm_outils_echoue(monkeypatch):
    def faux_outils(messages, schemas):
        raise RuntimeError("fournisseur indisponible")

    monkeypatch.setattr(agent.llm, "appeler_llm_outils", faux_outils)

    appele = {"fixe": False}

    def faux_audit_fixe(description, methode, niveau="L2", on_etape=None,
                        type_diagramme="classes", **kwargs):
        appele["fixe"] = True
        return {"rapport": "ok repli", "journal": ["repli fixe"], "modele": {}, "erreurs": []}

    monkeypatch.setattr(agent, "audit_automatique", faux_audit_fixe)

    journal = []
    resultat = agent.audit_avec_boucle_agent(
        "Un client passe des commandes.", "uml", "L2", on_etape=journal.append
    )
    assert appele["fixe"] is True
    assert resultat["rapport"] == "ok repli"
    assert any("Retour au parcours fixe" in ligne for ligne in journal)


def test_boucle_agent_plafond_huit_etapes_bascule_en_fixe(monkeypatch):
    compteur = {"appels": 0}

    def faux_outils_qui_boucle(messages, schemas):
        compteur["appels"] += 1
        return {
            "role": "assistant",
            "content": "Je réfléchis encore.",
            "tool_calls": [],
        }, "modele-test"

    monkeypatch.setattr(agent.llm, "appeler_llm_outils", faux_outils_qui_boucle)

    appele = {"fixe": False}

    def faux_audit_fixe(description, methode, niveau="L2", on_etape=None,
                        type_diagramme="classes", **kwargs):
        appele["fixe"] = True
        return {"rapport": "ok plafond", "journal": ["repli plafond"], "modele": {}, "erreurs": []}

    monkeypatch.setattr(agent, "audit_automatique", faux_audit_fixe)

    resultat = agent.audit_avec_boucle_agent(
        "Un client passe des commandes.", "uml", "L2"
    )
    assert compteur["appels"] == 8
    assert appele["fixe"] is True
    assert resultat["rapport"] == "ok plafond"


# ---------------------------------------------------------------------------
# Lot 2 : verrouillage des outils, diagramme final, repli rapide, S1 ciblé
# ---------------------------------------------------------------------------

def test_boucle_agent_verrouille_comparer_dessiner_et_proposer_tables(monkeypatch):
    modele_reel = copy.deepcopy(UML_U9)
    modele_falsifie = copy.deepcopy(UML_CORRECT)
    enonce_reel = "Un client passe plusieurs commandes."
    captures = {}

    monkeypatch.setitem(outils.FONCTIONS, "extraire_modele",
                        lambda **kwargs: copy.deepcopy(modele_reel))
    monkeypatch.setitem(outils.FONCTIONS, "comparer_a_l_enonce",
                        lambda enonce, modele: (
                            captures.update(comparer=(enonce, modele))
                            or {"regles": [], "contradictions": []}
                        ))
    monkeypatch.setitem(outils.FONCTIONS, "dessiner_diagramme",
                        lambda modele: (
                            captures.update(dessiner=modele) or "flowchart LR\n    FAKE"
                        ))
    monkeypatch.setitem(outils.FONCTIONS, "proposer_tables",
                        lambda modele: (
                            captures.update(proposer=modele) or {"tables": [], "sql": ""}
                        ))

    def faux(messages, schemas):
        nb = sum(1 for m in messages if m.get("role") == "tool")
        if nb == 0:
            return _reponse_outil("extraire_modele", {"texte": "x", "methode": "uml"}, "t1"), "m"
        if nb == 1:
            return _reponse_outil("comparer_a_l_enonce",
                                  {"enonce": "énoncé falsifié", "modele": modele_falsifie}, "t2"), "m"
        if nb == 2:
            return _reponse_outil("dessiner_diagramme", {"modele": modele_falsifie}, "t3"), "m"
        if nb == 3:
            return _reponse_outil("proposer_tables", {"modele": modele_falsifie}, "t4"), "m"
        if nb == 4:
            return _reponse_outil("verifier_modele", {"modele": modele_falsifie}, "t5"), "m"
        return {"role": "assistant", "content": "Terminé.", "tool_calls": []}, "m"

    monkeypatch.setattr(llm, "appeler_llm_outils", faux)
    agent.audit_avec_boucle_agent(enonce_reel, "uml", "L2")

    assert captures["comparer"][0] == enonce_reel
    assert captures["comparer"][1] == modele_reel
    assert captures["dessiner"] == modele_reel
    assert captures["proposer"] == modele_reel


def test_boucle_agent_refuse_outils_controle_avant_extraction(monkeypatch):
    def faux(messages, schemas):
        nb = sum(1 for m in messages if m.get("role") == "tool")
        if nb == 0:
            return _reponse_outil("verifier_modele", {"modele": copy.deepcopy(UML_CORRECT)}, "t0"), "m"
        if nb == 1:
            return _reponse_outil("extraire_modele", {"texte": "x", "methode": "uml"}, "t1"), "m"
        if nb == 2:
            return _reponse_outil("verifier_modele", {"modele": copy.deepcopy(UML_CORRECT)}, "t2"), "m"
        return {"role": "assistant", "content": "Fin.", "tool_calls": []}, "m"

    monkeypatch.setitem(outils.FONCTIONS, "extraire_modele",
                        lambda **kwargs: copy.deepcopy(UML_CORRECT))
    monkeypatch.setattr(llm, "appeler_llm_outils", faux)
    resultat = agent.audit_avec_boucle_agent("Un client.", "uml", "L2")
    assert any("appelle d'abord extraire_modele" in ligne for ligne in resultat["journal"])


def test_boucle_agent_regenere_toujours_le_diagramme_final(monkeypatch):
    appels_dessin = []
    original_dessiner = outils.dessiner_diagramme

    def dessiner_espion(modele):
        appels_dessin.append(copy.deepcopy(modele))
        return original_dessiner(modele)

    monkeypatch.setitem(outils.FONCTIONS, "extraire_modele",
                        lambda **kwargs: copy.deepcopy(UML_CORRECT))
    monkeypatch.setitem(outils.FONCTIONS, "dessiner_diagramme",
                        lambda modele: "%% diagramme factice mis en cache")
    monkeypatch.setattr(outils, "dessiner_diagramme", dessiner_espion)

    def faux(messages, schemas):
        nb = sum(1 for m in messages if m.get("role") == "tool")
        if nb == 0:
            return _reponse_outil("extraire_modele", {"texte": "x", "methode": "uml"}, "t1"), "m"
        if nb == 1:
            return _reponse_outil("dessiner_diagramme", {"modele": copy.deepcopy(UML_CORRECT)}, "t2"), "m"
        if nb == 2:
            return _reponse_outil("verifier_modele", {"modele": copy.deepcopy(UML_CORRECT)}, "t3"), "m"
        return {"role": "assistant", "content": "Fin.", "tool_calls": []}, "m"

    monkeypatch.setattr(llm, "appeler_llm_outils", faux)
    resultat = agent.audit_avec_boucle_agent("Un client.", "uml", "L2")
    assert len(appels_dessin) == 1
    assert resultat["diagramme"].startswith("classDiagram")
    assert "factice" not in resultat["diagramme"]
    assert any("Diagramme Mermaid régénéré depuis le modèle final." in l for l in resultat["journal"])


def test_boucle_agent_repli_passe_redaction_ia_false(monkeypatch):
    options = []

    def faux_audit_fixe(description, methode, niveau="L2", on_etape=None,
                        type_diagramme="classes", redaction_ia=True):
        options.append(redaction_ia)
        return {"rapport": "ok", "journal": [], "modele": {}, "erreurs": []}

    monkeypatch.setattr(agent, "audit_automatique", faux_audit_fixe)

    # Cas 1 : exception de appeler_llm_outils
    monkeypatch.setattr(agent.llm, "appeler_llm_outils",
                        lambda m, s: (_ for _ in ()).throw(RuntimeError("panne")))
    agent.audit_avec_boucle_agent("Un client.", "uml", "L2")

    # Cas 2 : plafond de 8 étapes sans conclusion
    monkeypatch.setattr(agent.llm, "appeler_llm_outils",
                        lambda m, s: ({"role": "assistant", "content": "encore", "tool_calls": []}, "m"))
    agent.audit_avec_boucle_agent("Un client.", "uml", "L2")

    assert options == [False, False]


@pytest.mark.parametrize("type_uml,modele", [
    ("cas_utilisation", {
        "methode": "uml", "type_diagramme": "cas_utilisation", "systeme": "Bib",
        "acteurs": [{"nom": "Lecteur"}], "cas_utilisation": [{"nom": "Emprunter un livre"}],
        "associations": [{"acteur": "Lecteur", "cas": "Emprunter un livre"}], "relations": [],
    }),
    ("sequence", {
        "methode": "uml", "type_diagramme": "sequence", "nom": "Emprunt",
        "participants": [{"nom": "Lecteur", "type": "acteur"}, {"nom": "Bib", "type": "objet"}],
        "messages": [{"numero": 1, "de": "Lecteur", "vers": "Bib", "nom": "emprunter()", "type": "synchrone"}],
        "fragments": [],
    }),
])
def test_audit_automatique_ignore_regles_gestion_hors_merise_et_classes(monkeypatch, type_uml, modele):
    monkeypatch.setattr(outils, "extraire_modele", lambda *a, **k: copy.deepcopy(modele))
    monkeypatch.setattr(outils, "extraire_regles_gestion",
                        lambda texte: (_ for _ in ()).throw(AssertionError("appel LLM inutile")))
    resultat = agent.audit_automatique("Un énoncé quelconque.", "uml", "L2",
                                       type_diagramme=type_uml, redaction_ia=False)
    assert resultat["regles_gestion"] == []


def test_audit_automatique_journalise_exception_regles_gestion(monkeypatch):
    def echec(_texte):
        raise RuntimeError("timeout règles")

    monkeypatch.setattr(outils, "extraire_regles_gestion", echec)
    phrases = []
    resultat = agent.audit_automatique(json.dumps(UML_CORRECT), "uml", "L2",
                                       on_etape=phrases.append, redaction_ia=False)
    assert resultat["regles_gestion"] == []
    assert any("Impossible d'extraire les règles de gestion" in p and "timeout règles" in p
               for p in resultat["journal"])
    assert phrases == resultat["journal"]


def test_regles_gestion_session_ne_cache_pas_erreur_et_ignore_hors_cible(monkeypatch):
    # Hors Merise / UML classes : aucun appel
    session_seq = agent.nouvelle_session("uml", "L2", "sequence")
    session_seq["_enonce"] = "Scénario."
    monkeypatch.setattr(outils, "extraire_regles_gestion",
                        lambda texte: (_ for _ in ()).throw(AssertionError("appel interdit")))
    assert agent._regles_gestion_session(session_seq) == []

    # UML classes : erreur -> journalisée, cache reste None, nouvel essai possible
    session = agent.nouvelle_session("uml", "L2", "classes")
    session["_enonce"] = "Un client passe plusieurs commandes."
    appels = {"n": 0}

    def flaky(_texte):
        appels["n"] += 1
        if appels["n"] == 1:
            raise RuntimeError("429 temporaire")
        return [{"phrase": "un client passe plusieurs commandes",
                 "sujet": "Client", "objet": "Commande", "max": "N"}]

    monkeypatch.setattr(outils, "extraire_regles_gestion", flaky)
    assert agent._regles_gestion_session(session) == []
    assert session["_regles_gestion"] is None
    assert any("Impossible d'extraire les règles de gestion" in p for p in session["journal"])

    regles = agent._regles_gestion_session(session)
    assert len(regles) == 1
    assert appels["n"] == 2
    assert session["_regles_gestion"] == regles


# ---------------------------------------------------------------------------
# Prompts : périmètre MVP et injection rétrocompatible de type_diagramme
# ---------------------------------------------------------------------------

def test_prompt_systeme_aligne_sur_mvp():
    import prompts

    texte = prompts.PROMPT_SYSTEME
    assert "diagramme de classes" in texte
    assert "cas d'utilisation" in texte
    assert "séquence" in texte
    assert "états-transitions" not in texte
    assert "activité" not in texte


def test_prompt_systeme_mentor_accepte_type_diagramme_optionnel():
    import prompts

    sans_type = prompts.prompt_systeme_mentor("uml", "L2")
    assert "Méthode choisie par l'étudiant : uml." in sans_type
    assert "Type de diagramme choisi" not in sans_type
    assert "Niveau déclaré de l'étudiant : L2." in sans_type

    avec_type = prompts.prompt_systeme_mentor("uml", "L2", type_diagramme=" sequence ")
    pos_methode = avec_type.index("Méthode choisie par l'étudiant : uml.")
    pos_type = avec_type.index("Type de diagramme choisi par l'étudiant : sequence.")
    pos_niveau = avec_type.index("Niveau déclaré de l'étudiant : L2.")
    assert pos_methode < pos_type < pos_niveau

    blanc = prompts.prompt_systeme_mentor("merise", "L1", type_diagramme="   ")
    assert "Type de diagramme choisi" not in blanc


