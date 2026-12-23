# NEXORA - comprendre le code pour le jury

Document de préparation orale. On ne récite pas le code : on explique ce qu’une fonction reçoit, ce qu’elle fait, ce qu’elle renvoie et pourquoi.

## La carte du code

| Fichier | Rôle principal | Fonction à connaître |
|---|---|---|
| `app.py` | Interface Gradio et callbacks | `lancer_audit`, `envoyer_chat_et_afficher` |
| `agent.py` | Orchestration, session, mentor, jury virtuel | `audit_avec_boucle_agent`, `envoyer_message` |
| `outils.py` | Extraire, vérifier, comparer, dessiner, MLD | `extraire_modele`, `verifier_modele`, `comparer_modele_enonce` |
| `rules.py` | UML classes U1–U11 et Merise M1–M9 | `verifier`, `_verifier_u9`, `_verifier_m7` |
| `regles_autres_uml.py` | Cas d’utilisation, séquence et autres UML | `verifier_autre_uml`, `_verifier_uc4` |
| `llm.py` | Fournisseurs d’IA et bascule | `appeler_llm`, `appeler_llm_outils` |
| `prompts.py` | Prompts, schémas JSON, schémas d’outils | `PROMPT_SYSTEME`, `SCHEMA_CAS_UTILISATION` |
| `hints.json` | Quatre niveaux d’indice | `outils.donner_indice` |
| `tests_*.py` | 266 tests sans réseau | `pytest -q` |

## Le trajet d’un audit

1. `app.lancer_audit` lit le texte, la méthode, le niveau et le type.
2. `agent.audit_avec_boucle_agent` confie un objectif et des outils au LLM ; le journal montre le choix et la raison.
3. Le LLM ne modifie pas le modèle ; `verifier_modele` est obligatoire et le code refait la vérification.
4. `outils.verifier_modele` normalise et appelle `rules.verifier`.
5. `extraire_regles_gestion` refuse une citation inventée ; `comparer_modele_enonce` compare le maximum et la cardinalité (S1).
6. `dessiner_diagramme` fabrique le Mermaid ; `_etape_mentorer` traite ensuite une erreur à la fois.

## Six fonctions à savoir expliquer

### 1. `outils.extraire_modele`

Reçoit un texte, une méthode et éventuellement un modèle courant. Si un JSON est collé, il le lit directement. Sinon il appelle le LLM avec `json_mode=True`, relit le JSON, normalise, et redemande une fois si besoin. Renvoie un modèle ou lève `ErreurExtraction`.

### 2. `outils.verifier_modele`

Reçoit un modèle JSON, appelle `normaliser_modele` puis `rules.verifier`. Renvoie une liste de constats (code, gravité, éléments, message). Aucun appel IA.

### 3. `outils.extraire_regles_gestion` puis `comparer_modele_enonce`

Le premier demande au LLM des règles avec phrase exacte, sujet, objet et maximum, puis refuse toute citation absente de l’énoncé. Le second retrouve l’association et compare en Python la cardinalité ou la multiplicité au maximum annoncé. Résultat : S1.

### 4. `agent.audit_avec_boucle_agent`

Mode optionnel « Boucle d’agent complète » : envoie le prompt d’agent et `SCHEMAS_OUTILS`. Le LLM choisit ses outils ; Python exécute `outils.FONCTIONS`. Huit étapes max, `verifier_modele` obligatoire, vérification finale recalculée. En cas d’échec, retour à `audit_automatique`.

### 5. `agent._etape_mentorer`

Distingue question et correction ; une question ne change pas le niveau. Une correction ratée fait monter les indices. Supprimer l’entité ne compte pas comme correction. Sans IA, la notion reste « à revoir ». Après correction, demande une explication.

### 6. `outils.dessiner_diagramme`

Reçoit le JSON, le normalise, puis appelle le constructeur Mermaid adapté : `_diagramme_uml`, `_diagramme_cas_utilisation`, `_diagramme_sequence`, `_diagramme_merise`. Renvoie une chaîne Mermaid. Aucun IA.

## Pour chaque membre

| Membre | Fichier | Fonction | Idée à défendre |
|---|---|---|---|
| Mohamed BATHILY, L2, capitaine | `rules.py` | `_verifier_u9` | Clé étrangère déguisée, sans faux positif sur un identifiant hérité. |
| Mohamed Dièye TINE, L3 | `llm.py` | `appeler_llm` | Ordre des fournisseurs, bascule, erreur claire. |
| El Hadji Mamadou KANE, L2 | `outils.py` | `dessiner_diagramme` | Aiguillage Mermaid sans IA. |
| Ndeye Arame SECK, L1 | `rules.py` | `_verifier_m4` | Cardinalités Merise valides. |

## Plan de révision de 30 minutes

- 5 min : réciter le trajet texte → JSON → règles → rapport → mentor.
- 10 min : lire les signatures de quatre fonctions dans `outils.py`.
- 10 min : faire les démos U6 et S1 et regarder le journal.
- 5 min : dire à voix haute la fonction choisie pour son rôle.

Phrase de secours : « Cette fonction reçoit… Elle appelle… Elle renvoie… Son intérêt, c’est que le verdict reste décidé par le code Python. »
