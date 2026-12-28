"""Le moteur de règles : le cœur fiable du projet.

L'IA ne décide jamais si un modèle est juste. Elle transforme le texte en
modèle pivot JSON (outils.extraire_modele), puis CES FONCTIONS Python
vérifient le modèle et renvoient des constats. Un même modèle donne toujours
le même résultat.

Codes et gravités : section 8 du cahier des charges v4.0, complétée par les
cours (le cours fait foi) :
  UML    U1 à U10, plus U11 (association n-aire, avertissement) ;
  Merise M1 à M7, plus M8 (propriété en double) et M9 (propriété non élémentaire).

Chaque constat est un dictionnaire avec exactement :
    code               « U4 », « M1 »…
    gravite            « erreur » ou « avertissement »
    elements           liste de noms concernés (classes, attributs, associations…)
    message_technique  texte court venu de hints.json

`outils.verifier_modele(modele)` est le point d'entrée normal ; ce module
expose aussi verifier_uml / verifier_merise pour les tests.

Règle optionnelle : EXIGER_IDENTIFIANT (U10) est désactivée par défaut.
Mettez-la à True si votre cours exige un identifiant dans chaque classe.
"""

from __future__ import annotations

import json
import re
import unicodedata

from nexora_chemins import dossier_ressources

# --- Réglage optionnel demandé par le cahier (U10) ---------------------------
EXIGER_IDENTIFIANT = False

DOSSIER = dossier_ressources()
with open(DOSSIER / "hints.json", encoding="utf-8") as _fichier:
    HINTS = json.load(_fichier)

# Codes figés (sert aux tests et à la documentation)
CODES_UML = ["U1", "U2", "U3", "U4", "U5", "U6", "U7", "U8", "U9", "U10", "U11"]
CODES_MERISE = ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "M9"]
CODES_SENS = ["S1"]


# ---------------------------------------------------------------------------
# Petits outils de texte (accents, casse, espaces)
# ---------------------------------------------------------------------------

def _sans_accents(texte: str) -> str:
    """« Élève » -> « Eleve » ; pour comparer sans se tromper."""
    decompose = unicodedata.normalize("NFKD", texte or "")
    return "".join(c for c in decompose if not unicodedata.combining(c))


def _cle(nom) -> str:
    """Forme comparable d'un nom : minuscules, sans accents ni séparateurs.
    « id_client », « IDClient » et « Id Client » donnent « idclient »."""
    return re.sub(r"[^a-z0-9]", "", _sans_accents(str(nom or "")).lower())


def _texte(valeur) -> str:
    return "" if valeur is None else str(valeur).strip()


def _liste(valeur) -> list:
    if valeur is None:
        return []
    return valeur if isinstance(valeur, list) else [valeur]


def _elements(*valeurs) -> list[str]:
    """Une liste de noms propres, sans doublons ni chaînes vides."""
    resultat = []
    for valeur in valeurs:
        texte = _texte(valeur)
        if texte and texte not in resultat:
            resultat.append(texte)
    return resultat


_CODES_AVERTISSEMENT = {
    "U5", "U6", "U10", "U11", "M5", "M6", "M8", "M9",
    "UC3", "UC5", "SQ3", "SQ5", "SQ7", "SQ8",
    "ET5", "ET6", "AC4", "AC5", "AC6",
    "OBJ5", "COM5", "COM6", "COM7", "CMP4", "CMP6",
    "DEP3", "DEP5", "DEP6", "DEP7",
}


def _constat(code: str, elements: list[str], gravite: str | None = None) -> dict:
    """Construit un constat au format exact du contrat (section 6).

    La gravité vient du code, sauf pour U4 : une multiplicité absente est un
    avertissement (le cours dit qu'elle vaut 1), une multiplicité invalide
    reste une erreur.
    """
    if gravite is None:
        gravite = "avertissement" if code in _CODES_AVERTISSEMENT else "erreur"
    return {
        "code": code,
        "gravite": gravite,
        "elements": elements,
        "message_technique": HINTS[code]["message_technique"],
    }


def _etiquette(nom, secours: str) -> str:
    nom = _texte(nom)
    return nom or secours


def _est_vrai(valeur) -> bool:
    if isinstance(valeur, str):
        return valeur.strip().lower() in {"true", "vrai", "oui", "1"}
    return bool(valeur)


# ---------------------------------------------------------------------------
# UML - U1 à U10
# ---------------------------------------------------------------------------

_MOTS_PLURIELS_TOLERES = {
    "cours", "concours", "parcours", "discours", "secours",
    "prix", "poids", "mois", "pays", "temps", "choix", "croix",
    "avis", "repas", "pas", "sens", "taux", "fonds", "frais",
    "acces", "succes", "proces", "deces", "progres", "exces",
    "devis", "colis", "campus",
}


def _est_pluriel(nom: str) -> bool:
    """Heuristique simple : un nom qui finit par s ou x est probablement au pluriel."""
    n = _sans_accents(_texte(nom)).lower()
    if len(n) < 4 or n in _MOTS_PLURIELS_TOLERES:
        return False
    return n.endswith("s") or n.endswith("x")


def _nom_classe_valide(nom: str) -> bool:
    """U1 : majuscule initiale, singulier, sans espace ni accent, explicite."""
    nom = _texte(nom)
    if len(nom) < 2:
        return False
    if not nom[0].isupper():
        return False
    # Lettres ASCII, chiffres et souligné uniquement (pas d'espace ni d'accent).
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", nom):
        return False
    if _est_pluriel(nom):
        return False
    return True


def _verifier_u1(modele: dict) -> list[dict]:
    """Nom de classe valide : majuscule initiale, singulier, sans doublon, explicite."""
    constats = []
    vus = set()
    for index, classe in enumerate(_liste(modele.get("classes"))):
        if not isinstance(classe, dict):
            continue
        nom = _texte(classe.get("nom"))
        etiquette = _etiquette(nom, f"classe #{index + 1}")
        if not _nom_classe_valide(nom):
            constats.append(_constat("U1", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus:
            constats.append(_constat("U1", [etiquette]))
        if cle:
            vus.add(cle)
    return constats


def _verifier_u2(modele: dict) -> list[dict]:
    """Chaque classe non abstraite a au moins un attribut."""
    constats = []
    for index, classe in enumerate(_liste(modele.get("classes"))):
        if not isinstance(classe, dict):
            continue
        nom = _etiquette(classe.get("nom"), f"classe #{index + 1}")
        if not _est_vrai(classe.get("abstraite")) and not _liste(classe.get("attributs")):
            constats.append(_constat("U2", [nom]))
    return constats


def _verifier_u3(modele: dict) -> list[dict]:
    """Chaque association relie au moins deux extrémités vers des classes qui existent."""
    constats = []
    classes = _liste(modele.get("classes"))
    noms = {_cle(c.get("nom")) for c in classes if isinstance(c, dict) and _cle(c.get("nom"))}
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        nom = _etiquette(association.get("nom"), f"association #{index + 1}")
        extremites = _liste(association.get("extremites"))
        if len(extremites) < 2:
            constats.append(_constat("U3", [nom]))
        for extremite in extremites:
            if not isinstance(extremite, dict):
                continue
            classe = _texte(extremite.get("classe"))
            if _cle(classe) not in noms:
                constats.append(_constat("U3", _elements(nom, classe or "(classe manquante)")))
    return constats


def _multiplicite_valide(multiplicite) -> bool:
    """Formes acceptées (section 7) : 1, 0..1, *, 0..*, 1..*, n, n..m."""
    m = _texte(multiplicite)
    if not m:
        return False
    if m in {"*", "n"}:
        return True
    if re.fullmatch(r"\d+", m):
        return True
    if m == "n..m":
        return True
    resultat = re.fullmatch(r"(\d+)\.\.(\d+|\*)", m)
    if resultat:
        if resultat.group(2) == "*":
            return True
        return int(resultat.group(1)) <= int(resultat.group(2))
    return False


def _verifier_u4(modele: dict) -> list[dict]:
    """Chaque extrémité porte une multiplicité valide (liste de la section 7)."""
    constats = []
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        nom = _etiquette(association.get("nom"), f"association #{index + 1}")
        for extremite in _liste(association.get("extremites")):
            if not isinstance(extremite, dict):
                continue
            multiplicite = extremite.get("multiplicite")
            classe = _texte(extremite.get("classe")) or "classe inconnue"
            if not _texte(multiplicite):
                # Cours : « En l'absence de spécification, la cardinalité vaut 1. »
                constats.append(_constat("U4", _elements(nom, classe),
                                         gravite="avertissement"))
            elif not _multiplicite_valide(multiplicite):
                constats.append(_constat("U4", _elements(nom, classe),
                                         gravite="erreur"))
    return constats


def _verifier_u5(modele: dict) -> list[dict]:
    """Chaque association a un nom (verbe ou rôle), sans doublon."""
    constats = []
    vus = set()
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        nom = _texte(association.get("nom"))
        etiquette = _etiquette(nom, f"association #{index + 1}")
        if not nom:
            constats.append(_constat("U5", [etiquette]))
            continue
        cle = nom.casefold()
        if cle in vus:
            constats.append(_constat("U5", [etiquette]))
        vus.add(cle)
    return constats


_MOTS_ATTRIBUT_ASSOCIATION = (
    "date", "quantite", "prix", "montant", "note", "heure", "statut",
)


def _attribut_association_typique(nom: str) -> bool:
    """Heuristique U6/M5 : date, quantité, prix, montant, note, heure, statut."""
    n = _sans_accents(_texte(nom)).lower()
    return any(mot in n for mot in _MOTS_ATTRIBUT_ASSOCIATION)


def _verifier_u6(modele: dict) -> list[dict]:
    """Plusieurs-à-plusieurs sans classe d'association + attribut typique d'association."""
    constats = []
    classes = {_cle(c.get("nom")): c for c in _liste(modele.get("classes")) if isinstance(c, dict)}
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        nom = _etiquette(association.get("nom"), f"association #{index + 1}")
        classe_association = association.get("classe_association")
        if isinstance(classe_association, dict) and _texte(classe_association.get("nom")):
            continue  # il y a déjà une classe d'association : pas de problème
        extremites = _liste(association.get("extremites"))
        if len(extremites) != 2:
            continue
        if not all(isinstance(e, dict) and "*" in _texte(e.get("multiplicite"))
                   for e in extremites):
            continue  # ce n'est pas un plusieurs-à-plusieurs aux deux bouts
        for extremite in extremites:
            classe = classes.get(_cle(extremite.get("classe")))
            if not classe:
                continue
            for attribut in _liste(classe.get("attributs")):
                if isinstance(attribut, dict) and _attribut_association_typique(attribut.get("nom")):
                    constats.append(_constat(
                        "U6",
                        _elements(nom, classe.get("nom"), attribut.get("nom")),
                    ))
    return constats


def _verifier_u7(modele: dict) -> list[dict]:
    """Héritage valide : la classe mère existe, pas de cycle, pas d'héritage de soi-même."""
    constats = []
    classes = [c for c in _liste(modele.get("classes")) if isinstance(c, dict)]
    par_cle = {}
    for index, classe in enumerate(classes):
        cle = _cle(classe.get("nom"))
        if cle:
            par_cle[cle] = classe

    parents = {}
    for cle, classe in par_cle.items():
        parent = _texte(classe.get("parent"))
        nom_classe = _texte(classe.get("nom"))
        if parent and _cle(parent) == cle:
            constats.append(_constat("U7", [nom_classe]))
            parents[cle] = None  # évite de signaler en plus un cycle
            continue
        if parent and _cle(parent) not in par_cle:
            constats.append(_constat("U7", _elements(nom_classe, parent)))
            parents[cle] = None
            continue
        parents[cle] = _cle(parent) or None

    # Détection des cycles (état 1 = en cours, 2 = terminé)
    etat = {}

    for depart in par_cle:
        if etat.get(depart, 0):
            continue
        chemin = []
        courant = depart
        while courant and etat.get(courant, 0) == 0:
            etat[courant] = 1
            chemin.append(courant)
            courant = parents.get(courant)
        if courant and etat.get(courant) == 1:
            boucle = chemin[chemin.index(courant):]
            constats.append(_constat(
                "U7", [par_cle[c].get("nom") for c in boucle]
            ))
        for c in chemin:
            etat[c] = 2

    return constats


def _verifier_u8(modele: dict) -> list[dict]:
    """Composition/agrégation : tout ≠ partie ; en composition, multiplicité côté tout = 1 ou 0..1."""
    constats = []
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        type_association = _texte(association.get("type")).lower()
        if type_association not in {"composition", "agregation"}:
            continue
        nom = _etiquette(association.get("nom"), f"association #{index + 1}")
        extremites = _liste(association.get("extremites"))
        if len(extremites) < 2:
            continue
        premiere = extremites[0] if isinstance(extremites[0], dict) else {}
        seconde = extremites[1] if isinstance(extremites[1], dict) else {}
        nom_tout = _texte(premiere.get("classe"))
        nom_partie = _texte(seconde.get("classe"))
        if _cle(nom_tout) == _cle(nom_partie):
            constats.append(_constat("U8", [nom]))
            continue
        if type_association == "composition":
            multiplicite = _texte(premiere.get("multiplicite"))
            if multiplicite not in {"1", "0..1"}:
                constats.append(_constat("U8", [nom]))
    return constats


def _cle_etrangere_deguisee(nom_attribut, nom_classe, noms_classes) -> str | None:
    """Cherche une autre classe dont l'identifiant est recopié dans un attribut.

    Exemples : id_client ou clientId dans Commande alors que Client existe.
    On ignore l'identifiant de la classe elle-même (id_client dans Client).
    """
    n = _cle(nom_attribut)
    courante = _cle(nom_classe)
    for autre in noms_classes:
        a = _cle(autre)
        if not a or a == courante or len(a) < 3:
            continue
        for marque in ("id", "num", "code"):
            # IDClient, id_client, NumCli, CodeCla… (préfixe, éventuellement abrégé)
            if n.startswith(marque):
                reste = n[len(marque):]
                if len(reste) >= 3 and (a.startswith(reste) or reste.startswith(a)):
                    return _texte(autre)
            # clientId, client_id, codeClient…
            if n.endswith(marque):
                reste = n[:-len(marque)]
                if len(reste) >= 3 and (a.startswith(reste) or reste.startswith(a)):
                    return _texte(autre)
    return None


def _verifier_u9(modele: dict) -> list[dict]:
    """Pas de clé étrangère déguisée dans une classe UML.

    On exclut les classes de la même hiérarchie d'héritage : id_compte dans
    Compte ne devient pas une clé étrangère simplement parce qu'une classe
    CompteEpargne hérite de Compte.
    """
    constats = []
    classes = [c for c in _liste(modele.get("classes")) if isinstance(c, dict)]
    noms_classes = [_texte(c.get("nom")) for c in classes if _texte(c.get("nom"))]
    parents = {_cle(c.get("nom")): _cle(c.get("parent")) for c in classes if _texte(c.get("nom"))}

    def _descend_de(nom_cle, ancetre_cle):
        courant = nom_cle
        vus = set()
        while courant and courant not in vus:
            vus.add(courant)
            parent = parents.get(courant)
            if parent == ancetre_cle:
                return True
            if not parent or parent == courant:
                break
            courant = parent
        return False

    for classe in classes:
        nom_classe = _texte(classe.get("nom"))
        cle_classe = _cle(nom_classe)
        noms_candidates = [
            autre for autre in noms_classes
            if _cle(autre) != cle_classe
            and not _descend_de(_cle(autre), cle_classe)
            and not _descend_de(cle_classe, _cle(autre))
        ]
        for attribut in _liste(classe.get("attributs")):
            if not isinstance(attribut, dict):
                continue
            nom_attribut = _texte(attribut.get("nom"))
            if _cle_etrangere_deguisee(nom_attribut, nom_classe, noms_candidates):
                constats.append(_constat("U9", _elements(nom_classe, nom_attribut)))
    return constats


def _attribut_identifiant_uml(nom: str) -> bool:
    """Heuristique U10 : un attribut qui commence ou finit par « id »."""
    n = _cle(nom)
    return bool(n) and (n == "id" or n.startswith("id") or n.endswith("id"))


def _classe_a_un_identifiant(nom_cle: str, par_cle: dict, vus=None) -> bool:
    if not nom_cle or nom_cle not in par_cle:
        return False
    vus = set() if vus is None else vus
    if nom_cle in vus:
        return False
    vus.add(nom_cle)
    classe = par_cle[nom_cle]
    if any(isinstance(a, dict) and _attribut_identifiant_uml(a.get("nom"))
           for a in _liste(classe.get("attributs"))):
        return True
    parent = _cle(classe.get("parent"))
    if parent in par_cle:
        return _classe_a_un_identifiant(parent, par_cle, vus)
    return False


def _verifier_u10(modele: dict) -> list[dict]:
    """Règle optionnelle (EXIGER_IDENTIFIANT) : identifiant dans chaque classe."""
    if not EXIGER_IDENTIFIANT:
        return []
    constats = []
    classes = [c for c in _liste(modele.get("classes")) if isinstance(c, dict)]
    par_cle = {_cle(c.get("nom")): c for c in classes if _cle(c.get("nom"))}
    for classe in classes:
        nom = _texte(classe.get("nom"))
        if not _classe_a_un_identifiant(_cle(nom), par_cle):
            constats.append(_constat("U10", [nom or "classe sans nom"]))
    return constats


def _verifier_u11(modele: dict) -> list[dict]:
    """Association n-aire (plus de deux classes) : le cours la dit peu fréquente."""
    constats = []
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        extremites = _liste(association.get("extremites"))
        if len(extremites) > 2:
            nom = _etiquette(association.get("nom"), f"association #{index + 1}")
            constats.append(_constat("U11", [nom]))
    return constats


# ---------------------------------------------------------------------------
# Merise - M1 à M7
# ---------------------------------------------------------------------------

def _verifier_m1(modele: dict) -> list[dict]:
    """Chaque entité a un identifiant."""
    constats = []
    for index, entite in enumerate(_liste(modele.get("entites"))):
        if not isinstance(entite, dict):
            continue
        nom = _etiquette(entite.get("nom"), f"entité #{index + 1}")
        if not any(isinstance(a, dict) and _est_vrai(a.get("identifiant"))
                   for a in _liste(entite.get("attributs"))):
            constats.append(_constat("M1", [nom]))
    return constats


def _verifier_m2(modele: dict) -> list[dict]:
    """Chaque entité a au moins un attribut en plus de l'identifiant."""
    constats = []
    for index, entite in enumerate(_liste(modele.get("entites"))):
        if not isinstance(entite, dict):
            continue
        nom = _etiquette(entite.get("nom"), f"entité #{index + 1}")
        autres = [a for a in _liste(entite.get("attributs"))
                  if not (isinstance(a, dict) and _est_vrai(a.get("identifiant")))]
        if not autres:
            constats.append(_constat("M2", [nom]))
    return constats


def _verifier_m3(modele: dict) -> list[dict]:
    """Chaque association relie au moins deux pattes vers des entités qui existent."""
    constats = []
    entites = _liste(modele.get("entites"))
    noms = {_cle(e.get("nom")) for e in entites if isinstance(e, dict) and _cle(e.get("nom"))}
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        nom = _etiquette(association.get("nom"), f"association #{index + 1}")
        pattes = _liste(association.get("pattes"))
        if len(pattes) < 2:
            constats.append(_constat("M3", [nom]))
        for patte in pattes:
            if not isinstance(patte, dict):
                continue
            entite = _texte(patte.get("entite"))
            if _cle(entite) not in noms:
                constats.append(_constat("M3", _elements(nom, entite or "(entité manquante)")))
    return constats


def _cardinalite_valide(cardinalite) -> bool:
    """Formes acceptées (section 7) : 0,1 / 1,1 / 0,N / 1,N."""
    c = _texte(cardinalite).replace(" ", "").upper()
    return c in {"0,1", "1,1", "0,N", "1,N"}


def _verifier_m4(modele: dict) -> list[dict]:
    """Chaque patte porte une cardinalité valide."""
    constats = []
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        nom = _etiquette(association.get("nom"), f"association #{index + 1}")
        for patte in _liste(association.get("pattes")):
            if not isinstance(patte, dict):
                continue
            if not _cardinalite_valide(patte.get("cardinalite")):
                entite = _texte(patte.get("entite")) or "entité inconnue"
                constats.append(_constat("M4", _elements(nom, entite)))
    return constats


def _pattes_toutes_plusieurs(association: dict) -> bool:
    """Vrai si toutes les pattes de l'association ont un maximum N (0,N ou 1,N)."""
    pattes = _liste(association.get("pattes"))
    if len(pattes) < 2:
        return False
    for patte in pattes:
        cardinalite = _texte(patte.get("cardinalite") if isinstance(patte, dict) else "")
        if not cardinalite.replace(" ", "").upper().endswith("N"):
            return False
    return True


def _attribut_semble_venir_de_l_association(nom_attribut: str,
                                             associations) -> bool:
    """Regroupe les indices heuristiques de M5 (sans crier au loup trop fort).

    Un attribut « date_emprunt » dans Livre, avec une association Emprunter :
    la racine « emprunt » se retrouve dans le nom de l'association. En revanche
    un « prixUnitaire » dans Produit ou un « date_commande » dans Commande ne
    partagent rien avec le nom de leur association : on ne les signale pas.
    Une quantité dans une association plusieurs-à-plusieurs reste signalée.
    """
    n = _cle(nom_attribut)
    if not n:
        return False
    for association in associations:
        nom_assoc = _cle(association.get("nom"))
        for mot in _MOTS_ATTRIBUT_ASSOCIATION:
            if mot not in n:
                continue
            reste = n.replace(mot, "", 1)
            if len(reste) >= 4 and nom_assoc and (
                    nom_assoc.startswith(reste) or reste.startswith(nom_assoc)):
                return True
            if reste == "" and mot == "quantite" and _pattes_toutes_plusieurs(association):
                return True
    return False


def _verifier_m5(modele: dict) -> list[dict]:
    """Heuristique : une propriété qui dépend de plusieurs entités irait dans l'association.

    On ne signale que si le nom de l'attribut partage une racine avec
    l'association concernée (date_emprunt / Emprunter), ou une quantité dans une
    association plusieurs-à-plusieurs. C'est volontairement prudent : M5 est un
    avertissement et ne doit pas crier au loup sur un prix unitaire de Produit.
    """
    constats = []
    entites = [e for e in _liste(modele.get("entites")) if isinstance(e, dict)]
    associations = [a for a in _liste(modele.get("associations")) if isinstance(a, dict)]

    for entite in entites:
        nom_entite = _texte(entite.get("nom"))
        cle_entite = _cle(nom_entite)
        assoc_entite = []
        for association in associations:
            pattes = _liste(association.get("pattes"))
            if len(pattes) >= 2 and any(
                    isinstance(p, dict) and _cle(p.get("entite")) == cle_entite
                    for p in pattes):
                assoc_entite.append(association)
        if not assoc_entite:
            continue
        for attribut in _liste(entite.get("attributs")):
            if not isinstance(attribut, dict):
                continue
            nom_attribut = _texte(attribut.get("nom"))
            if _est_vrai(attribut.get("identifiant")):
                continue
            if _attribut_semble_venir_de_l_association(nom_attribut, assoc_entite):
                constats.append(_constat("M5", _elements(nom_entite, nom_attribut)))
    return constats


_VERBES_IRREGULIERS = {
    "etre", "avoir", "faire", "aller", "dire", "prendre", "mettre", "voir",
    "savoir", "pouvoir", "vouloir", "venir", "devoir", "recevoir", "ecrire",
    "lire", "boire", "croire", "naitre", "mourir", "partir", "sentir",
    "servir", "sortir", "dormir", "courir", "tenir", "obtenir", "devenir",
    "revenir", "vivre", "suivre", "connaitre", "plaire", "taire", "resoudre",
    "coudre", "moudre", "perdre", "rendre", "vendre", "attendre", "entendre",
    "repondre", "rompre", "conclure", "inclure", "exclure", "produire",
    "conduire", "construire", "detruire", "traduire", "cuire", "fuir",
    "mentir", "offrir", "ouvrir", "couvrir", "souffrir", "decouvrir",
    "recueillir", "cueillir", "accueillir",
}


def _ressemble_a_un_verbe(nom: str) -> bool:
    """Heuristique M6 : un infinitif français finit par er, ir, re ou oir."""
    n = _sans_accents(_texte(nom)).lower().strip()
    if not n:
        return False
    premier = n.split()[0]
    return premier in _VERBES_IRREGULIERS or premier.endswith(("er", "ir", "re", "oir"))


def _verifier_m6(modele: dict) -> list[dict]:
    """Noms explicites et sans doublon : entité et propriété au singulier, association verbale."""
    constats = []
    # Le cours : « un nom de propriété doit toujours être au singulier ».
    for entite in _liste(modele.get("entites")):
        if not isinstance(entite, dict):
            continue
        for attribut in _liste(entite.get("attributs")):
            if isinstance(attribut, dict) and _est_pluriel(attribut.get("nom")):
                constats.append(_constat("M6", _elements(attribut.get("nom"))))
    for association in _liste(modele.get("associations")):
        if not isinstance(association, dict):
            continue
        for attribut in _liste(association.get("attributs")):
            if isinstance(attribut, dict) and _est_pluriel(attribut.get("nom")):
                constats.append(_constat("M6", _elements(attribut.get("nom"))))
    vus_entites = set()
    for index, entite in enumerate(_liste(modele.get("entites"))):
        if not isinstance(entite, dict):
            continue
        nom = _texte(entite.get("nom"))
        etiquette = _etiquette(nom, f"entité #{index + 1}")
        if not nom or len(nom) < 2 or _est_pluriel(nom):
            constats.append(_constat("M6", [etiquette]))
        cle = _cle(nom)
        if cle and cle in vus_entites:
            constats.append(_constat("M6", [etiquette]))
        if cle:
            vus_entites.add(cle)

    vus_associations = set()
    for index, association in enumerate(_liste(modele.get("associations"))):
        if not isinstance(association, dict):
            continue
        nom = _texte(association.get("nom"))
        etiquette = _etiquette(nom, f"association #{index + 1}")
        if not nom or not _ressemble_a_un_verbe(nom):
            constats.append(_constat("M6", [etiquette]))
        cle = nom.casefold()
        if cle and cle in vus_associations:
            constats.append(_constat("M6", [etiquette]))
        if cle:
            vus_associations.add(cle)
    return constats


def _verifier_m7(modele: dict) -> list[dict]:
    """Pas de clé étrangère dans un MCD."""
    constats = []
    entites = [e for e in _liste(modele.get("entites")) if isinstance(e, dict)]
    noms_entites = [_texte(e.get("nom")) for e in entites if _texte(e.get("nom"))]
    for entite in entites:
        nom_entite = _texte(entite.get("nom"))
        for attribut in _liste(entite.get("attributs")):
            if not isinstance(attribut, dict):
                continue
            nom_attribut = _texte(attribut.get("nom"))
            if _cle_etrangere_deguisee(nom_attribut, nom_entite, noms_entites):
                constats.append(_constat("M7", _elements(nom_entite, nom_attribut)))
    return constats


def _proprietes_du_mcd(modele: dict):
    """Rend (nom de propriété, endroit) pour toutes les propriétés du MCD."""
    for entite in _liste(modele.get("entites")):
        if not isinstance(entite, dict):
            continue
        for attribut in _liste(entite.get("attributs")):
            if isinstance(attribut, dict):
                yield _texte(attribut.get("nom")), "entité " + _texte(entite.get("nom"))
    for association in _liste(modele.get("associations")):
        if not isinstance(association, dict):
            continue
        for attribut in _liste(association.get("attributs")):
            if isinstance(attribut, dict):
                yield (_texte(attribut.get("nom")),
                       "association " + (_texte(association.get("nom")) or "(sans nom)"))


def _verifier_m8(modele: dict) -> list[dict]:
    """Une propriété ne peut pas apparaître plusieurs fois dans tout le MCD (cours)."""
    constats = []
    vus = {}
    for nom, endroit in _proprietes_du_mcd(modele):
        cle = _cle(nom)
        if not cle:
            continue
        if cle in vus:
            constats.append(_constat("M8", _elements(nom, vus[cle], endroit)))
        else:
            vus[cle] = endroit
    return constats


_NON_ELEMENTAIRE = re.compile(
    r"adresse|nomcomplet|montanttotal|nombrede|anciennete|^age$|total"
)


def _verifier_m9(modele: dict) -> list[dict]:
    """Heuristique M9 : propriété composée (adresse) ou calculée (montant total)."""
    constats = []
    for nom, endroit in _proprietes_du_mcd(modele):
        if _NON_ELEMENTAIRE.search(_cle(nom)):
            constats.append(_constat("M9", _elements(nom, endroit)))
    return constats


# ---------------------------------------------------------------------------
# Assemblage, tri, points d'entrée
# ---------------------------------------------------------------------------

REGLES_UML = {
    "U1": _verifier_u1, "U2": _verifier_u2, "U3": _verifier_u3,
    "U4": _verifier_u4, "U5": _verifier_u5, "U6": _verifier_u6,
    "U7": _verifier_u7, "U8": _verifier_u8, "U9": _verifier_u9,
    "U10": _verifier_u10, "U11": _verifier_u11,
}

REGLES_MERISE = {
    "M1": _verifier_m1, "M2": _verifier_m2, "M3": _verifier_m3,
    "M4": _verifier_m4, "M5": _verifier_m5, "M6": _verifier_m6,
    "M7": _verifier_m7, "M8": _verifier_m8, "M9": _verifier_m9,
}


def _trier_et_dedoublonner(constats: list[dict]) -> list[dict]:
    """Erreurs d'abord, puis par code, puis par éléments ; supprime les doublons."""
    vus = set()
    uniques = []
    for constat in constats:
        signature = (constat["code"], tuple(constat["elements"]))
        if signature not in vus:
            vus.add(signature)
            uniques.append(constat)

    def cle_tri(constat):
        chiffres = re.sub(r"\D", "", constat["code"]) or "0"
        return (0 if constat["gravite"] == "erreur" else 1,
                constat["code"][0], int(chiffres), constat["elements"])

    return sorted(uniques, key=cle_tri)


def verifier_uml(modele: dict) -> list[dict]:
    """Applique toutes les règles UML U1 à U11."""
    constats = []
    for fonction in REGLES_UML.values():
        constats.extend(fonction(modele))
    return _trier_et_dedoublonner(constats)


def verifier_merise(modele: dict) -> list[dict]:
    """Applique toutes les règles Merise M1 à M9."""
    constats = []
    for fonction in REGLES_MERISE.values():
        constats.extend(fonction(modele))
    return _trier_et_dedoublonner(constats)


def verifier(modele: dict) -> list[dict]:
    """Choisit le jeu de règles selon la clé methode du modèle."""
    if not isinstance(modele, dict):
        raise ValueError("Le modèle doit être un dictionnaire JSON.")
    methode = _texte(modele.get("methode")).lower()
    if methode == "uml":
        type_ = _texte(modele.get("type_diagramme") or "classes").lower()
        if type_ == "classes":
            return verifier_uml(modele)
        from regles_autres_uml import verifier_autre_uml
        return verifier_autre_uml(modele)
    if methode == "merise":
        return verifier_merise(modele)
    raise ValueError("La clé « methode » doit valoir « uml » ou « merise ».")
