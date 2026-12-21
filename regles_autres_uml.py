"""Règles de vérification des autres diagrammes UML.

Extension du projet : en plus du diagramme de classes (règles U1–U11 de
rules.py), on vérifie ici :

  - le diagramme de cas d'utilisation  → UC1…UC6
  - le diagramme de séquence            → SQ1…SQ8
  - le diagramme d'états-transitions    → ET1…ET6
  - le diagramme d'activité             → AC1…AC7

Ces règles suivent les cours du dossier documents/sources/ :
Diagramme des Cas d’Utilisation.pdf, Diagramme de Séquence.pdf,
uml-cours-slides.pdf (chapitres états-transitions et activités).

Chaque constat garde le format du contrat : code, gravite, elements,
message_technique (hints.json).
"""

from __future__ import annotations

from rules import (
    _cle,
    _constat,
    _elements,
    _texte,
    _liste,
    _etiquette,
    _ressemble_a_un_verbe,
    _trier_et_dedoublonner,
)

CODES_CAS_UTILISATION = ["UC1", "UC2", "UC3", "UC4", "UC5", "UC6"]
CODES_SEQUENCE = ["SQ1", "SQ2", "SQ3", "SQ4", "SQ5", "SQ6", "SQ7", "SQ8"]
CODES_ETATS = ["ET1", "ET2", "ET3", "ET4", "ET5", "ET6"]
CODES_ACTIVITE = ["AC1", "AC2", "AC3", "AC4", "AC5", "AC6", "AC7"]


# ---------------------------------------------------------------------------
# Cas d'utilisation — UC1 à UC6
# ---------------------------------------------------------------------------

def _noms(items) -> list[str]:
    noms = []
    for item in _liste(items):
        if isinstance(item, dict):
            noms.append(_texte(item.get("nom")))
        else:
            noms.append(_texte(item))
    return noms


def _verifier_uc1(modele: dict) -> list[dict]:
    """Acteurs : un nom, pas de doublon."""
    constats = []
    vus = set()
    for index, nom in enumerate(_noms(modele.get("acteurs"))):
        etiquette = _etiquette(nom, f"acteur #{index + 1}")
        if not nom:
            constats.append(_constat("UC1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("UC1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_uc2(modele: dict) -> list[dict]:
    """Cas d'utilisation : un nom, pas de doublon."""
    constats = []
    vus = set()
    for index, nom in enumerate(_noms(modele.get("cas_utilisation"))):
        etiquette = _etiquette(nom, f"cas #{index + 1}")
        if not nom:
            constats.append(_constat("UC2", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("UC2", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_uc3(modele: dict) -> list[dict]:
    """Le nom d'un cas d'utilisation commence par un verbe à l'infinitif (cours)."""
    constats = []
    for nom in _noms(modele.get("cas_utilisation")):
        if nom and not _ressemble_a_un_verbe(nom):
            constats.append(_constat("UC3", [nom]))
    return constats


def _verifier_uc4(modele: dict) -> list[dict]:
    """Association ou relation qui cite un élément inconnu ou mal relié."""
    constats = []
    acteurs = {_cle(n) for n in _noms(modele.get("acteurs")) if _cle(n)}
    cas = {_cle(n) for n in _noms(modele.get("cas_utilisation")) if _cle(n)}
    types_valides = {"inclusion", "extension", "generalisation"}

    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        a = _texte(association.get("acteur"))
        c = _texte(association.get("cas"))
        etiquette = f"association #{index + 1}"
        if _cle(a) not in acteurs or _cle(c) not in cas:
            constats.append(_constat("UC4", _elements(etiquette, a, c)))

    for index, relation in enumerate(_liste(modele.get("relations"))):
        if not isinstance(relation, dict):
            continue
        type_ = _texte(relation.get("type")).lower()
        source = _texte(relation.get("source"))
        cible = _texte(relation.get("cible"))
        etiquette = f"relation #{index + 1}"
        if type_ not in types_valides:
            constats.append(_constat("UC4", _elements(etiquette, source, cible)))
            continue
        if not source or not cible or _cle(source) == _cle(cible):
            constats.append(_constat("UC4", _elements(etiquette, source, cible)))
            continue
        if type_ in {"inclusion", "extension"}:
            if _cle(source) not in cas or _cle(cible) not in cas:
                constats.append(_constat("UC4", _elements(etiquette, source, cible)))
        else:  # generalisation : deux acteurs ou deux cas
            entre_acteurs = _cle(source) in acteurs and _cle(cible) in acteurs
            entre_cas = _cle(source) in cas and _cle(cible) in cas
            if not (entre_acteurs or entre_cas):
                constats.append(_constat("UC4", _elements(etiquette, source, cible)))
    return constats


def _verifier_uc5(modele: dict) -> list[dict]:
    """Un acteur ou un cas d'utilisation isolé (aucun lien)."""
    constats = []
    acteurs = _noms(modele.get("acteurs"))
    cas = _noms(modele.get("cas_utilisation"))

    acteurs_lies = set()
    cas_lies = set()
    for association in _liste(modele.get("associations")):
        if isinstance(association, dict):
            acteurs_lies.add(_cle(association.get("acteur")))
            cas_lies.add(_cle(association.get("cas")))
    for relation in _liste(modele.get("relations")):
        if not isinstance(relation, dict):
            continue
        type_ = _texte(relation.get("type")).lower()
        source = _cle(relation.get("source"))
        cible = _cle(relation.get("cible"))
        if type_ in {"inclusion", "extension"}:
            cas_lies.update([source, cible])
        elif type_ == "generalisation":
            if source in {_cle(n) for n in acteurs} and cible in {_cle(n) for n in acteurs}:
                acteurs_lies.update([source, cible])
            else:
                cas_lies.update([source, cible])

    for nom in acteurs:
        if nom and _cle(nom) not in acteurs_lies:
            constats.append(_constat("UC5", [nom]))
    for nom in cas:
        if nom and _cle(nom) not in cas_lies:
            constats.append(_constat("UC5", [nom]))
    return constats


def _verifier_uc6(modele: dict) -> list[dict]:
    """Cycle dans les relations de généralisation (acteurs ou cas)."""
    constats = []
    suivants = {}
    noms = {}
    for relation in _liste(modele.get("relations")):
        if not isinstance(relation, dict):
            continue
        if _texte(relation.get("type")).lower() != "generalisation":
            continue
        source = _texte(relation.get("source"))
        cible = _texte(relation.get("cible"))
        s, c = _cle(source), _cle(cible)
        if not s or not c or s == c:
            continue
        suivants.setdefault(s, []).append(c)
        noms[s] = source
        noms[c] = cible

    etat = {}

    def visiter(cle, chemin):
        etat[cle] = 1
        for suivant in suivants.get(cle, []):
            if etat.get(suivant) == 1:
                yield _constat("UC6", [noms.get(suivant, suivant)])
            elif etat.get(suivant, 0) == 0:
                yield from visiter(suivant, chemin + [suivant])
        etat[cle] = 2

    for depart in list(suivants):
        if etat.get(depart, 0) == 0:
            constats.extend(visiter(depart, [depart]))
    return constats


# ---------------------------------------------------------------------------
# Diagramme de séquence — SQ1 à SQ8
# ---------------------------------------------------------------------------

_TYPES_MESSAGE = {"synchrone", "asynchrone", "retour"}
_TYPES_FRAGMENT = {"alt", "opt", "loop"}


def _verifier_sq1(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, participant in enumerate(_liste(modele.get("participants"))):
        if isinstance(participant, dict):
            nom = _texte(participant.get("nom"))
        else:
            nom = _texte(participant)
        etiquette = _etiquette(nom, f"participant #{index + 1}")
        if not nom:
            constats.append(_constat("SQ1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("SQ1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _participants_cle(modele: dict) -> set[str]:
    return {_cle(p.get("nom")) for p in _liste(modele.get("participants"))
            if isinstance(p, dict) and _cle(p.get("nom"))}


def _verifier_sq2(modele: dict) -> list[dict]:
    """Un message qui cite un participant inconnu."""
    constats = []
    participants = _participants_cle(modele)
    for index, message in enumerate(_liste(modele.get("messages"))):
        if not isinstance(message, dict):
            continue
        numero = message.get("numero", index + 1)
        de = _texte(message.get("de"))
        vers = _texte(message.get("vers"))
        if _cle(de) not in participants or _cle(vers) not in participants:
            constats.append(_constat("SQ2", _elements(f"message {numero}", de, vers)))
    return constats


def _verifier_sq3(modele: dict) -> list[dict]:
    """Un message sans nom."""
    constats = []
    for index, message in enumerate(_liste(modele.get("messages"))):
        if not isinstance(message, dict):
            continue
        if not _texte(message.get("nom")):
            constats.append(_constat("SQ3", _elements(
                f"message {message.get('numero', index + 1)}")))
    return constats


def _verifier_sq4(modele: dict) -> list[dict]:
    """Type de message inconnu."""
    constats = []
    for index, message in enumerate(_liste(modele.get("messages"))):
        if not isinstance(message, dict):
            continue
        type_ = _texte(message.get("type")).lower()
        if type_ not in _TYPES_MESSAGE:
            constats.append(_constat("SQ4", _elements(
                f"message {message.get('numero', index + 1)}",
                _texte(message.get("nom")))))
    return constats


def _verifier_sq5(modele: dict) -> list[dict]:
    """La numérotation des messages doit être 1, 2, 3… (ordre chronologique)."""
    constats = []
    messages = _liste(modele.get("messages"))
    numeros = []
    for index, message in enumerate(messages):
        if isinstance(message, dict):
            numeros.append(message.get("numero"))
    valides = all(isinstance(n, int) and not isinstance(n, bool) for n in numeros)
    if valides and numeros != list(range(1, len(messages) + 1)):
        constats.append(_constat("SQ5", ["messages"]))
    elif not valides:
        constats.append(_constat("SQ5", ["messages"]))
    return constats


def _verifier_sq6(modele: dict) -> list[dict]:
    """Fragment d'interaction invalide (type, condition, bornes)."""
    constats = []
    nb_messages = len(_liste(modele.get("messages")))
    for index, fragment in enumerate(_liste(modele.get("fragments"))):
        if not isinstance(fragment, dict):
            constats.append(_constat("SQ6", [f"fragment #{index + 1}"]))
            continue
        type_ = _texte(fragment.get("type")).lower()
        etiquette = f"fragment {type_ or '#' + str(index + 1)}"
        beugle = False
        if type_ not in _TYPES_FRAGMENT:
            beugle = True
        if type_ in {"alt", "opt"} and not _texte(fragment.get("condition")):
            beugle = True
        debut, fin = fragment.get("debut"), fragment.get("fin")
        if (not isinstance(debut, int) or not isinstance(fin, int)
                or debut < 1 or fin > nb_messages or debut > fin):
            beugle = True
        if beugle:
            constats.append(_constat("SQ6", [etiquette]))
    return constats


def _verifier_sq7(modele: dict) -> list[dict]:
    """Un message de retour doit répondre à un appel synchrone antérieur."""
    constats = []
    messages = [m for m in _liste(modele.get("messages")) if isinstance(m, dict)]
    for index, message in enumerate(messages):
        if _texte(message.get("type")).lower() != "retour":
            continue
        appelant = _cle(message.get("vers"))
        appele = _cle(message.get("de"))
        trouve = any(
            _texte(avant.get("type")).lower() == "synchrone"
            and _cle(avant.get("de")) == appelant
            and _cle(avant.get("vers")) == appele
            for avant in messages[:index]
        )
        if not trouve:
            constats.append(_constat("SQ7", _elements(
                f"message {message.get('numero', index + 1)}",
                _texte(message.get("nom")))))
    return constats


def _verifier_sq8(modele: dict) -> list[dict]:
    """Un diagramme de séquence vide : moins de deux participants ou aucun message."""
    constats = []
    if len(_liste(modele.get("participants"))) < 2:
        constats.append(_constat("SQ8", ["participants"]))
    if not _liste(modele.get("messages")):
        constats.append(_constat("SQ8", ["messages"]))
    return constats


# ---------------------------------------------------------------------------
# Diagramme d'états-transitions — ET1 à ET6
# ---------------------------------------------------------------------------

def _etats_noms(modele: dict) -> list[str]:
    return _noms(modele.get("etats"))


def _verifier_et1(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, nom in enumerate(_etats_noms(modele)):
        etiquette = _etiquette(nom, f"état #{index + 1}")
        if not nom:
            constats.append(_constat("ET1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("ET1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_et2(modele: dict) -> list[dict]:
    """Transition vers un état inconnu."""
    constats = []
    etats = {_cle(n) for n in _etats_noms(modele) if _cle(n)}
    for index, transition in enumerate(_liste(modele.get("transitions"))):
        if not isinstance(transition, dict):
            continue
        de = _texte(transition.get("de"))
        vers = _texte(transition.get("vers"))
        if _cle(de) not in etats or _cle(vers) not in etats:
            constats.append(_constat("ET2", _elements(
                f"transition #{index + 1}", de, vers)))
    return constats


def _verifier_et3(modele: dict) -> list[dict]:
    """État initial : manquant (avertissement) ou inconnu (erreur)."""
    etats = {_cle(n) for n in _etats_noms(modele) if _cle(n)}
    initial = _texte(modele.get("initial"))
    if not initial:
        return [_constat("ET3", ["initial"], gravite="avertissement")]
    if _cle(initial) not in etats:
        return [_constat("ET3", [initial])]
    return []


def _verifier_et4(modele: dict) -> list[dict]:
    """État(s) final(aux) : absent (avertissement) ou inconnu (erreur)."""
    constats = []
    etats = {_cle(n) for n in _etats_noms(modele) if _cle(n)}
    finaux = [_texte(f) for f in _liste(modele.get("finaux")) if _texte(f)]
    if not finaux:
        return [_constat("ET4", ["finaux"], gravite="avertissement")]
    for nom in finaux:
        if _cle(nom) not in etats:
            constats.append(_constat("ET4", [nom]))
    return constats


def _verifier_et5(modele: dict) -> list[dict]:
    """État inatteignable depuis l'état initial."""
    etats = _etats_noms(modele)
    presents = {_cle(n) for n in etats if _cle(n)}
    depart = _cle(modele.get("initial"))
    if depart not in presents:
        return []
    suivants = {}
    for transition in _liste(modele.get("transitions")):
        if isinstance(transition, dict):
            de = _cle(transition.get("de"))
            vers = _cle(transition.get("vers"))
            if de in presents and vers in presents:
                suivants.setdefault(de, set()).add(vers)
    vus = {depart}
    pile = [depart]
    while pile:
        courant = pile.pop()
        for prochain in suivants.get(courant, ()):
            if prochain not in vus:
                vus.add(prochain)
                pile.append(prochain)
    return [_constat("ET5", [nom]) for nom in etats if _cle(nom) and _cle(nom) not in vus]


def _verifier_et6(modele: dict) -> list[dict]:
    """Transition sans événement, sans garde et sans action (avertissement)."""
    constats = []
    for index, transition in enumerate(_liste(modele.get("transitions"))):
        if not isinstance(transition, dict):
            continue
        if not any(_texte(transition.get(champ)) for champ in
                   ("evenement", "garde", "action")):
            constats.append(_constat("ET6", _elements(
                f"transition #{index + 1}", transition.get("de"), transition.get("vers"))))
    return constats


# ---------------------------------------------------------------------------
# Diagramme d'activité — AC1 à AC7
# ---------------------------------------------------------------------------

_TYPES_NOEUD = {"debut", "fin", "action", "decision", "barre"}


def _noeuds_noms(modele: dict) -> list[str]:
    return _noms(modele.get("noeuds"))


def _verifier_ac1(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, nom in enumerate(_noeuds_noms(modele)):
        etiquette = _etiquette(nom, f"nœud #{index + 1}")
        if not nom:
            constats.append(_constat("AC1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("AC1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_ac2(modele: dict) -> list[dict]:
    constats = []
    for index, noeud in enumerate(_liste(modele.get("noeuds"))):
        if not isinstance(noeud, dict):
            continue
        type_ = _texte(noeud.get("type")).lower()
        if type_ not in _TYPES_NOEUD:
            constats.append(_constat("AC2", _elements(
                _texte(noeud.get("nom")) or f"nœud #{index + 1}", type_)))
    return constats


def _verifier_ac3(modele: dict) -> list[dict]:
    constats = []
    noms = {_cle(n) for n in _noeuds_noms(modele) if _cle(n)}
    for index, transition in enumerate(_liste(modele.get("transitions"))):
        if not isinstance(transition, dict):
            continue
        de = _texte(transition.get("de"))
        vers = _texte(transition.get("vers"))
        if _cle(de) not in noms or _cle(vers) not in noms:
            constats.append(_constat("AC3", _elements(
                f"transition #{index + 1}", de, vers)))
    return constats


def _verifier_ac4(modele: dict) -> list[dict]:
    types = {_texte(n.get("type")).lower() for n in _liste(modele.get("noeuds"))
             if isinstance(n, dict)}
    constats = []
    if "debut" not in types:
        constats.append(_constat("AC4", ["début"]))
    if "fin" not in types:
        constats.append(_constat("AC4", ["fin"]))
    return constats


def _verifier_ac5(modele: dict) -> list[dict]:
    etats = _noeuds_noms(modele)
    presents = {_cle(n) for n in etats if _cle(n)}
    departs = {_cle(n.get("nom")) for n in _liste(modele.get("noeuds"))
               if isinstance(n, dict) and _texte(n.get("type")).lower() == "debut"}
    departs = {d for d in departs if d in presents}
    if not departs:
        return []
    suivants = {}
    for transition in _liste(modele.get("transitions")):
        if isinstance(transition, dict):
            de = _cle(transition.get("de"))
            vers = _cle(transition.get("vers"))
            if de in presents and vers in presents:
                suivants.setdefault(de, set()).add(vers)
    vus = set(departs)
    pile = list(departs)
    while pile:
        courant = pile.pop()
        for prochain in suivants.get(courant, ()):
            if prochain not in vus:
                vus.add(prochain)
                pile.append(prochain)
    return [_constat("AC5", [nom]) for nom in etats if _cle(nom) and _cle(nom) not in vus]


def _verifier_ac6(modele: dict) -> list[dict]:
    """Une décision doit avoir des conditions sur ses branches sortantes."""
    depart = {}
    for transition in _liste(modele.get("transitions")):
        if isinstance(transition, dict):
            depart.setdefault(_cle(transition.get("de")), []).append(transition)
    constats = []
    for noeud in _liste(modele.get("noeuds")):
        if not isinstance(noeud, dict) or _texte(noeud.get("type")).lower() != "decision":
            continue
        branches = depart.get(_cle(noeud.get("nom")), [])
        if len(branches) >= 2 and any(not _texte(t.get("condition")) for t in branches):
            constats.append(_constat("AC6", [_texte(noeud.get("nom"))]))
    return constats


def _verifier_ac7(modele: dict) -> list[dict]:
    """Aucune transition ne doit partir d'un nœud final."""
    constats = []
    finaux = {_cle(n.get("nom")) for n in _liste(modele.get("noeuds"))
              if isinstance(n, dict) and _texte(n.get("type")).lower() == "fin"}
    for index, transition in enumerate(_liste(modele.get("transitions"))):
        if isinstance(transition, dict) and _cle(transition.get("de")) in finaux:
            constats.append(_constat("AC7", _elements(
                f"transition #{index + 1}", transition.get("de"))))
    return constats


# ---------------------------------------------------------------------------
# Point d'entrée
# ---------------------------------------------------------------------------

VERIFICATEURS = {
    "cas_utilisation": (
        [_verifier_uc1, _verifier_uc2, _verifier_uc3, _verifier_uc4,
         _verifier_uc5, _verifier_uc6],
        CODES_CAS_UTILISATION,
    ),
    "sequence": (
        [_verifier_sq1, _verifier_sq2, _verifier_sq3, _verifier_sq4,
         _verifier_sq5, _verifier_sq6, _verifier_sq7, _verifier_sq8],
        CODES_SEQUENCE,
    ),
    "etats": (
        [_verifier_et1, _verifier_et2, _verifier_et3, _verifier_et4,
         _verifier_et5, _verifier_et6],
        CODES_ETATS,
    ),
    "activite": (
        [_verifier_ac1, _verifier_ac2, _verifier_ac3, _verifier_ac4,
         _verifier_ac5, _verifier_ac6, _verifier_ac7],
        CODES_ACTIVITE,
    ),
}


def verifier_autre_uml(modele: dict) -> list[dict]:
    """Applique le jeu de règles du type_diagramme (hors diagramme de classes)."""
    type_ = _texte(modele.get("type_diagramme")).lower()
    if type_ not in VERIFICATEURS:
        raise ValueError(f"Type de diagramme UML inconnu : {type_!r}.")
    fonctions, _codes = VERIFICATEURS[type_]
    constats = []
    for fonction in fonctions:
        constats.extend(fonction(modele))
    return _trier_et_dedoublonner(constats)
