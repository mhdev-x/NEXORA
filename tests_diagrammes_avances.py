"""Tests des diagrammes d'objets, de communication, de composants et de déploiement."""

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


OBJETS = {
    "methode": "uml", "type_diagramme": "objets", "nom": "Exemple de bibliothèque",
    "objets": [
        {"nom": "client1", "classe": "Client",
         "attributs": [{"nom": "nom", "valeur": "Awa"},
                       {"nom": "telephone", "valeur": "770000000"}]},
        {"nom": "livre1", "classe": "Livre",
         "attributs": [{"nom": "titre", "valeur": "UML"}]},
    ],
    "liens": [{"nom": "emprunte", "source": "client1", "cible": "livre1"}],
}

COMMUNICATION = {
    "methode": "uml", "type_diagramme": "communication", "nom": "Retirer de l'argent",
    "roles": [
        {"nom": "Client", "classe": "Client", "type": "acteur"},
        {"nom": "dab", "classe": "DAB", "type": "objet"},
        {"nom": "compte", "classe": "Compte", "type": "objet"},
    ],
    "connecteurs": [
        {"source": "Client", "cible": "dab"},
        {"source": "dab", "cible": "compte"},
    ],
    "messages": [
        {"numero": "1", "de": "Client", "vers": "dab", "nom": "insererCarte()",
         "type": "synchrone", "condition": ""},
        {"numero": "1.1", "de": "dab", "vers": "compte", "nom": "debiter()",
         "type": "synchrone", "condition": ""},
        {"numero": "2", "de": "compte", "vers": "dab", "nom": "ok",
         "type": "synchrone", "condition": "solde suffisant"},
    ],
}

COMPOSANTS = {
    "methode": "uml", "type_diagramme": "composants",
    "nom": "Architecture de la bibliothèque",
    "composants": [
        {"nom": "IHM", "fournit": [], "requiert": ["IEmprunt"]},
        {"nom": "ServiceEmprunt", "fournit": ["IEmprunt"], "requiert": ["ICompte"]},
        {"nom": "ServiceCompte", "fournit": ["ICompte"], "requiert": []},
    ],
    "dependances": [
        {"source": "IHM", "cible": "ServiceEmprunt", "interface": "IEmprunt"},
        {"source": "ServiceEmprunt", "cible": "ServiceCompte", "interface": "ICompte"},
    ],
}

DEPLOIEMENT = {
    "methode": "uml", "type_diagramme": "deploiement",
    "nom": "Déploiement de la bibliothèque",
    "noeuds": [
        {"nom": "Poste client", "type": "dispositif",
         "artefacts": [{"nom": "ihm.exe", "type": "executable"}]},
        {"nom": "Serveur", "type": "serveur",
         "artefacts": [{"nom": "bibliotheque.jar", "type": "executable"},
                       {"nom": "bibliotheque.sql", "type": "fichier"}]},
    ],
    "communications": [
        {"source": "Poste client", "cible": "Serveur", "protocole": "HTTPS"}
    ],
}

CORRECTS = {
    "objets": OBJETS,
    "communication": COMMUNICATION,
    "composants": COMPOSANTS,
    "deploiement": DEPLOIEMENT,
}


@pytest.mark.parametrize("type_", list(CORRECTS))
def test_les_quatre_modeles_corrects_ne_donnent_aucun_constat(type_):
    assert outils.verifier_modele(CORRECTS[type_]) == []


@pytest.mark.parametrize("type_", list(CORRECTS))
def test_audit_autonome_sans_ia(type_):
    resultat = agent.audit_automatique(
        json.dumps(CORRECTS[type_]), "uml", "L2", type_diagramme=type_
    )
    assert set(resultat) == {"modele", "erreurs", "diagramme", "rapport",
                             "journal", "hypotheses", "regles_gestion"}
    assert resultat["modele"]["type_diagramme"] == type_
    assert resultat["erreurs"] == []
    assert resultat["diagramme"].startswith("flowchart")


@pytest.mark.parametrize("type_", list(CORRECTS))
def test_nouvelle_session_accepte_le_type(type_):
    session = agent.nouvelle_session("uml", "L2", type_)
    assert session["type_diagramme"] == type_


def test_dessiner_les_quatre_types():
    for type_, modele in CORRECTS.items():
        code = outils.dessiner_diagramme(modele)
        assert code.startswith("flowchart")
        assert "->" in code or "---" in code


def test_objet_nom_avec_classe_dans_le_nom():
    m = copy.deepcopy(OBJETS)
    m["objets"][0]["nom"] = "client1 : Client"
    m["objets"][0]["classe"] = ""
    propres = outils.normaliser_modele(m)["objets"]
    assert propres[0]["nom"] == "client1"
    assert propres[0]["classe"] == "Client"


def test_module_b_refuse_les_quatre_nouveaux_types():
    for modele in CORRECTS.values():
        resultat = outils.proposer_tables(modele)
        assert resultat["tables"] == []
        assert resultat["sql"] == ""


# ---------------------------------------------------------------------------
# Un cas faux par code
# ---------------------------------------------------------------------------

CASES_A_TESTER = {}


def _ajouter(type_, nom, modele, code):
    CASES_A_TESTER[f"{type_}_{nom}_{code}"] = (type_, modele, code)


# Objets
m = copy.deepcopy(OBJETS); m["objets"].append({"nom": "client1", "classe": "Client", "attributs": []})
_ajouter("objets", "objet_double", m, "OBJ1")
m = copy.deepcopy(OBJETS); m["objets"].append({"nom": "inconnu1", "classe": "", "attributs": []})
_ajouter("objets", "objet_sans_classe", m, "OBJ2")
m = copy.deepcopy(OBJETS); m["liens"].append({"nom": "x", "source": "client1", "cible": "voiture1"})
_ajouter("objets", "lien_inconnu", m, "OBJ3")
m = copy.deepcopy(OBJETS); m["objets"][0]["attributs"].append({"nom": "", "valeur": "?"})
_ajouter("objets", "attribut_sans_nom", m, "OBJ4")
m = copy.deepcopy(OBJETS); m["liens"].append(dict(OBJETS["liens"][0]))
_ajouter("objets", "lien_double", m, "OBJ5")

# Communication
m = copy.deepcopy(COMMUNICATION); m["roles"].append({"nom": "Client", "classe": "Client", "type": "acteur"})
_ajouter("communication", "role_double", m, "COM1")
m = copy.deepcopy(COMMUNICATION); m["roles"].append({"nom": "sansclasse", "classe": "", "type": "objet"})
_ajouter("communication", "role_sans_classe", m, "COM2")
m = copy.deepcopy(COMMUNICATION); m["connecteurs"].append({"source": "Client", "cible": "inconnu"})
_ajouter("communication", "connecteur_inconnu", m, "COM3")
m = copy.deepcopy(COMMUNICATION)
m["messages"].append({"numero": "3", "de": "Client", "vers": "compte", "nom": "x()",
                      "type": "synchrone", "condition": ""})
_ajouter("communication", "message_sans_connecteur", m, "COM4")
m = copy.deepcopy(COMMUNICATION)
m["messages"].append({"numero": "3", "de": "Client", "vers": "dab", "nom": "",
                      "type": "synchrone", "condition": ""})
_ajouter("communication", "message_sans_nom", m, "COM5")
m = copy.deepcopy(COMMUNICATION)
m["messages"].append({"numero": "1", "de": "Client", "vers": "dab", "nom": "x()",
                      "type": "synchrone", "condition": ""})
_ajouter("communication", "numero_double", m, "COM6")
m = copy.deepcopy(COMMUNICATION); m["messages"] = []
_ajouter("communication", "communication_vide", m, "COM7")

# Composants
m = copy.deepcopy(COMPOSANTS); m["composants"].append({"nom": "IHM", "fournit": [], "requiert": []})
_ajouter("composants", "composant_double", m, "CMP1")
m = copy.deepcopy(COMPOSANTS); m["composants"][2]["fournit"].append("")
_ajouter("composants", "interface_sans_nom", m, "CMP2")
m = copy.deepcopy(COMPOSANTS)
m["dependances"].append({"source": "IHM", "cible": "Inconnu", "interface": "IEmprunt"})
_ajouter("composants", "dependance_inconnue", m, "CMP3")
m = copy.deepcopy(COMPOSANTS)
m["dependances"].append({"source": "IHM", "cible": "ServiceEmprunt", "interface": ""})
_ajouter("composants", "dependance_sans_interface", m, "CMP4")
m = copy.deepcopy(COMPOSANTS)
m["dependances"][0]["interface"] = "IInconnue"
_ajouter("composants", "interface_non_fournie", m, "CMP5")
m = copy.deepcopy(COMPOSANTS); m["composants"][0]["requiert"].append("ISession")
_ajouter("composants", "interface_sans_fournisseur", m, "CMP6")

# Déploiement
m = copy.deepcopy(DEPLOIEMENT); m["noeuds"].append(copy.deepcopy(DEPLOIEMENT["noeuds"][1]))
_ajouter("deploiement", "noeud_double", m, "DEP1")
m = copy.deepcopy(DEPLOIEMENT)
m["noeuds"][1]["artefacts"].append({"nom": "", "type": "fichier"})
_ajouter("deploiement", "artefact_sans_nom", m, "DEP2")
m = copy.deepcopy(DEPLOIEMENT)
m["noeuds"][1]["artefacts"].append({"nom": "x", "type": "inconnu"})
_ajouter("deploiement", "type_artefact_inconnu", m, "DEP3")
m = copy.deepcopy(DEPLOIEMENT)
m["communications"].append({"source": "Poste client", "cible": "Inconnu", "protocole": "TCP"})
_ajouter("deploiement", "communication_inconnue", m, "DEP4")
m = copy.deepcopy(DEPLOIEMENT)
m["communications"].append({"source": "Poste client", "cible": "Serveur", "protocole": ""})
_ajouter("deploiement", "communication_sans_protocole", m, "DEP5")
m = copy.deepcopy(DEPLOIEMENT); m["noeuds"].append({"nom": "Imprimante", "type": "dispositif", "artefacts": []})
_ajouter("deploiement", "noeud_sans_artefact", m, "DEP6")
m = copy.deepcopy(DEPLOIEMENT); m["noeuds"] = []; m["communications"] = []
_ajouter("deploiement", "deploiement_sans_noeud", m, "DEP7")


@pytest.mark.parametrize("nom", list(CASES_A_TESTER))
def test_un_modele_faux_donne_le_code_attendu(nom):
    type_, modele, code = CASES_A_TESTER[nom]
    assert code in codes(modele), (nom, codes(modele))


def test_tous_les_nouveaux_codes_sont_couverts():
    couverts = {code for _, _, code in CASES_A_TESTER.values()}
    assert couverts == set(autres.CODES_OBJETS + autres.CODES_COMMUNICATION
                           + autres.CODES_COMPOSANTS + autres.CODES_DEPLOIEMENT)


def test_les_nouveaux_hints_ont_les_quatre_niveaux():
    nouveaux = (autres.CODES_OBJETS + autres.CODES_COMMUNICATION
                + autres.CODES_COMPOSANTS + autres.CODES_DEPLOIEMENT)
    for code in nouveaux:
        assert code in outils.rules.HINTS
        for niveau in range(1, 5):
            assert outils.donner_indice(code, niveau).strip()
