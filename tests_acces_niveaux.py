"""Règle d'accès : un étudiant de L1 n'a pas accès à UML (enseigné en L2/L3)."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import agent
import app


def test_l1_na_pas_acces_a_uml():
    with pytest.raises(ValueError):
        agent.nouvelle_session("uml", "L1")


def test_l1_garde_merise():
    session = agent.nouvelle_session("merise", "L1")
    assert session["methode"] == "merise"
    assert session["niveau_etudiant"] == "L1"


@pytest.mark.parametrize("niveau", ["L2", "L3"])
def test_l2_l3_ont_acces_a_uml(niveau):
    session = agent.nouvelle_session("uml", niveau)
    assert session["methode"] == "uml"


def test_audit_l1_uml_est_refuse_avant_extraction():
    with pytest.raises(ValueError):
        agent.audit_automatique("{}", "uml", "L1")


def test_interface_bascule_en_merise_en_l1():
    assert app.methode_pour_le_niveau("uml", "L1") == "merise"
    assert app.methode_pour_le_niveau("uml", "L2") == "uml"

    sortie = app.changer_niveau("uml", "L1", "sequence")
    assert sortie[0]["methode"] == "merise"
    assert sortie[-3]["value"] == "merise"
    assert sortie[-2]["interactive"] is False

    retour = app.changer_niveau("merise", "L2", "classes")
    assert retour[0]["methode"] == "merise"
    assert retour[-2]["interactive"] is True
    assert ("UML", "uml") in retour[-3]["choices"]


@pytest.mark.parametrize("type_uml", ["cas_utilisation", "sequence", "etats"])
def test_onglet_mld_masque_pour_les_diagrammes_uml_sans_mld(type_uml):
    visible, selection = app.visibilite_module_b("uml", type_uml)
    assert visible["visible"] is False
    assert selection.get("selected") == "autonome"


def test_onglet_mld_visible_pour_uml_classes_et_mcd_merise():
    assert app.visibilite_module_b("uml", "classes")[0]["visible"] is True
    assert app.visibilite_module_b("merise", "sequence")[0]["visible"] is True
