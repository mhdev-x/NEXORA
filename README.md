# NEXORA - Agent Mentor de Conception (UML & Merise)

Agent IA du **Hackathon Agents IA ISI 2026** (Tech Galsen × AMEA).
Il aide les étudiants en Génie Logiciel à vérifier et comprendre leurs
diagrammes UML du MVP (classes, cas d'utilisation, séquence) et leurs MCD Merise. Les autres types UML sont en perspective.

> **Le problème.** En soutenance, les jurys regardent d'abord la conception :
> un diagramme UML et la conception de la base de données (Merise :
> MCD, puis MLD/SQL). Beaucoup d'étudiants y échouent parce qu'ils recopient
> la réponse sans la comprendre.
>
> **La solution.** Un agent mentor qui **vérifie le modèle avec des règles
> Python fiables**, le dessine, puis guide l'étudiant par des questions et des
> indices progressifs. L'IA extrait et rédige ; le code Python décide.

**Pourquoi « UML et Merise » et pas « UML et bases de données » ?**
UML est un langage de modélisation ; Merise est une méthode de conception, enseignée dans le cours de bases de données. Le MVP couvre le diagramme de classes, le cas d'utilisation, la séquence et le MCD Merise - et garde « bases de données » comme domaine et comme suite : le passage au relationnel (MLD), puis le SQL, est le Module B.

![Onglet 1. Audit après un audit](docs/captures/02_mode_autonome.png)

## Sommaire

- [Ce que l'agent sait faire](#ce-que-lagent-sait-faire)
- [Schéma de l'agent](#schéma-de-lagent)
- [Installation et lancement](#installation-et-lancement)
- [Utilisation](#utilisation)
- [Règles de vérification](#règles-de-vérification)
- [Structure du dépôt](#structure-du-dépôt)
- [Tests](#tests)
- [Démonstration](#démonstration)
- [Équipe](#équipe)
- [Documentation](#documentation)
- [Limites connues et suite](#limites-connues-et-suite)

## Ce que l'agent sait faire

> **Périmètre MVP du hackathon :** Merise (MCD vérifié, puis MLD et SQL dans
> l'onglet **4. MLD & SQL**) et UML (diagramme de classes, cas
> d'utilisation, séquence). Les autres types de diagrammes sont **en perspective**.
> Détail et plan de démonstration : [`docs/mvp.md`](docs/mvp.md).

- **Deux méthodes** : UML (trois types au MVP : classes, cas d'utilisation,
  séquence) ou Merise (MCD, puis MLD/SQL). **UML est réservé aux L2 et L3** ;
  en L1, l'interface ne propose que Merise - MCD.
- **Mode autonome** : un prompt détaillé → extraction, vérification,
  diagramme, recherche dans le cours, rapport complet. Le **journal des actions**
  s'affiche au fur et à mesure. On peut aussi **coller directement un énoncé
  d'exercice** : l'IA construit une proposition complète, déduit les liens
  implicites et les explique dans « Hypothèses ».
- **Audit rapide par défaut** : parcours fixe, sans la sélection d'outils ni la
  reformulation IA du rapport. L'extraction, les règles, la comparaison à
  l'énoncé et le diagramme restent identiques. C'est le mode conseillé.
- **Boucle d'agent (option)** : via le menu **Mode d'audit**, le LLM reçoit les
  schémas des outils et choisit lui-même lesquels appeler. Le journal affiche
  l'outil choisi, sa raison et le résultat appris. Huit étapes au maximum,
  `verifier_modele` obligatoire, vérification finale recalculée. Ce mode est
  plus lent ; en cas d'échec, le parcours fixe reprend.
- **Comparaison à l'énoncé** : le LLM extrait les règles de gestion avec leur
  phrase exacte. Une citation absente mot pour mot de l'énoncé est refusée.
  Python compare le maximum annoncé à la cardinalité écrite et signale S1 avec
  la phrase et la cardinalité côte à côte, en tête du rapport avant le JSON.
- **Mode mentor** : dialogue guidé, une erreur à la fois, quatre niveaux
  d'indices, question de compréhension après chaque correction, bilan final.
  Une question ou un message hors sujet ne fait pas monter le niveau d'indice.
  Supprimer l'élément concerné ne compte pas comme une correction. Sans IA,
  l'explication reste « à revoir », elle n'est jamais validée par sa longueur.
- **Jury virtuel** : après le bilan, l'agent pose trois questions de soutenance
  liées à des éléments réels du modèle. Une réponse vague déclenche une seule
  relance ; les notions fragiles sont ajoutées à « notions à revoir ».
- **Modèle JSON modifiable** avant vérification ; diagramme Mermaid avant/après
  correction, servi localement (sans CDN), plus un plan B textuel.
- **Règles du MVP** : 34 codes en Python pur, alignés sur les cours :
  U1–U11 (classes), UC1–UC6 (cas d'utilisation), SQ1–SQ8 (séquence),
  M1–M9 (Merise). Les 38 autres codes (états, activité, objets,
  communication, composants, déploiement) sont des **extensions en perspective**.
- **Extensions en perspective** : les autres diagrammes restent dans le code et
  les tests, mais ne sont pas proposés dans le sélecteur de l'interface.
  Voir [`docs/autres-diagrammes.md`](docs/autres-diagrammes.md).
- **Conception de base de données** : le MCD Merise est vérifié par M1–M9 ;
  l'onglet **4. MLD & SQL** propose les tables, clés primaires/étrangères,
  tables de jonction et un SQL simple à vérifier avec l'étudiant.
- **Pannes gérées** : bascule auto Groq → Gemini → OpenRouter → Mistral → DeepSeek → OpenAI → Ollama, JSON invalide redemandé,
  clé absente signalée clairement, question hors sujet ramenée vers le projet.
- **Valeurs de cours** : les écritures de multiplicités / cardinalités du cours,
  la clé étrangère déguisée (`id_client` dans Commande), l'héritage,
  la composition, la classe d'association.

## Schéma de l'agent

```mermaid
flowchart TD
    E["Étudiant"] --> UI["Navigateur ou fenêtre de bureau<br/>web/nexora.html + CSS/JS"]
    UI --> API["web_server.py - FastAPI local<br/>desktop.py ouvre la fenêtre sur 127.0.0.1:17860"]
    API --> AG["agent.py - boucle d'états<br/>CLARIFIER → MODELISER → VERIFIER → MENTORER → BILAN"]
    AG --> OUT["outils.py<br/>extraire_modele, verifier_modele, donner_indice,<br/>chercher_dans_documents, dessiner_diagramme"]
    OUT --> LLM["llm.py - fournisseurs LLM avec bascule"]
    OUT --> R["rules.py + regles_autres_uml.py<br/>U1–U11, M1–M9, UC, SQ, ET, AC"]
    OUT --> H["hints.json - 4 niveaux par règle"]
    OUT --> DOC["documents/ - cours .md"]
    AG --> MEM[("mémoire de session<br/>methode, type_diagramme, niveau, etat, modele,<br/>erreurs, niveau_indice, essais, notions, journal")]
    AG --> DIA["diagramme Mermaid servi localement<br/>+ plan B textuel"]
```

Le schéma détaillé (cas d'utilisation, architecture, séquence, états) est dans
[`docs/conception.md`](docs/conception.md).

## Installation et lancement

Prérequis : Python 3.10 ou plus. Une clé Groq gratuite :
<https://console.groq.com/keys>.

Sur macOS ou Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.exemple .env             # mets ta clé dans GROQ_API_KEY
python app.py                    # puis ouvre http://127.0.0.1:7860
```

Sous **Windows PowerShell**, dans le dossier `NEXORA` :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.exemple .env
notepad .env
python app.py
```

Si PowerShell refuse `Activate.ps1`, lance d'abord
`Set-ExecutionPolicy -Scope Process Bypass`, ou n'active pas l'environnement
et utilise directement `.\.venv\Scripts\python.exe app.py` (après
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`).

Le dossier `.venv` et le fichier `.env` ne sont pas sur GitHub : chacun les
recrée sur son PC. L'erreur `ModuleNotFoundError: No module named 'gradio'`
signifie que `pip install -r requirements.txt` n'a pas été lancé dans le bon
environnement Python.

### Application de bureau Windows et macOS

NEXORA peut aussi s'installer comme application de bureau avec PyWebView et
PyInstaller. La fenêtre lance le moteur en local sur `127.0.0.1` : aucun VPS,
aucun domaine et aucun abonnement d'hébergement ne sont nécessaires. Une clé
de fournisseur cloud ou Ollama reste nécessaire pour le modèle d'IA.

Le dépôt contient :

- `desktop.py` : lanceur de la fenêtre et du serveur local ;
- `configuration_bureau.py` : écran **Paramètres IA** pour choisir le fournisseur, le modèle et la clé API (Groq, Gemini, OpenRouter, Mistral, DeepSeek, OpenAI ou Ollama) ;
- `NEXORA.spec` et `scripts/build_desktop.py` : paquets PyInstaller ;
- `scripts/preparer_macos_universel.py` : préparation des dépendances natives pour le paquet macOS universel ;
- `packaging/windows/NEXORA.iss` : installateur Windows Inno Setup ;
- `.github/workflows/build-desktop.yml` : construction macOS universelle
  (Intel et Apple Silicon) et Windows ;
- [`INSTALLATION_BUREAU.md`](INSTALLATION_BUREAU.md) : installation pas à pas,
  premier lancement, dossier des données et limites.

Pour lancer depuis les sources : `python desktop.py`. Pour construire les
paquets : `python scripts/build_desktop.py`.

Les versions publiées sont disponibles dans les releases GitHub :
[Windows 64 bits](https://github.com/mhdev-x/NEXORA/releases/tag/v1.0.1-windows) et
[macOS universel (Intel et Apple Silicon)](https://github.com/mhdev-x/NEXORA/releases/tag/v1.0.0-macos).
La release Windows v1.0.1 permet de choisir le fournisseur d'IA, le modèle et
la clé API directement dans l'application.

### Interface web du prototype choisi

`python app.py` lance maintenant le prototype retenu (variante A - Nuit &
turquoise) sur <http://127.0.0.1:7860>. Le HTML du prototype est dans
`web/nexora.html`, le pont JavaScript dans `web/nexora_api.js` et le serveur
FastAPI dans `web_server.py`. Les appels LLM, les règles Python, le diagramme
Mermaid, le MLD/SQL, le mentor et le jury sont les vrais modules NEXORA : les
boutons ne sont plus des simulations.

- `python app.py --gradio` (ou `NEXORA_UI=gradio`) rouvre l'ancienne interface
  Gradio, conservée pour le notebook Colab.
- `NEXORA_PORT=7861 python app.py` change le port, et `NEXORA_HOST` l'adresse
  d'écoute.
- Les réglages (niveau, méthode, type UML, mode d'audit), le journal, le
  rapport, le JSON, le diagramme, le bilan, le jury, le MLD/SQL et les
  questions libres sont branchés sur `/api/session`, `/api/audit/start`,
  `/api/audit/status/{jobId}`, `/api/validate`, `/api/mentor/*`,
  `/api/jury/start`, `/api/sql` et `/api/chat`.
- Les pièces jointes PDF, DOCX et textes sont lues par `/api/extract` (pypdf et
  python-docx). Les photos ne sont pas transcrites automatiquement (pas d'OCR).
- La dictée vocale utilise `MediaRecorder` dans le navigateur puis Whisper via
  `/api/transcribe` (Groq, `whisper-large-v3`). Elle demande l'autorisation du
  micro et une clé `GROQ_API_KEY` dans `.env`. Pendant la dictée, le serveur
  transcrit l'audio au maximum une fois toutes les 6,5 s et 8 fois par minute,
  pour respecter la limite Groq de 10 requêtes par minute : le texte apparaît
  dans un panneau « Transcription en direct » avant l'insertion finale. Le
  silence ou une erreur passagère d'aperçu n'empêche pas la transcription finale.
- L'historique local et l'export SVG/PNG du prototype sont conservés. Une
  session rouverte est restaurée côté serveur à partir de son snapshot.
- Les champs de dialogue Mentor et Questions grandissent automatiquement avec le
  texte (Entrée envoie, Maj+Entrée ajoute une ligne). Un bouton flottant permet
  de revenir en haut de la page dès qu'on a défilé.
- Sur ordinateur, la barre latérale et le Canvas restent fixes (`position: sticky`) :
  seul le contenu central défile. Sur mobile, la barre latérale reste un tiroir.
- Les réponses au mentor sont évaluées et colorées : vert pour une réponse juste,
  rouge pour une réponse à retravailler, ambre si le modèle n'a pas pu évaluer.
  Un badge textuel double la couleur pour rester accessible.
- Le rapport d'audit est mis en forme côté client : sections numérotées, JSON et
  code Mermaid repliables, cartes d'erreurs avec code, gravité, éléments
  concernés, question et indice séparés, puis extraits de cours lisibles.
- Le pied de la barre latérale ouvre le choix des modèles : modèles Ollama
  installés puis fournisseurs cloud configurés dans `.env` (Groq, Gemini,
  OpenRouter, Mistral, DeepSeek, OpenAI). Chaque option indique le fournisseur
  et, pour Ollama, taille, quantification et capacités. Un clic active le modèle
  pour la session du serveur via `POST /api/model/select` ; la liste se recharge
  avec « Actualiser ». Les clés restent côté serveur.
- Les tests de cette interface sont dans `tests_web.py` : ils remplacent les
  appels LLM par des réponses déterministes et ne demandent aucune clé.
- Le CSS est classique et écrit à la main dans `web/nexora.css` : variables de
  thème, classes sémantiques (`.nx-page`, `.nx-carte-audit`, `.nx-message-...`),
  media queries et états `:hover`/`:focus`. Il n'y a plus de Tailwind, de
  compilation CSS ni de Node requis pour lancer le projet.

**Google Colab** (plan B de démo) : ouvre `demarrage.ipynb`, ajoute
`GROQ_API_KEY` dans les Secrets (icône clé), puis exécute les cellules.
Le notebook importe `repondre` depuis `agent.py` et `demo` depuis `app.py` :
ces deux noms sont conservés.

Guide pas à pas pour un autre ordinateur (macOS, Linux, Windows et Colab) :
[`docs/tester-sur-un-autre-ordinateur.md`](docs/tester-sur-un-autre-ordinateur.md).

Pour héberger NEXORA en HTTPS avec Docker, une seule commande et un domaine :
voir [`DEPLOIEMENT.md`](DEPLOIEMENT.md) et `docker-compose.production.yml`.

### Variables de `.env.exemple`

```dotenv
GROQ_API_KEY=gsk_votre_cle_ici
MODELE=openai/gpt-oss-20b
# FOURNISSEUR=ollama
GEMINI_API_KEY=
MODELE_GEMINI=
OPENROUTER_API_KEY=
MODELE_OPENROUTER=
MISTRAL_API_KEY=
MODELE_MISTRAL=
DEEPSEEK_API_KEY=
MODELE_DEEPSEEK=
OPENAI_API_KEY=
MODELE_OPENAI=
MODELE_OLLAMA=qwen2.5:3b
```

Sans `FOURNISSEUR`, `llm.py` essaie Groq ; puis Gemini, OpenRouter, Mistral,
DeepSeek et OpenAI **si leur clé et leur modèle sont renseignés** ; puis
Ollama. Avec `FOURNISSEUR=groq|gemini|openrouter|mistral|deepseek|openai|ollama`,
il n'utilise que celui-là. Le nom du modèle qui a répondu est affiché dans
l'interface. Détails et exemples dans `.env.exemple`.

Pour un fonctionnement local avec Ollama, installe le modèle, puis mets
`FOURNISSEUR=ollama` et `MODELE=qwen2.5:3b` dans `.env`. Le nom `MODELE` est
prioritaire sur `MODELE_OLLAMA` quand un fournisseur est forcé. Quand le modèle
local est prêt, `/api/config` renvoie `mode_local: true`, `alerte: ""` et un
message ; l'interface affiche le bandeau « Mode local Ollama actif ». Si Ollama
est arrêté ou si le modèle manque, l'alerte le dit explicitement.

## Utilisation

1. Choisis **Méthode** (UML ou Merise), **Type de diagramme UML** (classes,
   cas d'utilisation ou séquence) et **Niveau** (L1, L2, L3). Changer l'un des
   trois relance une nouvelle session. **En L1, UML n'est pas proposé et la
   session bascule sur Merise - MCD** : UML s'apprend en L2 et L3.
2. **Onglet 1. Audit** (mode autonome) : laisse **Mode d'audit = Rapide
   (recommandé)** pour la vitesse, ou choisis **Boucle d'agent complète** pour
   voir le LLM sélectionner les outils dans le journal. Vérifie que **Type de diagramme UML**
   correspond bien à l'énoncé (par exemple **Diagramme de classes** si le texte
   parle de multiplicités), colle l'énoncé, puis clique sur **Lancer l'audit**.
   Si le type choisi est incohérent, l'application le signale avant de lancer.
   Le journal se remplit, le rapport arrive et le diagramme est disponible dans
   l'onglet **3. Diagramme**.
3. **Onglet 2. Mentor** : dialogue pas à pas. L'agent pose 3 à 5 questions en
   mode guidé, propose un modèle JSON, puis traite une erreur à la fois. Écris
   tes réponses en langage naturel.
4. **3. Diagramme** : le diagramme Mermaid est rendu à partir du JSON, jamais
   par l'IA. Le panneau Canvas en donne un aperçu, le plan B textuel et le code
   Mermaid restent disponibles. Les boutons **Télécharger en SVG** et
   **Télécharger en PNG** exportent le diagramme affiché.
5. **Bilan** : il est dans un encadré replié de l'onglet 2 (notions maîtrisées,
   à revoir, nombre d'indices, diagramme final). Après le bilan, le chat reste
   ouvert : une question comme « Explique-moi comment on résout cet exercice »
   reçoit une explication basée sur le modèle final et le cours.
6. **4. MLD & SQL** : cet onglet n'apparaît que pour **Merise** ou pour
   **UML - Diagramme de classes**. Clique sur « Proposer le MLD et le SQL » pour
   obtenir le passage au relationnel (clés étrangères, tables de jonction) et un
   `CREATE TABLE` simple à vérifier. Pour cas d'utilisation et séquence, il est
   masqué.
7. **Modèle JSON** : il est dans un encadré replié de l'onglet 1. Corrige-le
   si besoin, puis clique sur **Valider le modèle et vérifier**.

Les prompts prêts à coller sont dans `exemples/`.
Guide complet : [`docs/guide-utilisation.md`](docs/guide-utilisation.md).

### Captures d'écran

| Mode mentor | Diagramme |
|---|---|
| ![Mode mentor](docs/captures/01_mode_mentor.png) | ![Diagramme](docs/captures/03_diagramme.png) |

| Modèle JSON modifiable | Après un audit, en mode mentor |
|---|---|
| ![Modèle JSON](docs/captures/04_modele_json.png) | ![Mentor après audit](docs/captures/05_mentor_apres_audit.png) |

## Règles de vérification

- **UML** : U1 nom de classe valide ; U2 classe non abstraite a un attribut ;
  U3 association vers des classes existantes ; U4 multiplicité (absente =
  avertissement, car le cours dit qu'elle vaut 1 ; invalide = erreur) ;
  U5 association nommée sans doublon ; U6 attribut d'association dans une
  classe (plusieurs-à-plusieurs) ; U7 héritage valide ; U8 composition/
  agrégation ; U9 clé étrangère déguisée (`id_client`, `IDClient`, `NumCli`,
  `CodeCla`…) ; U10 identifiant (optionnelle, `EXIGER_IDENTIFIANT = False`
  par défaut) ; U11 association n-aire (avertissement).
- **Cas d'utilisation** : UC1–UC6. UC4 distingue les association acteur-cas, les inclusions et extensions entre cas, et les généralisations du même genre. Une association est un trait plein sans flèche ; son stéréotype facultatif `communicate` est accepté et affiché. Les messages UC4 précisent le type d'erreur.
- **Merise** : M1 identifiant ; M2 attribut en plus de l'identifiant ;
  M3 association et entités ; M4 cardinalité ; M5 propriété mal placée
  (heuristique) ; M6 noms (entité et propriété au singulier, association
  verbale) ; M7 clé étrangère dans le MCD ; M8 propriété en double dans le
  MCD (avertissement) ; M9 propriété composée ou calculée (avertissement).
- **Comparaison à l'énoncé** : S1 signale un désaccord entre le maximum d'une
  règle citée et la cardinalité ou multiplicité écrite. Le maximum est comparé
  par Python, pas par le LLM. La phrase et la cardinalité sont affichées
  ensemble, sous forme de question.

Les règles U11, M8, M9 et la nouvelle gravité de U4 viennent des cours :
voir [`docs/cours-verifies.md`](docs/cours-verifies.md).

Chaque règle a `message_technique` + `niveau_1` … `niveau_4` dans
`hints.json`. Le rapport du mode autonome s'arrête aux niveaux 1 et 2 ; le
niveau 4 vient après trois corrections ratées, ou sur demande explicite.
Définitions et heuristiques : [`docs/regles.md`](docs/regles.md).

## Structure du dépôt

```
NEXORA/
  app.py              point d'entrée (prototype web + démo Gradio conservée)
  web_server.py       serveur FastAPI de l'interface web et API JSON
  web/nexora.html     prototype choisi (variante A - Nuit & turquoise)
  web/nexora_api.js   pont entre le prototype et les vrais modules Python
  web/nexora.css      styles classiques de l'interface (sans framework)
  agent.py            boucle d'états, audit_automatique, repondre
  outils.py           outils du cahier, comparaison à l’énoncé, FONCTIONS
  llm.py              fournisseurs LLM + bascule, appeler_llm()
  rules.py            règles U1–U11, M1–M9 (+ EXIGER_IDENTIFIANT)
  regles_autres_uml.py  règles UC, SQ, ET, AC, OBJ, COM, CMP, DEP
  prompts.py          prompts du cahier (section 9) + schémas par type
  assets/mermaid.min.js  Mermaid servi localement (aucun CDN requis)
  benchmark/           20 énoncés + script + résultats datés
  hints.json          73 codes × 4 niveaux d'indice (dont S1)
  tests_rules.py      tests des règles du diagramme de classes et de Merise
  tests_autres_diagrammes.py  tests UC, SQ, ET, AC
  tests_diagrammes_avances.py  tests OBJ, COM, CMP, DEP
  tests_data/modeles_tests.json   modèles faux + corrects
  tests_agent.py      tests de l'orchestration (modèle simulé)
  tests_acces_niveaux.py  restriction L1 (UML interdit, bascule Merise)
  tests_llm.py        tests de la bascule de fournisseurs
  tests_web.py        tests de l'interface web (audit, mentor, SQL, API)
  pytest.ini          découvre tests_*.py
  demarrage.ipynb     notebook Colab du kit (plan B)
  requirements.txt    openai, gradio, FastAPI, uvicorn, pypdf, python-docx, pytest
  .env.exemple        variables de la section 11
  .gitignore          exclut .env
  documents/          fiches de cours .md (lus par chercher_dans_documents)
  exemples/           prompts de démonstration (classes, Merise et autres UML)
  docs/               conception, architecture, règles, guide, tests, démo…
  README.md
```

## Tests

```bash
python -m pytest -q
```

**297 tests passent**, dont 15 pour l'interface web et 15 pour le lanceur de
bureau, sans clé d'API et sans réseau :

- `tests_rules.py` (78) : règles U1–U11, M1–M9, le format des constats, les
  multiplicités/cardinalités, `hints.json`, Mermaid, `proposer_tables` ;
- `tests_autres_diagrammes.py` (67) : UC1–UC6, SQ1–SQ8, ET1–ET6, AC1–AC7, hypothèses ;
- `tests_diagrammes_avances.py` (42) : OBJ1–OBJ5, COM1–COM7, CMP1–CMP6,
  DEP1–DEP7, normalisation et rendu Mermaid des quatre diagrammes avancés ;
- `tests_agent.py` (53) : boucle d'états, audit autonome, comparaison à l'énoncé,
  boucle d'agent, questions, suppression, jury virtuel, mémoire de session ;
- `tests_acces_niveaux.py` (10) : en L1, UML est refusé et l'interface basculte
  sur Merise - MCD ; en L2/L3, UML est autorisé ;
- `tests_llm.py` (17) : fournisseurs (Groq, Gemini, OpenRouter, Mistral, DeepSeek, OpenAI, Ollama), `FOURNISSEUR`, bascule, erreurs, repli JSON ;
- `tests_web.py` (15) : interface servie, CSS classique sémantique, sessions, audit en tâche de fond, rapport, SQL, mentor, validation JSON, chat, extraction PDF/DOCX/TXT, dictée serveur, quota Groq et restauration.
- `tests_desktop.py` (15) : chemins de données macOS, Windows et Linux, choix de tous les fournisseurs, modèles personnalisés, conservation des clés, dictée Groq indépendante, absence de clé dans les réponses, exposition des fournisseurs cloud dans le sélecteur de modèle, démarrage et arrêt du serveur local, port occupé et options de la fenêtre PyWebView.

Les modèles de test sont dans `tests_data/modeles_tests.json` (un modèle
correct par méthode + les trois cas faux imposés par le cahier : U4/U9/U6 et
M1/M4/M7). Détails : [`docs/tests.md`](docs/tests.md).

## Fiabilité mesurée sur 20 énoncés

Mesure faite le **2026-12-23** avec **openai/gpt-oss-20b** via le LLM configuré dans `.env`. Chaque énoncé a été passé au pipeline d'audit complet. Le tableau compare les codes attendus (choisis à la main parmi les cas des tests) aux codes effectivement trouvés. **20 réussites exactes sur 20, 21 codes attendus, 21 trouvés, 0 manqué, 0 inventé.**

| Énoncé | Méthode | Attendu | Obtenu | Manqué | Inventé |
|---|---|---|---|---|---|
| U01 | UML | U4 | U4 | - | - |
| U02 | UML | U9 | U9 | - | - |
| U03 | UML | U6 | U6 | - | - |
| U04 | UML | U1 | U1 | - | - |
| U05 | UML | U2 | U2 | - | - |
| U06 | UML | U3 | U3 | - | - |
| U07 | UML | U5 | U5 | - | - |
| U08 | UML | U7 | U7 | - | - |
| U09 | UML | U8 | U8 | - | - |
| U10 | UML | U11 | U11 | - | - |
| M01 | MERISE | M1 | M1 | - | - |
| M02 | MERISE | M4 | M4 | - | - |
| M03 | MERISE | M7, M8 | M7, M8 | - | - |
| M04 | MERISE | M2 | M2 | - | - |
| M05 | MERISE | M3 | M3 | - | - |
| M06 | MERISE | M5 | M5 | - | - |
| M07 | MERISE | M6 | M6 | - | - |
| M08 | MERISE | M8 | M8 | - | - |
| M09 | MERISE | M9 | M9 | - | - |
| M10 | MERISE | M6 | M6 | - | - |

Aucun échec sur cette série. Les énoncés, le script et les résultats bruts sont dans [`benchmark/`](benchmark/). La durée totale mesurée est de 733 secondes (36,7 s par énoncé en moyenne). Cette mesure vaut pour ce jeu de 20 énoncés et ne garantit pas tous les sujets futurs.

### Comparatif avec un chatbot sans outils

Le même modèle `openai/gpt-oss-20b`, le même jour et les mêmes 20 énoncés, avec une consigne unique et la liste des codes mais **sans outils Python** : **13 réussites exactes sur 20**, 15 codes trouvés sur 21, **6 manqués**, **8 inventés**. Échecs : U01, U03, M03, M06, M08, M09, M10. Détail dans [`benchmark/resultats_chatbot_2026-12-23.json`](benchmark/resultats_chatbot_2026-12-23.json) et script [`benchmark/run_chatbot_baseline.py`](benchmark/run_chatbot_baseline.py). C'est un comparatif indicatif d'un même LLM sans règles Python, pas une évaluation générale de tous les chatbots.

## Démonstration

Présentation finale : 10 minutes, dont 2 min 20 de démonstration finale en direct par Mohamed Dièye TINE.
Le runbook, le minutage, le plan B et la checklist sont dans
[`docs/demo.md`](docs/demo.md). Les PowerPoint et cahiers Word finaux
(versions 4 voix et 3 voix) sont dans `docs/`.

```bash
python app.py
# ou : python desktop.py
# onglet 1. Audit : coller exemples/uml_bibliotheque.txt, lancer l'audit
```

## Équipe

Équipe de 4 : un L3, deux L2 (dont toi), un L1. Chacun explique sa partie
devant le jury. Répartition de travail (cahier §16) :

| Membre | Niveau | Partie principale | Fichiers |
|---|---|---|---|
| Mohamed Dièye TINE | L3 | modèle, extraction, mode autonome, bascule | `llm.py`, `agent.py`, `prompts.py` |
| Mohamed BATHILY | L2 | règles UML, tests des règles UML | `rules.py` (U), `tests_rules.py`, `tests_data/` |
| El Hadji Mamadou KANE | L2 | indices, diagrammes, exemples | `hints.json`, `outils.py` (dessiner), `exemples/` |
| Ndeye Arame SECK | L1 | Merise, interface, README, cours | `rules.py` (M), `app.py`, `documents/`, `README.md` |

La répartition par niveau suit le tableau de travail ; la [documentation d'équipe (Word)](docs/NEXORA_documentation_equipe.docx) détaille le tout.

## Documentation

- [Conception - diagrammes](docs/conception.md)
- [Architecture technique](docs/architecture.md)
- [Règles de vérification](docs/regles.md)
- [Guide d'utilisation](docs/guide-utilisation.md)
- [Démonstration](docs/demo.md)
- [Tests](docs/tests.md)
- [Corrections apportées à la première ébauche](docs/corrections.md)
- [Vérification avec les cours](docs/cours-verifies.md)
- [Périmètre MVP et perspectives](docs/mvp.md)
- [Les autres diagrammes UML](docs/autres-diagrammes.md)
- [Comprendre tout le projet (Word, novices et jury, version démo finale)](docs/NEXORA_comprendre_tout_le_projet_demo_finale.docx)
- [Documentation d’équipe (Word)](docs/NEXORA_documentation_equipe.docx)

## Limites connues et suite

- La fiabilité de l'extraction a été mesurée sur 20 énoncés le 23 décembre 2026 :
  20 réussites exactes, 0 code manqué, 0 inventé (tableau plus haut). Ce résultat
  vaut pour ce jeu et ne garantit pas tous les sujets ; le comparatif avec un
  chatbot sans outils reste à faire.
- Les heuristiques (U6, M5, M6, « nom explicite » de U1) sont à confirmer avec
  le professeur : ce sont des avertissements, pas des erreurs.
- `documents/` contient des fiches de révision alignées sur le cours ; à
  remplacer par les vrais cours de l'équipe.
- Le Module B propose les tables et un SQL `CREATE TABLE` simple : c'est une aide
  à vérifier avec l'étudiant (pas de vérification automatique du SQL).
- La dictée vocale existe via Whisper (Groq), avec un quota d'aperçu en direct ;
  la recherche sémantique (Chroma) n'est pas encore implémentée.
- Les supports de la présentation finale (PowerPoint et cahiers Word, versions
  4 voix et 3 voix) sont dans `docs/`, ignoré par Git. Les transmettre à part.

## Sécurité et vie privée

Aucune clé n'est dans le code. Le fichier `.env` est dans `.gitignore`.
Les exemples n'utilisent que des données fictives. La session (modèle, échanges,
journal) est conservée en mémoire côté serveur FastAPI, et le navigateur garde
des snapshots locaux. En application de bureau, les clés, le journal et
l'historique restent dans le dossier de données de l'utilisateur, hors du paquet.
Le texte envoyé est transmis au fournisseur d'IA configuré (Groq par défaut, ou
un autre fournisseur déclaré dans `.env` ou dans Paramètres IA) pour
l'extraction, la rédaction ou le mentorat. La dictée utilise Whisper chez Groq.
N'utilise pas de données personnelles réelles dans les exemples.
