"""Tests du moteur de règles (pytest, sans clé d'API ni réseau).

    python -m pytest tests_rules.py -q

Le fichier tests_data/modeles_tests.json contient, pour chaque méthode, un
modèle correct et des modèles faux avec les codes attendus (« attendu »).
"""

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import outils
import rules
from rules import CODES_MERISE, CODES_UML, CODES_SENS
from regles_autres_uml import (
    CODES_ACTIVITE, CODES_CAS_UTILISATION, CODES_ETATS, CODES_SEQUENCE,
    CODES_OBJETS, CODES_COMMUNICATION, CODES_COMPOSANTS, CODES_DEPLOIEMENT,
)

DONNEES = json.loads((ROOT / "tests_data" / "modeles_tests.json").read_text(encoding="utf-8"))


def codes(constats):
    return [c["code"] for c in constats]


def verifier(modele):
    return outils.verifier_modele(modele)


# ---------------------------------------------------------------------------
# Les modèles du cahier : corrects et faux
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("methode", ["uml", "merise"])
def test_modele_correct_ne_declenche_aucune_erreur(methode):
    constats = verifier(DONNEES[methode]["correct"])
    assert constats == [], [c["code"] for c in constats]


@pytest.mark.parametrize("methode", ["uml", "merise"])
@pytest.mark.parametrize("indice", range(3))
def test_les_trois_premiers_modeles_faux_donnent_le_code_attendu(methode, indice):
    """Les trois modèles faux demandés par le cahier (U4, U9, U6 / M1, M4, M7)."""
    faux = DONNEES[methode]["faux"][indice]
    constats = verifier(faux["modele"])
    assert faux["attendu"][0] in codes(constats)
    # Les codes attendus sont exactement ceux obtenus (pas d'effet de bord).
    assert set(codes(constats)) == set(faux["attendu"])


@pytest.mark.parametrize("methode", ["uml", "merise"])
def test_tous_les_modeles_faux_donnent_exactement_les_codes_attendus(methode):
    for faux in DONNEES[methode]["faux"]:
        constats = verifier(faux["modele"])
        assert set(codes(constats)) == set(faux["attendu"]), (
            faux["nom"], codes(constats), faux["attendu"]
        )


def test_uml_sans_multiplicite_declenche_u4():
    faux = next(f for f in DONNEES["uml"]["faux"] if f["nom"] == "uml_sans_multiplicite")
    assert "U4" in codes(verifier(faux["modele"]))


def test_uml_id_client_dans_commande_declenche_u9():
    faux = next(f for f in DONNEES["uml"]["faux"] if f["nom"] == "uml_cle_etrangere")
    constats = verifier(faux["modele"])
    assert "U9" in codes(constats)
    assert "Commande" in constats[0]["elements"]


def test_uml_date_emprunt_dans_livre_declenche_u6():
    faux = next(f for f in DONNEES["uml"]["faux"]
                if f["nom"] == "uml_date_emprunt_dans_livre")
    assert "U6" in codes(verifier(faux["modele"]))


def test_merise_entite_sans_identifiant_declenche_m1():
    faux = next(f for f in DONNEES["merise"]["faux"]
                if f["nom"] == "merise_entite_sans_identifiant")
    assert "M1" in codes(verifier(faux["modele"]))


def test_merise_patte_sans_cardinalite_declenche_m4():
    faux = next(f for f in DONNEES["merise"]["faux"]
                if f["nom"] == "merise_patte_sans_cardinalite")
    assert "M4" in codes(verifier(faux["modele"]))


def test_merise_id_client_dans_commande_declenche_m7():
    faux = next(f for f in DONNEES["merise"]["faux"] if f["nom"] == "merise_cle_etrangere")
    assert "M7" in codes(verifier(faux["modele"]))


# ---------------------------------------------------------------------------
# Format exact des constats
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("methode", ["uml", "merise"])
def test_format_des_constats(methode):
    faux = DONNEES[methode]["faux"][0]
    constats = verifier(faux["modele"])
    assert constats
    for constat in constats:
        assert set(constat) == {"code", "gravite", "elements", "message_technique"}
        assert constat["gravite"] in {"erreur", "avertissement"}
        assert isinstance(constat["elements"], list)
        assert isinstance(constat["message_technique"], str) and constat["message_technique"]


def test_les_erreurs_sont_avant_les_avertissements():
    # Modele avec U4 invalide (erreur) et U5 (avertissement, nom vide).
    modele = copy.deepcopy(DONNEES["uml"]["faux"][0]["modele"])
    modele["associations"][0]["nom"] = ""
    modele["associations"][0]["extremites"][1]["multiplicite"] = "plusieurs"
    constats = verifier(modele)
    gravites = [c["gravite"] for c in constats]
    assert "avertissement" in gravites and "erreur" in gravites
    assert gravites == sorted(gravites, key=lambda g: g != "erreur")


# ---------------------------------------------------------------------------
# Toutes les règles (U1..U9, M1..M7) sont couvertes par des modèles faux
# ---------------------------------------------------------------------------

def test_tous_les_codes_uml_sauf_u10_sont_couverts():
    couverts = set()
    for faux in DONNEES["uml"]["faux"]:
        couverts.update(faux["attendu"])
    assert set(CODES_UML[:9]) <= couverts


def test_tous_les_codes_merise_sont_couverts():
    couverts = set()
    for faux in DONNEES["merise"]["faux"]:
        couverts.update(faux["attendu"])
    assert set(CODES_MERISE) <= couverts


# ---------------------------------------------------------------------------
# Multiplicités et cardinalités valides
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("multiplicite", ["1", "0..1", "*", "0..*", "1..*", "n", "3", "2..5"])
def test_multiplicites_acceptees(multiplicite):
    modele = copy.deepcopy(DONNEES["uml"]["correct"])
    # On ajoute un second lien Client–Commande avec les multiplicités testées.
    modele["associations"].append({
        "nom": "lien" + multiplicite.replace("*", "etoile").replace(".", "_"),
        "type": "association",
        "extremites": [
            {"classe": "Client", "multiplicite": "1", "role": ""},
            {"classe": "Commande", "multiplicite": multiplicite, "role": ""},
        ],
        "classe_association": None,
    })
    assert "U4" not in codes(verifier(modele))


@pytest.mark.parametrize("multiplicite", ["", "0..N", "plusieurs", "0-1", "beaucoup"])
def test_multiplicites_refusees(multiplicite):
    modele = copy.deepcopy(DONNEES["uml"]["faux"][0]["modele"])
    modele["associations"][0]["extremites"][1]["multiplicite"] = multiplicite
    assert "U4" in codes(verifier(modele))


@pytest.mark.parametrize("cardinalite", ["0,1", "1,1", "0,N", "1,N"])
def test_les_quatre_cardinalites_sont_acceptees(cardinalite):
    modele = copy.deepcopy(DONNEES["merise"]["correct"])
    modele["associations"][0]["pattes"][0]["cardinalite"] = cardinalite
    assert "M4" not in codes(verifier(modele))


@pytest.mark.parametrize("cardinalite", ["", "0..1", "1..N", "2,5", "N"])
def test_cardinalites_refusees(cardinalite):
    modele = copy.deepcopy(DONNEES["merise"]["faux"][1]["modele"])
    modele["associations"][0]["pattes"][0]["cardinalite"] = cardinalite
    assert "M4" in codes(verifier(modele))


# ---------------------------------------------------------------------------
# Cas particuliers utiles (heuristiques, clés étrangères)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("attribut", ["id_client", "clientId", "IDClient", "NumCli", "CodeCla"])
def test_u9_detecte_les_formes_de_cle_etrangere(attribut):
    # Cours : IDClient, NumCli, CodeCla - préfixes abrégés et majuscules compris.
    modele = copy.deepcopy(DONNEES["uml"]["correct"])
    modele["classes"].append({"nom": "Classe", "abstraite": False, "parent": None,
                              "attributs": [{"nom": "id_classe", "type": "Integer"}]})
    commande = next(c for c in modele["classes"] if c["nom"] == "Commande")
    commande["attributs"].append({"nom": attribut, "type": "Integer"})
    assert "U9" in codes(verifier(modele))


def test_u4_multiplicite_absente_est_un_avertissement():
    """Cours : « En l'absence de specification, la cardinalite vaut 1 ». Donc U4 = avertissement."""
    faux = next(f for f in DONNEES["uml"]["faux"] if f["nom"] == "uml_sans_multiplicite")
    constats = verifier(faux["modele"])
    u4 = next(c for c in constats if c["code"] == "U4")
    assert u4["gravite"] == "avertissement"
    assert all(c["gravite"] != "erreur" for c in constats)


def test_u4_multiplicite_invalide_reste_une_erreur():
    modele = copy.deepcopy(DONNEES["uml"]["faux"][0]["modele"])
    modele["associations"][0]["extremites"][1]["multiplicite"] = "plusieurs"
    u4 = next(c for c in verifier(modele) if c["code"] == "U4")
    assert u4["gravite"] == "erreur"


def test_u9_ne_detecte_pas_son_propre_identifiant():
    modele = copy.deepcopy(DONNEES["uml"]["correct"])
    assert "U9" not in codes(verifier(modele))


def test_u5_detecte_les_doublons_de_nom():
    modele = copy.deepcopy(DONNEES["uml"]["correct"])
    modele["associations"].append(copy.deepcopy(modele["associations"][0]))
    assert "U5" in codes(verifier(modele))


def test_u6_ne_declenche_pas_si_une_classe_association_existe():
    modele = copy.deepcopy(DONNEES["uml"]["faux"][2]["modele"])
    modele["associations"][0]["classe_association"] = {
        "nom": "Emprunt", "attributs": [{"nom": "date_emprunt", "type": "Date"}]
    }
    assert "U6" not in codes(verifier(modele))


def test_u10_est_optionnelle_et_controlee_par_exiger_identifiant(monkeypatch):
    modele = copy.deepcopy(DONNEES["uml"]["correct"])
    # On enlève tous les identifiants (ceux qui commencent ou finissent par id).
    for classe in modele["classes"]:
        classe["attributs"] = [a for a in classe["attributs"]
                               if "id" not in a["nom"].lower()]
    # Par défaut, U10 est désactivée : aucune erreur U10.
    assert "U10" not in codes(verifier(modele))
    monkeypatch.setattr(rules, "EXIGER_IDENTIFIANT", True)
    assert "U10" in codes(verifier(modele))


def test_m5_ne_declenche_pas_sur_le_modele_correct():
    assert "M5" not in codes(verifier(DONNEES["merise"]["correct"]))


def test_m5_ne_signale_pas_un_prix_unitaire_ou_une_date_de_l_entite():
    """Faux positifs corrigés : un prix unitaire de Produit n'est pas une propriété d'association."""
    modele = copy.deepcopy(DONNEES["merise"]["correct"])
    livre = next(e for e in modele["entites"] if e["nom"] == "Livre")
    livre["attributs"].append({"nom": "prixUnitaire"})
    assert "M5" not in codes(verifier(modele))


def test_m5_signale_toujours_date_emprunt_dans_livre():
    faux = next(f for f in DONNEES["merise"]["faux"]
                if f["nom"] == "merise_propriete_mal_placee")
    assert "M5" in codes(verifier(faux["modele"]))


# ---------------------------------------------------------------------------
# hints.json : format imposé, 4 niveaux pour chaque règle
# ---------------------------------------------------------------------------

def test_hints_contiennent_tous_les_codes_et_les_4_niveaux():
    assert set(rules.HINTS) == (set(CODES_UML) | set(CODES_MERISE) | set(CODES_SENS)
                                | set(CODES_CAS_UTILISATION) | set(CODES_SEQUENCE)
                                | set(CODES_ETATS) | set(CODES_ACTIVITE)
                                | set(CODES_OBJETS) | set(CODES_COMMUNICATION)
                                | set(CODES_COMPOSANTS) | set(CODES_DEPLOIEMENT))
    for code, entree in rules.HINTS.items():
        for cle in ("message_technique", "niveau_1", "niveau_2", "niveau_3", "niveau_4"):
            assert cle in entree, (code, cle)
            assert entree[cle].strip(), (code, cle)


def test_donner_indice_renvoie_le_texte_du_bon_niveau():
    for code in CODES_UML + CODES_MERISE:
        for niveau in (1, 2, 3, 4):
            assert outils.donner_indice(code, niveau) == rules.HINTS[code][f"niveau_{niveau}"]


def test_donner_indice_refuse_un_niveau_hors_bornes():
    with pytest.raises(ValueError):
        outils.donner_indice("U4", 0)
    with pytest.raises(ValueError):
        outils.donner_indice("U4", 5)


# ---------------------------------------------------------------------------
# Diagramme Mermaid et recherche dans les documents
# ---------------------------------------------------------------------------

def test_dessiner_diagramme_uml():
    texte = outils.dessiner_diagramme(DONNEES["uml"]["correct"])
    assert texte.startswith("classDiagram")
    assert "class Client" in texte
    assert "Personne <|-- Client" in texte
    assert "Client \"1\" -- \"0..*\" Commande : passe" in texte
    assert "Commande \"1\" *-- \"1..*\" LigneCommande : contenir" in texte
    assert "Inscription .. Etudiant" in texte


def test_dessiner_diagramme_merise():
    texte = outils.dessiner_diagramme(DONNEES["merise"]["correct"])
    assert texte.startswith("flowchart LR")
    assert "<u>id_adherent</u>" in texte
    assert 'Emprunter(["<b>Emprunter</b><br/>date_emprunt"])' in texte
    assert 'Adherent ---|"0,N"| Emprunter' in texte
    assert 'Livre ---|"0,N"| Emprunter' in texte


def test_chercher_dans_documents_trouve_le_cours():
    resultat = outils.chercher_dans_documents("multiplicité extrémité")
    assert resultat != "Rien trouvé dans les documents."
    assert "uml.md" in resultat


def test_donner_indice_code_inconnu():
    assert "Aucun indice" in outils.donner_indice("Z99", 1)


def test_diagramme_textuel_plan_b():
    texte = outils.diagramme_textuel(DONNEES["uml"]["correct"])
    assert "Classes :" in texte and "Client" in texte


def test_proposer_tables_merise():
    resultat = outils.proposer_tables(DONNEES["merise"]["correct"])
    assert resultat["methode"] == "merise"
    noms = [t["nom"] for t in resultat["tables"]]
    assert "Adherent" in noms and "Livre" in noms and "Emprunter" in noms


def test_proposer_tables_uml():
    resultat = outils.proposer_tables(DONNEES["uml"]["correct"])
    assert resultat["methode"] == "uml"
    assert any(t["nom"] == "Client" for t in resultat["tables"])


def test_proposer_tables_uml_traduit_les_associations():
    resultat = outils.proposer_tables(DONNEES["uml"]["correct"])
    tables = {t["nom"]: t for t in resultat["tables"]}
    # 1 à plusieurs : la clé migre du côté « plusieurs ».
    assert "id_client" in tables["Commande"]["colonnes"]
    assert "id_commande" in tables["LigneCommande"]["colonnes"]
    assert "id_produit" in tables["LigneCommande"]["colonnes"]
    # Héritage : clé du parent dans la table enfant.
    assert "id_personne" in tables["Client"]["colonnes"]
    # Classe d'association : table avec clé composée des clés des classes.
    assert "Inscription" in tables
    assert set(tables["Inscription"]["cles"]) == {"id_etudiant", "id_cours"}
    assert "dateInscription" in tables["Inscription"]["colonnes"]


def test_proposer_tables_merise_jonction_et_sql():
    resultat = outils.proposer_tables(DONNEES["merise"]["correct"])
    tables = {t["nom"]: t for t in resultat["tables"]}
    assert set(tables["Emprunter"]["cles"]) == {"id_adherent", "id_livre"}
    assert "date_emprunt" in tables["Emprunter"]["colonnes"]
    assert "CREATE TABLE Emprunter" in resultat["sql"]
    assert "FOREIGN KEY (id_adherent) REFERENCES Adherent (id_adherent)" in resultat["sql"]


def test_proposer_tables_sql_types():
    resultat = outils.proposer_tables(DONNEES["uml"]["correct"])
    assert "id_client INTEGER" in resultat["sql"]          # clé étrangère -> INTEGER
    assert "dateCommande TEXT" in resultat["sql"]
    assert "PRIMARY KEY (id_etudiant, id_cours)" in resultat["sql"]


# --- Module B Merise : la clé du côté max N migre vers le côté max 1 -------

def _mcd_client_commande(card_client="0,N", card_commande="1,1", inverse=False):
    def entite(nom, cle):
        return {"nom": nom, "attributs": [{"nom": cle, "identifiant": True}]}
    pattes = [{"entite": "Client", "cardinalite": card_client},
              {"entite": "Commande", "cardinalite": card_commande}]
    if inverse:
        pattes.reverse()
    return {"methode": "merise",
            "entites": [entite("Client", "id_client"),
                        entite("Commande", "id_commande")],
            "associations": [{"nom": "Passer", "pattes": pattes}]}


def test_la_cle_du_client_va_dans_commande():
    tables = {t["nom"]: t for t in outils.proposer_tables(_mcd_client_commande())["tables"]}
    assert "id_client" in tables["Commande"]["colonnes"]
    assert "id_commande" not in tables["Client"]["colonnes"]


def test_cle_va_dans_commande_quel_que_soit_l_ordre_des_pattes():
    tables = {t["nom"]: t for t in outils.proposer_tables(
        _mcd_client_commande(inverse=True))["tables"]}
    assert "id_client" in tables["Commande"]["colonnes"]
    assert "id_commande" not in tables["Client"]["colonnes"]


def test_cardinalite_0_1_max_un_recoit_aussi_la_cle_du_cote_n():
    tables = {t["nom"]: t for t in outils.proposer_tables(
        _mcd_client_commande("1,N", "0,1"))["tables"]}
    assert "id_client" in tables["Commande"]["colonnes"]
    assert "id_commande" not in tables["Client"]["colonnes"]


def test_association_reflexive_produit_deux_colonnes_distinctes():
    def entite(nom, cle):
        return {"nom": nom, "attributs": [{"nom": cle, "identifiant": True}]}
    mcd = {"methode": "merise", "entites": [entite("Employe", "id_employe")],
           "associations": [{"nom": "Encadrer", "pattes": [
               {"entite": "Employe", "cardinalite": "0,N", "role": "encadrant"},
               {"entite": "Employe", "cardinalite": "0,1", "role": "encadre"}]}]}
    tables = {t["nom"]: t for t in outils.proposer_tables(mcd)["tables"]}
    assert "Encadrer" in tables
    assert len(tables["Encadrer"]["cles"]) == 2
    assert len(set(tables["Encadrer"]["cles"])) == 2
    assert "FOREIGN KEY" in outils.proposer_tables(mcd)["sql"]


def test_u9_ne_signale_pas_l_identifiant_d_une_classe_heritee():
    modele = {"methode": "uml", "classes": [
        {"nom": "Compte", "abstraite": False, "parent": None,
         "attributs": [{"nom": "id_compte", "type": "Integer"}]},
        {"nom": "CompteEpargne", "abstraite": False, "parent": "Compte",
         "attributs": [{"nom": "taux", "type": "Float"}]},
    ], "associations": []}
    assert "U9" not in codes(verifier(modele))


@pytest.mark.parametrize("nom", ["Devis", "Colis", "Campus"])
def test_u1_accepte_les_noms_invariables_en_s(nom):
    modele = {"methode": "uml", "classes": [
        {"nom": nom, "abstraite": False, "parent": None,
         "attributs": [{"nom": "id_" + nom.lower(), "type": "Integer"}]},
    ], "associations": []}
    assert "U1" not in codes(verifier(modele))
