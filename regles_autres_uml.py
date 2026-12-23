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
# Cas d'utilisation - UC1 à UC6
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


def _constat_uc4(elements, message, gravite="erreur"):
    """Construit un UC4 à message précis sans ajouter de clé au contrat."""
    constat = _constat("UC4", elements, gravite=gravite)
    constat["message_technique"] = message
    return constat


def _verifier_uc4(modele: dict) -> list[dict]:
    """Relations entre acteurs et cas d'utilisation : genres, types et support."""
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
        ca, cc = _cle(a), _cle(c)

        if not a and not c:
            constats.append(_constat_uc4([etiquette], "Cette association n'indique ni acteur ni cas d'utilisation."))
            continue
        if not a:
            constats.append(_constat_uc4([etiquette, c], "Cette association n'indique pas d'acteur."))
            continue
        if not c:
            constats.append(_constat_uc4([etiquette, a], "Cette association n'indique pas de cas d'utilisation."))
            continue
        if ca in acteurs and cc in acteurs:
            constats.append(_constat_uc4(_elements(etiquette, a, c),
                f"Une association relie un acteur à un cas d'utilisation, pas deux acteurs. "
                f"{a} et {c} sont des acteurs ; pour relier deux acteurs, utilise une généralisation."))
            continue
        if ca in cas and cc in cas:
            constats.append(_constat_uc4(_elements(etiquette, a, c),
                "Une association relie un acteur à un cas d'utilisation, pas deux cas d'utilisation. "
                "Pour relier deux cas, utilise plutôt une inclusion, une extension ou une généralisation."))
            continue
        if ca in cas and cc in acteurs:
            constats.append(_constat_uc4(_elements(etiquette, a, c),
                f"Les rôles semblent inversés : {a} est un cas d'utilisation et {c} est un acteur. "
                "Mets l'acteur dans le champ acteur et le cas dans le champ cas."))
            continue
        if ca not in acteurs or cc not in cas:
            inconnus = []
            if ca not in acteurs:
                inconnus.append(f"l'acteur « {a} » n'existe pas")
            if cc not in cas:
                inconnus.append(f"le cas « {c} » n'existe pas")
            constats.append(_constat_uc4(_elements(etiquette, a, c),
                "Impossible de relier cette association : " + " et ".join(inconnus) +
                ". Vérifie les noms ou crée l'élément manquant."))
            continue

        stereotype = _texte(association.get("stereotype"))
        if stereotype and stereotype != "communicate":
            constats.append(_constat_uc4(_elements(etiquette, a, c, stereotype),
                f"Le stéréotype « {stereotype} » n'est pas reconnu pour une association acteur-cas. "
                "Laisse-le vide ou utilise « communicate »."))

    for index, relation in enumerate(_liste(modele.get("relations"))):
        if not isinstance(relation, dict):
            continue
        type_ = _texte(relation.get("type")).lower()
        source = _texte(relation.get("source"))
        cible = _texte(relation.get("cible"))
        etiquette = f"relation #{index + 1}"

        if type_ not in types_valides:
            constats.append(_constat_uc4(_elements(etiquette, source, cible),
                "Le type de cette relation n'est pas identifiable. Utilise « inclusion », "
                "« extension » ou « generalisation » ; pour un lien acteur-cas, utilise une association."))
            continue
        if not source or not cible:
            constats.append(_constat_uc4(_elements(etiquette, source, cible),
                "Cette relation n'a pas de source ou de cible identifiable."))
            continue
        if _cle(source) == _cle(cible):
            constats.append(_constat_uc4(_elements(etiquette, source, cible),
                "Une relation ne peut pas relier un élément à lui-même."))
            continue

        if type_ in {"inclusion", "extension"}:
            source_cas = _cle(source) in cas
            cible_cas = _cle(cible) in cas
            if not (source_cas and cible_cas):
                mot = "inclusion" if type_ == "inclusion" else "extension"
                details = []
                acteur_en_cause = False
                if not source_cas:
                    if _cle(source) in acteurs:
                        details.append(f"la source « {source} » est un acteur, pas un cas")
                        acteur_en_cause = True
                    else:
                        details.append(f"la source « {source} » n'est pas un cas existant")
                if not cible_cas:
                    if _cle(cible) in acteurs:
                        details.append(f"la cible « {cible} » est un acteur, pas un cas")
                        acteur_en_cause = True
                    else:
                        details.append(f"la cible « {cible} » n'est pas un cas existant")
                suite = (" Pour relier un acteur à un cas, utilise une association." if acteur_en_cause
                         else " Vérifie les noms des cas d'utilisation.")
                constats.append(_constat_uc4(_elements(etiquette, source, cible),
                    f"Une {mot} relie deux cas d'utilisation. Ici, " + " ; ".join(details) + "." + suite))
        else:  # generalisation : deux acteurs ou deux cas
            source_connu = _cle(source) in acteurs or _cle(source) in cas
            cible_connu = _cle(cible) in acteurs or _cle(cible) in cas
            if not (source_connu and cible_connu):
                constats.append(_constat_uc4(_elements(etiquette, source, cible),
                    "Cette généralisation cite un acteur ou un cas d'utilisation qui n'existe pas."))
                continue
            entre_acteurs = _cle(source) in acteurs and _cle(cible) in acteurs
            entre_cas = _cle(source) in cas and _cle(cible) in cas
            if not (entre_acteurs or entre_cas):
                constats.append(_constat_uc4(_elements(etiquette, source, cible),
                    "Une généralisation relie deux acteurs ou deux cas d'utilisation du même genre, "
                    "jamais un acteur à un cas d'utilisation."))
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
# Diagramme de séquence - SQ1 à SQ8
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
# Diagramme d'états-transitions - ET1 à ET6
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
# Diagramme d'activité - AC1 à AC7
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
# Diagramme d'objets - OBJ1 à OBJ5
# ---------------------------------------------------------------------------

CODES_OBJETS = ["OBJ1", "OBJ2", "OBJ3", "OBJ4", "OBJ5"]


def _objets_liste(modele: dict) -> list[dict]:
    return [o for o in _liste(modele.get("objets")) if isinstance(o, dict)]


def _verifier_obj1(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, objet in enumerate(_objets_liste(modele)):
        nom = _texte(objet.get("nom"))
        etiquette = _etiquette(nom, f"objet #{index + 1}")
        if not nom:
            constats.append(_constat("OBJ1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("OBJ1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_obj2(modele: dict) -> list[dict]:
    constats = []
    for index, objet in enumerate(_objets_liste(modele)):
        if not _texte(objet.get("classe")):
            constats.append(_constat("OBJ2", [
                _etiquette(objet.get("nom"), f"objet #{index + 1}")]))
    return constats


def _verifier_obj3(modele: dict) -> list[dict]:
    constats = []
    noms = {_cle(o.get("nom")) for o in _objets_liste(modele) if _cle(o.get("nom"))}
    for index, lien in enumerate(_liste(modele.get("liens"))):
        if not isinstance(lien, dict):
            continue
        source, cible = _texte(lien.get("source")), _texte(lien.get("cible"))
        if _cle(source) not in noms or _cle(cible) not in noms:
            constats.append(_constat("OBJ3", _elements(
                lien.get("nom") or f"lien #{index + 1}", source, cible)))
    return constats


def _verifier_obj4(modele: dict) -> list[dict]:
    """Un attribut d'objet a un nom et ne se répète pas dans le même objet."""
    constats = []
    for index, objet in enumerate(_objets_liste(modele)):
        vus = set()
        for attribut in _liste(objet.get("attributs")):
            if not isinstance(attribut, dict):
                continue
            nom = _texte(attribut.get("nom"))
            etiquette = _etiquette(nom, f"attribut de l'objet #{index + 1}")
            cle = _cle(nom)
            if not nom or (cle and cle in vus):
                constats.append(_constat("OBJ4", [etiquette]))
            if cle:
                vus.add(cle)
    return constats


def _verifier_obj5(modele: dict) -> list[dict]:
    """Un même lien (mêmes extrémités et même nom) ne doit pas être répété."""
    constats = []
    vus = set()
    for index, lien in enumerate(_liste(modele.get("liens"))):
        if not isinstance(lien, dict):
            continue
        signature = (_cle(lien.get("source")), _cle(lien.get("cible")),
                     _cle(lien.get("nom")))
        if signature in vus:
            constats.append(_constat("OBJ5", _elements(
                lien.get("nom") or f"lien #{index + 1}",
                lien.get("source"), lien.get("cible"))))
        vus.add(signature)
    return constats


# ---------------------------------------------------------------------------
# Diagramme de communication - COM1 à COM7
# ---------------------------------------------------------------------------

CODES_COMMUNICATION = ["COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7"]
_NUMERO_COMMUNICATION = __import__("re").compile(r"^\d+(?:\.[0-9A-Za-z]+)*$")


def _roles_liste(modele: dict) -> list[dict]:
    return [r for r in _liste(modele.get("roles")) if isinstance(r, dict)]


def _verifier_com1(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, role in enumerate(_roles_liste(modele)):
        nom = _texte(role.get("nom"))
        etiquette = _etiquette(nom, f"rôle #{index + 1}")
        if not nom:
            constats.append(_constat("COM1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("COM1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_com2(modele: dict) -> list[dict]:
    return [_constat("COM2", [_etiquette(role.get("nom"), f"rôle #{index + 1}")])
            for index, role in enumerate(_roles_liste(modele))
            if not _texte(role.get("classe"))]


def _verifier_com3(modele: dict) -> list[dict]:
    constats = []
    roles = {_cle(r.get("nom")) for r in _roles_liste(modele) if _cle(r.get("nom"))}
    for index, connecteur in enumerate(_liste(modele.get("connecteurs"))):
        if not isinstance(connecteur, dict):
            continue
        source, cible = _texte(connecteur.get("source")), _texte(connecteur.get("cible"))
        if _cle(source) not in roles or _cle(cible) not in roles:
            constats.append(_constat("COM3", _elements(
                f"connecteur #{index + 1}", source, cible)))
    return constats


def _verifier_com4(modele: dict) -> list[dict]:
    """Un message doit citer des rôles connus et être porté par un connecteur."""
    constats = []
    roles = {_cle(r.get("nom")) for r in _roles_liste(modele) if _cle(r.get("nom"))}
    connecteurs = set()
    for connecteur in _liste(modele.get("connecteurs")):
        if isinstance(connecteur, dict):
            a, b = _cle(connecteur.get("source")), _cle(connecteur.get("cible"))
            connecteurs.add(frozenset((a, b)))
    for index, message in enumerate(_liste(modele.get("messages"))):
        if not isinstance(message, dict):
            continue
        de, vers = _cle(message.get("de")), _cle(message.get("vers"))
        ok_roles = de in roles and vers in roles
        ok_connecteur = frozenset((de, vers)) in connecteurs
        if not (ok_roles and ok_connecteur):
            constats.append(_constat("COM4", _elements(
                f"message {message.get('numero') or index + 1}",
                _texte(message.get("de")), _texte(message.get("vers")))))
    return constats


def _verifier_com5(modele: dict) -> list[dict]:
    constats = []
    for index, message in enumerate(_liste(modele.get("messages"))):
        if isinstance(message, dict) and not _texte(message.get("nom")):
            constats.append(_constat("COM5", [
                f"message {message.get('numero') or index + 1}"]))
    return constats


def _verifier_com6(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, message in enumerate(_liste(modele.get("messages"))):
        if not isinstance(message, dict):
            continue
        numero = _texte(message.get("numero"))
        if (not _NUMERO_COMMUNICATION.match(numero)) or numero in vus:
            constats.append(_constat("COM6", [
                numero or f"message #{index + 1}"]))
        if numero:
            vus.add(numero)
    return constats


def _verifier_com7(modele: dict) -> list[dict]:
    constats = []
    if not _roles_liste(modele):
        constats.append(_constat("COM7", ["rôles"]))
    if not _liste(modele.get("messages")):
        constats.append(_constat("COM7", ["messages"]))
    return constats


# ---------------------------------------------------------------------------
# Diagramme de composants - CMP1 à CMP6
# ---------------------------------------------------------------------------

CODES_COMPOSANTS = ["CMP1", "CMP2", "CMP3", "CMP4", "CMP5", "CMP6"]


def _composants_liste(modele: dict) -> list[dict]:
    return [c for c in _liste(modele.get("composants")) if isinstance(c, dict)]


def _noms_interfaces(composant: dict, champ: str) -> list[str]:
    return [_texte(x) for x in _liste(composant.get(champ))]


def _verifier_cmp1(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, composant in enumerate(_composants_liste(modele)):
        nom = _texte(composant.get("nom"))
        etiquette = _etiquette(nom, f"composant #{index + 1}")
        if not nom:
            constats.append(_constat("CMP1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("CMP1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_cmp2(modele: dict) -> list[dict]:
    """Les noms d'interfaces d'un composant sont non vides et uniques."""
    constats = []
    for composant in _composants_liste(modele):
        vus = set()
        for champ in ("fournit", "requiert"):
            for interface in _noms_interfaces(composant, champ):
                cle = _cle(interface)
                if not cle or cle in vus:
                    constats.append(_constat("CMP2", [
                        _etiquette(composant.get("nom"), "composant"),
                        interface or "interface sans nom",
                    ]))
                if cle:
                    vus.add(cle)
    return constats


def _verifier_cmp3(modele: dict) -> list[dict]:
    """Une dépendance relie deux composants existants et différents."""
    constats = []
    noms = {_cle(c.get("nom")) for c in _composants_liste(modele) if _cle(c.get("nom"))}
    for index, dependance in enumerate(_liste(modele.get("dependances"))):
        if not isinstance(dependance, dict):
            continue
        source, cible = _texte(dependance.get("source")), _texte(dependance.get("cible"))
        if _cle(source) not in noms or _cle(cible) not in noms or _cle(source) == _cle(cible):
            constats.append(_constat("CMP3", _elements(
                f"dépendance #{index + 1}", source, cible)))
    return constats


def _verifier_cmp4(modele: dict) -> list[dict]:
    """Une dépendance doit préciser l'interface par laquelle elle passe."""
    constats = []
    for index, dependance in enumerate(_liste(modele.get("dependances"))):
        if isinstance(dependance, dict) and not _texte(dependance.get("interface")):
            constats.append(_constat("CMP4", _elements(
                f"dépendance #{index + 1}",
                _texte(dependance.get("source")), _texte(dependance.get("cible")))))
    return constats


def _verifier_cmp5(modele: dict) -> list[dict]:
    """L'interface d'une dépendance est fournie par la cible et requise par la source."""
    constats = []
    par_nom = {_cle(c.get("nom")): c for c in _composants_liste(modele)}
    for index, dependance in enumerate(_liste(modele.get("dependances"))):
        if not isinstance(dependance, dict):
            continue
        interface = _texte(dependance.get("interface"))
        if not interface:
            continue
        source = par_nom.get(_cle(dependance.get("source")))
        cible = par_nom.get(_cle(dependance.get("cible")))
        if not source or not cible:
            continue  # CMP3
        fournit = {_cle(x) for x in _noms_interfaces(cible, "fournit")}
        requiert = {_cle(x) for x in _noms_interfaces(source, "requiert")}
        if _cle(interface) not in fournit or _cle(interface) not in requiert:
            constats.append(_constat("CMP5", _elements(
                _texte(dependance.get("source")), _texte(dependance.get("cible")), interface)))
    return constats


def _verifier_cmp6(modele: dict) -> list[dict]:
    """Une interface requise par un composant doit être fournie par au moins un autre."""
    constats = []
    fournies = set()
    for composant in _composants_liste(modele):
        fournies.update(_cle(x) for x in _noms_interfaces(composant, "fournit"))
    for composant in _composants_liste(modele):
        for interface in _noms_interfaces(composant, "requiert"):
            if _cle(interface) and _cle(interface) not in fournies:
                constats.append(_constat("CMP6", _elements(
                    _texte(composant.get("nom")), interface)))
    return constats


# ---------------------------------------------------------------------------
# Diagramme de déploiement - DEP1 à DEP7
# ---------------------------------------------------------------------------

CODES_DEPLOIEMENT = ["DEP1", "DEP2", "DEP3", "DEP4", "DEP5", "DEP6", "DEP7"]
_TYPES_ARTEFACT = {"document", "executable", "fichier", "librairie", "source"}


def _noeuds_liste(modele: dict) -> list[dict]:
    return [n for n in _liste(modele.get("noeuds")) if isinstance(n, dict)]


def _verifier_dep1(modele: dict) -> list[dict]:
    constats = []
    vus = set()
    for index, noeud in enumerate(_noeuds_liste(modele)):
        nom = _texte(noeud.get("nom"))
        etiquette = _etiquette(nom, f"nœud #{index + 1}")
        if not nom:
            constats.append(_constat("DEP1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("DEP1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_dep2(modele: dict) -> list[dict]:
    """Un artefact porte un nom et ne se répète pas dans le même nœud."""
    constats = []
    for noeud in _noeuds_liste(modele):
        vus = set()
        for artefact in _liste(noeud.get("artefacts")):
            if not isinstance(artefact, dict):
                continue
            nom = _texte(artefact.get("nom"))
            etiquette = _etiquette(nom, "artefact sans nom")
            cle = _cle(nom)
            if not nom or (cle and cle in vus):
                constats.append(_constat("DEP2", [etiquette]))
            if cle:
                vus.add(cle)
    return constats


def _verifier_dep3(modele: dict) -> list[dict]:
    constats = []
    for noeud in _noeuds_liste(modele):
        for artefact in _liste(noeud.get("artefacts")):
            if not isinstance(artefact, dict):
                continue
            type_ = _texte(artefact.get("type")).lower()
            if type_ not in _TYPES_ARTEFACT:
                constats.append(_constat("DEP3", _elements(
                    _texte(artefact.get("nom")), type_)))
    return constats


def _verifier_dep4(modele: dict) -> list[dict]:
    constats = []
    noms = {_cle(n.get("nom")) for n in _noeuds_liste(modele) if _cle(n.get("nom"))}
    for index, communication in enumerate(_liste(modele.get("communications"))):
        if not isinstance(communication, dict):
            continue
        source, cible = _texte(communication.get("source")), _texte(communication.get("cible"))
        if _cle(source) not in noms or _cle(cible) not in noms:
            constats.append(_constat("DEP4", _elements(
                f"communication #{index + 1}", source, cible)))
    return constats


def _verifier_dep5(modele: dict) -> list[dict]:
    constats = []
    for index, communication in enumerate(_liste(modele.get("communications"))):
        if isinstance(communication, dict) and not _texte(communication.get("protocole")):
            constats.append(_constat("DEP5", _elements(
                f"communication #{index + 1}",
                communication.get("source"), communication.get("cible"))))
    return constats


def _verifier_dep6(modele: dict) -> list[dict]:
    return [_constat("DEP6", [_etiquette(n.get("nom"), "nœud sans nom")])
            for n in _noeuds_liste(modele) if not _liste(n.get("artefacts"))]


def _verifier_dep7(modele: dict) -> list[dict]:
    return [] if _noeuds_liste(modele) else [_constat("DEP7", ["nœuds"])]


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
    "objets": (
        [_verifier_obj1, _verifier_obj2, _verifier_obj3, _verifier_obj4,
         _verifier_obj5],
        CODES_OBJETS,
    ),
    "communication": (
        [_verifier_com1, _verifier_com2, _verifier_com3, _verifier_com4,
         _verifier_com5, _verifier_com6, _verifier_com7],
        CODES_COMMUNICATION,
    ),
    "composants": (
        [_verifier_cmp1, _verifier_cmp2, _verifier_cmp3, _verifier_cmp4,
         _verifier_cmp5, _verifier_cmp6],
        CODES_COMPOSANTS,
    ),
    "deploiement": (
        [_verifier_dep1, _verifier_dep2, _verifier_dep3, _verifier_dep4,
         _verifier_dep5, _verifier_dep6, _verifier_dep7],
        CODES_DEPLOIEMENT,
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
