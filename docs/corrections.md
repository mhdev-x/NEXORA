# Corrections apportées à la première ébauche

La première ébauche (dossier `agent-mentor/` du workspace) avait été faite à
partir de la seule conversation partagée, avant d'avoir le cahier des charges.
Ce dossier `NEXORA` est la reconstruction conforme au **cahier v4.0** (fichier
DOCX fourni par l'équipe) et au cours.

## Ce qui a été corrigé

| Problème de la première ébauche | Correction dans NEXORA |
|---|---|
| Le **JSON pivot** était inventé : `herite_de`, `multiplicites`, `entites` pour les extrémités Merise… | Schéma exact de la section 7 : classes `{nom, abstraite, parent, attributs}`, associations `{nom, type, extremites[{classe, multiplicite, role}], classe_association}` ; Merise : entités `{nom, attributs[{nom, identifiant}]}`, associations `{nom, attributs, pattes[{entite, cardinalite, role}]}` |
| Les **codes de règles** étaient une proposition (U11, M8, M9…, mauvaises définitions) | Les 17 codes du cahier (U1–U10, M1–M7) avec la définition et la gravité du cahier, plus les 3 ajouts issus des cours (U11, M8, M9) et la gravité U4 corrigée (absence = avertissement). U10 est optionnelle (`EXIGER_IDENTIFIANT = False` par défaut) |
| **Un seul diagramme UML** (classes) au départ | Extension aux autres diagrammes du cours : cas d'utilisation, séquence, états-transitions et activité. Sélecteur « Type de diagramme UML », champ `type_diagramme`, puis les diagrammes d'objets, de communication, de composants et de déploiement ; 52 règles UC/SQ/ET/AC/OBJ/COM/CMP/DEP et 52 entrées de hints, schémas JSON et Mermaid dédiés ; 231 tests au total |
| Des **signatures différentes** de celles du cahier | Signatures exactes : `extraire_modele(texte, methode, modele_courant=None)`, `verifier_modele(modele)`, `donner_indice(code_erreur, niveau)`, `chercher_dans_documents` (kit intact), `dessiner_diagramme(modele)`, `proposer_tables(modele)`, `appeler_llm(messages, json_mode=False)`, `audit_automatique(description, methode, niveau, on_etape=None)` |
| Le **format des constats** était un `message` long construit par nos soins | Un constat = `{code, gravite, elements, message_technique}`, le message technique venant de `hints.json` |
| Pas de **mémoire de session ni d'états** | Les 12 clés figées de session et les 5 états CLARIFIER → MODELISER → VERIFIER → MENTORER → BILAN, comme dans la section 10 |
| **Mode mentor absent** | Boucle complète : clarification 3–5 questions → extraction → validation du JSON → une erreur à la fois → niveau 1→4 → question de compréhension → notions maîtrisées / à revoir → bilan |
| Le **mode autonome** ne respectait pas son contrat | `audit_automatique` suit l'ordre imposé, appelle `on_etape(phrase)` à chaque action, rend exactement `modele, erreurs, diagramme, rapport, journal, hypotheses` ; le rapport a les 6 sections imposées et n'inclut pas le niveau 4 sans demande explicite |
| Pas de **plan de départ** pour un sujet seul | Si le modèle est vide : rapport = questions de plan de départ, sans donner les classes/entités |
| L'**extraction** n'était pas protégée | Prompt d'extraction du cahier + schéma ; 3 essais avec retour de l'erreur ; accepte un JSON collé ; `modele_courant` pour corriger ; normalisation tolérante ; hypothèses listées ; aucune exception ne remonte à l'écran |
| Pas de **bascule de fournisseurs** | `llm.py` essaie Groq → Gemini → OpenRouter → Mistral → DeepSeek → OpenAI → Ollama, ou un seul si `FOURNISSEUR` est fixé ; variables `.env` exactes ; message d'erreur clair ; modèle qui répond affiché dans l'interface |
| **Interface** trop pauvre / emojis | `gr.Blocks` avec méthode, niveau, 6 onglets, chat, JSON modifiable, diagramme iframe `srcdoc`, journal en direct (thread + queue), bilan. Aucun emoji ; Font Awesome seulement |
| Le **diagramme** ne suivait pas la correspondance du cahier | `classDiagram` UML (attributs typés, héritage `<|--`, composition `*--`, agrégation `o--`, classe d'association en pointillés `..`) ; Merise en `flowchart LR` avec identifiant souligné, association arrondie, cardinalité sur la patte ; plan B textuel toujours présent |
| **Tests** non conformes | `tests_rules.py` + `tests_data/modeles_tests.json` : un modèle correct par méthode, les 3 modèles faux imposés (U4/U9/U6, M1/M4/M7) + les autres règles ; 231 tests au total, sans réseau |
| **Documentation** absente | README, `docs/conception.md` (cas d'utilisation, architecture, séquence, états), architecture, règles, guide d'utilisation, ce fichier, tests, démo |
| **Dates** fausses dans l'ancienne ébauche (26 déc.) | Le cahier v4.0 dit : 23 décembre (mi-parcours / finale campus), 26 décembre (grande finale). Le [site officiel](https://hackathon.empireduweb.com/) affichait aussi le 30 décembre (finale de campus) - à reconfirmer avec les organisateurs |

## Ce qui n'a pas changé (et c'est voulu)

- La **stack** : Python, openai, gradio, requests, python-dotenv, pytest.
- Le **principe pédagogique** : question → indice → exemple voisin → solution
  seulement après deux essais ou demande explicite.
- Les **deux modes** : un seul code d'agent, comme demandé.
- Le **principe** : l'IA extrait et rédige, le Python (`rules.py`) décide.
- `repondre(question, historique=None)` et `demo` : le notebook de secours
  `demarrage.ipynb` continue de fonctionner.

## Ce qui reste après le MVP

- Les prompts ont été testés avec une vraie clé Groq sur les six exemples ;
  d'autres formulations restent à essayer.
- Relire les définitions avec le professeur, notamment les heuristiques
  (U6, M5, M6, le « nom explicite » de U1).
- Remplacer les fiches `documents/*.md` par les vrais cours de l'équipe.
- Le Module B (`proposer_tables` + SQL) propose maintenant les associations UML et un `CREATE TABLE` ; le vérifier avec l'étudiant.
- Ajouter la recherche sémantique (Chroma) et la voix (Whisper), après le MVP.
- Mettre le code sur le dépôt GitHub commun et faire relire par un autre membre.
