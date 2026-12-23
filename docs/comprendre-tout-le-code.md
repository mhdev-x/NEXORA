# NEXORA - Le code de A à Z

Parcours guidé pour comprendre le fonctionnement du logiciel, sans lire chaque ligne.

## 0. Comment lire ce document

Le code fait environ 9 000 lignes Python, dont à peu près 2 000 pour les tests. Personne ne vous demandera de le réciter. On suit le chemin d'une information, on ouvre les fonctions qui portent une décision, et on repère les tests qui prouvent qu'elles marchent.

Pour chaque fonction importante, posez quatre questions :

1. Que reçoit-elle ?
2. Que fait-elle ?
3. Que renvoie-t-elle ?
4. Pourquoi est-elle utile ?

Le trajet général est toujours le même :

```text
Texte de l'étudiant
  -> extraire_modele
  -> modèle JSON normalisé
  -> verifier_modele
  -> liste de constats (code, gravité, éléments, message)
  -> comparer_modele_enonce
  -> contradiction S1 éventuelle
  -> dessiner_diagramme et rapport
  -> mode mentor : une erreur à la fois
```

Le LLM transforme le langage en JSON et rédige. Les règles Python, `hints.json` et les tests décident du verdict.

## 1. Vue d'ensemble : les sept modules

| Fichier | Lignes | Rôle principal |
|---|---:|---|
| `app.py` | 658 | interface Gradio, quatre onglets, callbacks |
| `agent.py` | 1 635 | orchestration, audit, session, mentor, jury virtuel |
| `outils.py` | 1 874 | normalisation, extraction, comparaison, diagrammes, MLD et SQL |
| `rules.py` | 845 | règles UML de classes U1–U11 et règles Merise M1–M9 |
| `regles_autres_uml.py` | 1 012 | cas d'utilisation, séquence et autres diagrammes UML |
| `llm.py` | 351 | fournisseurs d'IA, bascule, appels avec ou sans outils |
| `prompts.py` | 626 | prompts, schémas JSON et schémas d'outils |

Les trois couches sont simples :

- **interface** : `app.py` affiche et transmet les clics ;
- **orchestration** : `agent.py` choisit la suite des opérations ;
- **décision** : `outils.py`, `rules.py` et `regles_autres_uml.py` traitent les données.

`llm.py` et `prompts.py` sont les branchements vers le modèle de langage. Un fournisseur peut être remplacé sans changer les règles. Un prompt ne décide jamais seul : le code valide et relit sa réponse.

## 2. Les deux formats à connaître

### Le modèle JSON

C'est le pivot du programme. Un texte devient un modèle, tous les outils lisent ce modèle, et le diagramme en est déduit.

Pour un diagramme de classes UML :

```json
{
  "methode": "uml",
  "type_diagramme": "classes",
  "classes": [
    {"nom": "Client", "abstraite": false, "parent": null,
     "attributs": [{"nom": "id_client", "type": "Integer"}]}
  ],
  "associations": [
    {"nom": "passe", "type": "association", "extremites": []}
  ],
  "hypotheses": []
}
```

Un MCD Merise a des `entites` avec `attributs` et un champ `identifiant`, et des `associations` avec des `pattes` qui portent une `cardinalite`. Un diagramme de cas d'utilisation a `acteurs`, `cas_utilisation`, `associations` et `relations`. Les autres types ont chacun leur forme, normalisée au même endroit.

### Le constat

Toutes les règles renvoient des objets de cette forme :

```json
{"code": "U9", "gravite": "erreur", "elements": ["Commande", "id_client"],
 "message_technique": "Clé étrangère déguisée dans une classe UML"}
```

`code` identifie la règle, `gravite` vaut `erreur` ou `avertissement`, `elements` cite les objets concernés. Le même format sert au rapport, au mentor, au jury et aux tests. C'est pour cela qu'une nouvelle règle n'a pas besoin de tout réinventer.

### La session

La session est un dictionnaire Python côté serveur. Ses clés principales sont :

- `methode`, `type_diagramme`, `niveau_etudiant`, `etat` ;
- `modele`, `erreurs` ;
- `niveau_indice`, `essais`, `notions_maitrisees`, `notions_a_revoir`, `nb_indices_utilises` ;
- `historique`, `journal`.

Les clés préfixées par `_` sont internes : `_sujet`, `_comprehension`, `_enonce`, `_regles_gestion`, `_jury`. L'état de la session survit d'un clic à l'autre dans `gr.State(None)` ; il n'y a pas de base de données.

## 3. `app.py` : l'interface

`creer_interface()` construit un `gr.Blocks` avec quatre onglets :

1. **Audit** : zone de texte, bouton « Lancer l'audit », journal, rapport, Modèle JSON replié.
2. **Mentor** : chatbot, champ de message, Bilan replié et bouton « Lancer le jury virtuel ».
3. **Diagramme** : rendu Mermaid et plan B textuel.
4. **MLD & SQL** : bouton de proposition, texte et SQL.

### `_sorties` et les callbacks

Chaque callback Gradio renvoie le même tuple de onze valeurs : session, chat, JSON, HTML et code du diagramme, journal, rapport, bilan, statut du modèle, texte et SQL du Module B. `_sorties()` construit ce tuple pour éviter de recopier la logique.

Les actions de l'interface sont :

| Callback | Ce qu'il fait |
|---|---|
| `lancer_audit` | lance l'audit et diffuse le journal avec un générateur |
| `envoyer_chat_et_afficher` | envoie un message au mentor et ouvre le diagramme quand un modèle vient d'être extrait |
| `valider_modele_ui` et `valider_et_afficher_mentor` | relisent le JSON modifié, puis appellent `agent.valider_modele` |
| `passer_en_mentor_et_afficher` | passe du résultat d'audit au mentor |
| `lancer_jury_virtuel_ui` | démarre trois questions de soutenance |
| `proposer_tables_ui` | appelle le Module B |

### Le lancement d'un audit

`lancer_audit` est un générateur. Il vérifie d'abord si la description est vide, si l'étudiant est en L1 avec UML, et si le type de diagramme est incohérent avec une description qui parle de multiplicités. Ensuite, il lance un thread qui appelle `agent.audit_avec_boucle_agent` avec une fonction `on_etape`. Le thread place les messages dans une `queue.Queue` ; le générateur les affiche au fur et à mesure.

Quand l'audit finit, `agent.session_depuis_audit` crée la session, et l'application garde le rapport dans `session["_rapport_audit"]`.

`_iframe_mermaid(code)` assemble un document HTML contenant le code Mermaid. Le fichier `assets/mermaid.min.js` est servi localement par Gradio. Si le fichier manquait, un CDN servirait de secours. `_html_diagramme` ajoute toujours le plan B textuel.

## 4. `agent.py` : le chef d'orchestre

### L'entrée et la session

`nouvelle_session(methode, niveau_etudiant, type_diagramme)` crée le dictionnaire décrit plus haut. Elle vérifie aussi qu'un étudiant de L1 ne peut pas choisir UML. `verifier_acces_niveau` est la garde, aussi appliquée côté interface.

`envoyer_message(session, message)` est le point d'entrée du mentor. Il ajoute le message à l'historique, observe `session["etat"]`, puis aiguille :

- `CLARIFIER` : `_etape_clarifier` pose des questions ou extrait un premier modèle ;
- `MODELISER` : l'étudiant doit valider son JSON ;
- `VERIFIER` : l'agent affiche la première erreur ou le bilan ;
- `MENTORER` : `_etape_mentorer` corrige une erreur à la fois ;
- `BILAN` : questions libres ou jury virtuel.

`valider_modele` normalise le JSON proposé, compare la méthode et le type à la session, vérifie le modèle, puis passe en `MENTORER` ou en `BILAN`. `session_depuis_audit` part du résultat d'un audit et prépare la même session.

### Les deux chemins d'audit

`audit_automatique` est le parcours fixe historique : il extrait, vérifie, analyse, dessine et rédige dans un ordre décidé par le code. `audit_avec_boucle_agent` est le mode optionnel « Boucle d'agent complète » : le LLM choisit ses outils, mais le code impose la vérification finale. L'interface utilise par défaut `audit_automatique(..., redaction_ia=False)` : même extraction, mêmes règles, même S1, sans la sélection d'outils ni la reformulation IA du rapport.

Le second fonctionne ainsi :

1. Le message système est `PROMPT_AGENT` ; l'énoncé et le type sont dans le message utilisateur.
2. `llm.appeler_llm_outils(messages, SCHEMAS_OUTILS)` rend un message contenant d'éventuels `tool_calls`.
3. Pour chaque appel, le code lit son nom et ses arguments, puis appelle `outils.FONCTIONS[nom](**arguments)`.
4. Le journal reçoit une ligne « l'agent choisit … Raison : … » et le résumé du résultat.
5. `verifier_modele` est obligatoire après la dernière extraction. Le modèle de l'étudiant n'est pas modifié par le LLM : dans le code, `verifier_modele` reçoit toujours le dernier modèle extrait.
6. À la fin, le code recalcule la vérification, les contradictions avec l'énoncé, le diagramme et le rapport. En cas d'échec, `audit_automatique` reprend et le journal est conservé.

Les outils disponibles sont dans `SCHEMAS_OUTILS` : `extraire_modele`, `verifier_modele`, `comparer_a_l_enonce`, `chercher_dans_documents`, `dessiner_diagramme`, `proposer_tables` et `donner_indice`. Ils sont limités à huit étapes.

### Le rapport

`_preparer_constats` complète chaque constat avec la question de niveau 1 (ou la question spécifique de S1), l'indice de niveau 2 et un extrait du cours.

`composer_rapport` produit un Markdown déterministe : titre, contradictions, modèle JSON, diagramme, erreurs, extraits, hypothèses et conclusion. Pour S1, la question est placée avant le bloc JSON. `_rediger_rapport` peut demander au LLM une version plus lisible, puis `_rapport_ia_acceptable` vérifie qu'elle contient les bons éléments ; sinon le rapport déterministe est conservé.

`_trier_erreurs` place S1 en tête, puis les erreurs, puis les avertissements. `_compter` donne les totaux.

### Le mentor

`_presenter_erreur_courante` prend la première erreur, lit le niveau dans `niveau_indice` et appelle `outils.donner_indice(code, niveau)`. Le compteur `nb_indices_utilises` est incrémenté.

`_etape_mentorer` suit cet ordre :

1. Si une question de compréhension est en attente, répondre passe par `_evaluer_comprehension`.
2. Si le message demande la solution, le niveau 4 est donné.
3. Si le message est une question (question mark ou mot interrogatif), l'agent vérifie le sujet et répond avec `prompt_systeme_mentor`, sans monter le niveau.
4. Sinon, c'est une tentative de correction : elle passe par `_extraire_selon_type` avec le modèle courant.
5. Si l'erreur a disparu : refuser la correction si un élément nommé a été supprimé (`_correction_par_suppression`), sinon demander une explication.
6. Si l'erreur reste : enregistrer le modèle, augmenter `essais` et `niveau_indice`, et afficher l'indice suivant.
7. Si la correction a fait disparaître l'erreur, `_evaluer_comprehension` demande au LLM si l'explication est suffisante. Sans IA, elle retourne `None` et la notion va dans `notions_a_revoir` ; la longueur du texte ne suffit jamais.

`_generer_bilan` affiche les notions maîtrisées, les notions à revoir, le nombre d'indices et le diagramme final. `_repondre_apres_bilan` laisse ensuite poser une question libre avec le modèle final comme contexte.

### Le jury virtuel

`demarrer_jury_virtuel` demande trois questions à `_questions_jury_virtuel`. Chaque question doit citer un élément présent dans le modèle. Si le LLM échoue ou produit moins de trois questions valides, un repli déterministe en fabrique à partir des classes, entités, associations ou attributs.

`_repondre_jury_virtuel` évalue la réponse (`_evaluer_reponse_jury`), relance une seule fois si elle est vague, ajoute alors l'élément aux notions à revoir et termine par un bilan. Le jury est limité à trois questions.

### Autres fonctions utiles

- `_resume_modele`, `_resume_sortie_outil` : résumés lisibles pour le journal.
- `_hypotheses_modele` : signale les informations manquantes ou déduites.
- `_demande_solution` : expressions du type « donne-moi la solution ».
- `_questions_clarification`, `_questions_repli` : début du mode mentor.
- `repondre` : ancienne signature du notebook, conservée pour compatibilité.

## 5. `outils.py` : la boîte à outils

### Normalisation

`normaliser_modele(modele)` est appelé avant presque chaque traitement. Il choisit le normaliseur du type (`_normaliser_modele_uml`, `_normaliser_modele_merise`, `_normaliser_cas_utilisation`, `_normaliser_sequence`, etc.), ajoute les champs manquants et conserve les `hypotheses`. Il accepte quelques variantes de noms et de types. Il ne corrige pas le fond : une entité sans identifiant reste sans identifiant et sera signalée par M1.

### Extraction

`extraire_modele(texte, methode, modele_courant=None, type_diagramme="classes")` :

- lit directement un JSON si l'étudiant en a collé un ;
- sinon, appelle le LLM avec `prompt_extraction(methode, type_diagramme)` et `json_mode=True` ;
- relit le JSON avec `_lire_json`, le normalise, et redemande une fois en cas de JSON invalide ;
- si `modele_courant` est fourni, demande une modification du modèle complet, sans repartir de zéro ;
- lève `ErreurExtraction` après deux essais ratés.

### Comparaison avec l'énoncé

`extraire_regles_gestion(texte)` demande au LLM une liste de règles : phrase, sujet, objet, maximum. La fonction refuse une règle dont la phrase n'est pas retrouvée dans l'énoncé. `_citation_normalisee` met seulement les accents, les espaces et la casse sous une forme comparable ; les mots doivent rester ceux du texte.

`comparer_modele_enonce(modele, regles)` fait la comparaison en Python. Pour Merise, il lit la cardinalité de la patte du sujet ; pour UML classes, il lit la multiplicité de l'extrémité de l'objet. Si le maximum annoncé et le maximum écrit diffèrent, il crée un constat S1 contenant la phrase, la cardinalité et la question.

`comparer_a_l_enonce(enonce, modele)` est l'outil de la boucle d'agent : il enveloppe les deux fonctions dans un seul appel et renvoie les règles retenues et les contradictions.

### Vérification et indices

`verifier_modele(modele)` normalise puis appelle `rules.verifier`. C'est un simple aiguillage, sans appel IA. `donner_indice(code, niveau)` lit `rules.HINTS` chargé depuis `hints.json`. `chercher_dans_documents(mots)` fait une recherche par score de mots dans `documents/`.

### Diagrammes et Module B

`dessiner_diagramme(modele)` aiguille vers `_diagramme_uml`, `_diagramme_cas_utilisation`, `_diagramme_sequence`, `_diagramme_merise`, ou un des autres types. Il renvoie le code Mermaid, construit uniquement à partir du JSON. `diagramme_textuel` fournit le plan B sous forme de liste.

`proposer_tables(modele)` appelle `_tables_merise` ou `_tables_uml`, ajoute un champ `sql` avec `generer_sql`. Pour Merise : une entité devient une table ; une association plusieurs-à-plusieurs devient une table de jonction ; une association un-à-plusieurs envoie la clé de l'entité côté N vers la table de l'entité côté 1. Une association réflexive reçoit une table de jonction avec deux rôles. Des tests vérifient ces choix, y compris les pattes dans l'ordre inverse, le cas 0,1 et la réflexivité.

`FONCTIONS` rassemble à la fin tous les outils que la boucle d'agent peut appeler.

## 6. `rules.py` et `regles_autres_uml.py` : les décisions

### Le squelette d'une règle

Une règle est une fonction Python qui reçoit le modèle et renvoie une liste de constats. Elle utilise `_constat` pour le format et `_elements` pour la liste des noms concernés. La gravité vient de `_CODES_AVERTISSEMENT` : une règle non listée est une erreur, une règle listée est un avertissement. Le message fixe vient de `hints.json`.

`_cle(nom)` normalise les noms pour comparer sans piège : `id_client`, `IDClient` ou `Id Client` deviennent la même clé. `_sans_accents` traite les accents. Les noms des classes et des entités ne sont pas modifiés dans le modèle : ces fonctions ne servent qu'à la comparaison.

### UML classes (U1–U11)

| Code | Ce que la règle vérifie |
|---|---|
| U1 | nom de classe valide, singulier, unique, sans espace ni accent |
| U2 | une classe non abstraite a au moins un attribut |
| U3 | chaque association a au moins deux extrémités vers des classes existantes |
| U4 | multiplicités valides ; l'absence est un avertissement, une valeur invalide une erreur |
| U5 | association nommée, sans doublon |
| U6 | attribut qui semble dépendre d'une association plusieurs-à-plusieurs |
| U7 | héritage : parent existant, pas de cycle |
| U8 | composition/agrégation : deux classes distinctes, multiplicité correcte du côté « tout » |
| U9 | clé étrangère déguisée dans une classe |
| U10 | identifiant de classe (optionnel, `EXIGER_IDENTIFIANT` désactivé par défaut) |
| U11 | association n-aire, signalée comme avertissement |

`_verifier_u9` compare le nom d'un attribut à celui des autres classes, ignore la classe elle-même et les classes de la même hiérarchie d'héritage. C'est ce qui évite le faux positif `id_compte` dans `Compte` quand `CompteEpargne` en hérite.

### Merise (M1–M9)

M1 identifiant d'entité ; M2 autre attribut ; M3 association vers des entités existantes ; M4 cardinalité valide ; M5 propriété qui semble appartenir à l'association ; M6 noms et verbes corrects ; M7 clé étrangère dans le MCD ; M8 propriété en double ; M9 propriété composée ou calculée. Les codes M5, M6, M8 et M9 sont heuristiques et produisent des avertissements plutôt que des erreurs.

`verifier_uml`, `verifier_merise` et `verifier` choisissent le bon groupe. `_trier_et_dedoublonner` enlève les doublons et trie les constats : erreurs d'abord, puis par code et éléments.

### Autres diagrammes UML

`regles_autres_uml.py` contient :

- **cas d'utilisation** : UC1–UC6 ;
- **séquence** : SQ1–SQ8 ;
- **états-transitions** : ET1–ET6 ;
- **activité** : AC1–AC7 ;
- **objets** : OBJ1–OBJ5 ;
- **communication** : COM1–COM7 ;
- **composants** : CMP1–CMP6 ;
- **déploiement** : DEP1–DEP7.

`VERIFICATEURS` associe chaque type à ses fonctions et à ses codes. `verifier_autre_uml` les exécute puis trie. L'interface du MVP ne propose que classes, cas d'utilisation et séquence ; les autres restent dans le code et les tests en perspective.

Pour les cas d'utilisation, UC4 accepte une association acteur-cas avec un champ facultatif `stereotype`. La seule valeur normalisée est `communicate` (aussi accepté pour « relation de communication ») et le rendu produit `A -- "«communicate»" -- U`, un trait sans flèche. Sans stéréotype, il produit simplement `A -- U`.

## 7. `llm.py` et `prompts.py` : le modèle de langage

`lister_fournisseurs` construit l'ordre des fournisseurs : Groq, Gemini, OpenRouter, Mistral, DeepSeek, OpenAI, puis Ollama. Une clé vide ou un modèle non défini fait sauter le fournisseur. `FOURNISSEUR` peut en imposer un seul. `_appeler_un_fournisseur` crée un client OpenAI compatible avec l'adresse du fournisseur, un délai de 20 secondes et un maximum de jetons. En mode JSON, si le fournisseur refuse `response_format`, un nouveau essai est fait sans ce champ.

`appeler_llm` essaie les fournisseurs, mémorise le modèle et le fournisseur qui a répondu, et lève `ErreurLLM` avec le détail des essais si tout échoue. `appeler_llm_outils` fait la même bascule avec une liste d'outils ; il renvoie un message assistant avec `content` et `tool_calls`. C'est lui qui alimente la boucle d'agent.

`prompts.py` ne contient que des chaînes et des schémas : prompt système, prompt d'extraction par type, consignes du mentor, schémas de sortie, `SCHEMA_CAS_UTILISATION`, et `SCHEMAS_OUTILS`. Un schéma décrit les clés attendues et les types. Le code relit toujours la réponse JSON et la normalise ; il ne fait pas confiance au prompt seul.

## 8. Les tests et les mesures

Les tests sont dans six fichiers :

| Fichier | Tests | Ce qu'il vérifie |
|---|---:|---|
| `tests_rules.py` | 78 | règles U et M, format des constats, indices, Mermaid, MLD |
| `tests_agent.py` | 53 | session, audit, S1, boucle d'agent, mentor, jury virtuel |
| `tests_llm.py` | 17 | fournisseurs, bascule, mode JSON, erreurs |
| `tests_autres_diagrammes.py` | 65 | UC, SQ, états, activité et schéma de cas d'utilisation |
| `tests_diagrammes_avances.py` | 42 | objets, communication, composants, déploiement |
| `tests_acces_niveaux.py` | 10 | blocage UML en L1 |

Au total : **265 tests**, sans clé d'API ni réseau. Les tests remplacent `llm.appeler_llm` par une fonction simulée. Un test typique construit un modèle, appelle `outils.verifier_modele` et vérifie les codes. Un test de la boucle d'agent fabrique un faux LLM qui renvoie des appels d'outils et vérifie le journal.

`benchmark/` contient 20 énoncés et deux scripts. `run_benchmark.py` passe ces 20 énoncés dans NEXORA avec un vrai LLM : 20/20 réussites exactes, 0 code manqué, 0 code inventé. `run_chatbot_baseline.py` donne les mêmes 20 énoncés au même modèle sans outils Python : 13/20 réussites exactes, 6 codes manqués, 8 inventés. Les résultats sont datés dans le dossier.

## 9. Ordre de lecture conseillé

1. `app.py` : chercher `lancer_audit` et suivre l'appel vers l'agent.
2. `agent.py` : lire `audit_avec_boucle_agent` et `audit_automatique`.
3. `outils.py` : lire `extraire_modele`, `verifier_modele`, `comparer_modele_enonce`, `dessiner_diagramme`.
4. `rules.py` : lire `_constat`, `_verifier_u9`, `verifier_uml`, puis `verifier`.
5. `agent.py` : lire `envoyer_message` et `_etape_mentorer`.
6. `llm.py` : lire `appeler_llm` et `appeler_llm_outils`.
7. `tests_agent.py` : lire les tests de la boucle d'agent et du mentor.

Pour chaque fonction, ne cherchez pas les imports ni les détails de mise en forme. Cherchez la ligne `def`, lisez ses appels et demandez-vous ce qu'elle transforme en quoi.

## 10. Ce que tu dois savoir dire sans lire

- Un texte devient un modèle JSON ; le modèle devient des constats ; un constat devient une explication.
- `extraire_modele` produit le JSON, `verifier_modele` interroge les règles, `dessiner_diagramme` produit le Mermaid.
- L'IA extrait et rédige ; le code Python décide.
- `S1` compare une phrase exacte de l'énoncé à une cardinalité du modèle.
- Le mentor traite une erreur à la fois et ne note jamais une compréhension à la longueur de la réponse.
- La boucle d'agent laisse le LLM choisir ses outils, mais le code exige `verifier_modele` et recalcule le verdict.
- La clé étrangère dit non à l'intuition : côté N, on envoie la clé vers la table côté 1.
- 265 tests automatiques. 20 énoncés testés avec un vrai LLM : 20/20. Sans les outils Python : 13/20.
- La validation fonctionnelle d'une relation (pertinence d'un include, caractère optional d'un extend) demande le contexte ; elle n'est pas entièrement automatisable.
