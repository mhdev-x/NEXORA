"""Tests des autres diagrammes UML : cas d'utilisation, séquence, états, activité.

Aucun appel réseau : les modèles JSON sont passés directement.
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
import regles_autres_uml as autres


@pytest.fixture(autouse=True)
def pas_de_vrai_modele(monkeypatch):
    """Aucun appel réseau : le modèle d'IA lève une erreur si on l'appelle."""
    def refus(*args, **kwargs):
        raise llm.ErreurLLM("test : pas de modèle d'IA")
    monkeypatch.setattr(llm, "appeler_llm", refus)


def codes(modele):
    return [c["code"] for c in outils.verifier_modele(modele)]


CAS_UTILISATION = {
    "methode": "uml", "type_diagramme": "cas_utilisation",
    "systeme": "Distributeur automatique de billets",
    "acteurs": [{"nom": "Client"}, {"nom": "Client de la banque"}],
    "cas_utilisation": [
        {"nom": "Retirer de l'argent"},
        {"nom": "Verifier la carte"},
        {"nom": "Consulter le solde"},
    ],
    "associations": [
        {"acteur": "Client", "cas": "Retirer de l'argent"},
        {"acteur": "Client de la banque", "cas": "Consulter le solde"},
    ],
    "relations": [
        {"type": "inclusion", "source": "Retirer de l'argent", "cible": "Verifier la carte"},
        {"type": "extension", "source": "Consulter le solde", "cible": "Retirer de l'argent"},
        {"type": "generalisation", "source": "Client de la banque", "cible": "Client"},
    ],
}

SEQUENCE = {
    "methode": "uml", "type_diagramme": "sequence", "nom": "Retirer de l'argent",
    "participants": [
        {"nom": "Client", "type": "acteur"},
        {"nom": "DAB", "type": "objet"},
        {"nom": "Compte", "type": "objet"},
    ],
    "messages": [
        {"numero": 1, "de": "Client", "vers": "DAB", "nom": "insererCarte()", "type": "synchrone"},
        {"numero": 2, "de": "DAB", "vers": "Compte", "nom": "debiter()", "type": "synchrone"},
        {"numero": 3, "de": "Compte", "vers": "DAB", "nom": "ok", "type": "retour"},
    ],
    "fragments": [
        {"type": "alt", "condition": "solde suffisant", "debut": 2, "fin": 3}
    ],
}

ETATS = {
    "methode": "uml", "type_diagramme": "etats", "nom": "Cycle de vie d'une commande",
    "classe": "Commande",
    "etats": [{"nom": "Creee"}, {"nom": "En preparation"},
              {"nom": "Livree"}, {"nom": "Annulee"}],
    "initial": "Creee",
    "finaux": ["Livree", "Annulee"],
    "transitions": [
        {"de": "Creee", "vers": "En preparation", "evenement": "preparer",
         "garde": "", "action": ""},
        {"de": "En preparation", "vers": "Livree", "evenement": "livrer",
         "garde": "", "action": ""},
        {"de": "Creee", "vers": "Annulee", "evenement": "annuler",
         "garde": "", "action": ""},
    ],
}

ACTIVITE = {
    "methode": "uml", "type_diagramme": "activite", "nom": "Traiter une commande",
    "noeuds": [
        {"nom": "Debut", "type": "debut"},
        {"nom": "Recevoir la commande", "type": "action"},
        {"nom": "Commande valide ?", "type": "decision"},
        {"nom": "Preparer l'expedition", "type": "action"},
        {"nom": "Refuser", "type": "action"},
        {"nom": "Fin", "type": "fin"},
    ],
    "transitions": [
        {"de": "Debut", "vers": "Recevoir la commande", "condition": ""},
        {"de": "Recevoir la commande", "vers": "Commande valide ?", "condition": ""},
        {"de": "Commande valide ?", "vers": "Preparer l'expedition", "condition": "oui"},
        {"de": "Commande valide ?", "vers": "Refuser", "condition": "non"},
        {"de": "Preparer l'expedition", "vers": "Fin", "condition": ""},
        {"de": "Refuser", "vers": "Fin", "condition": ""},
    ],
}

CORRECTS = {
    "cas_utilisation": CAS_UTILISATION,
    "sequence": SEQUENCE,
    "etats": ETATS,
    "activite": ACTIVITE,
}


@pytest.mark.parametrize("type_", list(CORRECTS))
def test_les_quatre_modeles_corrects_ne_donnent_aucun_constat(type_):
    assert outils.verifier_modele(CORRECTS[type_]) == []


@pytest.mark.parametrize("type_", list(CORRECTS))
def test_type_diagramme_est_conserve_et_audit_sans_ia(type_):
    resultat = agent.audit_automatique(
        json.dumps(CORRECTS[type_]), "uml", "L2", type_diagramme=type_
    )
    assert set(resultat) == {"modele", "erreurs", "diagramme", "rapport",
                             "journal", "hypotheses", "regles_gestion"}
    assert resultat["modele"]["type_diagramme"] == type_
    assert resultat["erreurs"] == []
    assert resultat["diagramme"].strip()


@pytest.mark.parametrize("type_", list(CORRECTS))
def test_mermaid_utilise_la_syntaxe_du_type(type_):
    debut_attendu = {
        "cas_utilisation": "usecase",
        "sequence": "sequenceDiagram",
        "etats": "stateDiagram-v2",
        "activite": "flowchart",
    }[type_]
    assert outils.dessiner_diagramme(CORRECTS[type_]).startswith(debut_attendu)


def test_le_diagramme_de_cas_utilisation_dessine_des_stick_figures():
    """Le cours utilise des stick figures : le type Mermaid `usecase` les fournit."""
    code = outils.dessiner_diagramme(CAS_UTILISATION)
    assert code.startswith("usecase\n")
    assert 'actor A0("Client")' in code
    assert 'systemBoundary SYS[' in code

    import app
    iframe = app._iframe_mermaid(code)
    assert "mermaid.min.js" in iframe
    if app.MERMAID_LOCAL.exists():
        assert "/gradio_api/file=" in iframe


@pytest.mark.parametrize("type_", list(CORRECTS))
def test_le_type_se_retrouve_dans_une_session(type_):
    session = agent.nouvelle_session("uml", "L2", type_)
    assert session["type_diagramme"] == type_
    assert "type_diagramme" in session


def test_type_inconnu_est_refuse():
    with pytest.raises(ValueError):
        agent.nouvelle_session("uml", "L2", "pie")
    with pytest.raises(outils.ModeleInvalide):
        outils.normaliser_modele({"methode": "uml", "type_diagramme": "pie", "classes": []})


def test_type_par_defaut_reste_classes():
    modele = {"methode": "uml", "classes": [{"nom": "Client",
              "attributs": [{"nom": "id_client", "type": "Integer"}]}],
              "associations": []}
    assert outils.normaliser_modele(modele)["type_diagramme"] == "classes"
    assert agent.nouvelle_session().get("type_diagramme") == "classes"


def test_module_b_refuse_les_autres_types():
    resultat = outils.proposer_tables(SEQUENCE)
    assert resultat["tables"] == []
    assert resultat["sql"] == ""
    assert "diagramme de classes" in " ".join(resultat["remarques"]).lower()


# ---------------------------------------------------------------------------
# Un cas faux par code, construit à partir des modèles corrects
# ---------------------------------------------------------------------------

def _avec(modele, **changements):
    m = copy.deepcopy(modele)
    m.update(changements)
    return m


CASES_A_TESTER = {}


def _ajouter(type_, nom, modele, code):
    CASES_A_TESTER[f"{type_}_{nom}_{code}"] = (type_, modele, code)


# Cas d'utilisation
m = copy.deepcopy(CAS_UTILISATION); m["acteurs"].append({"nom": "Client"})
_ajouter("cas_utilisation", "acteur_double", m, "UC1")
m = copy.deepcopy(CAS_UTILISATION); m["cas_utilisation"].append({"nom": "Retirer de l'argent"})
_ajouter("cas_utilisation", "cas_double", m, "UC2")
m = copy.deepcopy(CAS_UTILISATION)
m["associations"] = [{"acteur": "Client", "cas": "Gestion des clients"}]
m["cas_utilisation"] = [{"nom": "Gestion des clients"}]
m["relations"] = []
_ajouter("cas_utilisation", "cas_sans_verbe", m, "UC3")
m = copy.deepcopy(CAS_UTILISATION)
m["associations"].append({"acteur": "Client", "cas": "Cas inconnu"})
_ajouter("cas_utilisation", "association_inconnue", m, "UC4")
m = copy.deepcopy(CAS_UTILISATION)
m["cas_utilisation"].append({"nom": "Consulter l'historique"})
_ajouter("cas_utilisation", "cas_isole", m, "UC5")
m = copy.deepcopy(CAS_UTILISATION)
m["relations"].append({"type": "generalisation", "source": "Client", "cible": "Client de la banque"})
_ajouter("cas_utilisation", "cycle_generalisation", m, "UC6")

# Séquence
m = copy.deepcopy(SEQUENCE); m["participants"].append({"nom": "Client", "type": "acteur"})
_ajouter("sequence", "participant_double", m, "SQ1")
m = copy.deepcopy(SEQUENCE)
m["messages"].append({"numero": 3, "de": "Client", "vers": "Inconnu", "nom": "x()", "type": "synchrone"})
# Renumérote pour ne pas ajouter SQ5.
m["messages"][-1]["numero"] = 4
_ajouter("sequence", "message_participant_inconnu", m, "SQ2")
m = copy.deepcopy(SEQUENCE)
m["messages"].append({"numero": 4, "de": "Client", "vers": "DAB", "nom": "", "type": "synchrone"})
_ajouter("sequence", "message_sans_nom", m, "SQ3")
m = copy.deepcopy(SEQUENCE)
m["messages"].append({"numero": 4, "de": "Client", "vers": "DAB", "nom": "x()", "type": "bizarre"})
_ajouter("sequence", "type_message_inconnu", m, "SQ4")
m = copy.deepcopy(SEQUENCE); m["messages"][1]["numero"] = 7
_ajouter("sequence", "numeros_incoherents", m, "SQ5")
m = copy.deepcopy(SEQUENCE)
m["fragments"] = [{"type": "alt", "condition": "", "debut": 1, "fin": 99}]
_ajouter("sequence", "fragment_invalide", m, "SQ6")
m = copy.deepcopy(SEQUENCE); m["participants"].append({"nom": "Compte", "type": "objet"})
m["messages"].append({"numero": 4, "de": "Compte", "vers": "Client", "nom": "reponse", "type": "retour"})
_ajouter("sequence", "retour_orphelin", m, "SQ7")
m = copy.deepcopy(SEQUENCE); m["messages"] = []
_ajouter("sequence", "sequence_vide", m, "SQ8")

# États
m = copy.deepcopy(ETATS); m["etats"].append({"nom": "Creee"})
_ajouter("etats", "etat_double", m, "ET1")
m = copy.deepcopy(ETATS)
m["transitions"].append({"de": "Creee", "vers": "Etat inconnu", "evenement": "x",
                         "garde": "", "action": ""})
_ajouter("etats", "transition_inconnue", m, "ET2")
m = copy.deepcopy(ETATS); m["initial"] = "Inconnu"
_ajouter("etats", "etat_initial_inconnu", m, "ET3")
m = copy.deepcopy(ETATS); m["finaux"] = []
_ajouter("etats", "etat_final_absent", m, "ET4")
m = copy.deepcopy(ETATS); m["etats"].append({"nom": "Perdue"})
_ajouter("etats", "etat_inatteignable", m, "ET5")
m = copy.deepcopy(ETATS)
m["transitions"].append({"de": "Creee", "vers": "Livree", "evenement": "",
                         "garde": "", "action": ""})
_ajouter("etats", "transition_sans_declencheur", m, "ET6")

# Activité
m = copy.deepcopy(ACTIVITE); m["noeuds"].append({"nom": "Refuser", "type": "action"})
_ajouter("activite", "noeud_double", m, "AC1")
m = copy.deepcopy(ACTIVITE); m["noeuds"].append({"nom": "X", "type": "inconnu"})
_ajouter("activite", "type_noeud_inconnu", m, "AC2")
m = copy.deepcopy(ACTIVITE)
m["transitions"].append({"de": "Debut", "vers": "Noeud inconnu", "condition": ""})
_ajouter("activite", "transition_inconnue", m, "AC3")
m = copy.deepcopy(ACTIVITE); m["noeuds"] = [n for n in m["noeuds"] if n["type"] != "fin"]
_ajouter("activite", "fin_absent", m, "AC4")
m = copy.deepcopy(ACTIVITE); m["noeuds"].append({"nom": "Orphelin", "type": "action"})
_ajouter("activite", "noeud_inatteignable", m, "AC5")
m = copy.deepcopy(ACTIVITE); m["transitions"][3]["condition"] = ""
_ajouter("activite", "decision_sans_condition", m, "AC6")
m = copy.deepcopy(ACTIVITE)
m["transitions"].append({"de": "Fin", "vers": "Recevoir la commande", "condition": ""})
_ajouter("activite", "transition_apres_fin", m, "AC7")


@pytest.mark.parametrize("nom", list(CASES_A_TESTER))
def test_un_modele_faux_donne_le_code_attendu(nom):
    type_, modele, code = CASES_A_TESTER[nom]
    assert code in codes(modele), (nom, codes(modele))


def test_tous_les_nouveaux_codes_sont_couverts():
    couverts = {code for _, _, code in CASES_A_TESTER.values()}
    assert couverts == set(autres.CODES_CAS_UTILISATION + autres.CODES_SEQUENCE
                           + autres.CODES_ETATS + autres.CODES_ACTIVITE)


def test_les_nouveaux_hints_ont_les_quatre_niveaux():
    nouveaux = (autres.CODES_CAS_UTILISATION + autres.CODES_SEQUENCE
                + autres.CODES_ETATS + autres.CODES_ACTIVITE)
    for code in nouveaux:
        assert code in outils.rules.HINTS
        for niveau in range(1, 5):
            assert outils.donner_indice(code, niveau).strip()


def test_normalisation_conserve_les_hypotheses_deduites():
    """L'agent peut proposer des liens implicites : ils restent dans le modèle et le rapport."""
    m = copy.deepcopy(CAS_UTILISATION)
    m["hypotheses"] = ["Étudiant utilise Consulter un étudiant : association proposée."]
    propre = outils.normaliser_modele(m)
    assert propre["hypotheses"] == ["Étudiant utilise Consulter un étudiant : association proposée."]
    assert agent._hypotheses_modele(propre) == [
        "Étudiant utilise Consulter un étudiant : association proposée."
    ]
    assert outils.verifier_modele(m) == []


def test_prompt_use_case_explique_comment_resoudre_un_enonce():
    import prompts
    texte = prompts.prompt_extraction("uml", "cas_utilisation")
    assert "exercice à résoudre" in texte
    assert "hypotheses" in texte
    assert "généralisation" in texte


def test_prompt_generique_autorise_la_deduction_pour_un_exercice():
    import prompts
    texte = prompts.prompt_extraction("uml", "classes")
    assert "CONSIGNE_SOLUTION_EXERCICE" not in texte  # c'est une constante, pas son nom
    assert "résolution d'énoncé d'exercice" in texte
    assert "hypotheses" in texte


def test_le_schema_cas_utilisation_est_valide_et_extension_va_vers_le_cas_de_base():
    from prompts import SCHEMA_CAS_UTILISATION
    modele = json.loads(SCHEMA_CAS_UTILISATION)
    modele["methode"] = "uml"
    modele["type_diagramme"] = "cas_utilisation"
    assert outils.verifier_modele(modele) == []
    extension = next(r for r in modele["relations"] if r["type"] == "extension")
    assert extension["source"] == "Consulter le solde"
    assert extension["cible"] == "Retirer de l'argent"


def _messages_uc4(modele):
    return [c["message_technique"] for c in outils.verifier_modele(modele)
            if c["code"] == "UC4"]


def test_uc4_signale_une_association_entre_deux_acteurs():
    m = copy.deepcopy(CAS_UTILISATION)
    m["associations"].append({"acteur": "Client", "cas": "Client de la banque"})
    messages = _messages_uc4(m)
    assert any("deux acteurs" in msg and "généralisation" in msg for msg in messages)


def test_uc4_signale_une_association_entre_deux_cas():
    m = copy.deepcopy(CAS_UTILISATION)
    m["associations"].append({"acteur": "Retirer de l'argent", "cas": "Consulter le solde"})
    assert any("deux cas" in msg for msg in _messages_uc4(m))


def test_uc4_signale_des_roles_inverses_dans_une_association():
    m = copy.deepcopy(CAS_UTILISATION)
    m["associations"].append({"acteur": "Retirer de l'argent", "cas": "Client"})
    assert any("rôles semblent inversés" in msg for msg in _messages_uc4(m))


@pytest.mark.parametrize("type_", ["inclusion", "extension"])
def test_uc4_signale_include_ou_extend_avec_un_acteur(type_):
    m = copy.deepcopy(CAS_UTILISATION)
    m["relations"].append({"type": type_, "source": "Client", "cible": "Retirer de l'argent"})
    messages = _messages_uc4(m)
    assert any("relie deux cas" in msg and "acteur" in msg for msg in messages)


def test_uc4_signale_generalisation_acteur_vers_cas():
    m = copy.deepcopy(CAS_UTILISATION)
    m["relations"].append({"type": "generalisation", "source": "Client",
                           "cible": "Retirer de l'argent"})
    assert any("jamais un acteur à un cas" in msg for msg in _messages_uc4(m))


@pytest.mark.parametrize("type_", ["", "inconnu"])
def test_uc4_signale_un_type_de_relation_absent_ou_inconnu(type_):
    m = copy.deepcopy(CAS_UTILISATION)
    m["relations"].append({"type": type_, "source": "Client", "cible": "Retirer de l'argent"})
    assert any("type" in msg and "identifiable" in msg for msg in _messages_uc4(m))


def test_uc4_signale_source_ou_cible_absente_ou_identique():
    m = copy.deepcopy(CAS_UTILISATION)
    m["relations"].append({"type": "inclusion", "source": "", "cible": "Retirer de l'argent"})
    assert any("pas de source ou de cible" in msg for msg in _messages_uc4(m))
    m = copy.deepcopy(CAS_UTILISATION)
    m["relations"].append({"type": "inclusion", "source": "Retirer de l'argent",
                           "cible": "Retirer de l'argent"})
    assert any("lui-même" in msg for msg in _messages_uc4(m))


def test_stereotype_communicate_est_normalise_et_valide():
    m = copy.deepcopy(CAS_UTILISATION)
    m["associations"][0]["stereotype"] = " <<COMMUNICATE>> "
    propre = outils.normaliser_modele(m)
    assert propre["associations"][0]["stereotype"] == "communicate"
    assert _messages_uc4(m) == []


def test_stereotype_inconnu_dune_association_est_signale():
    m = copy.deepcopy(CAS_UTILISATION)
    m["associations"][0]["stereotype"] = "include"
    assert any("pas reconnu" in msg and "communicate" in msg for msg in _messages_uc4(m))


def test_rendu_association_trait_simple_ou_stereotype_communicate():
    simple = outils.dessiner_diagramme(CAS_UTILISATION)
    assert "A0 -- U0" in simple
    assert "A0 --> U0" not in simple
    m = copy.deepcopy(CAS_UTILISATION)
    m["associations"][0]["stereotype"] = "communicate"
    rendu = outils.dessiner_diagramme(m)
    assert 'A0 -- "«communicate»" -- U0' in rendu


def test_le_diagramme_tient_dans_le_cadre_sans_scroll_interne():
    import app
    iframe = app._iframe_mermaid("classDiagram\n    class Client")
    assert "height:78vh" in iframe
    assert "min-height:520px" in iframe
    assert "overflow:hidden" in iframe
    assert "#diagram svg{width:100%!important;height:100%!important;" in iframe


def test_le_diagramme_de_classes_est_dispose_de_gauche_a_droite():
    import json
    modele = json.load(open('tests_data/modeles_tests.json'))['uml']['correct']
    code = outils.dessiner_diagramme(modele)
    assert code.startswith('classDiagram\n    direction LR\n')
