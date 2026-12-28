"""Les outils de l'agent Mentor (cahier v4.0, section 6).

Les signatures sont figées :
    extraire_modele(texte, methode, modele_courant=None) -> dict
    verifier_modele(modele) -> list[dict]
    donner_indice(code_erreur, niveau) -> str
    chercher_dans_documents(mots) -> str          (fonction du kit, gardée telle quelle)
    dessiner_diagramme(modele) -> str
    proposer_tables(modele) -> dict               (Module B, souhaitable)

FONCTIONS : dictionnaire nom -> fonction (contrat du kit).

Les fonctions heure_dakar et wikipedia du kit sont supprimées : elles ne
servent pas au projet.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

import llm
import rules
from nexora_chemins import dossier_ressources
from prompts import (
    CONSIGNE_CORRECTION,
    CONSIGNE_REGLES_GESTION,
    PROMPT_SYSTEME,
    prompt_extraction,
)

DOSSIER = dossier_ressources()
DOSSIER_DOCUMENTS = DOSSIER / "documents"

TYPES_UML = ("String", "Integer", "Float", "Boolean", "Date")
TYPES_ALIASES = {
    "str": "String", "string": "String", "texte": "String", "text": "String",
    "int": "Integer", "integer": "Integer", "entier": "Integer",
    "float": "Float", "double": "Float", "decimal": "Float", "réel": "Float",
    "reel": "Float", "bool": "Boolean", "boolean": "Boolean",
    "date": "Date", "datetime": "Date",
}


class ModeleInvalide(ValueError):
    """Le JSON reçu ne peut pas être lu comme un modèle UML ou Merise."""


class ErreurExtraction(RuntimeError):
    """Le modèle d'IA n'a pas réussi à rendre un modèle JSON lisible."""


# ---------------------------------------------------------------------------
# Petits outils de texte
# ---------------------------------------------------------------------------

def _sans_accents(texte: str) -> str:
    decompose = unicodedata.normalize("NFKD", texte or "")
    return "".join(c for c in decompose if not unicodedata.combining(c))


def _texte(valeur) -> str:
    return "" if valeur is None else str(valeur).strip()


def _liste(valeur) -> list:
    if valeur is None:
        return []
    if isinstance(valeur, list):
        return valeur
    if isinstance(valeur, tuple):
        return list(valeur)
    return [valeur]


def _est_vrai(valeur) -> bool:
    if isinstance(valeur, str):
        return valeur.strip().lower() in {"true", "vrai", "oui", "1"}
    return bool(valeur)


def _canoniser_type(type_brut) -> str:
    """« int » -> « Integer », « str » -> « String »… Sinon on garde tel quel."""
    t = _texte(type_brut)
    if not t:
        return ""
    return TYPES_ALIASES.get(t.lower(), t)


# ---------------------------------------------------------------------------
# Normalisation du modèle pivot (même l'entrée d'un petit modèle local)
# ---------------------------------------------------------------------------

def _normaliser_attribut_uml(attribut) -> dict:
    if isinstance(attribut, str):
        attribut = {"nom": attribut}
    if not isinstance(attribut, dict):
        return {"nom": "", "type": ""}
    return {
        "nom": _texte(attribut.get("nom") or attribut.get("name") or ""),
        "type": _canoniser_type(attribut.get("type") or attribut.get("type_donnee") or ""),
    }


def _normaliser_attributs_uml(valeur) -> list[dict]:
    return [_normaliser_attribut_uml(a) for a in _liste(valeur)]


def _normaliser_extremite(extremite) -> dict:
    if not isinstance(extremite, dict):
        extremite = {}
    return {
        "classe": _texte(extremite.get("classe") or extremite.get("class") or ""),
        "multiplicite": _texte(extremite.get("multiplicite")
                               or extremite.get("multiplicity") or ""),
        "role": _texte(extremite.get("role") or ""),
    }


def _normaliser_modele_uml(brut: dict) -> dict:
    classes = []
    for classe in _liste(brut.get("classes")):
        if isinstance(classe, str):
            classe = {"nom": classe}
        if not isinstance(classe, dict):
            continue
        parent = classe.get("parent")
        classes.append({
            "nom": _texte(classe.get("nom") or classe.get("name") or ""),
            "abstraite": _est_vrai(classe.get("abstraite", classe.get("abstract", False))),
            "parent": _texte(parent) if parent not in (None, "") else None,
            "attributs": _normaliser_attributs_uml(classe.get("attributs")),
        })

    associations = []
    for association in _liste(brut.get("associations")):
        if not isinstance(association, dict):
            continue
        type_ = _texte(association.get("type") or "association").lower()
        if type_ not in {"association", "composition", "agregation"}:
            type_ = "association"
        extremites = [_normaliser_extremite(e) for e in _liste(association.get("extremites"))]
        classe_association = association.get("classe_association")
        if isinstance(classe_association, dict) and _texte(classe_association.get("nom")
                                                           or classe_association.get("name")):
            classe_association = {
                "nom": _texte(classe_association.get("nom") or classe_association.get("name")),
                "attributs": _normaliser_attributs_uml(classe_association.get("attributs")),
            }
        else:
            classe_association = None
        associations.append({
            "nom": _texte(association.get("nom") or association.get("name") or ""),
            "type": type_,
            "extremites": extremites,
            "classe_association": classe_association,
        })

    return {"methode": "uml", "classes": classes, "associations": associations}


def _normaliser_attribut_merise(attribut) -> dict:
    if isinstance(attribut, str):
        attribut = {"nom": attribut}
    if not isinstance(attribut, dict):
        return {"nom": "", "identifiant": False}
    return {
        "nom": _texte(attribut.get("nom") or attribut.get("name") or ""),
        "identifiant": _est_vrai(attribut.get("identifiant", False)),
    }


def _normaliser_modele_merise(brut: dict) -> dict:
    entites = []
    for entite in _liste(brut.get("entites")):
        if isinstance(entite, str):
            entite = {"nom": entite}
        if not isinstance(entite, dict):
            continue
        entites.append({
            "nom": _texte(entite.get("nom") or entite.get("name") or ""),
            "attributs": [_normaliser_attribut_merise(a)
                          for a in _liste(entite.get("attributs") or entite.get("proprietes"))],
        })

    associations = []
    for association in _liste(brut.get("associations")):
        if not isinstance(association, dict):
            continue
        pattes_brutes = association.get("pattes")
        if pattes_brutes is None and association.get("entites") is not None:
            # Tolérance : un modèle qui donne « entites » + « cardinalites ».
            noms = _liste(association.get("entites"))
            cards = _liste(association.get("cardinalites"))
            pattes_brutes = [
                {"entite": noms[i] if i < len(noms) else "",
                 "cardinalite": cards[i] if i < len(cards) else ""}
                for i in range(max(len(noms), len(cards)))
            ]
        pattes = []
        for patte in _liste(pattes_brutes):
            if not isinstance(patte, dict):
                patte = {}
            pattes.append({
                "entite": _texte(patte.get("entite") or patte.get("classe") or ""),
                "cardinalite": _texte(patte.get("cardinalite") or ""),
                "role": _texte(patte.get("role") or ""),
            })
        associations.append({
            "nom": _texte(association.get("nom") or association.get("name") or ""),
            "attributs": [{"nom": _texte((a.get("nom") if isinstance(a, dict) else a) or "")}
                          for a in _liste(association.get("attributs") or [])],
            "pattes": pattes,
        })

    return {"methode": "merise", "entites": entites, "associations": associations}



def _normaliser_type_uml(type_brut) -> str:
    """Ramène le type de diagramme UML à sa clé canonique."""
    t = _sans_accents(_texte(type_brut)).lower().strip().replace(" ", "_").replace("-", "_")
    correspondances = {
        "": "classes", "classes": "classes", "classe": "classes", "class": "classes",
        "diagramme_de_classes": "classes", "diagramme_classes": "classes",
        "cas_utilisation": "cas_utilisation", "cas_d_utilisation": "cas_utilisation",
        "cas_utilisation_uml": "cas_utilisation", "usecase": "cas_utilisation",
        "sequence": "sequence", "diagramme_de_sequence": "sequence",
        "etats": "etats", "etat": "etats", "etats_transitions": "etats",
        "etats_transition": "etats", "diagramme_d_etats": "etats",
        "diagramme_d_etats_transitions": "etats", "machine_a_etats": "etats",
        "activite": "activite", "activites": "activite", "diagramme_d_activite": "activite",
        "diagramme_d_activites": "activite",
        "objets": "objets", "objet": "objets", "diagramme_d_objets": "objets",
        "communication": "communication", "diagramme_de_communication": "communication",
        "composants": "composants", "composant": "composants",
        "diagramme_de_composants": "composants", "diagramme_de_composant": "composants",
        "deploiement": "deploiement", "diagramme_de_deploiement": "deploiement",
    }
    return correspondances.get(t, t)


def _normaliser_stereotype_association(valeur) -> str:
    """Le stéréotype d'une association acteur-cas est facultatif.

    La forme du cours est « communicate ». On tolère les guillemets et les
    chevrons qui l'entourent. Une valeur vide reste vide.
    """
    t = _sans_accents(_texte(valeur)).lower().strip()
    t = t.strip("<>«»\"' ").strip()
    if not t:
        return ""
    if t in {"communicate", "communication", "communique"}:
        return "communicate"
    return t


def _normaliser_cas_utilisation(brut: dict) -> dict:
    def nom_item(item):
        return _texte(item.get("nom") if isinstance(item, dict) else item)

    acteurs = [{"nom": nom_item(a)} for a in _liste(brut.get("acteurs"))]
    cas = [{"nom": nom_item(c)} for c in _liste(brut.get("cas_utilisation")
                                               or brut.get("cas") or brut.get("use_cases"))]
    associations = []
    for a in _liste(brut.get("associations")):
        if isinstance(a, dict):
            associations.append({
                "acteur": _texte(a.get("acteur") or a.get("actor") or ""),
                "cas": _texte(a.get("cas") or a.get("cas_utilisation") or a.get("use_case") or ""),
                "stereotype": _normaliser_stereotype_association(
                    a.get("stereotype") or a.get("stéréotype") or a.get("stereotyp") or ""),
            })

    noms_types = {
        "include": "inclusion", "inclusion": "inclusion", "inclut": "inclusion",
        "extend": "extension", "extension": "extension", "etend": "extension",
        "generalisation": "generalisation", "généralisation": "generalisation",
        "generalization": "generalisation",
    }
    relations = []
    for r in _liste(brut.get("relations")):
        if not isinstance(r, dict):
            continue
        type_ = _sans_accents(_texte(r.get("type"))).lower().strip()
        relations.append({
            "type": noms_types.get(type_, type_),
            "source": _texte(r.get("source") or r.get("de") or ""),
            "cible": _texte(r.get("cible") or r.get("vers") or ""),
        })
    return {
        "methode": "uml", "type_diagramme": "cas_utilisation",
        "systeme": _texte(brut.get("systeme") or brut.get("nom_systeme") or ""),
        "acteurs": acteurs, "cas_utilisation": cas,
        "associations": associations, "relations": relations,
    }


def _normaliser_sequence(brut: dict) -> dict:
    participants = []
    for p in _liste(brut.get("participants") or brut.get("lignes_de_vie")):
        if isinstance(p, str):
            p = {"nom": p}
        if not isinstance(p, dict):
            continue
        type_ = _sans_accents(_texte(p.get("type") or "objet")).lower().strip()
        if type_ in {"actor", "acteur"}:
            type_ = "acteur"
        elif type_ in {"objet", "object", "participant", "classe", "class"}:
            type_ = "objet"
        participants.append({"nom": _texte(p.get("nom") or p.get("name") or ""), "type": type_})

    def entier(valeur):
        try:
            return int(valeur)
        except (TypeError, ValueError):
            return valeur

    messages = []
    for i, m in enumerate(_liste(brut.get("messages"))):
        if not isinstance(m, dict):
            continue
        type_ = _sans_accents(_texte(m.get("type") or "")).lower().strip()
        type_ = {"sync": "synchrone", "synchronous": "synchrone",
                 "async": "asynchrone", "asynchronous": "asynchrone",
                 "return": "retour", "reponse": "retour"}.get(type_, type_)
        messages.append({
            "numero": entier(m.get("numero", m.get("num", i + 1))),
            "de": _texte(m.get("de") or m.get("source") or m.get("from") or ""),
            "vers": _texte(m.get("vers") or m.get("cible") or m.get("to") or ""),
            "nom": _texte(m.get("nom") or m.get("libelle") or m.get("message") or m.get("label") or ""),
            "type": type_,
        })

    fragments = []
    for f in _liste(brut.get("fragments")):
        if not isinstance(f, dict):
            continue
        fragments.append({
            "type": _sans_accents(_texte(f.get("type"))).lower().strip(),
            "condition": _texte(f.get("condition") or f.get("garde") or ""),
            "debut": entier(f.get("debut")),
            "fin": entier(f.get("fin")),
        })

    return {"methode": "uml", "type_diagramme": "sequence",
            "nom": _texte(brut.get("nom") or brut.get("titre") or ""),
            "participants": participants, "messages": messages, "fragments": fragments}


def _normaliser_etats(brut: dict) -> dict:
    etats = []
    for e in _liste(brut.get("etats")):
        etats.append({"nom": _texte(e.get("nom") if isinstance(e, dict) else e)})
    transitions = []
    for t in _liste(brut.get("transitions")):
        if not isinstance(t, dict):
            continue
        transitions.append({
            "de": _texte(t.get("de") or t.get("source") or ""),
            "vers": _texte(t.get("vers") or t.get("cible") or ""),
            "evenement": _texte(t.get("evenement") or t.get("event") or ""),
            "garde": _texte(t.get("garde") or t.get("guard") or ""),
            "action": _texte(t.get("action") or ""),
        })
    initial = _texte(brut.get("initial") or "")
    finaux = [_texte(f) for f in _liste(brut.get("finaux") or brut.get("final") or []) if _texte(f)]
    return {"methode": "uml", "type_diagramme": "etats",
            "nom": _texte(brut.get("nom") or ""), "classe": _texte(brut.get("classe") or ""),
            "etats": etats, "initial": initial, "finaux": finaux,
            "transitions": transitions}


def _normaliser_activite(brut: dict) -> dict:
    noeuds = []
    for n in _liste(brut.get("noeuds") or brut.get("activites") or brut.get("actions")):
        if isinstance(n, str):
            n = {"nom": n}
        if not isinstance(n, dict):
            continue
        type_ = _sans_accents(_texte(n.get("type") or "action")).lower().strip()
        type_ = {"start": "debut", "initial": "debut", "end": "fin", "final": "fin",
                 "action": "action", "decision": "decision", "barre": "barre",
                 "fork": "barre", "join": "barre"}.get(type_, type_)
        noeuds.append({"nom": _texte(n.get("nom") or ""), "type": type_})
    transitions = []
    for t in _liste(brut.get("transitions")):
        if not isinstance(t, dict):
            continue
        transitions.append({
            "de": _texte(t.get("de") or t.get("source") or ""),
            "vers": _texte(t.get("vers") or t.get("cible") or ""),
            "condition": _texte(t.get("condition") or t.get("garde") or ""),
        })
    return {"methode": "uml", "type_diagramme": "activite",
            "nom": _texte(brut.get("nom") or ""), "noeuds": noeuds,
            "transitions": transitions}


def _normaliser_objets(brut: dict) -> dict:
    objets = []
    for o in _liste(brut.get("objets") or brut.get("instances")):
        if isinstance(o, str):
            o = {"nom": o}
        if not isinstance(o, dict):
            continue
        nom = _texte(o.get("nom") or o.get("name") or "")
        classe = _texte(o.get("classe") or o.get("classeur") or o.get("type") or "")
        if not classe and ":" in nom:
            # Tolérance : « client1 : Client » dans le seul champ nom.
            avant, _, apres = nom.partition(":")
            if avant.strip() and apres.strip():
                nom, classe = avant.strip(), apres.strip()
        attributs = []
        for a in _liste(o.get("attributs") or o.get("valeurs")):
            if not isinstance(a, dict):
                continue
            attributs.append({
                "nom": _texte(a.get("nom") or a.get("name") or ""),
                "valeur": _texte(a.get("valeur") if "valeur" in a else a.get("value", "")),
            })
        objets.append({"nom": nom, "classe": classe, "attributs": attributs})

    liens = []
    for l in _liste(brut.get("liens")):
        if not isinstance(l, dict):
            continue
        liens.append({
            "nom": _texte(l.get("nom") or ""),
            "source": _texte(l.get("source") or l.get("de") or ""),
            "cible": _texte(l.get("cible") or l.get("vers") or ""),
        })
    return {"methode": "uml", "type_diagramme": "objets",
            "nom": _texte(brut.get("nom") or ""), "objets": objets, "liens": liens}


def _normaliser_communication(brut: dict) -> dict:
    roles = []
    for r in _liste(brut.get("roles") or brut.get("participants")):
        if isinstance(r, str):
            r = {"nom": r}
        if not isinstance(r, dict):
            continue
        type_ = _sans_accents(_texte(r.get("type") or "objet")).lower().strip()
        type_ = "acteur" if type_ in {"acteur", "actor"} else "objet"
        roles.append({
            "nom": _texte(r.get("nom") or r.get("role") or ""),
            "classe": _texte(r.get("classe") or r.get("classeur") or ""),
            "type": type_,
        })

    connecteurs = []
    for c in _liste(brut.get("connecteurs") or brut.get("liens")):
        if not isinstance(c, dict):
            continue
        connecteurs.append({
            "source": _texte(c.get("source") or c.get("de") or c.get("role1") or ""),
            "cible": _texte(c.get("cible") or c.get("vers") or c.get("role2") or ""),
        })

    messages = []
    for m in _liste(brut.get("messages")):
        if not isinstance(m, dict):
            continue
        type_ = _sans_accents(_texte(m.get("type") or "synchrone")).lower().strip()
        type_ = {"sync": "synchrone", "synchronous": "synchrone",
                 "async": "asynchrone", "asynchronous": "asynchrone",
                 "signal": "asynchrone"}.get(type_, type_)
        messages.append({
            "numero": _texte(m.get("numero") or m.get("num") or ""),
            "de": _texte(m.get("de") or m.get("source") or ""),
            "vers": _texte(m.get("vers") or m.get("cible") or ""),
            "nom": _texte(m.get("nom") or m.get("libelle") or m.get("message") or ""),
            "type": type_,
            "condition": _texte(m.get("condition") or m.get("expression") or ""),
        })
    return {"methode": "uml", "type_diagramme": "communication",
            "nom": _texte(brut.get("nom") or ""), "roles": roles,
            "connecteurs": connecteurs, "messages": messages}


def _normaliser_composants(brut: dict) -> dict:
    composants = []
    for c in _liste(brut.get("composants")):
        if isinstance(c, str):
            c = {"nom": c}
        if not isinstance(c, dict):
            continue
        composants.append({
            "nom": _texte(c.get("nom") or ""),
            "fournit": [_texte(x) for x in _liste(c.get("fournit") or c.get("fournies"))],
            "requiert": [_texte(x) for x in _liste(c.get("requiert") or c.get("requises"))],
            "description": _texte(c.get("description") or ""),
        })
    dependances = []
    for d in _liste(brut.get("dependances")):
        if not isinstance(d, dict):
            continue
        dependances.append({
            "source": _texte(d.get("source") or d.get("de") or ""),
            "cible": _texte(d.get("cible") or d.get("vers") or ""),
            "interface": _texte(d.get("interface") or d.get("via") or ""),
        })
    return {"methode": "uml", "type_diagramme": "composants",
            "nom": _texte(brut.get("nom") or ""), "composants": composants,
            "dependances": dependances}


def _normaliser_deploiement(brut: dict) -> dict:
    noeuds = []
    for n in _liste(brut.get("noeuds")):
        if isinstance(n, str):
            n = {"nom": n}
        if not isinstance(n, dict):
            continue
        artefacts = []
        for a in _liste(n.get("artefacts")):
            if isinstance(a, str):
                a = {"nom": a}
            if not isinstance(a, dict):
                continue
            type_ = _sans_accents(_texte(a.get("type") or "")).lower().strip()
            artefacts.append({"nom": _texte(a.get("nom") or a.get("name") or ""),
                              "type": type_})
        noeuds.append({
            "nom": _texte(n.get("nom") or ""),
            "type": _texte(n.get("type") or n.get("stereotype") or ""),
            "artefacts": artefacts,
        })
    communications = []
    for c in _liste(brut.get("communications") or brut.get("liens")):
        if not isinstance(c, dict):
            continue
        communications.append({
            "source": _texte(c.get("source") or c.get("de") or ""),
            "cible": _texte(c.get("cible") or c.get("vers") or ""),
            "protocole": _texte(c.get("protocole") or c.get("protocol") or ""),
        })
    return {"methode": "uml", "type_diagramme": "deploiement",
            "nom": _texte(brut.get("nom") or ""), "noeuds": noeuds,
            "communications": communications}


def _ajouter_hypotheses(resultat: dict, brut: dict) -> dict:
    """Conserve les hypothèses que l'IA a jointes au modèle (facultatif)."""
    hypotheses = []
    for valeur in _liste(brut.get("hypotheses")):
        texte = _texte(valeur)
        if texte and texte not in hypotheses:
            hypotheses.append(texte)
    if hypotheses:
        resultat["hypotheses"] = hypotheses[:10]
    return resultat


def normaliser_modele(modele) -> dict:
    """Remet un modèle au format exact de la section 7.

    On ne juge pas le fond (les règles le font) : on complète seulement les
    clés manquantes pour que le reste du code puisse lire le modèle sans planter.
    """
    if not isinstance(modele, dict):
        raise ModeleInvalide("Un modèle doit être un objet JSON (dictionnaire).")
    methode = _texte(modele.get("methode")).lower()
    if methode == "uml":
        type_ = _normaliser_type_uml(modele.get("type_diagramme"))
        if type_ == "classes":
            resultat = _normaliser_modele_uml(modele)
            resultat["type_diagramme"] = "classes"
        elif type_ == "cas_utilisation":
            resultat = _normaliser_cas_utilisation(modele)
        elif type_ == "sequence":
            resultat = _normaliser_sequence(modele)
        elif type_ == "etats":
            resultat = _normaliser_etats(modele)
        elif type_ == "activite":
            resultat = _normaliser_activite(modele)
        elif type_ == "objets":
            resultat = _normaliser_objets(modele)
        elif type_ == "communication":
            resultat = _normaliser_communication(modele)
        elif type_ == "composants":
            resultat = _normaliser_composants(modele)
        elif type_ == "deploiement":
            resultat = _normaliser_deploiement(modele)
        else:
            raise ModeleInvalide(f"Type de diagramme UML inconnu : {type_!r}.")
        return _ajouter_hypotheses(resultat, modele)
    if methode == "merise":
        return _ajouter_hypotheses(_normaliser_modele_merise(modele), modele)
    raise ModeleInvalide(
        "La clé « methode » doit valoir « uml » ou « merise » "
        f"(reçu : {methode or 'vide'})."
    )


# ---------------------------------------------------------------------------
# 1. extraire_modele
# ---------------------------------------------------------------------------

def _lire_json(texte: str):
    """Lit un objet JSON même entouré de ```json ... ``` ou de texte."""
    if not texte:
        return None
    texte = texte.strip()
    if texte.startswith("```"):
        texte = re.sub(r"^```(?:json|JSON)?\s*", "", texte)
        texte = re.sub(r"\s*```$", "", texte)
    try:
        return json.loads(texte)
    except json.JSONDecodeError:
        pass
    # Cherche le premier objet { … } valide.
    debut = texte.find("{")
    if debut == -1:
        return None
    try:
        objet, _ = json.JSONDecoder().raw_decode(texte, debut)
        return objet
    except json.JSONDecodeError:
        # Dernier recours : du premier { au dernier }
        fin = texte.rfind("}")
        if fin > debut:
            try:
                return json.loads(texte[debut:fin + 1])
            except json.JSONDecodeError:
                return None
    return None


def extraire_modele(texte: str, methode: str,
                    modele_courant: dict | None = None,
                    type_diagramme: str = "classes") -> dict:
    """Transforme la description de l'étudiant en modèle pivot (JSON de la section 7).

    - Si l'étudiant colle déjà un modèle JSON, on le lit sans appeler le modèle.
    - Sinon, on demande au modèle d'IA avec la consigne d'extraction, on relit
      le JSON ; s'il est invalide on redemande UNE FOIS (deux essais au total).
    - Si modele_courant est fourni, on demande d'appliquer uniquement la
      correction demandée à ce modèle et de rendre le modèle complet.

    Lève ErreurExtraction si les deux essais échouent.
    """
    methode = _texte(methode).lower()
    if methode not in {"uml", "merise"}:
        raise ValueError("La méthode doit être « uml » ou « merise ».")
    type_uml = _normaliser_type_uml(type_diagramme) if methode == "uml" else "classes"

    # Cas pratique : un JSON de modèle est collé directement.
    if not modele_courant:
        colle = _lire_json(texte)
        if isinstance(colle, dict) and any(
                cle in colle for cle in ("classes", "entites", "type_diagramme",
                                         "acteurs", "participants", "noeuds", "etats")):
            try:
                colle["methode"] = methode
                if methode == "uml" and not _texte(colle.get("type_diagramme")):
                    colle["type_diagramme"] = type_uml
                return normaliser_modele(colle)
            except (ModeleInvalide, TypeError, KeyError):
                pass

    systeme = prompt_extraction(methode, type_uml)
    if modele_courant is not None:
        systeme = systeme + "\n\n" + CONSIGNE_CORRECTION

    if modele_courant is not None:
        contenu = (
            "MODÈLE COURANT :\n"
            + json.dumps(modele_courant, ensure_ascii=False, indent=1)
            + "\n\nDEMANDE DE L'ÉTUDIANT :\n" + _texte(texte)
        )
    else:
        contenu = _texte(texte)

    messages = [
        {"role": "system", "content": systeme},
        {"role": "user", "content": contenu},
    ]

    derniere_erreur = "réponse inutilisable"
    for essai in range(2):
        try:
            reponse, _modele = llm.appeler_llm(messages, json_mode=True)
        except llm.ErreurConfiguration as erreur:
            # Configuration invalide (FOURNISSEUR inconnu) : inutile de réessayer.
            raise ErreurExtraction(str(erreur)) from erreur
        except llm.ErreurLLM as erreur:
            # Le fournisseur peut refuser une sortie JSON une seule fois
            # (BadRequestError « Failed to validate JSON », coup de réseau) :
            # on refait la demande avant d'abandonner.
            derniere_erreur = str(erreur)
            continue

        donnees = _lire_json(reponse)
        if not isinstance(donnees, dict):
            derniere_erreur = "la réponse ne contenait pas un objet JSON lisible"
            messages.append({"role": "assistant", "content": reponse or ""})
            messages.append({
                "role": "user",
                "content": ("Ta réponse ne contenait pas un objet JSON lisible. "
                            "Réponds uniquement par l'objet JSON, sans texte autour, "
                            "sans balises. Essaie encore."),
            })
            continue

        donnees["methode"] = methode
        if methode == "uml" and not _texte(donnees.get("type_diagramme")):
            donnees["type_diagramme"] = type_uml
        try:
            return normaliser_modele(donnees)
        except (ModeleInvalide, TypeError, KeyError) as erreur:
            derniere_erreur = str(erreur)
            messages.append({"role": "assistant", "content": reponse})
            messages.append({
                "role": "user",
                "content": (f"Ce JSON n'est pas valide : {erreur}. "
                            "Corrige sa forme et renvoie uniquement l'objet JSON complet."),
            })

    raise ErreurExtraction(
        f"Je n'ai pas réussi à extraire un modèle {methode} après deux essais "
        f"({derniere_erreur}). Reformule ta description en précisant les classes ou "
        "entités, leurs attributs et leurs associations, puis réessaie."
    )


# ---------------------------------------------------------------------------
# 1 bis. comparaison du modèle avec les règles de gestion de l'énoncé
# ---------------------------------------------------------------------------

def _citation_normalisee(texte: str) -> str:
    t = _texte(texte).replace("’", "'").replace("‘", "'")
    t = t.replace("«", "").replace("»", "").replace("“", '"').replace("”", '"')
    t = _sans_accents(t).lower()
    return re.sub(r"\s+", " ", t).strip(" .!?;:")


def _phrase_est_dans_enonce(phrase: str, enonce: str) -> bool:
    p = _citation_normalisee(phrase)
    return bool(p) and p in _citation_normalisee(enonce)


def _max_attendu(valeur) -> str | None:
    t = _texte(valeur).upper().replace(" ", "")
    if not t:
        return None
    if t in {"1", "UN", "UNE", "0..1", "1..1"} or t.endswith("1"):
        return "1"
    if t in {"N", "PLUSIEURS", "PLUSIEUR", "*", "0..*", "1..*"} or t.endswith("N") or t.endswith("*"):
        return "N"
    return None


def _max_dans_modele(valeur) -> str | None:
    t = _texte(valeur).upper().replace(" ", "")
    if not t:
        return None
    if "*" in t or t.endswith("N") or t in {"N", "PLUSIEURS"}:
        return "N"
    if t in {"1", "0..1", "1..1", "0,1", "1,1"}:
        return "1"
    return None


def extraire_regles_gestion(texte: str) -> list[dict]:
    """Demande au LLM les règles de gestion et refuse toute citation inventée.

    Chaque règle rendue contient : phrase, sujet, objet, max. Une règle dont
    la phrase ne figure pas mot pour mot dans l'énoncé est écartée.
    """
    texte = _texte(texte)
    if not texte or _lire_json(texte) is not None:
        return []
    messages = [
        {"role": "system", "content": PROMPT_SYSTEME + "\n\n" + CONSIGNE_REGLES_GESTION},
        {"role": "user", "content": texte},
    ]
    donnees = None
    for essai in range(2):
        try:
            reponse, _modele = llm.appeler_llm(messages, json_mode=True)
        except Exception:
            return []
        donnees = _lire_json(reponse)
        if isinstance(donnees, dict) and isinstance(donnees.get("regles"), list):
            break
        messages += [
            {"role": "assistant", "content": reponse or ""},
            {"role": "user", "content": "Réponds uniquement par un objet JSON avec la clé regles."},
        ]
        donnees = None
    if not isinstance(donnees, dict) or not isinstance(donnees.get("regles"), list):
        return []

    regles = []
    for brute in donnees["regles"]:
        if not isinstance(brute, dict):
            continue
        phrase = _texte(brute.get("phrase"))
        sujet = _texte(brute.get("sujet"))
        objet = _texte(brute.get("objet"))
        maxi = _max_attendu(brute.get("max"))
        if not (phrase and sujet and objet and maxi):
            continue
        if not _phrase_est_dans_enonce(phrase, texte):
            continue  # citation refusée : elle ne figure pas mot pour mot
        regles.append({"phrase": phrase, "sujet": sujet, "objet": objet, "max": maxi})
    return regles


def comparer_modele_enonce(modele: dict, regles: list[dict]) -> list[dict]:
    """Compare en Python le maximum annoncé et la cardinalité écrite.

    Ne dépend pas du LLM : les règles ont déjà été extraites et citées.
    Retourne des constats S1 prêts pour le rapport et le mentor.
    """
    if not isinstance(modele, dict) or not regles:
        return []
    methode = _texte(modele.get("methode")).lower()
    if methode == "merise":
        entites = [_texte(e.get("nom")) for e in modele.get("entites", []) if isinstance(e, dict)]
        associations = modele.get("associations", [])
        attr_entite, attr_max, attr_lien = "entite", "cardinalite", "pattes"
        def cote_compare(pattes, sujet): return next(
            (p for p in pattes if _cle_meme(p.get(attr_entite), sujet)), None)
    elif (methode == "uml" and modele.get("type_diagramme", "classes") == "classes"):
        entites = [_texte(e.get("nom")) for e in modele.get("classes", []) if isinstance(e, dict)]
        associations = modele.get("associations", [])
        attr_entite, attr_max, attr_lien = "classe", "multiplicite", "extremites"
        def cote_compare(extremites, objet): return next(
            (p for p in extremites if _cle_meme(p.get(attr_entite), objet)), None)
    else:
        return []

    constats = []
    for regle in regles:
        sujet, objet = _texte(regle.get("sujet")), _texte(regle.get("objet"))
        attendu = _max_attendu(regle.get("max"))
        if not (sujet and objet and attendu):
            continue
        if not any(_cle_meme(n, sujet) for n in entites) or not any(_cle_meme(n, objet) for n in entites):
            continue
        rencontres = []
        for association in associations:
            if not isinstance(association, dict):
                continue
            extremites = association.get(attr_lien) or []
            cote_valide = (cote_compare(extremites, sujet) if methode == "merise"
                           else cote_compare(extremites, objet))
            noms = [_texte(x.get(attr_entite)) for x in extremites if isinstance(x, dict)]
            if cote_valide is None or not any(_cle_meme(n, sujet) for n in noms) or not any(_cle_meme(n, objet) for n in noms):
                continue
            actual = _max_dans_modele(cote_valide.get(attr_max))
            if actual is None:
                continue
            ph = _texte(association.get("nom")) or "association sans nom"
            rencontres.append((ph, cote_valide.get(attr_max), actual))
            if actual == attendu:
                rencontres = []
                break
        if not rencontres:
            continue
        nom_assoc, affiche, actual = rencontres[0]
        if methode == "merise":
            question = (f"Ton énoncé dit « {regle['phrase']} », mais ton MCD écrit "
                        f"{sujet} ({affiche}). Lequel des deux est juste ?")
        else:
            question = (f"Ton énoncé dit « {regle['phrase']} », mais ton diagramme écrit "
                        f"{objet} ({affiche}). Lequel des deux est juste ?")
        constats.append({
            "code": "S1", "gravite": "erreur", "elements": [sujet, objet],
            "message_technique": question, "question": question,
            "phrase": regle["phrase"], "sujet": sujet, "objet": objet,
            "max_attendu": attendu, "max_modele": actual, "association": nom_assoc,
        })
    return constats


# ---------------------------------------------------------------------------
# 2. verifier_modele
# ---------------------------------------------------------------------------

def verifier_modele(modele: dict) -> list[dict]:
    """Lit la clé methode et applique le jeu de règles U ou M.

    Rend une liste de constats : {code, gravite, elements, message_technique}.
    Les erreurs sont classées avant les avertissements.
    """
    if not isinstance(modele, dict):
        raise ValueError("Le modèle doit être un dictionnaire JSON.")
    methode = _texte(modele.get("methode")).lower()
    if methode not in {"uml", "merise"}:
        raise ValueError("La clé « methode » doit valoir « uml » ou « merise ».")
    propre = normaliser_modele(modele)
    return rules.verifier(propre)


# ---------------------------------------------------------------------------
# 3. donner_indice
# ---------------------------------------------------------------------------

def donner_indice(code_erreur: str, niveau: int) -> str:
    """Lit hints.json et renvoie le texte du niveau demandé (1 à 4)."""
    try:
        niveau = int(niveau)
    except (TypeError, ValueError):
        raise ValueError("Le niveau d'indice doit être un entier de 1 à 4.")
    if niveau not in (1, 2, 3, 4):
        raise ValueError("Le niveau d'indice doit être un entier de 1 à 4.")
    entree = rules.HINTS.get(_texte(code_erreur).upper())
    if not entree:
        return f"Aucun indice n'existe pour le code « {code_erreur} » dans hints.json."
    return entree[f"niveau_{niveau}"]


# ---------------------------------------------------------------------------
# 4. chercher_dans_documents - fonction du kit, gardée telle quelle
# ---------------------------------------------------------------------------

def chercher_dans_documents(mots):
    """Cherche des mots dans les fichiers .txt et .md du dossier documents/ (vos cours, règlements, FAQ...)."""
    mots_cles = [m.lower() for m in mots.split() if len(m) > 2]
    trouves = []
    for f in DOSSIER_DOCUMENTS.glob("*.*"):
        if f.suffix not in (".txt", ".md"):
            continue
        for paragraphe in f.read_text(encoding="utf-8").split("\n\n"):
            score = sum(paragraphe.lower().count(m) for m in mots_cles)
            if score:
                trouves.append((score, f.name, paragraphe.strip()))
    trouves.sort(reverse=True)
    return "\n---\n".join(f"[{nom}] {texte}" for _, nom, texte in trouves[:3]) or "Rien trouvé dans les documents."


# ---------------------------------------------------------------------------
# 5. dessiner_diagramme
# ---------------------------------------------------------------------------

def _id_mermaid(nom: str, prefixe: str, utilises: set) -> str:
    """Un identifiant Mermaid sûr et unique (sans accents, espaces ni ponctuation)."""
    base = _sans_accents(_texte(nom) or prefixe)
    base = re.sub(r"[^A-Za-z0-9_]", "_", base).strip("_") or prefixe
    if not (base[0].isalpha() or base[0] == "_"):
        base = f"{prefixe}_{base}"
    candidat = base
    numero = 2
    while candidat in utilises:
        candidat = f"{base}_{numero}"
        numero += 1
    utilises.add(candidat)
    return candidat


def _texte_mermaid(valeur) -> str:
    """Un texte sûr pour un libellé Mermaid (guillemets et retours ligne)."""
    return _texte(valeur).replace('"', "'").replace("\n", " ")


def _diagramme_uml(modele: dict) -> str:
    classes = modele.get("classes", [])
    associations = modele.get("associations", [])
    utilises: set[str] = set()
    ids = {}
    for i, classe in enumerate(classes):
        ids[i] = _id_mermaid(classe.get("nom"), f"Classe{i + 1}", utilises)

    # Sens horizontal : l'écran est plus large que haut, le diagramme
    # reste ainsi lisible au lieu d'être réduit pour tenir sur 604 px.
    lignes = ["classDiagram", "    direction LR"]

    # 1. Les classes et leurs attributs
    for i, classe in enumerate(classes):
        lignes.append(f"    class {ids[i]} {{")
        if classe.get("abstraite"):
            lignes.append("        <<abstract>>")
        for attribut in classe.get("attributs", []):
            nom = _texte_mermaid(attribut.get("nom"))
            type_ = _texte_mermaid(attribut.get("type")) or "String"
            if nom:
                lignes.append(f"        +{type_} {nom}")
        lignes.append("    }")

    # 2. L'héritage : parent <|-- enfant
    for i, classe in enumerate(classes):
        parent = _texte(classe.get("parent"))
        if not parent:
            continue
        for j, autre in enumerate(classes):
            if _cle_meme(autre.get("nom"), parent):
                lignes.append(f"    {ids[j]} <|-- {ids[i]}")
                break

    # 3. Les associations
    for i, association in enumerate(associations):
        extremites = association.get("extremites", [])
        nom = _texte_mermaid(association.get("nom"))
        type_ = _texte(association.get("type")).lower()
        if len(extremites) == 2:
            gauche = _indice_classe(classes, extremites[0].get("classe"))
            droite = _indice_classe(classes, extremites[1].get("classe"))
            if gauche is None or droite is None:
                continue  # règle U3 : la classe n'existe pas
            mg = _texte_mermaid(extremites[0].get("multiplicite"))
            md = _texte_mermaid(extremites[1].get("multiplicite"))
            fleche = {"composition": "*--", "agregation": "o--"}.get(type_, "--")
            morceau = f"    {ids[gauche]}"
            if mg:
                morceau += f' "{mg}"'
            morceau += f" {fleche}"
            if md:
                morceau += f' "{md}"'
            morceau += f" {ids[droite]}"
            if nom:
                morceau += f" : {nom}"
            lignes.append(morceau)
        elif len(extremites) > 2:
            # Association n-aire (rare) : un nœud central relié à chaque classe.
            assoc_id = _id_mermaid(f"Association{i + 1}", "Association", utilises)
            lignes.append(f'    class {assoc_id}["{nom or "association"}"]')
            for extremite in extremites:
                indice = _indice_classe(classes, extremite.get("classe"))
                if indice is not None:
                    lignes.append(f"    {ids[indice]} -- {assoc_id}")
            lignes.append(f"    {assoc_id} : <<association>>")

        # La classe d'association est dessinée comme une classe reliée en pointillés
        # à la première extrémité (cahier, correspondance Mermaid).
        classe_association = association.get("classe_association")
        if isinstance(classe_association, dict) and _texte(classe_association.get("nom")):
            assoc_classe_id = _id_mermaid(classe_association.get("nom"),
                                          f"ClasseAssociation{i + 1}", utilises)
            lignes.append(f"    class {assoc_classe_id} {{")
            for attribut in classe_association.get("attributs", []):
                nom_a = _texte_mermaid(attribut.get("nom"))
                type_a = _texte_mermaid(attribut.get("type")) or "String"
                if nom_a:
                    lignes.append(f"        +{type_a} {nom_a}")
            lignes.append("    }")
            if extremites:
                indice = _indice_classe(classes, extremites[0].get("classe"))
                if indice is not None:
                    lignes.append(f"    {assoc_classe_id} .. {ids[indice]}")

    return "\n".join(lignes)


def _cle_meme(a, b) -> bool:
    return _sans_accents(_texte(a)).lower().replace(" ", "") == \
        _sans_accents(_texte(b)).lower().replace(" ", "")


def _indice_classe(classes, nom):
    for i, classe in enumerate(classes):
        if _cle_meme(classe.get("nom"), nom):
            return i
    return None


def _diagramme_merise(modele: dict) -> str:
    entites = modele.get("entites", [])
    associations = modele.get("associations", [])
    utilises: set[str] = set()
    ids_entites = {}
    for i, entite in enumerate(entites):
        ids_entites[i] = _id_mermaid(entite.get("nom"), f"Entite{i + 1}", utilises)

    lignes = ["flowchart LR"]

    # Entités : rectangle avec identifiant souligné en premier.
    for i, entite in enumerate(entites):
        identifiants = [a for a in entite.get("attributs", []) if a.get("identifiant")]
        autres = [a for a in entite.get("attributs", []) if not a.get("identifiant")]
        morceaux = [f"<b>{_texte(entite.get('nom')) or 'Entite'}</b>"]
        for attribut in identifiants:
            morceaux.append(f"<u>{_texte(attribut.get('nom'))}</u>")
        for attribut in autres:
            morceaux.append(_texte(attribut.get("nom")) or "?")
        label = "<br/>".join(morceaux).replace('"', "'")
        lignes.append(f'    {ids_entites[i]}["{label}"]')

    # Associations : forme arrondie avec leurs attributs.
    ids_associations = {}
    for i, association in enumerate(associations):
        ids_associations[i] = _id_mermaid(association.get("nom"), f"Association{i + 1}",
                                           utilises)
        morceaux = [f"<b>{_texte(association.get('nom')) or 'Association'}</b>"]
        for attribut in association.get("attributs", []):
            morceaux.append(_texte(attribut.get("nom")) or "?")
        label = "<br/>".join(morceaux).replace('"', "'")
        lignes.append(f'    {ids_associations[i]}(["{label}"])')

    # Une patte = un trait entre l'entité et l'association, libellé cardinalité.
    for i, association in enumerate(associations):
        for patte in association.get("pattes", []):
            indice = _indice_entite(entites, patte.get("entite"))
            if indice is None:
                continue  # règle M3 : entité inconnue
            cardinalite = _texte_mermaid(patte.get("cardinalite")) or "?"
            lignes.append(
                f'    {ids_entites[indice]} ---|"{cardinalite}"| {ids_associations[i]}'
            )

    return "\n".join(lignes)


def _indice_entite(entites, nom):
    for i, entite in enumerate(entites):
        if _cle_meme(entite.get("nom"), nom):
            return i
    return None




# ---------------------------------------------------------------------------
# 5 bis. Autres diagrammes UML - rendus Mermaid
# ---------------------------------------------------------------------------

def _diagramme_cas_utilisation(modele: dict) -> str:
    """Diagramme de cas d'utilisation natif Mermaid (acteurs en stick figures)."""
    lignes = ["usecase", "    direction LR"]
    acteurs = modele.get("acteurs", [])
    cas = modele.get("cas_utilisation", [])
    ids_acteurs = {}
    ids_cas = {}

    for i, acteur in enumerate(acteurs):
        nom = _texte(acteur.get("nom")) or f"Acteur {i + 1}"
        ids_acteurs.setdefault(_cle_meme_key(nom), f"A{i}")
        lignes.append(f'    actor A{i}("{_texte_mermaid(nom)}")')

    systeme = _texte(modele.get("systeme"))
    if systeme:
        lignes.append(f'    systemBoundary SYS["{_texte_mermaid(systeme)}"]')
    for i, u in enumerate(cas):
        nom = _texte(u.get("nom")) or f"Cas {i + 1}"
        ids_cas.setdefault(_cle_meme_key(nom), f"U{i}")
        lignes.append(f'    {"    " if systeme else ""}U{i}("{_texte_mermaid(nom)}")')
    if systeme:
        lignes.append("    end")

    for association in modele.get("associations", []):
        a = ids_acteurs.get(_cle_meme_key(association.get("acteur")))
        u = ids_cas.get(_cle_meme_key(association.get("cas")))
        if a and u:
            stereotype = _texte(association.get("stereotype"))
            if stereotype:
                lignes.append(f'    {a} -- "«{_texte_mermaid(stereotype)}»" -- {u}')
            else:
                lignes.append(f"    {a} -- {u}")

    for relation in modele.get("relations", []):
        type_ = _texte(relation.get("type")).lower()
        source = _cle_meme_key(relation.get("source"))
        cible = _cle_meme_key(relation.get("cible"))
        if type_ in {"inclusion", "extension"}:
            a, b = ids_cas.get(source), ids_cas.get(cible)
            if a and b:
                mot = "include" if type_ == "inclusion" else "extend"
                lignes.append(f"    {a} ..> : {mot} {b}")
        elif type_ == "generalisation":
            a = ids_acteurs.get(source) or ids_cas.get(source)
            b = ids_acteurs.get(cible) or ids_cas.get(cible)
            if a and b:
                lignes.append(f"    {a} --|> {b}")
    return "\n".join(lignes)


def _diagramme_sequence(modele: dict) -> str:
    lignes = ["sequenceDiagram"]
    ids = {}
    for i, participant in enumerate(modele.get("participants", [])):
        nom = _texte(participant.get("nom")) or f"Participant {i + 1}"
        pid = f"P{i}"
        ids.setdefault(_cle_meme_key(nom), pid)
        mot = "actor" if _texte(participant.get("type")).lower() == "acteur" else "participant"
        lignes.append(f"    {mot} {pid} as {_texte_mermaid(nom)}")

    messages = list(modele.get("messages", []))
    try:
        messages.sort(key=lambda m: int(m.get("numero")))
    except (TypeError, ValueError):
        pass

    # Seuls les fragments valides sont rendus : les autres sont signalés par SQ6.
    fragments = []
    for fragment in modele.get("fragments", []):
        type_ = _texte(fragment.get("type")).lower()
        debut, fin = fragment.get("debut"), fragment.get("fin")
        if (type_ in {"alt", "opt", "loop"} and isinstance(debut, int)
                and isinstance(fin, int) and 1 <= debut <= fin <= len(messages)):
            fragments.append(fragment)
    ouvrir, fermer = {}, {}
    for fragment in fragments:
        ouvrir.setdefault(fragment["debut"], []).append(fragment)
        fermer.setdefault(fragment["fin"], []).append(fragment)
    numero_reel = {}
    for i, message in enumerate(messages, start=1):
        numero_reel.setdefault(str(message.get("numero")), i)

    for indice, message in enumerate(messages, start=1):
        num = message.get("numero", indice)
        for fragment in ouvrir.get(num, []):
            condition = _texte_mermaid(fragment.get("condition"))
            tete = fragment.get("type", "").strip()
            lignes.append(f"    {tete} {condition}".rstrip())
        de, vers = ids.get(_cle_meme_key(message.get("de"))), ids.get(_cle_meme_key(message.get("vers")))
        if de and vers:
            fleche = {"synchrone": "->>", "asynchrone": "-)", "retour": "-->>"}.get(
                _texte(message.get("type")).lower(), "->>")
            libelle = _texte_mermaid(message.get("nom")) or "?"
            lignes.append(f"    {de} {fleche} {vers}: {num}. {libelle}")
        for fragment in fermer.get(num, []):
            lignes.append("    end")
    return "\n".join(lignes)


def _diagramme_etats(modele: dict) -> str:
    lignes = ["stateDiagram-v2"]
    ids = {}
    for i, etat in enumerate(modele.get("etats", [])):
        nom = _texte(etat.get("nom")) or f"État {i + 1}"
        ids.setdefault(_cle_meme_key(nom), f"E{i}")
        lignes.append(f'    state "{_texte_mermaid(nom)}" as E{i}')
    initial = ids.get(_cle_meme_key(modele.get("initial")))
    if initial:
        lignes.append(f"    [*] --> {initial}")
    for transition in modele.get("transitions", []):
        source = ids.get(_cle_meme_key(transition.get("de")))
        cible = ids.get(_cle_meme_key(transition.get("vers")))
        if not (source and cible):
            continue
        morceaux = []
        if _texte(transition.get("evenement")):
            morceaux.append(_texte_mermaid(transition.get("evenement")))
        if _texte(transition.get("garde")):
            morceaux.append(f"[{_texte_mermaid(transition.get('garde'))}]")
        if _texte(transition.get("action")):
            morceaux.append(f"/ {_texte_mermaid(transition.get('action'))}")
        libelle = " ".join(morceaux)
        lignes.append(f"    {source} --> {cible}" + (f" : {libelle}" if libelle else ""))
    for final in modele.get("finaux", []):
        identifiant = ids.get(_cle_meme_key(final))
        if identifiant:
            lignes.append(f"    {identifiant} --> [*]")
    return "\n".join(lignes)


def _diagramme_activite(modele: dict) -> str:
    lignes = ["flowchart TD"]
    ids = {}
    for i, noeud in enumerate(modele.get("noeuds", [])):
        nom = _texte(noeud.get("nom")) or f"Nœud {i + 1}"
        ids.setdefault(_cle_meme_key(nom), f"N{i}")
        type_ = _texte(noeud.get("type")).lower()
        if type_ == "debut":
            lignes.append(f'    N{i}(("{_texte_mermaid(nom)}"))')
        elif type_ == "fin":
            lignes.append(f'    N{i}(("{_texte_mermaid(nom)}"))')
        elif type_ == "decision":
            lignes.append(f'    N{i}{{"{_texte_mermaid(nom)}"}}')
        elif type_ == "barre":
            lignes.append(f'    N{i}["barre"]')
        else:
            lignes.append(f'    N{i}["{_texte_mermaid(nom)}"]')
    for transition in modele.get("transitions", []):
        source = ids.get(_cle_meme_key(transition.get("de")))
        cible = ids.get(_cle_meme_key(transition.get("vers")))
        if not (source and cible):
            continue
        condition = _texte_mermaid(transition.get("condition"))
        if condition:
            lignes.append(f'    {source} -->|"{condition}"| {cible}')
        else:
            lignes.append(f"    {source} --> {cible}")
    return "\n".join(lignes)




def _diagramme_objets(modele: dict) -> str:
    lignes = ["flowchart LR"]
    ids = {}
    for i, objet in enumerate(modele.get("objets", [])):
        nom = _texte(objet.get("nom")) or f"objet{i + 1}"
        classe = _texte(objet.get("classe"))
        ids.setdefault(_cle_meme_key(nom), f"O{i}")
        morceaux = [f"<u>{_texte_mermaid(nom)}</u> : {_texte_mermaid(classe or '?')}"]
        for attribut in objet.get("attributs", []):
            an = _texte_mermaid(attribut.get("nom")) or "?"
            av = _texte_mermaid(attribut.get("valeur"))
            morceaux.append(f"{an} = {av}" if av else an)
        label = "<br/>".join(morceaux)
        lignes.append(f'    O{i}["{label}"]')
    for lien in modele.get("liens", []):
        source = ids.get(_cle_meme_key(lien.get("source")))
        cible = ids.get(_cle_meme_key(lien.get("cible")))
        if not (source and cible):
            continue
        nom = _texte(lien.get("nom"))
        if nom:
            lignes.append(f'    {source} ---|"{_texte_mermaid(nom)}"| {cible}')
        else:
            lignes.append(f"    {source} --- {cible}")
    return "\n".join(lignes)


def _diagramme_communication(modele: dict) -> str:
    lignes = ["flowchart LR"]
    ids = {}
    for i, role in enumerate(modele.get("roles", [])):
        nom = _texte(role.get("nom")) or f"role{i + 1}"
        ids.setdefault(_cle_meme_key(nom), f"R{i}")
        classe = _texte(role.get("classe"))
        label = f"<b>{_texte_mermaid(nom)}</b>"
        if classe:
            label += f"<br/>: {_texte_mermaid(classe)}"
        lignes.append(f'    R{i}(["{label}"])')

    connecteurs = []
    for connecteur in modele.get("connecteurs", []):
        a = ids.get(_cle_meme_key(connecteur.get("source")))
        b = ids.get(_cle_meme_key(connecteur.get("cible")))
        if a and b:
            connecteurs.append((a, b))

    # Un message s'affiche sur le connecteur de sa paire de rôles.
    par_paire = {}
    for message in modele.get("messages", []):
        a = ids.get(_cle_meme_key(message.get("de")))
        b = ids.get(_cle_meme_key(message.get("vers")))
        if not (a and b):
            continue
        par_paire.setdefault((a, b), []).append(message)

    for a, b in connecteurs:
        sens = [sens for sens in ((a, b), (b, a)) if par_paire.get(sens)]
        if not sens:
            lignes.append(f"    {a} --- {b}")
            continue
        for source, cible in sens:
            morceaux = []
            for message in par_paire[(source, cible)]:
                numero = _texte_mermaid(message.get("numero"))
                nom = _texte_mermaid(message.get("nom")) or "?"
                condition = _texte_mermaid(message.get("condition"))
                morceaux.append(f"{numero} [ {condition} ]: {nom}" if condition
                                  else f"{numero}: {nom}")
            lignes.append(f'    {source} -->|"{"<br/>".join(morceaux)}"| {cible}')

    # Message signalé par COM4 (connecteur absent) : on le montre quand même s'il a deux rôles.
    for (source, cible), messages in par_paire.items():
        if (source, cible) in connecteurs or (cible, source) in connecteurs:
            continue
        for message in messages:
            numero = _texte_mermaid(message.get("numero"))
            nom = _texte_mermaid(message.get("nom")) or "?"
            lignes.append(f'    {source} -->|"{numero}: {nom}"| {cible}')
    return "\n".join(lignes)


def _diagramme_composants(modele: dict) -> str:
    lignes = ["flowchart LR"]
    ids = {}
    for i, composant in enumerate(modele.get("composants", [])):
        nom = _texte(composant.get("nom")) or f"composant{i + 1}"
        ids.setdefault(_cle_meme_key(nom), f"C{i}")
        morceaux = ["«composant»", f"<b>{_texte_mermaid(nom)}</b>"]
        fournit = ", ".join(_texte_mermaid(x) for x in composant.get("fournit", []))
        requiert = ", ".join(_texte_mermaid(x) for x in composant.get("requiert", []))
        if fournit:
            morceaux.append(f"fournit : {fournit}")
        if requiert:
            morceaux.append(f"requiert : {requiert}")
        lignes.append(f'    C{i}[["{"<br/>".join(morceaux)}"]]')
    for dependance in modele.get("dependances", []):
        source = ids.get(_cle_meme_key(dependance.get("source")))
        cible = ids.get(_cle_meme_key(dependance.get("cible")))
        if not (source and cible):
            continue
        interface = _texte(dependance.get("interface"))
        libelle = f"via {_texte_mermaid(interface)}" if interface else "dépend de"
        lignes.append(f'    {source} -.->|"{libelle}"| {cible}')
    return "\n".join(lignes)


def _diagramme_deploiement(modele: dict) -> str:
    lignes = ["flowchart LR"]
    ids = {}
    for i, noeud in enumerate(modele.get("noeuds", [])):
        nom = _texte(noeud.get("nom")) or f"nœud{i + 1}"
        ids.setdefault(_cle_meme_key(nom), f"D{i}")
        morceaux = ["«nœud»", f"<b>{_texte_mermaid(nom)}</b>"]
        type_ = _texte(noeud.get("type"))
        if type_:
            morceaux.append(f"({_texte_mermaid(type_)})")
        for artefact in noeud.get("artefacts", []):
            an = _texte_mermaid(artefact.get("nom")) or "?"
            at = _texte_mermaid(artefact.get("type"))
            morceaux.append(f"▸ {an}" + (f" ({at})" if at else ""))
        lignes.append(f'    D{i}[["{"<br/>".join(morceaux)}"]]')
    for communication in modele.get("communications", []):
        source = ids.get(_cle_meme_key(communication.get("source")))
        cible = ids.get(_cle_meme_key(communication.get("cible")))
        if not (source and cible):
            continue
        protocole = _texte_mermaid(communication.get("protocole"))
        if protocole:
            lignes.append(f'    {source} -->|"{protocole}"| {cible}')
        else:
            lignes.append(f"    {source} --> {cible}")
    return "\n".join(lignes)

def dessiner_diagramme(modele: dict) -> str:
    """Renvoie le code Mermaid du diagramme (UML classes, autres UML, MCD Merise)."""
    propre = normaliser_modele(modele)
    if propre["methode"] == "uml":
        type_ = propre.get("type_diagramme", "classes")
        if type_ == "cas_utilisation":
            return _diagramme_cas_utilisation(propre)
        if type_ == "sequence":
            return _diagramme_sequence(propre)
        if type_ == "etats":
            return _diagramme_etats(propre)
        if type_ == "activite":
            return _diagramme_activite(propre)
        if type_ == "objets":
            return _diagramme_objets(propre)
        if type_ == "communication":
            return _diagramme_communication(propre)
        if type_ == "composants":
            return _diagramme_composants(propre)
        if type_ == "deploiement":
            return _diagramme_deploiement(propre)
        return _diagramme_uml(propre)
    return _diagramme_merise(propre)


def diagramme_textuel(modele: dict) -> str:
    """Plan B si Mermaid ne s'affiche pas : liste simple des éléments du modèle."""
    propre = normaliser_modele(modele)
    if propre["methode"] == "uml" and propre.get("type_diagramme", "classes") != "classes":
        return json.dumps(propre, ensure_ascii=False, indent=2)
    lignes = []
    if propre["methode"] == "uml":
        lignes.append("Classes :")
        for c in propre["classes"]:
            attrs = ", ".join(a["nom"] or "?" for a in c["attributs"])
            lignes.append(f"- {c['nom'] or '?'} : {attrs or '(aucun attribut)'}")
        lignes.append("Associations :")
        for a in propre["associations"]:
            bouts = " - ".join(
                f"{e['classe']} [{e['multiplicite'] or '?'}]" for e in a["extremites"]
            )
            lignes.append(f"- {a['nom'] or '(sans nom)'} : {bouts}")
    else:
        lignes.append("Entités :")
        for e in propre["entites"]:
            attrs = ", ".join(
                (("(id) " if a["identifiant"] else "") + (a["nom"] or "?"))
                for a in e["attributs"]
            )
            lignes.append(f"- {e['nom'] or '?'} : {attrs or '(aucun attribut)'}")
        lignes.append("Associations :")
        for a in propre["associations"]:
            bouts = " - ".join(
                f"{p['entite']} ({p['cardinalite'] or '?'})" for p in a["pattes"]
            )
            lignes.append(f"- {a['nom'] or '(sans nom)'} : {bouts}")
    return "\n".join(lignes)


# ---------------------------------------------------------------------------
# 6. proposer_tables - Module B (souhaitable, première version)
# ---------------------------------------------------------------------------

def _nom_table(nom: str) -> str:
    """Nom de table simple, sans accents ni espaces (ex. « LigneCommande »)."""
    n = _sans_accents(_texte(nom)).strip()
    n = re.sub(r"[^A-Za-z0-9_]", "_", n)
    return n or "Table"


def proposer_tables(modele: dict) -> dict:
    """Renvoie les tables relationnelles déduites du modèle validé (Module B).

    Format de retour (proposition non prévue par le cahier) :
        {"methode": "merise"|"uml",
         "tables": [{"nom", "cles": [...], "colonnes": [...],
                     "cles_etrangeres": [{"colonnes", "table", "colonnes_table"}],
                     "origine": "entite|classe|association|heritage"}],
         "remarques": [...]}

    C'est une aide de première version, à vérifier avec l'étudiant (vérification guidée).
    """
    propre = normaliser_modele(modele)
    if propre["methode"] == "uml" and propre.get("type_diagramme", "classes") != "classes":
        return {"methode": "uml", "tables": [],
                "remarques": ["Le Module B (tables & SQL) s'applique au diagramme de "
                              "classes UML ou au MCD Merise, pas à ce type de diagramme."],
                "sql": ""}
    if propre["methode"] == "merise":
        resultat = _tables_merise(propre)
    else:
        resultat = _tables_uml(propre)
    resultat["sql"] = generer_sql(resultat)
    return resultat


def _tables_merise(modele: dict) -> dict:
    tables = []
    entites = modele["entites"]
    noms_entites = [_texte(e.get("nom")) for e in entites]
    cle_entite = {}

    for entite in entites:
        nom_table = _nom_table(entite.get("nom"))
        cles = [a["nom"] for a in entite.get("attributs", []) if a.get("identifiant")]
        colonnes = [a["nom"] for a in entite.get("attributs", []) if not a.get("identifiant")]
        cle_entite[_cle_meme_key(entite.get("nom"))] = cles
        tables.append({"nom": nom_table, "cles": cles, "colonnes": colonnes,
                       "cles_etrangeres": [], "origine": "entite"})

    for association in modele["associations"]:
        pattes = association.get("pattes", [])
        nom_assoc = association.get("nom") or "Association"
        nom_table = _nom_table(nom_assoc)
        attributs_assoc = [a["nom"] for a in association.get("attributs", [])]
        noms = [p.get("entite") for p in pattes]
        est_plusieurs = all((p.get("cardinalite", "").upper().endswith("N"))
                            for p in pattes)

        if (len(pattes) == 2 and noms[0] and noms[1]
                and _cle_meme_key(noms[0]) == _cle_meme_key(noms[1])):
            # Association réflexive : table de jonction avec deux rôles distincts.
            source_table = next(
                (t for t in tables if t["nom"].lower() == _nom_table(noms[0]).lower()),
                None,
            )
            if source_table is not None:
                participants = [
                    {"table": source_table,
                     "role": p.get("role") or f"role{i + 1}"}
                    for i, p in enumerate(pattes)
                ]
                tables.append(_table_jonction(nom_table, participants, attributs_assoc))
        elif len(pattes) >= 2 and est_plusieurs:
            # Plusieurs-à-plusieurs : table de jonction avec clé composée.
            ck = []
            for p in pattes:
                cle = cle_entite.get(_cle_meme_key(p.get("entite"))) or []
                ck.extend(cle or ["id_" + _nom_table(p.get("entite")).lower()])
            tables.append({
                "nom": nom_table,
                "cles": _uniques(ck),
                "colonnes": attributs_assoc,
                "cles_etrangeres": [
                    {"colonnes": cle_entite.get(_cle_meme_key(p.get("entite"))) or
                     ["id_" + _nom_table(p.get("entite")).lower()],
                     "table": _nom_table(p.get("entite")),
                     "colonnes_table": cle_entite.get(_cle_meme_key(p.get("entite"))) or
                     ["id_" + _nom_table(p.get("entite")).lower()]}
                    for p in pattes
                ],
                "origine": "association",
            })
        elif len(pattes) == 2:
            # La clé de l'entité du côté max N migre vers la table du côté max 1.
            cotes_un = [i for i, p in enumerate(pattes)
                        if not (p.get("cardinalite", "").upper().endswith("N"))]
            cote_un = cotes_un[0] if cotes_un else 0
            cote_plusieurs = 1 - cote_un
            source = _nom_table(noms[cote_plusieurs]) if noms[cote_plusieurs] else "Source"
            destination = _nom_table(noms[cote_un]) if noms[cote_un] else "Destination"
            cle_source = cle_entite.get(_cle_meme_key(noms[cote_plusieurs])) or []
            marque = destino = None
            for t in tables:
                if t["nom"].lower() == destination.lower():
                    destino = t
                    break
            if destino is not None:
                for c in _uniques(cle_source + attributs_assoc):
                    if c not in destino["colonnes"] and c not in destino["cles"]:
                        destino["colonnes"].append(c)
                if cle_source:
                    destino["cles_etrangeres"].append({
                        "colonnes": cle_source, "table": source,
                        "colonnes_table": cle_source,
                    })
            # Les attributs de l'association restent dans la table pour la vérification.
        else:
            # Association ternaire ou réflexive : table de jonction.
            ck = []
            for p in pattes:
                ck.extend(cle_entite.get(_cle_meme_key(p.get("entite"))) or [])
            tables.append({
                "nom": nom_table, "cles": _uniques(ck),
                "colonnes": attributs_assoc,
                "cles_etrangeres": [],
                "origine": "association",
            })

    return {"methode": "merise", "tables": tables,
            "remarques": ["Vérifie chaque clé étrangère avec l'étudiant : une erreur de "
                          "cardinalité change le côté où migre la clé."]}


def _cle_meme_key(nom) -> str:
    return _sans_accents(_texte(nom)).lower().replace(" ", "")


def _uniques(valeurs):
    sortie = []
    for v in valeurs:
        if v and v not in sortie:
            sortie.append(v)
    return sortie


def _est_plusieurs_uml(multiplicite) -> bool:
    """Heuristique : une multiplicité autorise-t-elle « plusieurs » (max > 1) ?"""
    m = _texte(multiplicite).replace(" ", "")
    if not m:
        return False
    if "*" in m:
        return True
    if ".." in m:
        droite = m.split("..", 1)[1]
        if droite.isdigit():
            return int(droite) > 1
        return droite in {"n", "m"}
    if m.isdigit():
        return int(m) > 1
    return m in {"n", "n..m"}


def _colonnes_fk_uniques(table: dict, cles_source: list[str], role: str = "") -> list[str]:
    """Fabrique des noms de colonnes FK uniques dans la table destination."""
    deja = set(table.get("cles", [])) | set(table.get("colonnes", []))
    colonnes = []
    for pk in cles_source:
        nom = pk
        if nom in deja:
            suffixe = re.sub(r"[^A-Za-z0-9_]", "_", _sans_accents(_texte(role)).strip()) or "2"
            nom = f"{pk}_{suffixe}"
            numero = 2
            while nom in deja:
                nom = f"{pk}_{suffixe}{numero}"
                numero += 1
        deja.add(nom)
        colonnes.append(nom)
    return colonnes


def _ajouter_cle_etrangere(destination: dict, source: dict, role: str = "") -> list[str]:
    """Ajoute une clé étrangère (dans « colonnes ») vers la table source."""
    colonnes = _colonnes_fk_uniques(destination, source.get("cles", []), role)
    destination.setdefault("colonnes", []).extend(colonnes)
    destination.setdefault("cles_etrangeres", []).append({
        "colonnes": colonnes,
        "table": source.get("nom", ""),
        "colonnes_table": list(source.get("cles", [])),
    })
    return colonnes


def _ajouter_colonnes(table: dict, noms) -> None:
    deja = set(table.get("cles", [])) | set(table.get("colonnes", []))
    for nom in noms:
        nom = _texte(nom)
        if nom and nom not in deja:
            table.setdefault("colonnes", []).append(nom)
            deja.add(nom)


def _table_jonction(nom: str, participants: list[dict], attributs: list[str],
                    origine: str = "association") -> dict:
    """Table de jonction : clé primaire composée des clés des participants."""
    table = {"nom": nom, "cles": [], "colonnes": [], "cles_etrangeres": [],
             "origine": origine}
    for participant in participants:
        source = participant["table"]
        role = participant.get("role", "")
        colonnes = _colonnes_fk_uniques(table, source.get("cles", []), role)
        table["cles"].extend(colonnes)          # la clé du lien est aussi sa clé primaire
        table["cles_etrangeres"].append({
            "colonnes": colonnes,
            "table": source.get("nom", ""),
            "colonnes_table": list(source.get("cles", [])),
        })
    _ajouter_colonnes(table, attributs)
    return table


def _tables_uml(modele: dict) -> dict:
    """Passage du diagramme de classes aux tables relationnelles (Module B)."""
    tables = []
    classes = modele["classes"]
    par_classe = {}
    table_classe = {}
    remarques = []

    # 1. Une classe -> une table, avec sa clé primaire (heuristique : attribut qui
    #    commence ou finit par « id »). Sinon on propose une clé technique.
    for classe in classes:
        nom = _texte(classe.get("nom")) or "Classe"
        attributs = [a["nom"] for a in classe.get("attributs", []) if a.get("nom")]
        identifiant = next((a for a in attributs
                            if _cle_meme_key(a).startswith("id")
                            or _cle_meme_key(a).endswith("id")), None)
        if identifiant is None:
            identifiant = "id_" + _nom_table(nom).lower()
            if identifiant in attributs:
                identifiant = "cle_" + _nom_table(nom).lower()
            remarques.append(
                f"Classe « {nom} » sans identifiant : clé primaire « {identifiant} » proposée "
                "(à vérifier avec l'étudiant)."
            )
        table = {"nom": _nom_table(nom), "cles": [identifiant],
                 "colonnes": [a for a in attributs if a != identifiant],
                 "cles_etrangeres": [], "origine": "classe"}
        tables.append(table)
        par_classe[_cle_meme_key(nom)] = table
        table_classe[_cle_meme_key(nom)] = table
        if classe.get("abstraite"):
            remarques.append(
                f"La classe abstraite « {nom} » est devenue une table ; "
                "elle n'est normalement pas instanciée directement."
            )

    # 2. Héritage : choix proposé = une table par classe + clé étrangère vers le parent.
    for classe in classes:
        parent = _texte(classe.get("parent"))
        if not parent:
            continue
        source = par_classe.get(_cle_meme_key(parent))
        destination = par_classe.get(_cle_meme_key(classe.get("nom")))
        if source is not None and destination is not None:
            _ajouter_cle_etrangere(destination, source, role="parent")
            remarques.append(
                f"Héritage « {classe.get('nom')} » -> « {parent} » : une table par classe "
                "avec la clé du parent en clé étrangère. Autres choix possibles : une seule "
                "table pour la mère et ses filles, ou clé du parent comme clé primaire partagée."
            )

    # 3. Associations.
    for numero, association in enumerate(modele["associations"], start=1):
        nom_assoc = _texte(association.get("nom")) or f"Association{numero}"
        extremites = association.get("extremites", [])
        type_assoc = _texte(association.get("type")).lower()
        attributs_assoc = [a.get("nom") for a in association.get("attributs", []) if a.get("nom")]

        # Les classes citées par les extrémités existent-elles ?
        participants = []
        for extremite in extremites:
            nom_classe = _texte(extremite.get("classe"))
            table = par_classe.get(_cle_meme_key(nom_classe))
            if table is None:
                break
            participants.append({"table": table, "multiplicite": extremite.get("multiplicite", ""),
                                 "role": extremite.get("role", ""), "classe": nom_classe})
        if len(participants) != len(extremites) or not participants:
            remarques.append(f"Association « {nom_assoc} » ignorée : une classe citée est inconnue.")
            continue

        # Une classe d'association donne directement une table (ses attributs + les clés).
        classe_assoc = association.get("classe_association")
        if isinstance(classe_assoc, dict) and _texte(classe_assoc.get("nom")):
            table_ca = _table_jonction(
                _nom_table(classe_assoc.get("nom")),
                participants,
                [a.get("nom") for a in classe_assoc.get("attributs", []) if a.get("nom")],
                origine="classe_association",
            )
            tables.append(table_ca)
            remarques.append(
                f"Classe d'association « {classe_assoc.get('nom')} » : table avec clé composée "
                "des clés des classes reliées."
            )
            continue

        if len(participants) >= 3:
            table_j = _table_jonction(_nom_table(nom_assoc), participants, attributs_assoc)
            tables.append(table_j)
            remarques.append(
                f"Association ternaire (ou plus) « {nom_assoc} » : table de jonction avec "
                "clé composée."
            )
            continue

        if len(participants) != 2:
            remarques.append(f"Association « {nom_assoc} » ignorée : il faut deux extrémités.")
            continue

        mults = [p["multiplicite"] for p in participants]
        if not all(_texte(m) for m in mults):
            remarques.append(
                f"Association « {nom_assoc} » ignorée : une multiplicité est vide. "
                "Il faut d'abord corriger le modèle (règle U4)."
            )
            continue

        plusieurs = [_est_plusieurs_uml(m) for m in mults]
        if all(plusieurs):
            table_j = _table_jonction(_nom_table(nom_assoc), participants, attributs_assoc)
            tables.append(table_j)
            remarques.append(
                f"Association plusieurs-à-plusieurs « {nom_assoc} » : table de jonction, "
                "clé primaire composée des clés des deux classes."
            )
            continue

        if any(plusieurs):
            idx_many = 0 if plusieurs[0] else 1
            idx_one = 1 - idx_many
            source = participants[idx_one]["table"]
            destination = participants[idx_many]["table"]
            _ajouter_cle_etrangere(destination, source, role=nom_assoc)
            _ajouter_colonnes(destination, attributs_assoc)
            remarques.append(
                f"Association « {nom_assoc} » (1 à plusieurs) : clé étrangère ajoutée dans "
                f"« {destination['nom']} » vers « {source['nom']} »."
            )
            continue

        # Un à un (ou multiplicité max 1 des deux côtés) : on choisit la table
        # dont la multiplicité est 0..1 pour recevoir la clé étrangère ; sinon la seconde.
        if "0..1" in mults:
            idx_dest = mults.index("0..1")
        else:
            idx_dest = 1
        idx_source = 1 - idx_dest
        destination = participants[idx_dest]["table"]
        source = participants[idx_source]["table"]
        _ajouter_cle_etrangere(destination, source, role=nom_assoc)
        _ajouter_colonnes(destination, attributs_assoc)
        remarques.append(
            f"Association un-à-un « {nom_assoc} » : clé étrangère choisie dans "
            f"« {destination['nom']} » vers « {source['nom']} ». L'autre choix est possible."
        )

    return {"methode": "uml", "tables": tables, "remarques": remarques}


def generer_sql(resultat: dict) -> str:
    """SQL simple (CREATE TABLE) déduit des tables proposées par Module B.

    Types : INTEGER pour clés, TEXT pour le reste. Ce SQL est une aide à
    vérifier avec l'étudiant, pas une vérité automatique.
    """
    blocs = []
    for table in resultat.get("tables", []):
        cles = list(table.get("cles", []))
        colonnes = [c for c in table.get("colonnes", []) if c not in cles]
        colonnes_fk = {c for fk in table.get("cles_etrangeres", [])
                       for c in fk.get("colonnes", [])}
        lignes = []
        for colonne in cles:
            lignes.append(f"    {colonne} INTEGER NOT NULL")
        for colonne in colonnes:
            type_sql = "INTEGER" if colonne in colonnes_fk else "TEXT"
            lignes.append(f"    {colonne} {type_sql}")
        if cles:
            lignes.append(f"    PRIMARY KEY ({', '.join(cles)})")
        for fk in table.get("cles_etrangeres", []):
            if fk.get("colonnes") and fk.get("table"):
                lignes.append(
                    "    FOREIGN KEY (" + ", ".join(fk["colonnes"]) + ") REFERENCES "
                    + fk["table"] + " (" + ", ".join(fk.get("colonnes_table", [])) + ")"
                )
        if not lignes:
            lignes.append("    -- aucune colonne")
        blocs.append("CREATE TABLE " + table["nom"] + " (\n" + ",\n".join(lignes) + "\n);")
    return "\n\n".join(blocs)


# ---------------------------------------------------------------------------
# Le dictionnaire du kit : nom -> fonction
# ---------------------------------------------------------------------------

def comparer_a_l_enonce(enonce: str, modele: dict) -> dict:
    """Outil agent : extraire les citations, puis comparer maxima et cardinalités."""
    regles = extraire_regles_gestion(enonce)
    return {"regles": regles, "contradictions": comparer_modele_enonce(modele, regles)}


FONCTIONS = {
    "extraire_modele": extraire_modele,
    "comparer_a_l_enonce": comparer_a_l_enonce,
    "verifier_modele": verifier_modele,
    "donner_indice": donner_indice,
    "chercher_dans_documents": chercher_dans_documents,
    "dessiner_diagramme": dessiner_diagramme,
    "proposer_tables": proposer_tables,
}
