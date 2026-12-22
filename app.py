"""Interface web Gradio de l'Agent Mentor de Conception (cahier v4.0, §12).

Lancer :   python app.py      (puis ouvrir le lien affiché, http://127.0.0.1:7860)

L'interface garde `demo` et `texte()` du kit (le notebook demarrage.ipynb
importe demo). Elle propose :
  - le choix de la méthode (UML ou Merise) et du niveau (L1, L2, L3) ;
  - le mode autonome : prompt détaillé, journal d'actions en direct, rapport ;
  - le mode mentor : dialogue, correction guidée erreur par erreur ;
  - le modèle JSON modifiable avant vérification ;
  - le diagramme Mermaid dans un iframe srcdoc (gr.HTML) + plan B textuel ;
  - le bilan final (notions maîtrisées, notions à revoir, indices utilisés).
"""

from __future__ import annotations

import html
import json
import queue
import sys
import threading

import gradio as gr

import agent
import llm
import outils
from prompts import MODELE_PROMPT_DETAILLE, MODELES_PROMPTS_DETAILLES

# Font Awesome uniquement : aucun emoji dans l'interface (cahier §12).
FONT_AWESOME = (
    '<link rel="stylesheet" '
    'href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css">'
)


# ---------------------------------------------------------------------------
# Utilitaires d'affichage (le `texte()` du kit est conservé)
# ---------------------------------------------------------------------------

def texte(contenu):
    """Gradio donne le texte tel quel, ou en morceaux selon la version : on récupère le texte."""
    if isinstance(contenu, str):
        return contenu
    if isinstance(contenu, list):
        return " ".join(texte(c) for c in contenu)
    if isinstance(contenu, dict):
        return contenu.get("text", "")
    return str(contenu)


def _journal_md(phrases) -> str:
    phrases = list(phrases or [])
    if not phrases:
        return ""
    return "### Journal des actions\n\n" + "\n".join(f"- {p}" for p in phrases)


def _statut_md() -> str:
    modele = llm.modele_qui_repond()
    return f"**Modèle d'IA :** {modele}" if modele else "**Modèle d'IA :** -"


def _alerte_cle() -> str:
    """Message explicite au démarrage si aucune clé d'API n'est configurée."""
    try:
        fournisseurs = llm.lister_fournisseurs()
    except Exception as erreur:
        return f"**Configuration :** problème dans le .env - {erreur}"
    noms = {f["nom"] for f in fournisseurs}
    if "groq" not in noms and "gemini" not in noms:
        return ("**Configuration :** aucune clé Groq ni Gemini détectée. "
                "L'agent essaiera Ollama (s'il tourne). Copie `.env.exemple` en `.env` "
                "et mets ta clé gratuite dans `GROQ_API_KEY`, puis relance `python app.py`.")
    return ""


def _json_de_session(session) -> str:
    if not session or not session.get("modele"):
        return ""
    return json.dumps(session["modele"], ensure_ascii=False, indent=2)


def _iframe_mermaid(code: str) -> str:
    """Un iframe srcdoc qui charge Mermaid.js et affiche le code fourni."""
    document = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<script src='https://cdn.jsdelivr.net/npm/mermaid@13/dist/mermaid.min.js'></script>"
        "<style>body{margin:0;padding:10px;font-family:system-ui,sans-serif;background:#fff}"
        "</style></head><body><pre class='mermaid'>"
        + html.escape(code)
        + "</pre><script>mermaid.initialize({startOnLoad:true});</script></body></html>"
    )
    return (
        '<iframe srcdoc="' + html.escape(document, quote=True) + '" '
        'style="width:100%;height:520px;border:1px solid #d1d5db;border-radius:8px;">'
        "</iframe>"
    )


def _html_diagramme(modele):
    """(html, code_mermaid) : iframe Mermaid + plan B textuel toujours disponible."""
    if not modele:
        return ("<p>Aucun diagramme pour le moment. Lance un audit ou décris ton modèle "
                "en mode mentor.</p>", "")
    try:
        code = outils.dessiner_diagramme(modele)
        plan_b = outils.diagramme_textuel(modele)
    except Exception as erreur:
        return (f"<p>Le diagramme n'a pas pu être fabriqué : {html.escape(str(erreur))}</p>", "")
    bloc_secours = (
        '<details style="margin-top:8px" open><summary>Plan B : liste textuelle '
        '(si Mermaid ne s\'affiche pas)</summary>'
        "<pre style='white-space:pre-wrap'>" + html.escape(plan_b) + "</pre></details>"
    )
    return (_iframe_mermaid(code) + bloc_secours, code)


def _markdown_tables(resultat: dict) -> str:
    """Rend la proposition de tables (Module B) en Markdown lisible."""
    lignes = ["### Proposition de tables (Module B)", ""]
    for table in resultat.get("tables", []):
        cles = ", ".join(table.get("cles") or []) or "aucune"
        colonnes = ", ".join(table.get("colonnes") or []) or "aucune"
        lignes.append(f"**{table.get('nom', '?')}** - clé primaire : {cles} ; colonnes : {colonnes}")
        for fk in table.get("cles_etrangeres", []):
            lignes.append(
                "  - clé étrangère " + ", ".join(fk.get("colonnes", []))
                + " → " + fk.get("table", "?")
                + " (" + ", ".join(fk.get("colonnes_table", [])) + ")"
            )
    lignes.append("")
    remarques = resultat.get("remarques") or []
    if remarques:
        lignes.append("**Remarques (à vérifier avec l'étudiant) :**")
        lignes.extend(f"- {r}" for r in remarques)
    lignes.append("")
    lignes.append("Ce ne sont que des **propositions** : vérifie chaque clé étrangère avec le cours.")
    return "\n".join(lignes)


def proposer_tables_ui(session, chat):
    """Bouton de l'onglet Module B : propose tables + SQL à partir du modèle courant."""
    if session is None:
        return _sorties(session, chat)
    if not session.get("modele"):
        session["_module_b_md"] = ("Lance d'abord un audit (ou décris ton modèle en mode mentor) : "
                                   "il n'y a pas encore de modèle pour le Module B.")
        session["_module_b_sql"] = ""
        return _sorties(session, chat)
    try:
        resultat = outils.proposer_tables(session["modele"])
        session["_module_b_md"] = _markdown_tables(resultat)
        session["_module_b_sql"] = resultat.get("sql", "")
    except Exception as erreur:
        session["_module_b_md"] = ("Module B impossible : " + type(erreur).__name__
                                   + " - " + str(erreur))
        session["_module_b_sql"] = ""
    return _sorties(session, chat)


def _bilan_affichage(session) -> str:
    """Contenu de l'onglet Bilan : un message d'attente tant que ce n'est pas fini."""
    if session is None:
        return "Aucun bilan pour le moment. Commence par une session et un audit."
    if session.get("etat") == "BILAN":
        contenu = session.get("_bilan") or ""
        if not contenu:
            try:
                contenu = agent._generer_bilan(session)
                session["_bilan"] = contenu
            except Exception as erreur:
                contenu = ("Le bilan n'a pas pu être fabriqué : "
                           + type(erreur).__name__ + " - " + str(erreur))
        return contenu
    restants = len(session.get("erreurs") or [])
    phrase = ("Le bilan final n'est pas encore prêt. État actuel : **"
              + str(session.get("etat", "?")) + "**.")
    if restants:
        phrase += f" Il reste {restants} problème(s) à corriger en mode mentor."
    phrase += ("\n\nQuand tu auras audité ton modèle et corrigé ses erreurs, "
               "ce panneau affichera les notions maîtrisées, les notions à revoir, "
               "le nombre d'indices utilisés et le diagramme final.")
    return "### Bilan\n\n" + phrase


def _sorties(session, chat, journal_md=None, rapport_md=None, bilan_md=None):
    """Le tuple standard des 11 sorties partagées par tous les callbacks."""
    if session is None:
        return (None, chat or [], "", _html_diagramme(None)[0], "",
                journal_md or "", rapport_md or "", bilan_md or "", _statut_md(), "", "")

    diagramme_html, diagramme_code = _html_diagramme(session.get("modele"))
    if journal_md is None:
        journal_md = _journal_md(session.get("journal"))
    if rapport_md is None:
        rapport_md = session.get("_rapport_audit", "")
    if bilan_md is None:
        bilan_md = _bilan_affichage(session)
    return (
        session,
        chat or [],
        _json_de_session(session),
        diagramme_html,
        diagramme_code,
        journal_md,
        rapport_md,
        bilan_md,
        _statut_md(),
        session.get("_module_b_md", ""),
        session.get("_module_b_sql", ""),
    )


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------

CHOIX_METHODES = [("UML", "uml"), ("Merise - MCD", "merise")]
CHOIX_TYPES_UML_MVP = [("Diagramme de classes", "classes"),
                         ("Diagramme de cas d'utilisation", "cas_utilisation"),
                         ("Diagramme de séquence", "sequence")]
CHAMP_TYPES_UML_HORS_MVP = [
    ("Diagramme d'états-transitions", "etats"),
    ("Diagramme d'activité", "activite"),
    ("Diagramme d'objets", "objets"),
    ("Diagramme de communication", "communication"),
    ("Diagramme de composants", "composants"),
    ("Diagramme de déploiement", "deploiement"),
]
CHOIX_METHODES_L1 = [("Merise - MCD", "merise")]
MESSAGE_UML_L1 = (
    "UML est enseigné en L2 et L3 : en L1, seul Merise (MCD) est accessible. "
    "Le choix de la méthode a été ramené à Merise - MCD."
)


def description_pour(methode: str, type_uml: str):
    """Le prompt détaillé affiché correspond au type de diagramme UML choisi."""
    if methode == "merise":
        return MODELE_PROMPT_DETAILLE
    return MODELES_PROMPTS_DETAILLES.get(type_uml, MODELE_PROMPT_DETAILLE)


def methode_pour_le_niveau(methode: str, niveau: str) -> str:
    """En L1, UML n'est pas accessible : la méthode retombe sur Merise."""
    if niveau == "L1" and methode == "uml":
        return "merise"
    return methode


def nouvelle_session(methode: str, niveau: str, type_uml: str = "classes"):
    methode = methode_pour_le_niveau(methode, niveau)
    session = agent.nouvelle_session(methode, niveau, type_uml)
    bienvenue = (
        "Bonjour, je suis Mentor. Je t'aide à concevoir en UML ou en Merise, "
        "et à comprendre tes erreurs avec des questions et des indices.\n\n"
        "Écris ton sujet ou la description de ton modèle dans le message ci-dessous. "
        "Je te poserai d'abord quelques questions pour clarifier ton sujet."
    )
    chat = [{"role": "assistant", "content": bienvenue}]
    return _sorties(session, chat, journal_md="", rapport_md="")


def envoyer_chat(message, chat, session, methode, niveau, type_uml: str = "classes"):
    if session is None:
        session = agent.nouvelle_session(
            methode_pour_le_niveau(methode, niveau), niveau, type_uml)
    message = (message or "").strip()
    if not message:
        return _sorties(session, chat)
    session.pop("_module_b_md", None)
    session.pop("_module_b_sql", None)
    reponse = agent.envoyer_message(session, message)
    chat = list(chat or [])
    chat.append({"role": "user", "content": message})
    chat.append({"role": "assistant", "content": reponse})
    if session.get("etat") == "BILAN":
        session["_bilan"] = reponse
    return _sorties(session, chat)


def envoyer_chat_et_afficher(message, chat, session, methode, niveau,
                             type_uml: str = "classes"):
    """Envoie un message au mentor et, quand le modèle vient d'être extrait,
    ouvre l'onglet Diagramme pour que l'étudiant le voie tout de suite."""
    avant = session.get("etat") if isinstance(session, dict) else None
    resultat = envoyer_chat(message, chat, session, methode, niveau, type_uml)
    apres = resultat[0].get("etat") if resultat[0] else None
    if avant != "MODELISER" and apres == "MODELISER":
        return (*resultat, gr.update(selected="diagramme"))
    return (*resultat, gr.update())


def valider_modele_ui(json_text, chat, session, methode, niveau,
                      type_uml: str = "classes"):
    if session is None:
        session = agent.nouvelle_session(
            methode_pour_le_niveau(methode, niveau), niveau, type_uml)
    session.pop("_module_b_md", None)
    session.pop("_module_b_sql", None)
    reponse = agent.valider_modele(session, json_text)
    chat = list(chat or [])
    chat.append({"role": "user", "content": "Je valide ce modèle JSON."})
    chat.append({"role": "assistant", "content": reponse})
    if session.get("etat") == "BILAN":
        session["_bilan"] = reponse
    return _sorties(session, chat)


def passer_en_mentor(session, chat):
    if session is None or not session.get("modele"):
        chat = list(chat or []) + [{"role": "assistant", "content":
            "Lance d'abord un audit en mode autonome (ou décris ton sujet en mode mentor) "
            "pour que nous ayons un modèle à corriger."}]
        return _sorties(session, chat)
    reponse = agent.demarrer_mentor(session)
    chat = list(chat or []) + [{"role": "assistant", "content": reponse}]
    if session.get("etat") == "BILAN":
        session["_bilan"] = reponse
    return _sorties(session, chat)


def passer_en_mentor_et_afficher(session, chat):
    """Comme passer_en_mentor, puis ouvre l'onglet Mode mentor (sinon on ne voit rien)."""
    return (*passer_en_mentor(session, chat), gr.update(selected="mentor"))


def valider_et_afficher_mentor(json_text, chat, session, methode, niveau,
                               type_uml: str = "classes"):
    """Valider le JSON puis ouvrir l'onglet Mode mentor pour voir la suite."""
    return (*valider_modele_ui(json_text, chat, session, methode, niveau, type_uml),
            gr.update(selected="mentor"))


def changer_niveau(methode, niveau, type_uml):
    """Change de niveau, relance la session et masque UML si l'on passe en L1."""
    methode = methode_pour_le_niveau(methode, niveau)
    sortie = nouvelle_session(methode, niveau, type_uml)
    choix = CHOIX_METHODES_L1 if niveau == "L1" else CHOIX_METHODES
    return (*sortie,
            gr.update(choices=choix, value=methode),
            gr.update(interactive=(niveau != "L1")),
            gr.update(value=description_pour(methode, type_uml)))


def lancer_audit(description, methode, niveau, session, chat,
                 type_uml: str = "classes", image=None):
    """Générateur : lance l'audit texte ou photo et montre le journal au fur et à mesure."""
    if not (description or "").strip():
        if image:
            message = ("Écris d'abord l'énoncé de l'exercice, puis ajoute la photo "
                       "de ton diagramme et clique sur « Lire la photo et vérifier le diagramme ».")
        else:
            message = ("Écris d'abord une description (ou choisis un exemple), "
                       "puis relance l'audit.")
        chat = list(chat or []) + [{"role": "assistant", "content": message}]
        yield (*_sorties(session, chat), gr.update())
        return

    if methode == "uml" and niveau == "L1":
        chat = list(chat or []) + [{"role": "assistant", "content": MESSAGE_UML_L1}]
        yield (*_sorties(session, chat), gr.update())
        return

    journal = []
    file_attente: queue.Queue = queue.Queue()
    resultat = {}

    def on_etape(phrase):
        file_attente.put(("journal", phrase))

    def travail():
        try:
            resultat["valeur"] = agent.audit_automatique(
                description, methode, niveau, on_etape=on_etape,
                type_diagramme=type_uml, image=image
            )
        except Exception as erreur:  # filet de sécurité, l'agent gère déjà les pannes usuelles
            resultat["erreur"] = f"{type(erreur).__name__} : {erreur}"
        finally:
            file_attente.put(("fin", None))

    fil = threading.Thread(target=travail, daemon=True)
    fil.start()

    # Premier affichage : on vide le rapport précédent et on montre le journal naissant.
    yield (*_sorties(session, chat, journal_md=_journal_md([]),
                      rapport_md="", bilan_md=""), gr.update())

    while True:
        genre, contenu = file_attente.get()
        if genre == "journal":
            journal.append(contenu)
            yield (*_sorties(session, chat, journal_md=_journal_md(journal),
                              rapport_md="", bilan_md=""), gr.update())
        else:
            break

    if "erreur" in resultat:
        chat = list(chat or []) + [{"role": "assistant", "content":
            "L'audit s'est arrêté sur une erreur inattendue : " + resultat["erreur"]}]
        yield (*_sorties(session, chat, journal_md=_journal_md(journal),
                          rapport_md="", bilan_md=""), gr.update())
        return

    r = resultat["valeur"]
    session = agent.session_depuis_audit(r, methode, niveau)
    session["_rapport_audit"] = r.get("rapport", "")
    session["_bilan"] = ""
    if agent._modele_est_vide(r.get("modele") or {}) or not r.get("erreurs"):
        # Plan de départ ou modèle sans erreur : on peut continuer en mentor plus tard.
        if agent._modele_est_vide(r.get("modele") or {}):
            session["etat"] = "CLARIFIER"
    if agent._modele_est_vide(r.get("modele") or {}):
        message_audit = ("L'audit autonome est terminé, mais il manque encore des éléments "
                         "pour un modèle complet. Lis le plan de départ dans le rapport.")
    elif r.get("erreurs"):
        message_audit = ("L'audit autonome est terminé. Lis le rapport et le journal. "
                         "Clique sur « Passer en mode mentor » pour corriger les erreurs "
                         "une par une.")
    else:
        message_audit = ("L'audit autonome est terminé. Aucune erreur n'a été détectée "
                         "par les règles. Lis le rapport et vérifie le diagramme.")
    if image:
        message_audit = "Photo lue et vérifiée. " + message_audit
    chat = [{"role": "assistant", "content": message_audit}]
    selection = gr.update(selected="diagramme") if r.get("diagramme") else gr.update()
    yield (*_sorties(session, chat, journal_md=_journal_md(r.get("journal") or journal),
                      rapport_md=r.get("rapport", "")), selection)


# ---------------------------------------------------------------------------
# Construire l'interface
# ---------------------------------------------------------------------------

def creer_interface():
    with gr.Blocks(title="Agent Mentor de Conception") as demo:
        gr.HTML(
            FONT_AWESOME +
            '<h1 style="margin-bottom:0">'
            '<i class="fa-solid fa-graduation-cap"></i> Agent Mentor de Conception</h1>'
            '<p style="margin-top:4px">Un mentor UML et Merise qui vérifie ton modèle '
            'avec des règles fiables et t\'explique comment le corriger.</p>'
        )

        with gr.Row():
            methode = gr.Radio(
                choices=CHOIX_METHODES,
                value="uml", label="Méthode",
            )
            type_uml = gr.Dropdown(
                choices=CHOIX_TYPES_UML_MVP,
                value="classes", label="Type de diagramme UML",
                info="S'applique à la méthode UML ; ignoré pour Merise.",
            )
            niveau = gr.Radio(choices=["L1", "L2", "L3"], value="L2",
                              label="Niveau de l'étudiant")
            bouton_nouvelle = gr.Button("Nouvelle session", variant="secondary")

        gr.Markdown(
            "**Périmètre MVP :** MCD Merise vers MLD/SQL, diagramme de classes, "
            "cas d'utilisation et séquence. Les autres types (états-transitions, "
            "activité, objets, communication, composants, déploiement) sont en perspective."
        )
        gr.Markdown(
            "**Accès par niveau :** UML est enseigné en L2 et L3. En L1, le choix "
            "de la méthode est limité à Merise - MCD (le sélecteur UML est désactivé)."
        )
        statut = gr.Markdown("**Modèle d'IA :** -")
        gr.Markdown(_alerte_cle())

        with gr.Tabs() as onglets_principaux:
            with gr.Tab("Mode autonome", id="autonome"):
                gr.Markdown(
                    "1. Choisis la méthode et le type de diagramme. 2. Colle ton énoncé "
                    "d'exercice ou la description de ton modèle. 3. Clique sur **Lancer "
                    "l'audit**. Le journal se remplit, puis le rapport apparaît et "
                    "l'onglet **Diagramme** s'ouvre automatiquement."
                )
                description = gr.Textbox(
                    value=MODELE_PROMPT_DETAILLE,
                    lines=15,
                    label="Énoncé ou modèle actuel",
                )
                bouton_audit = gr.Button("Lancer l'audit", variant="primary")

                gr.Markdown(
                    "### Vérifier une photo ou une capture de ton diagramme\n"
                    "Écris d'abord l'énoncé complet de l'exercice ci-dessus, puis ajoute "
                    "la photo ou la capture de ton diagramme. L'agent la transcrit en "
                    "JSON, lance les mêmes règles et t'explique ce qui est correct "
                    "et ce qui doit être corrigé."
                )
                image_diagramme = gr.Image(
                    type="filepath", label="Photo ou capture du diagramme",
                    height=300,
                )
                bouton_photo = gr.Button(
                    "Lire la photo et vérifier le diagramme", variant="primary"
                )

                journal_md = gr.Markdown()
                rapport_md = gr.Markdown()
                bouton_mentor = gr.Button("Passer en mode mentor")

            with gr.Tab("Mode mentor", id="mentor"):
                chatbot = gr.Chatbot(
                    label="Dialogue avec Mentor", height=460,
                    placeholder="Décris ton sujet ou ton modèle…",
                    show_label=True,
                )
                with gr.Row():
                    message_box = gr.Textbox(label="Ton message", lines=2, scale=4,
                                             placeholder="Écris ta réponse ou ta correction…")
                    bouton_envoyer = gr.Button("Envoyer", variant="primary", scale=1)
                gr.Markdown(
                    "Le modèle décodé apparaît dans l'onglet **Modèle JSON** : "
                    "corrige-le si besoin, puis clique sur **Valider le modèle et vérifier**. "
                    "Les erreurs sont traitées une par une ; écris ta correction en langage naturel."
                )

            with gr.Tab("Modèle JSON", id="modele-json"):
                gr.Markdown(
                    "Modèle pivot (section 7 du cahier). Tu peux le corriger à la main, "
                    "puis **Valider le modèle et vérifier**."
                )
                modele_json = gr.Code(value="", language="json", lines=22,
                                      label="Modèle pivot (modifiable)",
                                      interactive=True)
                bouton_valider = gr.Button("Valider le modèle et vérifier",
                                           variant="primary")

            with gr.Tab("Diagramme", id="diagramme"):
                gr.Markdown(
                    "Le diagramme est fabriqué à partir du JSON (jamais par l'IA). "
                    "S'il ne s'affiche pas (pas d'internet), le plan B textuel est "
                    "dans le bloc « Plan B » sous le cadre."
                )
                diagramme_html = gr.HTML(
                    "<p>Aucun diagramme pour le moment.</p>"
                )
                diagramme_code = gr.Code(
                    value="", language="markdown", lines=14,
                    label="Texte Mermaid (à coller dans mermaid.live)",
                    interactive=False,
                )

            with gr.Tab("Bilan", id="bilan"):
                bilan_md = gr.Markdown()

            with gr.Tab("MLD & SQL (Module B)", id="module-b"):
                gr.Markdown(
                    "**MLD et SQL (Module B)** : à partir du MCD Merise (ou du diagramme de classes), "
                    "propose les tables, clés primaires et étrangères et un SQL simple. "
                    "Ce sont des **propositions à vérifier** avec l'étudiant."
                )
                bouton_moduleb = gr.Button("Proposer les tables et le SQL (Module B)",
                                           variant="primary")
                moduleb_md = gr.Markdown()
                moduleb_sql = gr.Code(value="", language="sql", lines=18,
                                      label="SQL proposé (à vérifier)", interactive=False)

        session_state = gr.State(None)

        sorties = [session_state, chatbot, modele_json, diagramme_html,
                   diagramme_code, journal_md, rapport_md, bilan_md, statut,
                   moduleb_md, moduleb_sql]

        # Au chargement de la page : une session prête à l'emploi.
        demo.load(nouvelle_session, inputs=[methode, niveau, type_uml], outputs=sorties)

        bouton_nouvelle.click(nouvelle_session, inputs=[methode, niveau, type_uml], outputs=sorties)

        # Changer de méthode relance une nouvelle session (cahier §10).
        methode.change(nouvelle_session, inputs=[methode, niveau, type_uml], outputs=sorties)
        niveau.change(changer_niveau, inputs=[methode, niveau, type_uml],
                      outputs=sorties + [methode, type_uml, description])

        # Changer de type de diagramme UML relance une session et adapte le prompt.
        type_uml.change(nouvelle_session, inputs=[methode, niveau, type_uml], outputs=sorties)
        methode.change(description_pour, inputs=[methode, type_uml], outputs=[description])
        type_uml.change(description_pour, inputs=[methode, type_uml], outputs=[description])

        bouton_audit.click(
            lancer_audit,
            inputs=[description, methode, niveau, session_state, chatbot, type_uml],
            outputs=sorties + [onglets_principaux],
        )
        bouton_photo.click(
            lancer_audit,
            inputs=[description, methode, niveau, session_state, chatbot, type_uml,
                    image_diagramme],
            outputs=sorties + [onglets_principaux],
        )

        bouton_envoyer.click(
            envoyer_chat_et_afficher,
            inputs=[message_box, chatbot, session_state, methode, niveau, type_uml],
            outputs=sorties + [onglets_principaux],
        )
        message_box.submit(
            envoyer_chat_et_afficher,
            inputs=[message_box, chatbot, session_state, methode, niveau, type_uml],
            outputs=sorties + [onglets_principaux],
        )

        bouton_valider.click(
            valider_et_afficher_mentor,
            inputs=[modele_json, chatbot, session_state, methode, niveau, type_uml],
            outputs=sorties + [onglets_principaux],
        )

        bouton_mentor.click(
            passer_en_mentor_et_afficher,
            inputs=[session_state, chatbot],
            outputs=sorties + [onglets_principaux],
        )

        bouton_moduleb.click(
            proposer_tables_ui,
            inputs=[session_state, chatbot],
            outputs=sorties,
        )

    demo.queue()
    return demo


# Le notebook demarrage.ipynb fait : from app import demo ; demo.launch(share=True)
demo = creer_interface()


if __name__ == "__main__":
    demo.launch(share=("google.colab" in sys.modules))
