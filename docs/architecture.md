# Architecture technique

## Vue d'ensemble

```
app.py (Gradio)  ──►  agent.py (boucle d'états)
                          │
          ┌───────────────┼────────────────────┐
          ▼               ▼                    ▼
     outils.py        rules.py             prompts.py
          │               │
          ├──► llm.py     └──► hints.json
          ├──► hints.json
          └──► documents/
```

- **`app.py`** : interface Gradio. Ne décide rien : il appelle `agent.py`,
  affiche les sorties, les erreurs et le journal.
- **`agent.py`** : orchestration, mémoire de session, états, mode autonome
  (`audit_automatique`) et mode mentor (`envoyer_message`).
- **`outils.py`** : les cinq outils du cahier (+ `proposer_tables`, Module B).
- **`rules.py`** : les règles U1–U11 et M1–M9 du diagramme de classes et du MCD, en Python pur.
- **`regles_autres_uml.py`** : UC1–UC6 (cas d’utilisation), SQ1–SQ8 (séquence),
  ET1–ET6 (états-transitions), AC1–AC7 (activité), OBJ1–OBJ5 (objets),
  COM1–COM7 (communication), CMP1–CMP6 (composants), DEP1–DEP7 (déploiement),
  même format de constat.
- **`hints.json`** : message technique + 4 niveaux d'indice pour chaque code.
- **`llm.py`** : un seul endroit qui appelle un fournisseur gratuit ; bascule
  Groq → Gemini → OpenRouter → Mistral → DeepSeek → OpenAI → Ollama
  (ou un seul fournisseur si `FOURNISSEUR` est fixé).
- **`prompts.py`** : les prompts du cahier (section 9) et les prompts techniques.
- **`documents/`** : les cours en `.md` pour `chercher_dans_documents`.

Le principe à retenir : **l'IA extrait et rédige, le code Python décide.**
`rules.py` ne dépend d'aucun modèle d'IA et ne fait aucun appel réseau.

## Les contrats (cahier §6, §7, §11)

### Outils (`outils.py`)

```python
extraire_modele(texte: str, methode: str, modele_courant: dict | None = None,
                type_diagramme: str = "classes") -> dict   # extension optionnelle
verifier_modele(modele: dict) -> list[dict]
donner_indice(code_erreur: str, niveau: int) -> str
chercher_dans_documents(mots: str) -> str
dessiner_diagramme(modele: dict) -> str
proposer_tables(modele: dict) -> dict            # Module B
extraire_regles_gestion(texte: str) -> list[dict]        # citations exactes
comparer_modele_enonce(modele: dict, regles: list[dict]) -> list[dict]
comparer_a_l_enonce(enonce: str, modele: dict) -> dict   # outil de la boucle
```

- `verifier_modele` rend une liste de constats
  `{code, gravite, elements, message_technique}`.
- `FONCTIONS` est le dictionnaire nom → fonction exigé par le kit.
- `chercher_dans_documents` est la fonction du kit, **non modifiée**.
- `heure_dakar` et `wikipedia` sont supprimées.

### Modèle d'IA (`llm.py`)

```python
appeler_llm(messages: list[dict], json_mode: bool = False) -> tuple[str, str]
appeler_llm_outils(messages: list[dict], schemas: list[dict]) -> tuple[dict, str]
```

Rend `(texte, nom_du_modèle)`. Ordre d'essai sans `FOURNISSEUR` :
Groq ; Gemini, OpenRouter, Mistral, DeepSeek et OpenAI **si leur clé et leur
modèle sont renseignés** ; puis Ollama. Avec
`FOURNISSEUR=groq|gemini|openrouter|mistral|deepseek|openai|ollama`, un seul
fournisseur est utilisé. Une panne ou un quota fait passer au suivant ; si
tout échoue, l'erreur contient le détail des essais et un message clair (pas
de traceback à l'écran).

Les adresses de base sont dans `llm.py` (conformément à la section 11) :
`api.groq.com/openai/v1`, `generativelanguage.googleapis.com/v1beta/openai/`,
`openrouter.ai/api/v1`, `api.mistral.ai/v1`, `api.deepseek.com/v1`,
`api.openai.com/v1`, `localhost:11434/v1`.

### Mode autonome (`agent.py`)

```python
audit_automatique(description: str, methode: str, niveau: str, on_etape=None,
                  type_diagramme: str = "classes",
                  redaction_ia: bool = True) -> dict   # extension optionnelle
```

Retour : les six clés du contrat `modele, erreurs, diagramme, rapport,
journal, hypotheses`, plus `regles_gestion` (les citations retenues pour S1).

Déroulé (cahier §10) :

1. `extraire_modele` (2 essais en cas de JSON invalide) ;
2. `verifier_modele` → constats triés (S1, puis erreurs, puis avertissements) ;
   `extraire_regles_gestion` puis `comparer_modele_enonce` ajoutent S1 si le
   maximum cité contredit la cardinalité du modèle ;
3. `dessiner_diagramme` ;
4. pour chaque constat : `donner_indice(code, 1)`, `donner_indice(code, 2)`,
   puis `chercher_dans_documents(message_technique)` ;
5. rédaction du rapport par le modèle d'IA à partir de ces seuls résultats,
   avec repli déterministe si le modèle ne répond pas ;
6. retour du dictionnaire du contrat.

`on_etape(phrase)` est appelé pour chaque phrase ajoutée à `journal`, au fur
et à mesure. L'interface l'utilise pour remplir le journal en direct. Le mode
**Rapide** de l'interface appelle `audit_automatique(..., redaction_ia=False)` :
il garde l'extraction, la vérification, S1 et le diagramme, mais saute la
reformulation IA du rapport. Le mode **Boucle d'agent complète** appelle
`audit_avec_boucle_agent`.

### Boucle d'agent (`agent.py`)

```python
audit_avec_boucle_agent(description, methode, niveau="L2",
                        on_etape=None, type_diagramme="classes") -> dict
```

`llm.appeler_llm_outils` envoie au modèle les schémas de `SCHEMAS_OUTILS`
(extraire, vérifier, comparer à l'énoncé, chercher dans le cours, dessiner,
proposer les tables, demander un indice). Le modèle choisit les outils ; le
journal note chaque outil, sa raison et le résultat appris. Huit étapes au
maximum. Sans appel à `verifier_modele` après la dernière extraction, la
boucle ne conclut pas. Si elle échoue, `audit_automatique` reprend et son
journal est ajouté à celui de la boucle. La vérification finale est toujours
recalculée par le code Python.

### Mémoire de session et états (`agent.py`)

États : `CLARIFIER → MODELISER → VERIFIER → MENTORER → BILAN`.

Clés figées de la session : `methode`, `niveau_etudiant`, `etat`, `modele`,
`erreurs`, `niveau_indice`, `essais`, `notions_maitrisees`, `notions_a_revoir`,
`nb_indices_utilises`, `historique` (10 derniers messages), `journal`.
L'extension ajoute `type_diagramme` (`classes`, `cas_utilisation`, `sequence`,
`etats`, `activite`, ou `mcd` pour Merise) ; les anciens appels gardent
`classes` par défaut.

Quelques clés internes préfixées `_` complètent le dialogue sans modifier le
contrat : `_sujet`, `_questions_posees`, `_comprehension`, `_enonce`,
`_regles_gestion`, `_jury`, et dans l'interface `_rapport_audit`, `_bilan`.

## Ce que fait chaque module

### `rules.py`

- Un fonction par règle (`_verifier_u4`, `_verifier_m7`…), réunies dans
  `REGLES_UML` et `REGLES_MERISE`.
- `verifier_uml` / `verifier_merise` : tous les constats, dédoublonnés et triés
  (erreurs d'abord, puis par code).
- `EXIGER_IDENTIFIANT = False` en tête de fichier : la règle U10 est optionnelle.
- Aucune dépendance à un modèle : uniquement `rules.py`, `hints.json`, Python.
- Détails des définitions et des heuristiques : [regles.md](regles.md).
- Les autres types ont leurs règles dans `regles_autres_uml.py` ; voir
  [autres-diagrammes.md](autres-diagrammes.md).

### `outils.py`

- `extraire_modele` : lit d'abord un JSON collé ; sinon construit le prompt
  d'extraction, appelle `llm.appeler_llm(json_mode=True)`, relit le JSON et le
  normalise. En cas de JSON illisible, redemande avec le message d'erreur
  (2 essais au total). Avec `modele_courant`, demande une correction du modèle
  complet (pour le mode mentor). Le prompt contient le complément
  `CONSIGNE_SOLUTION_EXERCICE` : pour un énoncé d'exercice, l'IA peut déduire
  les liens implicites ; ils sont conservés dans le champ `hypotheses` et
  affichés dans la section « Hypothèses faites » du rapport.
- `normaliser_modele` (interne) : complète les champs manquants et accepte de
  petites variantes (types `int` → `Integer`, `str` → `String`, etc.), sans
  jamais corriger le fond du modèle. Le champ `type_diagramme` choisit le
  schéma normalisé (valeurs par défaut : `classes` pour UML, `mcd` pour Merise).
- `verifier_modele` : normalise puis appelle les règles selon `methode` et
  `type_diagramme`.
- `donner_indice` : lit `hints.json`, `niveau_1` à `niveau_4`.
- `dessiner_diagramme` : Mermaid `classDiagram` pour les classes, `usecase`
  pour les cas d’utilisation (acteurs en stick figures, Mermaid 13),
  `flowchart` pour Merise, l’activité, les objets, la communication, les
  composants et le déploiement ; `sequenceDiagram` pour la séquence,
  `stateDiagram-v2` pour les états ; les noms sont nettoyés pour Mermaid,
  les guillemets échappés.
- `diagramme_textuel` : plan B (liste des classes/entités et des associations).
- `proposer_tables` : Module B. Réservé au diagramme de classes et au MCD ;
  pour les diagrammes comportementaux, il renvoie une liste vide et une remarque.
  Il traduit le modèle validé en tables (clés
  primaires, clés étrangères, tables de jonction, classe d'association,
  héritage) et ajoute un `sql` simple (`CREATE TABLE`, `PRIMARY KEY`,
  `FOREIGN KEY`) à vérifier avec l'étudiant.

### `agent.py`

- `nouvelle_session` : crée le dictionnaire de mémoire. `verifier_acces_niveau`
  refuse UML en L1 (UML est enseigné en L2 et L3) ; l'interface masque alors
  l'option et bascule sur Merise - MCD.
- `envoyer_message` : fait avancer la boucle d'états (mode mentor).
- `valider_modele` : passe de MODELISER à VERIFIER, puis MENTORER ou BILAN.
- `demarrer_mentor` : reprend le modèle et les erreurs d'un audit (état direct
  MENTORER).
- `session_depuis_audit` : construit la session à partir du résultat d'audit.
- `composer_rapport` : rapport Markdown déterministe, dans l'ordre imposé.
- `repondre` : compatibilité notebook, même retour `(réponse, outils_utilisés)`.

Le mode mentor traite **une erreur à la fois** :

- niveau 1 au départ ; chaque échec augmente le niveau (2, 3, 4) ;
- le niveau 4 vient après trois corrections ratées, ou sur demande explicite ;
- une question, un message hors sujet ou la suppression d'un élément ne fait pas monter le niveau ;
- sans IA, l'explication est classée « à revoir » (jamais validée par sa longueur) ;
- quand l'erreur disparaît, l'agent demande « Explique-moi avec tes mots pourquoi
  c'était nécessaire », puis range la notion dans `notions_maitrisees` ou
  `notions_a_revoir` ;
- `nb_indices_utilises` est incrémenté à chaque indice affiché ;
- le bilan reprend les deux listes, le compteur et le diagramme final.

### `app.py`

Un seul `gr.Blocks`, avec 4 onglets : 1. Audit, 2. Mentor, 3. Diagramme,
4. MLD & SQL. Dans l'onglet 1, l'encadré replié « Modèle JSON »; dans l'onglet
2, l'encadré replié « Bilan ». La méthode et le niveau sont choisis en haut ;
**changer de méthode ou de niveau relance une session** (cahier §10).

- L'audit tourne dans un fil (thread) et envoie chaque phrase du journal par
  une `queue.Queue` ; le générateur Gradio « yield » dès qu'une phrase arrive.
- Le diagramme est un **iframe `srcdoc`** (`gr.HTML`) qui charge Mermaid.js.
  Le plan B textuel est **toujours** visible sous le cadre.
- Le modèle JSON est modifiable dans l'encadré replié « Modèle JSON » de l'onglet 1,
  puis validé par le bouton « Valider le modèle et vérifier ».
- Aucun emoji ; les icônes (s'il y en a) viennent uniquement de Font Awesome.

## Gestion des pannes (cahier §14)

| Situation | Comportement |
|---|---|
| Pas d'internet | `llm.py` essaie le fournisseur suivant, puis Ollama ; si rien ne répond : message clair |
| Limite journalière | bascule vers le fournisseur configuré suivant puis Ollama (ou un seul si `FOURNISSEUR` est fixé) |
| JSON invalide du modèle | une nouvelle tentative (2 essais au total), puis demande de reformuler |
| Extraction impossible | `Audit impossible` dans le rapport, journal explicite, aucune exception |
| Question hors sujet | le prompt système dit de ramener gentiment vers la conception |
| Information absente | champ vide + hypothèse écrite dans `hypotheses` (ex. type supposé `String`) |
| Clé absente | `ErreurConfiguration` lisible ; l'application démarre quand même |
| Mermaid ne s'affiche pas | liste textuelle sous le diagramme (`diagramme_textuel`) |
| Modèle vide (sujet seul) | rapport = plan de départ avec des questions, sans donner les classes |

## Compatibilité Colab

`demarrage.ipynb` importe `repondre` depuis `agent.py` et `demo` depuis
`app.py`. Les deux existent toujours, avec le même nom. Le notebook lance
`demo.launch(share=True)` ; Gradio crée alors un lien `*.gradio.live`.
