"""L'Agent Mentor de Conception : orchestration en Python (cahier v4.0, §10).

Deux modes, un seul code :

  * Mode autonome : audit_automatique(description, methode, niveau, on_etape)
    enchaîne tout seul extraction -> vérification -> diagramme -> indices ->
    recherche dans les cours -> rapport. Il ne pose aucune question.

  * Mode mentor : la mémoire de session (dictionnaire) traverse les états
    CLARIFIER -> MODELISER -> VERIFIER -> MENTORER -> BILAN.
    envoyer_message(session, texte) fait avancer la boucle.

La mémoire de session contient les clés FIGÉES de la section 6 :
    methode, niveau_etudiant, etat, modele, erreurs, niveau_indice, essais,
    notions_maitrisees, notions_a_revoir, nb_indices_utilises, historique, journal
Elle contient aussi quelques clés internes préfixées « _ » (sujet, questions
posées, compréhension en attente) : elles ne changent aucun contrat.

La fonction repondre() de l'agent de départ est conservée (le notebook
demarrage.ipynb l'importe).
"""

from __future__ import annotations

import json
import re

import llm
import outils
from outils import ErreurExtraction
from prompts import (
    CONSIGNE_APRES_BILAN,
    CONSIGNE_CLARIFICATION,
    CONSIGNE_COMPREHENSION,
    CONSIGNE_HORS_SUJET,
    CONSIGNE_JURY_EVALUATION,
    CONSIGNE_JURY_QUESTIONS,
    CONSIGNE_PLAN_DEPART,
    CONSIGNE_QUESTION_MENTOR,
    CONSIGNE_RAPPORT,
    PROMPT_AGENT,
    PROMPT_SYSTEME,
    SCHEMAS_OUTILS,
    prompt_systeme_mentor,
)

ETATS = ("CLARIFIER", "MODELISER", "VERIFIER", "MENTORER", "BILAN")
NIVEAUX = ("L1", "L2", "L3")


# ---------------------------------------------------------------------------
# Petits utilitaires
# ---------------------------------------------------------------------------

def _texte(valeur) -> str:
    return "" if valeur is None else str(valeur).strip()


def _normaliser_methode(methode) -> str:
    m = _texte(methode).lower()
    if m in {"mcd", "merise", "merise (mcd)"}:
        return "merise"
    if m == "uml":
        return "uml"
    raise ValueError("La méthode doit valoir « uml » ou « merise ».")


def _normaliser_niveau(niveau) -> str:
    n = _texte(niveau).upper()
    if n in {"1", "L1"}:
        return "L1"
    if n in {"2", "L2"}:
        return "L2"
    if n in {"3", "L3"}:
        return "L3"
    raise ValueError("Le niveau doit valoir « L1 », « L2 » ou « L3 ».")


def verifier_acces_niveau(methode: str, niveau_etudiant: str) -> None:
    """Les cours de UML commencent en L2 : un étudiant de L1 n'y a pas accès."""
    if methode == "uml" and niveau_etudiant == "L1":
        raise ValueError(
            "UML est enseigné en L2 et L3 : en L1, choisis la méthode Merise (MCD)."
        )


def _modele_vide(methode: str, type_diagramme: str = "classes") -> dict:
    """Un modèle vide, au bon format, pour une session qui n'a pas encore de modèle."""
    if methode == "uml":
        type_ = outils._normaliser_type_uml(type_diagramme)
        if type_ == "cas_utilisation":
            return {"methode": "uml", "type_diagramme": type_, "systeme": "",
                    "acteurs": [], "cas_utilisation": [], "associations": [],
                    "relations": []}
        if type_ == "sequence":
            return {"methode": "uml", "type_diagramme": type_, "nom": "",
                    "participants": [], "messages": [], "fragments": []}
        if type_ == "etats":
            return {"methode": "uml", "type_diagramme": type_, "nom": "",
                    "classe": "", "etats": [], "initial": "", "finaux": [],
                    "transitions": []}
        if type_ == "activite":
            return {"methode": "uml", "type_diagramme": type_, "nom": "",
                    "noeuds": [], "transitions": []}
        if type_ == "objets":
            return {"methode": "uml", "type_diagramme": type_, "nom": "",
                    "objets": [], "liens": []}
        if type_ == "communication":
            return {"methode": "uml", "type_diagramme": type_, "nom": "",
                    "roles": [], "connecteurs": [], "messages": []}
        if type_ == "composants":
            return {"methode": "uml", "type_diagramme": type_, "nom": "",
                    "composants": [], "dependances": []}
        if type_ == "deploiement":
            return {"methode": "uml", "type_diagramme": type_, "nom": "",
                    "noeuds": [], "communications": []}
        return {"methode": "uml", "type_diagramme": "classes",
                "classes": [], "associations": []}
    return {"methode": "merise", "entites": [], "associations": []}


def _type_diagramme(modele: dict) -> str:
    if not isinstance(modele, dict) or modele.get("methode") != "uml":
        return "classes"
    return _texte(modele.get("type_diagramme") or "classes")


def _modele_est_vide(modele: dict) -> bool:
    if not isinstance(modele, dict):
        return True
    if modele.get("methode") == "uml":
        type_ = _type_diagramme(modele)
        if type_ == "cas_utilisation":
            return not (_liste(modele.get("acteurs"))
                        or _liste(modele.get("cas_utilisation")))
        if type_ == "sequence":
            return not (_liste(modele.get("participants"))
                        or _liste(modele.get("messages")))
        if type_ == "etats":
            return not _liste(modele.get("etats"))
        if type_ == "activite":
            return not _liste(modele.get("noeuds"))
        if type_ == "objets":
            return not _liste(modele.get("objets"))
        if type_ == "communication":
            return not (_liste(modele.get("roles")) or _liste(modele.get("messages")))
        if type_ == "composants":
            return not _liste(modele.get("composants"))
        if type_ == "deploiement":
            return not _liste(modele.get("noeuds"))
        return not _liste(modele.get("classes"))
    return not _liste(modele.get("entites"))


def _liste(valeur) -> list:
    if valeur is None:
        return []
    return valeur if isinstance(valeur, list) else [valeur]


def _resume_modele(modele: dict) -> str:
    if modele.get("methode") == "uml":
        type_ = _type_diagramme(modele)
        if type_ == "cas_utilisation":
            return (f"{len(_liste(modele.get('acteurs')))} acteur(s), "
                    f"{len(_liste(modele.get('cas_utilisation')))} cas d'utilisation, "
                    f"{len(_liste(modele.get('associations')))} association(s) et "
                    f"{len(_liste(modele.get('relations')))} relation(s)")
        if type_ == "sequence":
            return (f"{len(_liste(modele.get('participants')))} participant(s), "
                    f"{len(_liste(modele.get('messages')))} message(s) et "
                    f"{len(_liste(modele.get('fragments')))} fragment(s)")
        if type_ == "etats":
            return (f"{len(_liste(modele.get('etats')))} état(s) et "
                    f"{len(_liste(modele.get('transitions')))} transition(s)")
        if type_ == "activite":
            return (f"{len(_liste(modele.get('noeuds')))} nœud(s) et "
                    f"{len(_liste(modele.get('transitions')))} transition(s)")
        if type_ == "objets":
            return (f"{len(_liste(modele.get('objets')))} objet(s) et "
                    f"{len(_liste(modele.get('liens')))} lien(s)")
        if type_ == "communication":
            return (f"{len(_liste(modele.get('roles')))} rôle(s), "
                    f"{len(_liste(modele.get('connecteurs')))} connecteur(s) et "
                    f"{len(_liste(modele.get('messages')))} message(s)")
        if type_ == "composants":
            return (f"{len(_liste(modele.get('composants')))} composant(s) et "
                    f"{len(_liste(modele.get('dependances')))} dépendance(s)")
        if type_ == "deploiement":
            return (f"{len(_liste(modele.get('noeuds')))} nœud(s) et "
                    f"{len(_liste(modele.get('communications')))} communication(s)")
        return (f"{len(modele.get('classes', []))} classe(s) et "
                f"{len(modele.get('associations', []))} association(s)")
    return (f"{len(modele.get('entites', []))} entité(s) et "
            f"{len(modele.get('associations', []))} association(s)")


def _compter(erreurs: list[dict]) -> tuple[int, int]:
    erreurs_reelles = sum(1 for e in erreurs if e.get("gravite") == "erreur")
    avertissements = sum(1 for e in erreurs if e.get("gravite") != "erreur")
    return erreurs_reelles, avertissements


def _cle_erreur(erreur: dict) -> str:
    """Clé stable d'une erreur : code + éléments concernés."""
    elements = erreur.get("elements") or []
    if isinstance(elements, str):
        elements = [elements]
    return "|".join([_texte(erreur.get("code"))] + [_texte(x) for x in elements])


def _ajouter_historique(session: dict, role: str, contenu: str) -> None:
    session.setdefault("historique", []).append({"role": role, "content": contenu[:2000]})
    session["historique"] = session["historique"][-10:]  # dix derniers messages


# ---------------------------------------------------------------------------
# Mémoire de session (clés figées par le cahier, + quelques clés _ internes)
# ---------------------------------------------------------------------------

def nouvelle_session(methode: str = "uml", niveau_etudiant: str = "L2",
                     type_diagramme: str = "classes") -> dict:
    """Crée le dictionnaire de mémoire d'une session, avec les clés du contrat.

    type_diagramme vaut « classes » par défaut ; pour UML on peut aussi choisir
    « cas_utilisation », « sequence », « etats » ou « activite ».
    """
    methode = _normaliser_methode(methode)
    niveau_etudiant = _normaliser_niveau(niveau_etudiant)
    verifier_acces_niveau(methode, niveau_etudiant)
    if methode == "uml":
        type_diagramme = outils._normaliser_type_uml(type_diagramme)
        types_connus = {"classes", "cas_utilisation", "sequence", "etats", "activite",
                        "objets", "communication", "composants", "deploiement"}
        if type_diagramme not in types_connus:
            raise ValueError("Type de diagramme UML inconnu.")
    else:
        type_diagramme = "mcd"
    return {
        "type_diagramme": type_diagramme,
        # --- clés figées (section 6) ---
        "methode": methode,
        "niveau_etudiant": niveau_etudiant,
        "etat": "CLARIFIER",
        "modele": None,
        "erreurs": [],
        "niveau_indice": {},       # clé d'erreur -> niveau courant (1 à 4)
        "essais": {},              # clé d'erreur -> nombre d'échecs
        "notions_maitrisees": [],
        "notions_a_revoir": [],
        "nb_indices_utilises": 0,
        "historique": [],          # dix derniers messages
        "journal": [],             # actions de l'agent (mode autonome)
        # --- clés internes (préfixées _) ---
        "_sujet": "",
        "_questions_posees": False,
        "_comprehension": None,    # {"code", "notion", "cle"} quand on attend une explication
        "_enonce": "",
        "_regles_gestion": None,   # None = pas encore demandé ; [] = chargé mais vide
    }


def initialiser_suivi_erreurs(session: dict) -> None:
    """Donne un niveau 1 et 0 essai aux nouvelles erreurs de la session."""
    for erreur in session.get("erreurs") or []:
        cle = _cle_erreur(erreur)
        session.setdefault("niveau_indice", {}).setdefault(cle, 1)
        session.setdefault("essais", {}).setdefault(cle, 0)


def session_depuis_audit(resultat: dict, methode: str, niveau_etudiant: str = "L2") -> dict:
    """Après un audit autonome, prépare la session pour continuer en mode mentor."""
    modele = resultat.get("modele")
    type_ = modele.get("type_diagramme") if isinstance(modele, dict) else None
    session = nouvelle_session(methode, niveau_etudiant, type_ or "classes")
    session["modele"] = modele
    session["erreurs"] = list(resultat.get("erreurs") or [])
    session["journal"] = list(resultat.get("journal") or [])
    session["_regles_gestion"] = list(resultat.get("regles_gestion") or [])
    initialiser_suivi_erreurs(session)
    if session["erreurs"]:
        session["etat"] = "MENTORER"
    else:
        session["etat"] = "BILAN"
    return session


# ---------------------------------------------------------------------------
# Les hypothèses de l'agent
# ---------------------------------------------------------------------------

def _hypotheses_modele(modele: dict) -> list[str]:
    """Ce que l'agent a dû supposer faute d'information (liste de phrases)."""
    hypotheses = []
    for hypothese in _liste(modele.get("hypotheses")):
        if _texte(hypothese) and _texte(hypothese) not in hypotheses:
            hypotheses.append(_texte(hypothese))
    if modele.get("methode") == "uml":
        for classe in modele.get("classes", []):
            for attribut in classe.get("attributs", []):
                if not _texte(attribut.get("type")):
                    hypotheses.append(
                        f"Le type de l'attribut « {_texte(attribut.get('nom'))} » de la "
                        f"classe « {_texte(classe.get('nom'))} » n'était pas précisé : "
                        "String a été supposé pour l'affichage."
                    )
        for association in modele.get("associations", []):
            classe_association = association.get("classe_association")
            if isinstance(classe_association, dict):
                for attribut in classe_association.get("attributs", []):
                    if not _texte(attribut.get("type")):
                        hypotheses.append(
                            f"Le type de l'attribut « {_texte(attribut.get('nom'))} » de la "
                            f"classe d'association « {_texte(classe_association.get('nom'))} » "
                            "n'était pas précisé : String a été supposé pour l'affichage."
                        )
    return hypotheses


# ---------------------------------------------------------------------------
# Mode autonome : audit_automatique
# ---------------------------------------------------------------------------

def _extraire_selon_type(texte, methode, type_diagramme="classes", modele_courant=None):
    """Appelle outils.extraire_modele en ne passant type_diagramme que si utile.

    Pour le diagramme de classes (cas historique), on garde exactement les
    appels à deux ou trois arguments attendus par les tests et les anciens
    branchements.
    """
    if type_diagramme in (None, "", "classes"):
        if modele_courant is None:
            return outils.extraire_modele(texte, methode)
        return outils.extraire_modele(texte, methode, modele_courant=modele_courant)
    if modele_courant is None:
        return outils.extraire_modele(texte, methode, type_diagramme=type_diagramme)
    return outils.extraire_modele(texte, methode, modele_courant=modele_courant,
                                  type_diagramme=type_diagramme)


def _demande_correction_complete(texte: str) -> bool:
    """Vrai si l'étudiant demande explicitement la solution complète (niveau 4)."""
    t = _texte(texte).lower()
    if not t:
        return False
    motifs = (
        r"correction\s+(complète|complete|finale)",
        r"solution\s+(complète|complete|finale)",
        r"donne[- ]?moi\s+(la\s+)?(solution|réponse|reponse|correction)",
        r"je\s+veux\s+(la\s+)?(solution|réponse|reponse|correction)",
        r"explique[- ]?moi\s+(la\s+)?(solution|réponse|reponse)",
        r"corrige[- ]?(le|mon|ce)\s+(modèle|modele|diagramme)(\s+pour\s+moi)?",
        r"niveau\s*4",
    )
    return any(re.search(motif, t) for motif in motifs)


def _message_erreur_extraction(erreur: Exception) -> str:
    """Message clair quand l'extraction (ou le fournisseur) n'a pas marché."""
    if isinstance(erreur, ErreurExtraction):
        detail = str(erreur)
    elif isinstance(erreur, Exception):
        detail = str(erreur)
    else:
        detail = ""
    detail = detail[:800]
    return ("Je n'ai pas réussi à transformer ta description en modèle après deux essais. "
            "Vérifie que le type de diagramme choisi correspond à l'énoncé, puis réessaie "
            "en précisant ses éléments (acteurs, cas, classes, entités, messages…).\n\n"
            f"Détail : {detail}")


def _rapport_impossible(message: str) -> str:
    return ("# Audit impossible\n\n" + message + "\n\n"
            "Vérifie ta clé dans le fichier .env et ta connexion. "
            "En dernier recours, démarre Ollama et mets FOURNISSEUR=ollama dans .env.")


def _preparer_constats(erreurs: list[dict]) -> list[dict]:
    """Ajoute à chaque constat la question (niveau 1), l'indice (niveau 2) et l'extrait."""
    enrichis = []
    for erreur in erreurs:
        code = erreur.get("code", "")
        enrichi = dict(erreur)
        enrichi["question"] = erreur.get("question") or outils.donner_indice(code, 1)
        enrichi["indice"] = outils.donner_indice(code, 2)
        enrichi["extrait"] = outils.chercher_dans_documents(
            erreur.get("message_technique") or code
        )
        enrichis.append(enrichi)
    return enrichis


def _trier_erreurs(erreurs: list[dict]) -> list[dict]:
    """La contradiction d'énoncé d'abord, puis les erreurs, puis les avertissements."""
    return sorted(erreurs, key=lambda e: (
        0 if e.get("code") == "S1" else
        1 if e.get("gravite") == "erreur" else 2
    ))


def composer_rapport(modele: dict, constats: list[dict], diagramme: str,
                     hypotheses: list[str], niveau_etudiant: str = "L2",
                     correction_demandee: bool = False) -> str:
    """Rapport Markdown déterministe (sert aussi de repli si le modèle d'IA tombe).

    Ordre imposé par la section 6 : modèle compris, diagramme, erreurs classées
    (gravité erreur d'abord) avec question niveau 1 + indice niveau 2, extraits
    du cours, hypothèses, invitation au mode mentor.
    La correction complète (niveau 4) n'est ajoutée que si explicitement demandée.
    """
    methode = _texte(modele.get("methode", "?")).upper()
    lignes = [f"# Rapport d'audit - {methode}", ""]
    lignes.append(f"**Niveau de l'étudiant :** {niveau_etudiant}")
    lignes.append("")

    contradictions = [c for c in constats if c.get("code") == "S1"]
    if contradictions:
        lignes.append("## Contradiction avec l'énoncé")
        lignes.append("")
        for c in contradictions:
            lignes.append(c.get("question") or c.get("message_technique", ""))
            lignes.append("")
        lignes.append("Le modèle et l'énoncé ne disent pas la même chose. "
                      "À toi de décider lequel doit être corrigé.")
        lignes.append("")

    lignes.append("## 1. Le modèle compris par l'agent")
    lignes.append("")
    lignes.append("```json")
    lignes.append(json.dumps(modele, ensure_ascii=False, indent=2))
    lignes.append("```")
    lignes.append("")

    lignes.append("## 2. Le diagramme")
    lignes.append("")
    lignes.append("Le diagramme interactif est dans l'onglet **Diagramme**. "
                  "Le code ci-dessous est le code Mermaid de secours.")
    lignes.append("")
    lignes.append("```text")
    lignes.append(diagramme or "%% diagramme indisponible")
    lignes.append("```")
    lignes.append("")

    lignes.append("## 3. Les erreurs trouvées")
    lignes.append("")
    if not constats:
        lignes.append("Aucune erreur détectée par les règles vérifiées. "
                      "Ce n'est pas une preuve que ton modèle est parfait : "
                      "relis-le aussi avec ton cours.")
        lignes.append("")
    else:
        for numero, constat in enumerate(constats, start=1):
            lignes.append(
                f"### 3.{numero} [{constat.get('gravite', 'erreur')}] "
                f"{constat.get('code', '?')} - {constat.get('message_technique', '')}"
            )
            lignes.append("")
            elements = ", ".join(str(x) for x in (constat.get("elements") or []))
            lignes.append(f"**Éléments concernés :** {elements or '-'}")
            lignes.append("")
            lignes.append(f"**Question (niveau 1) :** {constat.get('question', '')}")
            lignes.append("")
            lignes.append(f"**Indice (niveau 2) :** {constat.get('indice', '')}")
            lignes.append("")
            if correction_demandee:
                lignes.append("**Explication complète (niveau 4, demandée) :** "
                              + outils.donner_indice(constat.get("code", ""), 4))
                lignes.append("")

    lignes.append("## 4. Extraits utiles du cours")
    lignes.append("")
    vus = set()
    if constats:
        for constat in constats:
            extrait = constat.get("extrait", "")
            if constat.get("code") in vus:
                continue
            vus.add(constat.get("code"))
            lignes.append(f"**{constat.get('code', '?')}** - {extrait or 'Aucun extrait trouvé.'}")
            lignes.append("")
    else:
        lignes.append("Aucun extrait nécessaire : aucune erreur détectée.")
        lignes.append("")

    lignes.append("## 5. Hypothèses faites")
    lignes.append("")
    if hypotheses:
        for hypothese in hypotheses:
            lignes.append(f"- {hypothese}")
    else:
        lignes.append("- Aucune hypothèse : toutes les informations nécessaires étaient présentes.")
    lignes.append("")

    lignes.append("## 6. Et maintenant ?")
    lignes.append("")
    lignes.append("Tu peux passer en **mode mentor** : on traitera les erreurs une par une, "
                  "avec des questions et des indices, jusqu'à ce que tu saches expliquer "
                  "pourquoi c'était nécessaire.")
    lignes.append("")
    return "\n".join(lignes)


def _rapport_ia_acceptable(texte: str, erreurs: list[dict]) -> bool:
    """Vérifie que le modèle d'IA n'a pas oublié de section ni inventé d'étape."""
    if not texte or len(texte.strip()) < 200:
        return False
    bas = texte.lower()
    if "mentor" not in bas:
        return False
    if erreurs:
        if "question" not in bas or "indice" not in bas:
            return False
        for erreur in erreurs:
            if _texte(erreur.get("code")).lower() not in bas:
                return False
    return True


def _sans_bloc_mermaid_rendu(texte: str) -> str:
    """Gradio Markdown embarque Mermaid 11 : on lui évite les blocs mermaid.

    Le rendu interactif du diagramme est fait dans un iframe avec Mermaid 13
    (voir app._iframe_mermaid). Dans le rapport et le bilan, le code Mermaid
    doit rester un simple bloc de texte, sinon Gradio tente de le redessiner
    avec sa version 11 et affiche « Syntax error » pour le type `usecase`.
    """
    texte = _texte(texte)
    texte = re.sub(r"```\s*mermaid", "```text", texte, flags=re.IGNORECASE)
    texte = re.sub(r"~~~\s*mermaid", "~~~text", texte, flags=re.IGNORECASE)
    return texte


def _rediger_rapport(modele: dict, constats: list[dict], diagramme: str,
                     hypotheses: list[str], niveau_etudiant: str,
                     correction_demandee: bool, utiliser_ia: bool = True) -> str:
    """Demande au modèle d'IA de reformuler le rapport ; repli déterministe sinon.

    Le rapport de référence est construit par le programme. Le modèle d'IA ne
    fait que le reformuler à partir des seuls résultats (consigne de la section 9).
    S'il manque quelque chose, on renvoie le rapport de référence (plus sûr).
    """
    reference = composer_rapport(modele, constats, diagramme, hypotheses,
                                 niveau_etudiant, correction_demandee)
    if not utiliser_ia:
        return reference
    try:
        systeme = PROMPT_SYSTEME + "\n\n" + CONSIGNE_RAPPORT
        message = (
            "Voici le rapport de référence produit par le programme, avec tous les faits :\n\n"
            + reference
            + "\n\nReformule-le selon la consigne. Garde les mêmes codes d'erreur, "
              "les mêmes questions et les mêmes indices : ne les remplace pas. "
              "N'ajoute aucune erreur et n'en retire aucune."
        )
        texte, _modele = llm.appeler_llm([
            {"role": "system", "content": systeme},
            {"role": "user", "content": message},
        ])
        if _rapport_ia_acceptable(texte, constats):
            return _sans_bloc_mermaid_rendu(texte)
    except Exception:
        pass
    return reference


def _plan_de_depart_texte(methode: str, type_diagramme: str = "classes") -> str:
    """Plan de départ de repli : des questions, sans donner les classes/entités."""
    if methode == "uml":
        questions = _questions_repli(type_diagramme)
    else:
        questions = [
            "Quels sont les types de fiches (entités) dont ton sujet a besoin ?",
            "Quelles informations faut-il retenir sur chaque fiche ?",
            "Laquelle sert à identifier une fiche de façon unique ?",
            "Quels verbes relient les fiches, et combien de fois au minimum et au maximum ?",
            "Certaines informations dépendent-elles de plusieurs fiches à la fois ?",
        ]
    lignes = ["# Plan de départ", "",
              "Tu n'as pas encore décrit de modèle. Réponds à ces questions pour le construire :", ""]
    lignes.extend(f"{i}. {q}" for i, q in enumerate(questions, start=1))
    lignes += ["", "Quand tu as tes premiers éléments, reviens avec ton modèle : "
                   "je le vérifierai avec les règles."]
    return "\n".join(lignes)


def _plan_de_depart(description: str, methode: str, niveau_etudiant: str,
                    type_diagramme: str = "classes") -> str:
    """Plan de départ : un appel court au modèle, sinon les cinq questions de repli."""
    try:
        texte, _modele = llm.appeler_llm([
            {"role": "system", "content": PROMPT_SYSTEME + "\n\n" + CONSIGNE_PLAN_DEPART},
            {"role": "user", "content": (
                f"Méthode : {methode}. Type de diagramme : {type_diagramme}. "
                f"Niveau de l'étudiant : {niveau_etudiant}.\n"
                f"Sujet décrit par l'étudiant :\n{description}"
            )},
        ])
        if _texte(texte):
            return texte
    except Exception:
        pass
    return _plan_de_depart_texte(methode, type_diagramme)


def audit_automatique(description: str, methode: str, niveau: str = "L2",
                      on_etape=None, type_diagramme: str = "classes",
                      redaction_ia: bool = True) -> dict:
    """Mode autonome : un seul prompt, aucun retour vers l'étudiant.

    Signature et retour (cahier §6) :
        audit_automatique(description, methode, niveau, on_etape=None) -> dict
        clés : modele, erreurs, diagramme, rapport, journal, hypotheses

    on_etape(phrase) est appelé à chaque phrase ajoutée au journal, dès que
    l'action correspondante est faite.

    redaction_ia=False produit directement le rapport déterministe, sans
    demander au LLM de le reformuler. L'audit rapide de l'interface utilise ce
    mode : une requête d'extraction et une requête de règles au lieu de
    plusieurs appels d'outils successifs.
    """
    methode = _normaliser_methode(methode)
    niveau_etudiant = _normaliser_niveau(niveau)
    verifier_acces_niveau(methode, niveau_etudiant)
    type_uml = outils._normaliser_type_uml(type_diagramme) if methode == "uml" else "classes"

    journal: list[str] = []
    hypotheses: list[str] = []
    regles_gestion: list[dict] = []

    def dire(phrase: str):
        journal.append(phrase)
        if on_etape is not None:
            on_etape(phrase)

    dire("Lecture de la description de l'étudiant.")

    # 1) Extraction -----------------------------------------------------------
    try:
        modele = _extraire_selon_type(_texte(description), methode, type_uml)
    except Exception as erreur:
        message = _message_erreur_extraction(erreur)
        dire(message)
        vide = _modele_vide(methode, type_uml)
        return {"modele": vide, "erreurs": [], "diagramme": "",
                "rapport": _rapport_impossible(message),
                "journal": journal, "hypotheses": [], "regles_gestion": []}

    hypotheses = _hypotheses_modele(modele)

    if _modele_est_vide(modele):
        dire("Aucun modèle n'a été décrit : je prépare un plan de départ.")
        rapport = _plan_de_depart(description, methode, niveau_etudiant, type_uml)
        dire("Plan de départ rédigé.")
        return {"modele": modele, "erreurs": [], "diagramme": "",
                "rapport": rapport, "journal": journal, "hypotheses": hypotheses, "regles_gestion": regles_gestion}

    dire(f"Modèle extrait : {_resume_modele(modele)}.")

    # 2) Vérification ---------------------------------------------------------
    dire(f"Vérification avec les règles {methode.upper()}.")
    try:
        erreurs = outils.verifier_modele(modele)
    except Exception as erreur:
        message = ("Je n'ai pas réussi à vérifier ce modèle : "
                   f"{type(erreur).__name__} - {erreur}")
        dire(message)
        return {"modele": modele, "erreurs": [], "diagramme": "",
                "rapport": _rapport_impossible(message),
                "journal": journal, "hypotheses": hypotheses, "regles_gestion": []}
    regles_gestion = []
    if _comparaison_enonce_pertinente(methode, type_uml):
        try:
            regles_gestion = outils.extraire_regles_gestion(description)
        except Exception as erreur:
            regles_gestion = []
            dire("Impossible d'extraire les règles de gestion de l'énoncé "
                 f"({type(erreur).__name__} - {_texte(erreur)[:160]}).")
        else:
            if regles_gestion:
                contradictions = outils.comparer_modele_enonce(modele, regles_gestion)
                if contradictions:
                    erreurs = list(contradictions) + list(erreurs)
                    dire(f"{len(contradictions)} contradiction(s) entre l'énoncé et le modèle.")
                else:
                    dire("Comparaison avec les règles de gestion : aucune contradiction.")
    erreurs = _trier_erreurs(erreurs)
    nb_erreurs, nb_avertissements = _compter(erreurs)
    dire(f"{nb_erreurs} erreur(s) et {nb_avertissements} avertissement(s) trouvés.")

    # 3) Diagramme ------------------------------------------------------------
    try:
        diagramme = outils.dessiner_diagramme(modele)
        dire("Diagramme Mermaid dessiné.")
    except Exception as erreur:
        diagramme = ""
        dire(f"Le diagramme n'a pas pu être dessiné ({type(erreur).__name__}).")

    # 4) Pour chaque erreur : indice niveau 1, indice niveau 2, extrait du cours
    constats = _preparer_constats(erreurs)
    for constat in constats:
        dire(f"Indice niveau 1 prêt pour {constat['code']}.")
        dire(f"Indice niveau 2 prêt pour {constat['code']}.")
        dire(f"Extrait du cours cherché pour {constat['code']}.")

    # 5) Rédaction du rapport ------------------------------------------------
    correction_demandee = _demande_correction_complete(description)
    rapport = _rediger_rapport(modele, constats, diagramme, hypotheses,
                               niveau_etudiant, correction_demandee,
                               utiliser_ia=redaction_ia)
    dire("Rapport rédigé.")

    # 6) Retour du contrat ----------------------------------------------------
    return {
        "modele": modele,
        "erreurs": erreurs,
        "diagramme": diagramme,
        "rapport": rapport,
        "journal": journal,
        "hypotheses": hypotheses,
        "regles_gestion": regles_gestion,
    }


def _resume_sortie_outil(nom: str, resultat) -> str:
    """Phrase courte pour le journal (ce que l'outil a appris)."""
    try:
        if nom == "extraire_modele" and isinstance(resultat, dict):
            return _resume_modele(resultat)
        if nom == "verifier_modele" and isinstance(resultat, list):
            e, a = _compter(resultat)
            return f"{e} erreur(s), {a} avertissement(s)"
        if nom == "comparer_a_l_enonce" and isinstance(resultat, dict):
            return (f"{len(resultat.get('regles') or [])} règle(s) citée(s), "
                    f"{len(resultat.get('contradictions') or [])} contradiction(s)")
        if nom == "chercher_dans_documents" and isinstance(resultat, str):
            return "extrait de cours trouvé" if resultat != "Rien trouvé dans les documents." else "aucun extrait"
        if nom == "dessiner_diagramme":
            return "diagramme Mermaid prêt"
        if nom == "proposer_tables":
            return "tables et SQL proposés"
        if nom == "donner_indice":
            return f"indice prêt : {_texte(resultat)[:100]}"
    except Exception:
        pass
    if isinstance(resultat, dict) and resultat.get("erreur"):
        return "erreur : " + _texte(resultat.get("erreur"))[:160]
    return ""


def audit_avec_boucle_agent(description: str, methode: str, niveau: str = "L2",
                            on_etape=None, type_diagramme: str = "classes") -> dict:
    """Parcours avec une vraie boucle d'agent.

    Le LLM choisit les outils dans SCHEMAS_OUTILS. Python exécute les outils et
    impose la vérification finale. Si la boucle échoue, on revient au parcours
    fixe audit_automatique sans perdre le journal de l'essai.
    """
    methode = _normaliser_methode(methode)
    niveau_etudiant = _normaliser_niveau(niveau)
    verifier_acces_niveau(methode, niveau_etudiant)
    type_uml = outils._normaliser_type_uml(type_diagramme) if methode == "uml" else "classes"

    journal = []
    def dire(phrase):
        journal.append(phrase)
        if on_etape is not None:
            on_etape(phrase)

    dire("Boucle d'agent : le modèle va choisir ses outils.")
    messages = [
        {"role": "system", "content": PROMPT_AGENT},
        {"role": "user", "content": (
            f"Méthode : {methode}. Type de diagramme : {type_uml}. "
            f"Niveau de l'étudiant : {niveau_etudiant}.\n\nÉNONCÉ :\n{_texte(description)}"
        )},
    ]
    etat = {"modele": None, "verifie": False, "regles_gestion": None, "diagramme": ""}
    conclu = False

    for etape in range(1, 9):
        try:
            reponse, _modele_llm = llm.appeler_llm_outils(messages, SCHEMAS_OUTILS)
        except Exception as erreur:
            dire("Boucle d'agent indisponible (" + type(erreur).__name__ + "). "
                 "Retour au parcours fixe.")
            resultat = audit_automatique(description, methode, niveau_etudiant,
                                         on_etape=on_etape, type_diagramme=type_diagramme,
                                         redaction_ia=False)
            resultat["journal"] = journal + list(resultat.get("journal") or [])
            return resultat

        messages.append(reponse)
        appels = reponse.get("tool_calls") or []
        if not appels:
            if etat["verifie"] and isinstance(etat["modele"], dict):
                dire("L'agent conclut après avoir appelé verifier_modele.")
                conclu = True
                break
            messages.append({"role": "user", "content":
                             "Tu dois appeler verifier_modele avant de conclure."})
            dire("L'agent veut conclure sans vérification : je lui demande de vérifier.")
            continue

        raison = _texte(reponse.get("content")) or "choix de l'outil"
        for appel in appels:
            fonction = appel.get("function") or {}
            nom = _texte(fonction.get("name"))
            brut = fonction.get("arguments") or "{}"
            try:
                arguments = json.loads(brut) if isinstance(brut, str) else dict(brut)
                if not isinstance(arguments, dict):
                    raise ValueError("arguments non objet")
                if nom not in outils.FONCTIONS:
                    raise ValueError("outil inconnu : " + nom)
                # Dans l'audit, le LLM ne doit altérer ni le modèle ni l'énoncé :
                # Python impose les vraies valeurs à chaque outil de contrôle/rendu.
                if nom in {"verifier_modele", "comparer_a_l_enonce",
                           "dessiner_diagramme", "proposer_tables"}:
                    if not isinstance(etat.get("modele"), dict):
                        raise ValueError("Aucun modèle extrait : appelle d'abord extraire_modele.")
                    arguments["modele"] = etat["modele"]
                    if nom == "comparer_a_l_enonce":
                        arguments["enonce"] = _texte(description)
                resultat_outil = outils.FONCTIONS[nom](**arguments)
            except Exception as erreur:
                resultat_outil = {"erreur": f"{type(erreur).__name__} : {erreur}"}
            messages.append({"role": "tool",
                             "tool_call_id": appel.get("id") or f"appel-{etape}",
                             "content": json.dumps(resultat_outil,
                                                    ensure_ascii=False, default=str)})
            dire(f"Étape {etape} : l'agent choisit {nom}. Raison : {raison[:240]}")
            resume = _resume_sortie_outil(nom, resultat_outil)
            if resume:
                dire(f"Résultat de {nom} : {resume}")
            if nom == "extraire_modele" and isinstance(resultat_outil, dict):
                etat["modele"] = resultat_outil
                etat["verifie"] = False
            elif nom == "verifier_modele" and isinstance(resultat_outil, list):
                etat["verifie"] = True
            elif nom == "comparer_a_l_enonce" and isinstance(resultat_outil, dict):
                etat["regles_gestion"] = resultat_outil.get("regles") or []
            elif nom == "dessiner_diagramme" and isinstance(resultat_outil, str):
                etat["diagramme"] = resultat_outil

    if not conclu or not isinstance(etat["modele"], dict) or not etat["verifie"]:
        dire("La boucle n'a pas abouti à une vérification valide. Retour au parcours fixe.")
        resultat = audit_automatique(description, methode, niveau_etudiant,
                                     on_etape=on_etape, type_diagramme=type_diagramme,
                                     redaction_ia=False)
        resultat["journal"] = journal + list(resultat.get("journal") or [])
        return resultat

    # Le code garde le dernier mot : on recalcule la vérification finale.
    modele = etat["modele"]
    dire("Vérification finale par le code Python.")
    hypotheses = _hypotheses_modele(modele)
    try:
        erreurs = list(outils.verifier_modele(modele))
    except Exception as erreur:
        message = ("Je n'ai pas réussi à vérifier ce modèle : "
                   f"{type(erreur).__name__} - {erreur}")
        dire(message)
        return {"modele": modele, "erreurs": [], "diagramme": "",
                "rapport": _rapport_impossible(message), "journal": journal,
                "hypotheses": hypotheses, "regles_gestion": etat.get("regles_gestion") or []}
    regles = etat.get("regles_gestion")
    if regles is None and _comparaison_enonce_pertinente(methode, type_uml):
        try:
            regles = outils.extraire_regles_gestion(description)
        except Exception as erreur:
            regles = []
            dire("Impossible d'extraire les règles de gestion de l'énoncé "
                 f"({type(erreur).__name__} - {_texte(erreur)[:160]}).")
    if regles:
        contradictions = outils.comparer_modele_enonce(modele, regles)
        if contradictions:
            erreurs = list(contradictions) + erreurs
            dire(f"{len(contradictions)} contradiction(s) entre l'énoncé et le modèle.")
    erreurs = _trier_erreurs(erreurs)
    nb_erreurs, nb_avertissements = _compter(erreurs)
    dire(f"Vérification finale : {nb_erreurs} erreur(s) et {nb_avertissements} avertissement(s).")
    try:
        diagramme = outils.dessiner_diagramme(modele)
        dire("Diagramme Mermaid régénéré depuis le modèle final.")
    except Exception as erreur:
        diagramme = ""
        dire(f"Le diagramme n'a pas pu être dessiné ({type(erreur).__name__}).")
    constats = _preparer_constats(erreurs)
    rapport = _rediger_rapport(modele, constats, diagramme, hypotheses,
                               niveau_etudiant, _demande_correction_complete(description))
    dire("Rapport final rédigé.")
    return {"modele": modele, "erreurs": erreurs, "diagramme": diagramme,
            "rapport": rapport, "journal": journal, "hypotheses": hypotheses,
            "regles_gestion": regles or []}


# ---------------------------------------------------------------------------
# Mode mentor : la boucle d'états
# ---------------------------------------------------------------------------

def _questions_repli(type_diagramme: str) -> list[str]:
    """Questions de repli pour amorcer un sujet, selon le type de diagramme."""
    questions = {
        "classes": [
            "Quels sont les objets importants de ton sujet, et quel nom leur donnerais-tu ?",
            "Quelles informations faut-il retenir pour chacun de ces objets ?",
            "Quels liens existent entre eux ? Combien de fois de chaque côté ?",
            "L'un de ces objets est-il une sorte d'un autre ?",
            "Comment reconnaît-on un objet précis parmi tous ceux de la même sorte ?",
        ],
        "cas_utilisation": [
            "Qui utilise le système ? Quels acteurs externes agissent sur lui ?",
            "Quelles grandes fonctionnalités le système offre-t-il ?",
            "Pour chaque fonctionnalité, quel acteur l'utilise ?",
            "Certaines fonctionnalités incluent-elles un cas commun, ou l'étendent-elles ?",
            "Certains acteurs ou cas sont-ils des variantes d'un autre ?",
        ],
        "sequence": [
            "Quel scénario ou cas d'utilisation veux-tu dérouler ?",
            "Quels objets et acteurs participent à cet échange ?",
            "Quels messages s'envoient-ils, dans quel ordre ?",
            "Quels appels attendent une réponse, et lesquels sont des signaux ?",
            "Y a-t-il une alternative, une boucle ou une option dans le scénario ?",
        ],
        "etats": [
            "Quel objet (classe) veux-tu suivre au cours de son cycle de vie ?",
            "Quels états cet objet peut-il prendre ?",
            "Par quel état commence-t-il, et par quel état se termine-t-il ?",
            "Quel événement déclenche chaque passage d'un état à un autre ?",
        ],
        "activite": [
            "Quel traitement ou processus veux-tu décrire ?",
            "Quelles actions se succèdent, et où commence et finit le flot ?",
            "Quelles décisions ou conditions orientent le flot ?",
            "Y a-t-il des branches parallèles à représenter par une barre ?",
        ],
        "objets": [
            "Quel exemple concret veux-tu montrer avec ce diagramme d'objets ?",
            "Quels objets (instances) apparaissent, et de quelle classe chacun vient-il ?",
            "Quelles valeurs d'attributs veux-tu donner à chaque objet ?",
            "Quels liens relient ces objets ?",
        ],
        "communication": [
            "Quel scénario veux-tu dérouler ?",
            "Quels rôles participent à l'interaction, et quel classeur chacun représente-t-il ?",
            "Quels connecteurs relient ces rôles ?",
            "Quels messages numérotés s'échangent-ils ?",
        ],
        "composants": [
            "Quelles sont les grandes briques logicielles du système ?",
            "Quelles interfaces chaque composant fournit-il ou requiert-il ?",
            "Quelles dépendances existent entre ces composants, via quelle interface ?",
        ],
        "deploiement": [
            "Sur quels nœuds (machines, environnements) le système s'exécute-t-il ?",
            "Quels artefacts chaque nœud héberge-t-il ?",
            "Quelles communications relient les nœuds, avec quels protocoles ?",
        ],
    }
    return questions.get(type_diagramme, questions["classes"])


def _questions_clarification(session: dict, sujet: str) -> str:
    """Trois à cinq questions pour clarifier le sujet (repli : questions types)."""
    try:
        texte, _modele = llm.appeler_llm([
            {"role": "system", "content": PROMPT_SYSTEME + "\n\n" + CONSIGNE_CLARIFICATION},
            {"role": "user", "content": (
                f"Méthode : {session['methode']}. "
                f"Type de diagramme : {session.get('type_diagramme', 'classes')}. "
                f"Niveau : {session['niveau_etudiant']}.\n"
                f"Ce que l'étudiant a écrit :\n{sujet}"
            )},
        ])
        if _texte(texte):
            return texte
    except Exception:
        pass
    questions = _questions_repli(session.get("type_diagramme", "classes"))
    return ("Je n'ai pas pu appeler le modèle d'IA pour préparer mes questions. "
            "En attendant, réponds à celles-ci :\n\n"
            + "\n".join(f"{i}. {q}" for i, q in enumerate(questions, start=1)))


def _etape_clarifier(session: dict, message: str) -> str:
    """CLARIFIER : 3 à 5 questions, puis passage à MODELISER sur la réponse."""
    if not session.get("_questions_posees"):
        session["_sujet"] = message
        session["_questions_posees"] = True
        return _questions_clarification(session, message)

    session["_sujet"] = (session.get("_sujet") or "") + "\n\n" + message
    try:
        modele = _extraire_selon_type(
            session["_sujet"], session["methode"],
            session.get("type_diagramme", "classes"))
    except Exception as erreur:
        return ("Je n'ai pas réussi à transformer tes réponses en modèle "
                f"({_texte(erreur)[:400]}). Tu peux préciser les classes ou entités, "
                "leurs attributs et leurs associations, ou corriger ta réponse.")

    if _modele_est_vide(modele):
        return ("Je n'ai pas encore assez d'éléments pour construire un modèle. "
                "Ajoute les classes/entités, leurs attributs et les associations.")

    session["modele"] = modele
    session["_enonce"] = session.get("_sujet", "")
    session["etat"] = "MODELISER"
    return ("Voici le modèle que j'ai compris : "
            f"{_resume_modele(modele)}.\n\n"
            "Ouvre l'onglet « Modèle JSON » : tu peux le corriger, puis clique sur "
            "« Valider le modèle et vérifier ». Le diagramme s'affiche aussi dans "
            "l'onglet « Diagramme ».")


def _comparaison_enonce_pertinente(methode: str, type_diagramme: str = "classes") -> bool:
    """La comparaison S1 ne s'applique qu'au MCD Merise et au diagramme de classes UML."""
    if methode == "merise":
        return True
    return methode == "uml" and outils._normaliser_type_uml(type_diagramme) == "classes"


def _regles_gestion_session(session: dict) -> list[dict]:
    """Demande les règles de gestion une fois (si pertinentes), sans cacher une erreur."""
    if not _comparaison_enonce_pertinente(
            session.get("methode", ""), session.get("type_diagramme", "classes")):
        return []
    if session.get("_regles_gestion") is None:
        try:
            session["_regles_gestion"] = outils.extraire_regles_gestion(
                session.get("_enonce") or "")
        except Exception as erreur:
            session["_regles_gestion"] = None
            session.setdefault("journal", []).append(
                "Impossible d'extraire les règles de gestion de l'énoncé "
                f"({type(erreur).__name__} - {_texte(erreur)[:160]})."
            )
            return []
    return session.get("_regles_gestion") or []


def _verifier_modele_session(session: dict, modele: dict) -> list[dict]:
    """Règles ordinaires + comparaison à l'énoncé (S1) pour la session."""
    erreurs = list(outils.verifier_modele(modele))
    regles = _regles_gestion_session(session)
    if regles:
        erreurs.extend(outils.comparer_modele_enonce(modele, regles))
    return _trier_erreurs(erreurs)


def valider_modele(session: dict, modele_ou_texte) -> str:
    """L'étudiant a corrigé/validé le JSON : on passe à VERIFIER puis MENTORER/BILAN."""
    try:
        if isinstance(modele_ou_texte, str):
            modele = json.loads(modele_ou_texte)
        else:
            modele = modele_ou_texte
        propre = outils.normaliser_modele(modele)
        if propre.get("methode") != session.get("methode"):
            return ("La méthode du modèle ne correspond pas à la méthode de la session "
                    f"({session.get('methode')}).")
        if (propre.get("methode") == "uml"
                and propre.get("type_diagramme", "classes")
                != session.get("type_diagramme", "classes")):
            return ("Le type de diagramme du modèle ne correspond pas à celui de la session "
                    f"({session.get('type_diagramme', 'classes')}).")
        erreurs = _verifier_modele_session(session, propre)
    except Exception as erreur:
        return f"Le modèle JSON n'est pas lisible : {type(erreur).__name__} - {erreur}"

    session["modele"] = propre
    session["erreurs"] = _trier_erreurs(erreurs)
    session["etat"] = "VERIFIER"
    initialiser_suivi_erreurs(session)

    if not session["erreurs"]:
        session["etat"] = "BILAN"
        return _generer_bilan(session)

    session["etat"] = "MENTORER"
    session["_comprehension"] = None
    return _presenter_erreur_courante(session)


def _presenter_erreur_courante(session: dict) -> str:
    """Montre la première erreur à traiter et son indice du niveau courant."""
    if not session.get("erreurs"):
        session["etat"] = "BILAN"
        return _generer_bilan(session)

    erreur = session["erreurs"][0]
    cle = _cle_erreur(erreur)
    niveau = session.setdefault("niveau_indice", {}).get(cle, 1)
    if niveau < 1:
        niveau = 1
    session["niveau_indice"][cle] = niveau
    session.setdefault("essais", {}).setdefault(cle, 0)

    texte_hint = outils.donner_indice(erreur.get("code", ""), niveau)
    session["nb_indices_utilises"] = session.get("nb_indices_utilises", 0) + 1

    elements = ", ".join(str(x) for x in (erreur.get("elements") or []))
    lignes = [
        f"### Prochaine erreur : {erreur.get('code')} - {erreur.get('message_technique')}",
        "",
        f"**Éléments concernés :** {elements or '-'}",
        "",
    ]
    question_specifique = erreur.get("question") or outils.donner_indice(erreur.get("code", ""), 1)
    if niveau == 1:
        lignes.append(f"**Question :** {question_specifique}")
    else:
        lignes.append(f"**Question (niveau 1) :** {question_specifique}")
        lignes.append("")
        lignes.append(f"**Indice (niveau {niveau}) :** {texte_hint}")
    lignes += ["", "Écris ce que tu proposes ; je vérifie ta correction."]
    return "\n".join(lignes)


def _demande_solution(message: str) -> bool:
    return _demande_correction_complete(message)


def _evaluer_comprehension(session: dict, info: dict, message: str) -> tuple[bool, str]:
    """Demande au modèle si l'explication montre la compréhension (OUI/NON)."""
    try:
        systeme = PROMPT_SYSTEME + "\n\n" + CONSIGNE_COMPREHENSION
        contenu = (
            f"Méthode : {session['methode']}. Niveau : {session['niveau_etudiant']}.\n"
            f"Notion à expliquer : {info.get('notion', '')}.\n"
            f"Explication de l'étudiant : {message}"
        )
        texte, _modele = llm.appeler_llm([
            {"role": "system", "content": systeme},
            {"role": "user", "content": contenu},
        ])
        premier = _texte(texte).upper()
        compris = premier.startswith("OUI")
        # On enlève le OUI/NON du début pour la phrase de retour.
        phrase = _texte(texte)
        if phrase.upper().startswith(("OUI", "NON")):
            phrase = phrase[3:].strip(" :.,\n\t")
        return compris, phrase
    except Exception:
        # Sans IA, on ne peut pas évaluer le sens. On ne valide jamais par la longueur.
        return None, "Je n'ai pas pu vérifier cette explication sans le modèle d'IA."


def _repondre_comprehension(session: dict, message: str) -> str:
    info = session.get("_comprehension") or {}
    compris, phrase = _evaluer_comprehension(session, info, message)
    notion = info.get("notion", "")
    code = info.get("code", "")

    if compris is None:
        # IA indisponible : ne pas prétendre avoir compris. On note à revoir et
        # on laisse l'étudiant poursuivre, sans boucle infinie.
        if notion and notion not in session["notions_a_revoir"]:
            session["notions_a_revoir"].append(notion)
        session["_comprehension"] = None
        reponse = ("Je ne peux pas évaluer cette explication sans le modèle d'IA. "
                   "Je la note dans les notions « à revoir ».\n\n" + (phrase or ""))
        if session.get("erreurs"):
            reponse += "\n\n" + _presenter_erreur_courante(session)
        else:
            session["etat"] = "BILAN"
            reponse += "\n\n" + _generer_bilan(session)
        return reponse

    if compris:
        if notion and notion not in session["notions_maitrisees"]:
            session["notions_maitrisees"].append(notion)
        if notion in session["notions_a_revoir"]:
            session["notions_a_revoir"].remove(notion)
        session["_comprehension"] = None
        reponse = "Bien, tu as compris. " + (phrase or "Tu peux le réexpliquer avec tes mots.")
        if session.get("erreurs"):
            reponse += "\n\n" + _presenter_erreur_courante(session)
        else:
            session["etat"] = "BILAN"
            reponse += "\n\n" + _generer_bilan(session)
        return reponse

    if notion and notion not in session["notions_a_revoir"]:
        session["notions_a_revoir"].append(notion)
    # On réexplique autrement (niveau 4), puis on redemande l'explication.
    explication = outils.donner_indice(code, 4) if code else ""
    session["nb_indices_utilises"] = session.get("nb_indices_utilises", 0) + 1
    return ("Pas tout à fait encore. " + (phrase or "") + "\n\n"
            "Je te réexplique autrement :\n\n" + explication + "\n\n"
            "Réessaie : explique-moi avec tes mots pourquoi cette correction était nécessaire.")


_PREFIXES_QUESTION = (
    "c'est quoi", "c’est quoi", "qu'est-ce", "qu’est-ce", "que veut dire",
    "que signifie", "pourquoi", "comment", "explique", "peux-tu expliquer",
    "peux tu expliquer", "quelle est", "quel est", "où", "ou est",
    "je ne comprends pas", "je n'ai pas compris", "je n’ai pas compris",
    "un indice", "donne-moi un indice", "donne moi un indice", "aide-moi",
)


def _est_question(message: str) -> bool:
    """Reconnaît une question sans la confondre avec une tentative de correction."""
    t = _texte(message).lower()
    if "?" in t or t.rstrip().endswith(" ?"):
        return True
    return any(t.startswith(prefixe) for prefixe in _PREFIXES_QUESTION)


def _question_dans_le_sujet(session: dict, message: str) -> bool:
    """Branche CONSIGNE_HORS_SUJET ; repli déterministe si l'IA manque."""
    try:
        texte, _modele = llm.appeler_llm([
            {"role": "system", "content": PROMPT_SYSTEME + "\n\n" + CONSIGNE_HORS_SUJET},
            {"role": "user", "content": message},
        ])
        reponse = _texte(texte).upper()
        if reponse.startswith("OUI"):
            return True
        if reponse.startswith("NON"):
            return False
    except Exception:
        pass
    bas = outils._sans_accents(_texte(message)).lower()
    mots = ("uml", "merise", "mcd", "mld", "sql", "classe", "entite", "association",
            "attribut", "cardinalite", "multiplicite", "cle etrangere", "diagramme",
            "modele", "conception", "base de donnees", "relation", "heritage")
    return any(mot in bas for mot in mots)


def _repondre_question_mentor(session: dict, message: str) -> str:
    """Répond à une question sans toucher aux essais ni au niveau d'indice."""
    extraits = ""
    try:
        trouve = outils.chercher_dans_documents(message)
        if trouve and trouve != "Rien trouvé dans les documents.":
            extraits = trouve
    except Exception:
        pass
    systeme = prompt_systeme_mentor(
        session.get("methode", "uml"), session.get("niveau_etudiant", "L2"),
        erreurs=session.get("erreurs") or [],
        historique=session.get("historique") or [],
        extraits=extraits,
    ) + "\n\n" + CONSIGNE_QUESTION_MENTOR
    try:
        texte, _modele = llm.appeler_llm([
            {"role": "system", "content": systeme},
            {"role": "user", "content": message},
        ])
        if _texte(texte):
            return _texte(texte)
    except Exception:
        pass
    if extraits:
        return ("Je n'ai pas pu joindre le modèle d'IA pour reformuler, mais voici "
                "un extrait du cours qui répond en partie :\n\n" + extraits)
    return ("Je n'ai pas pu joindre le modèle d'IA pour répondre à cette question. "
            "Reformule-la ou demande-moi de l'aide sur l'erreur en cours.")


def _reponse_hors_sujet(session: dict) -> str:
    return ("Je suis le mentor NEXORA : je peux répondre aux questions sur la conception, "
            "l'UML, Merise, les bases de données ou ton modèle. Ta question sort de ce "
            "cadre. Revenons à l'erreur en cours.")


def _noms_de_premier_niveau(modele: dict) -> set[str]:
    if not isinstance(modele, dict):
        return set()
    noms = set()
    for cle in ("classes", "entites", "associations"):
        for element in modele.get(cle) or []:
            if isinstance(element, dict) and _texte(element.get("nom")):
                noms.add(_texte(element.get("nom")).lower())
    return noms


def _correction_par_suppression(avant: dict, apres: dict, erreur: dict) -> bool:
    """Vrai si l'erreur a disparu parce qu'un objet nommé a été supprimé."""
    noms_avant = _noms_de_premier_niveau(avant)
    noms_apres = _noms_de_premier_niveau(apres)
    if len(noms_apres) >= len(noms_avant):
        return False
    concernes = [e for e in (erreur.get("elements") or [])
                 if _texte(e).lower() in noms_avant]
    return any(str(e).lower() not in noms_apres for e in concernes)


def _etape_mentorer(session: dict, message: str) -> str:
    """MENTORER : correction guidée, une erreur à la fois, 4 niveaux d'indices."""
    if session.get("_comprehension"):
        return _repondre_comprehension(session, message)

    if not session.get("erreurs"):
        session["etat"] = "BILAN"
        return _generer_bilan(session)

    courante = session["erreurs"][0]
    cle = _cle_erreur(courante)
    code = courante.get("code", "")

    # Demande explicite de la solution : niveau 4 (permis par le cahier).
    if _demande_solution(message):
        session["niveau_indice"][cle] = 4
        session["nb_indices_utilises"] = session.get("nb_indices_utilises", 0) + 1
        return ("Voici l'explication complète, comme tu l'as demandée :\n\n"
                + outils.donner_indice(code, 4)
                + "\n\nEssaie maintenant de l'appliquer et écris-moi ta correction.")

    if _est_question(message):
        if _question_dans_le_sujet(session, message):
            return _repondre_question_mentor(session, message)
        return _reponse_hors_sujet(session)

    # Sinon l'étudiant propose une correction : on ré-extrait tout le modèle.
    try:
        nouveau = _extraire_selon_type(
            message, session["methode"],
            session.get("type_diagramme", "classes"),
            modele_courant=session["modele"])
    except Exception as erreur:
        return ("Je n'ai pas réussi à transformer ta réponse en correction "
                f"({_texte(erreur)[:400]}). Reformule-la, ou dis-moi « donne-moi la solution ».")

    nouvelles = _verifier_modele_session(session, nouveau)
    cles_restantes = {_cle_erreur(e) for e in nouvelles}
    if cle not in cles_restantes:
        if _correction_par_suppression(session.get("modele"), nouveau, courante):
            return ("Je ne peux pas accepter cette correction : l'élément concerné a été "
                    "supprimé du modèle. Corrige l'erreur sans supprimer la classe ou "
                    "l'entité, puis réessaie. Je garde le modèle précédent.")
        session["modele"] = nouveau
        session["erreurs"] = nouvelles
        initialiser_suivi_erreurs(session)
        # L'erreur a disparu : on demande la vérification de compréhension.
        session["_comprehension"] = {
            "code": code,
            "notion": courante.get("message_technique", ""),
            "cle": cle,
        }
        return ("Bien, cette erreur a disparu. "
                "Explique-moi avec tes mots pourquoi c'était nécessaire.")

    # Toujours là : on enregistre le modèle et on monte d'un niveau.
    session["modele"] = nouveau
    session["erreurs"] = [e for e in nouvelles if _cle_erreur(e) == cle] + \
                         [e for e in nouvelles if _cle_erreur(e) != cle]
    initialiser_suivi_erreurs(session)
    session["essais"][cle] = session.get("essais", {}).get(cle, 0) + 1
    nouveau_niveau = min(session.get("niveau_indice", {}).get(cle, 1) + 1, 4)
    session["niveau_indice"][cle] = nouveau_niveau
    session["nb_indices_utilises"] = session.get("nb_indices_utilises", 0) + 1
    reponse = "Ce n'est pas encore corrigé.\n\n"
    if nouveau_niveau == 1:
        reponse += f"**Question :** {outils.donner_indice(code, 1)}"
    else:
        reponse += (f"**Question (niveau 1) :** {outils.donner_indice(code, 1)}\n\n"
                    f"**Indice (niveau {nouveau_niveau}) :** "
                    f"{outils.donner_indice(code, nouveau_niveau)}")
    return reponse


def _generer_bilan(session: dict) -> str:
    """BILAN : notions maîtrisées, notions à revoir, nb d'indices, diagramme final."""
    session["etat"] = "BILAN"
    maitrisees = session.get("notions_maitrisees") or []
    a_revoir = session.get("notions_a_revoir") or []
    lignes = [
        "## Bilan",
        "",
        "**Notions maîtrisées :** "
        + (", ".join(maitrisees) if maitrisees else "-"),
        "",
        "**Notions à revoir :** " + (", ".join(a_revoir) if a_revoir else "-"),
        "",
        f"**Nombre d'indices utilisés :** {session.get('nb_indices_utilises', 0)}",
        "",
        "### Diagramme final",
        "",
        "Le rendu est dans l'onglet **Diagramme**. Code Mermaid de secours :",
        "",
        "```text",
    ]
    modele = session.get("modele")
    if modele:
        try:
            lignes.append(outils.dessiner_diagramme(modele))
        except Exception:
            lignes.append("")
    lignes += ["```", ""]
    if not session.get("erreurs"):
        if session.get("essais"):
            lignes.append("Toutes les erreurs détectées ont été corrigées. Bravo !")
        else:
            lignes.append("Aucune erreur détectée dans ce modèle. La vérification est terminée.")
    else:
        lignes.append(f"Il reste {len(session.get('erreurs') or [])} problème(s) à revoir.")
    return "\n".join(lignes)



def _repondre_apres_bilan(session: dict, message: str) -> str:
    """Après le bilan, une question libre reçoit une vraie explication."""
    modele = session.get("modele")
    if not isinstance(modele, dict):
        return ("Le bilan est terminé. Tu peux relancer une nouvelle session avec "
                "le bouton « Nouvelle session ».")
    extraits = ""
    try:
        trouve = outils.chercher_dans_documents(message)
        if trouve and trouve != "Rien trouvé dans les documents.":
            extraits = trouve
    except Exception:
        extraits = ""

    systeme = "\n\n".join([
        PROMPT_SYSTEME, CONSIGNE_APRES_BILAN,
        "MODÈLE FINAL (JSON) :",
        json.dumps(modele, ensure_ascii=False, indent=2),
        "EXTRAITS DU COURS UTILES :", extraits or "Aucun extrait supplémentaire trouvé.",
    ])
    historique = [m for m in (session.get("historique") or []) if isinstance(m, dict)]
    messages = [{"role": "system", "content": systeme}] + historique[-10:]
    try:
        reponse, _modele = llm.appeler_llm(messages)
        if _texte(reponse):
            return _texte(reponse)
    except Exception:
        pass
    return ("Je n'ai pas pu joindre le modèle d'IA pour détailler cette explication. "
            "Le modèle final est dans l'onglet « Modèle JSON » et le diagramme dans "
            "l'onglet « Diagramme » : relis-les, puis réessaie ta question.")


def _cle_nom(valeur) -> str:
    return re.sub(r"[^a-z0-9]", "", outils._sans_accents(_texte(valeur)).lower())


def _noms_presents(modele) -> list[str]:
    """Tous les noms d'éléments présents dans un modèle, sans doublons."""
    noms = []
    def parcourir(valeur):
        if isinstance(valeur, dict):
            for cle, contenu in valeur.items():
                if cle in {"nom", "classe", "entite", "acteur", "cas", "objet", "role"} and isinstance(contenu, str):
                    if contenu.strip() and contenu.strip() not in noms:
                        noms.append(contenu.strip())
                elif isinstance(contenu, (dict, list)):
                    parcourir(contenu)
        elif isinstance(valeur, list):
            for element in valeur:
                parcourir(element)
    parcourir(modele)
    return noms


def _questions_jury_virtuel(session: dict) -> list[dict]:
    """Trois questions liées chacune à un élément réel du modèle."""
    modele = session.get("modele")
    if not isinstance(modele, dict):
        return []
    noms = _noms_presents(modele)
    try:
        texte, _modele_llm = llm.appeler_llm([
            {"role": "system", "content": PROMPT_SYSTEME + "\n\n" + CONSIGNE_JURY_QUESTIONS},
            {"role": "user", "content": (
                f"Niveau : {session.get('niveau_etudiant', 'L2')}.\n"
                f"Méthode : {session.get('methode', 'uml')}.\n"
                "MODÈLE :\n" + json.dumps(modele, ensure_ascii=False)
            )},
        ], json_mode=True)
        donnees = outils._lire_json(texte)
        questions = []
        for brute in (donnees or {}).get("questions", []) if isinstance(donnees, dict) else []:
            if not isinstance(brute, dict):
                continue
            question = _texte(brute.get("question"))
            element = _texte(brute.get("element"))
            if question and element and any(_cle_nom(element) in _cle_nom(n)
                                             or _cle_nom(n) in _cle_nom(element)
                                             for n in noms):
                questions.append({"question": question, "element": element})
        if len(questions) >= 3:
            return questions[:3]
    except Exception:
        pass

    # Repli déterministe : on fabrique trois questions depuis le modèle.
    classes = [_texte(c.get("nom")) for c in (modele.get("classes") or [])
               if isinstance(c, dict) and _texte(c.get("nom"))]
    entites = [_texte(e.get("nom")) for e in (modele.get("entites") or [])
               if isinstance(e, dict) and _texte(e.get("nom"))]
    noeuds = classes or entites
    associations = modele.get("associations") or []
    questions = []
    if noeuds:
        questions.append({"question": f"Quel est le rôle de « {noeuds[0]} » dans ton modèle, et quels sont ses attributs essentiels ?",
                          "element": noeuds[0]})
    if len(noeuds) > 1:
        questions.append({"question": f"Quelle différence fais-tu entre « {noeuds[0]} » et « {noeuds[1]} » ?",
                          "element": noeuds[1]})
    if associations:
        assoc = associations[0] if isinstance(associations[0], dict) else {}
        nom = _texte(assoc.get("nom")) or "cette association"
        questions.append({"question": f"Pourquoi l'association « {nom} » a-t-elle cette cardinalité ?",
                          "element": nom})
    if len(questions) < 3 and noeuds:
        questions.append({"question": f"Comment as-tu choisi l'identifiant de « {noeuds[0]} » ?",
                          "element": noeuds[0]})
    if len(questions) < 3:
        questions.append({"question": "Comment défendrais-tu tes choix de conception devant le jury ?",
                          "element": noms[0] if noms else "modèle"})
    return questions[:3]


def _evaluer_reponse_jury(session: dict, question: dict, message: str) -> tuple[bool | None, str]:
    try:
        texte, _modele = llm.appeler_llm([
            {"role": "system", "content": PROMPT_SYSTEME + "\n\n" + CONSIGNE_JURY_EVALUATION},
            {"role": "user", "content": (
                f"Question du jury : {question.get('question', '')}\n"
                f"Élément concerné : {question.get('element', '')}\n"
                f"Réponse de l'étudiant : {message}"
            )},
        ], json_mode=True)
        donnees = outils._lire_json(texte)
        if isinstance(donnees, dict) and isinstance(donnees.get("precise"), bool):
            return donnees["precise"], _texte(donnees.get("feedback"))
    except Exception:
        pass
    bas = _texte(message).lower()
    if len(bas.split()) < 3 or any(m in bas for m in ("je ne sais pas", "aucune idée", "pas sûr")):
        return False, "Ta réponse est très courte : développe ton raisonnement."
    return None, "Je n'ai pas pu évaluer précisément cette réponse sans le modèle d'IA."


def demarrer_jury_virtuel(session: dict) -> str:
    """Lance trois questions de soutenance après le bilan."""
    if session.get("etat") != "BILAN":
        return ("Le jury virtuel se lance après le bilan, quand tu as corrigé les erreurs "
                "et expliqué ta démarche.")
    questions = _questions_jury_virtuel(session)
    if not questions:
        return "Je ne peux pas préparer le jury virtuel : le modèle est vide."
    session["_jury"] = {"actif": True, "questions": questions, "index": 0,
                         "relance_faite": False, "resultats": [], "notions_fragiles": []}
    q = questions[0]
    return ("**Jury virtuel - question 1 sur 3**\n\n" + q["question"] +
            "\n\nRéponds avec tes mots, en t'appuyant sur ton modèle.")


def _repondre_jury_virtuel(session: dict, message: str) -> str:
    jury = session.get("_jury") or {}
    if not jury.get("actif"):
        return "Le jury virtuel n'est pas en cours."
    questions = jury.get("questions") or []
    index = jury.get("index", 0)
    if index >= len(questions):
        jury["actif"] = False
        return "Le jury virtuel est terminé."
    question = questions[index]
    precise, feedback = _evaluer_reponse_jury(session, question, message)
    if precise is False and not jury.get("relance_faite"):
        jury["relance_faite"] = True
        return ("Réponse encore vague. " + (feedback or "Développe ton raisonnement.") +
                "\n\nJe te repose la question :\n\n" + question["question"])
    jury["resultats"].append({"question": question, "reponse": message,
                               "precise": precise})
    if precise is False:
        fragile = question.get("element", "question du jury")
        jury.setdefault("notions_fragiles", [])
        if fragile not in jury["notions_fragiles"]:
            jury["notions_fragiles"].append(fragile)
        session.setdefault("notions_a_revoir", [])
        if fragile not in session["notions_a_revoir"]:
            session["notions_a_revoir"].append(fragile)
    jury["index"] = index + 1
    jury["relance_faite"] = False
    if jury["index"] >= len(questions):
        jury["actif"] = False
        fragiles = jury.get("notions_fragiles") or []
        lignes = ["**Bilan du jury virtuel**", "",
                  "Tu as répondu aux trois questions de soutenance. "]
        if fragiles:
            lignes.append("Notions à revoir : " + ", ".join(fragiles) + ".")
        else:
            lignes.append("Réponses jugées précises : rien ajouté aux notions à revoir.")
        return "\n".join(lignes)
    q = questions[jury["index"]]
    suite = (feedback + "\n\n") if feedback else ""
    return (suite + f"**Jury virtuel - question {jury['index'] + 1} sur {len(questions)}**\n\n" +
            q["question"])


def envoyer_message(session: dict, message: str) -> str:
    """Fait avancer la boucle d'états avec un message de l'étudiant (mode mentor)."""
    message = _texte(message)
    if not message:
        return "Écris-moi un message pour continuer."
    _ajouter_historique(session, "user", message)

    etat = session.get("etat", "CLARIFIER")
    if etat == "CLARIFIER":
        reponse = _etape_clarifier(session, message)
    elif etat == "MODELISER":
        reponse = ("Le modèle est prêt. Corrige-le dans l'onglet « Modèle JSON », "
                   "puis clique sur « Valider le modèle et vérifier ».")
    elif etat == "VERIFIER":
        reponse = ("Le modèle a été vérifié. " +
                   (_presenter_erreur_courante(session) if session.get("erreurs")
                    else _generer_bilan(session)))
    elif etat == "MENTORER":
        reponse = _etape_mentorer(session, message)
    elif etat == "BILAN":
        if (session.get("_jury") or {}).get("actif"):
            reponse = _repondre_jury_virtuel(session, message)
        else:
            reponse = _repondre_apres_bilan(session, message)
    else:
        reponse = "État inconnu. Relance une nouvelle session."

    _ajouter_historique(session, "assistant", reponse)
    return reponse


def demarrer_mentor(session: dict) -> str:
    """Après un audit autonome : passer directement à MENTORER (cahier §10)."""
    if session.get("etat") == "BILAN" and not session.get("erreurs"):
        return _generer_bilan(session)
    session["etat"] = "MENTORER"
    session["_comprehension"] = None
    initialiser_suivi_erreurs(session)
    return _presenter_erreur_courante(session)


# ---------------------------------------------------------------------------
# Compatibilité avec le notebook de départ : repondre()
# ---------------------------------------------------------------------------

def repondre(question, historique=None, max_etapes=5):
    """Répond à une question libre (notebook demarrage.ipynb).

    Même signature et même retour que le kit : (réponse, liste des outils utilisés).
    On utilise le prompt système du cahier et, si possible, le cours comme contexte.
    La boucle d'états du mode mentor est dans envoyer_message().
    """
    question = _texte(question)
    outils_utilises = []
    extraits = ""
    try:
        extraits = outils.chercher_dans_documents(question)
        if extraits and extraits != "Rien trouvé dans les documents.":
            outils_utilises.append("chercher_dans_documents")
        else:
            extraits = ""
    except Exception:
        extraits = ""

    messages = [{"role": "system", "content": PROMPT_SYSTEME}]
    messages += list(historique or [])
    contenu = question
    if extraits:
        contenu += "\n\nExtraits du cours (à utiliser pour répondre, sans inventer) :\n" + extraits
    messages.append({"role": "user", "content": contenu})

    try:
        reponse, _modele = llm.appeler_llm(messages)
        return reponse, outils_utilises
    except Exception as erreur:
        return (f"Désolé, le modèle ne répond pas pour le moment : {erreur}", outils_utilises)
