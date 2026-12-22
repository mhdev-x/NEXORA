# Guide d'utilisation

## 1. Installer (une seule fois)

Prérequis : Python 3.10 ou plus, une clé gratuite Groq
(<https://console.groq.com/keys>) et Internet.

Sur macOS ou Linux :

```bash
cd NEXORA
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.exemple .env
```

Sous **Windows PowerShell** :

```powershell
cd NEXORA
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.exemple .env
```

Si l'activation est bloquée, utilise directement
`.\.venv\Scripts\python.exe app.py` après avoir lancé
`.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
`.venv` et `.env` ne sont pas sur GitHub : ils se recréent sur chaque PC.

Ouvre `.env` et mets ta clé dans `GROQ_API_KEY=...`. Ne mets jamais cette clé
dans le code, ni dans un message, ni sur GitHub (`.env` est dans `.gitignore`).

Vérifie que tout va bien avant la démo :

```bash
python -m pytest -q
```

## 2. Lancer

```bash
python app.py
```

Le terminal affiche un lien, en général <http://127.0.0.1:7860> : ouvre-le
dans le navigateur.

Variante Google Colab : ouvre `demarrage.ipynb` dans Colab, ajoute la clé
dans les Secrets (🔑) sous le nom `GROQ_API_KEY`, puis exécute les cellules.
Le notebook importe `repondre` depuis `agent.py` et `demo` depuis `app.py` ;
ces deux noms sont conservés.

## 3. L'écran principal

En haut :

- **Méthode** : UML ou Merise (MCD). Si tu choisis UML, précise le
  **Type de diagramme UML** : classes, cas d'utilisation, séquence,
  états-transitions, activité, objets, communication, composants ou
  déploiement. Changer de méthode, de type ou de niveau
  relance une nouvelle session ; le prompt détaillé est adapté au type choisi.
- **Niveau de l'étudiant** : L1, L2 ou L3. Il change la façon dont l'agent
  parle (plus d'analogies pour un L1). **En L1, UML est interdit** : le choix
  de la méthode est limité à Merise - MCD et le sélecteur de type UML est
  désactivé, car UML est enseigné en L2 et L3.
- **Modèle d'IA** : le nom du modèle qui a répondu au dernier appel.

Six onglets :

| Onglet | À quoi il sert |
|---|---|
| Mode autonome | un prompt détaillé → audit complet tout seul, journal en direct, rapport |
| Mode mentor | dialogue pas à pas : questions, corrections, indices |
| Modèle JSON | voir et corriger le modèle pivot avant de cliquer sur « Valider le modèle et vérifier » |
| Diagramme | le diagramme Mermaid, + le plan B textuel |
| Bilan | notions maîtrisées, notions à revoir, nombre d'indices utilisés |
| Module B - Tables & SQL | passage au relationnel : tables, clés étrangères, SQL simple à vérifier |

## 4. Le mode autonome (pour aller vite)

1. Choisis la méthode, le type de diagramme UML et le niveau.
2. Tu peux coller **directement l'énoncé d'un exercice** (« Représentez le
   diagramme de cas d'utilisation… ») : l'agent en déduit les associations et
   relations manquantes, puis les liste dans la section **Hypothèses** du
   rapport. Tu peux aussi remplacer les `...` du prompt détaillé :

```
Méthode : UML
Sujet : gestion d'une bibliothèque
Acteurs ou objets du sujet : adhérents, livres, emprunts
Informations à retenir pour chacun : nom, téléphone, titre, date d'emprunt
Règles de gestion : un adhérent peut emprunter plusieurs livres ; un livre peut être emprunté plusieurs fois
Mon modèle actuel : Livre (id_livre, titre, date_emprunt) ; Adherent (id_adherent, nom, telephone).
Association Emprunter entre Livre et Adherent, multiplicités 0..* des deux côtés.
Ce que je veux : un audit complet de mon modèle.
```

3. Clique sur **Lancer l'audit**. Le journal se remplit phrase par phrase :
   lecture, extraction, vérification, diagramme, indices, extraits du cours,
   rapport. À la fin, l'onglet **Diagramme** s'ouvre automatiquement.
4. Lis le **rapport** : modèle compris, diagramme, erreurs classées, pour chacune
   la question (niveau 1) et l'indice (niveau 2), les extraits du cours, les
   hypothèses, l'invitation au mode mentor.
5. Tu peux corriger le JSON dans l'onglet **Modèle JSON** puis **Valider le
   modèle et vérifier**, ou cliquer sur **Passer en mode mentor** pour être guidé.

Si tu ne décris qu'un **sujet** (sans modèle), le rapport devient un **plan de
départ** : des questions pour t'aider à trouver tes classes ou entités, sans te
donner la réponse.

## 5. Le mode mentor (pour comprendre)

- Tu écris ton sujet dans le chat. L'agent pose 3 à 5 questions de
  clarification, puis propose un modèle JSON dans l'onglet **Modèle JSON**.
- Relis ce JSON, corrige-le si besoin, puis clique sur **Valider le modèle et
  vérifier**.
- L'agent traite **une erreur à la fois**, en commençant par les plus graves.
  Il donne d'abord une **question** (niveau 1). Écris ce que tu proposes en
  langage naturel : « j'enlève id_client de Commande et je garde l'association
  passer ».
- S'il reste une erreur, il donne l'indice suivant (niveau 2, puis 3, puis 4
  après au moins deux essais). Tu peux aussi demander explicitement
  « donne-moi la solution » ou « correction complète ».
- Quand l'erreur disparaît, il demande : « Explique-moi avec tes mots pourquoi
  c'était nécessaire ». C'est cette explication qui permet de ranger la notion
  dans **maîtrisées** ou **à revoir**.
- Après tes réponses aux questions de clarification, l'application ouvre automatiquement l'onglet **Diagramme** ; le plan B textuel est ouvert sous le cadre.
- À la fin : onglet **Bilan** (notions, nombre d'indices, diagramme final).
  Tant que la session n'est pas finie, l'onglet Bilan indique l'état actuel et le
  nombre de problèmes restants (il n'est donc plus vide).

Tu peux aussi écrire un modèle JSON entier dans l'onglet **Modèle JSON** et
cliquer sur **Valider le modèle et vérifier** sans passer par le chat.

### L'onglet Module B - Tables & SQL

Quand un modèle existe dans la session (après un audit ou une validation), ouvre
l'onglet **Module B - Tables & SQL** et clique sur **Proposer les tables et le
SQL (Module B)**. L'agent propose :

- une table par classe/entité, avec sa clé primaire ;
- les clés étrangères (une association 1 à plusieurs, la classe du côté
  « plusieurs » reçoit la clé de l'autre) ;
- une table de jonction pour les associations plusieurs-à-plusieurs ;
- une table pour une classe d'association (clé composée des classes reliées) ;
- un `CREATE TABLE` simple, avec `PRIMARY KEY` et `FOREIGN KEY`.

Ce sont des **propositions à vérifier** avec l'étudiant, pas une correction
automatique. Les remarques de l'agent disent notamment quels choix ont été
faits pour l'héritage ou les associations un-à-un.

Après le bilan, le chat reste ouvert : tu peux demander « explique-moi comment on résout l'exercice » ou poser une question sur une relation du diagramme. L'agent relit le modèle final et les extraits du cours pour répondre ; il ne redonne pas un simple message de fin de session.

## 6. Si quelque chose ne marche pas

| Message / symptôme | Que faire |
|---|---|
| « La clé GROQ_API_KEY n'est pas définie » | copie `.env.exemple` en `.env`, mets la clé, relance `python app.py` |
| « Le modèle d'IA n'a pas pu répondre » | vérifie la connexion, le quota Groq ; le message détaille les essais. Attends un peu ou mets une autre clé / Ollama |
| Le diagramme ne s'affiche pas | pas d'internet pour Mermaid.js : ouvre le **Plan B : liste textuelle** sous le cadre (toujours présent) |
| Le modèle JSON est refusé | l'agent dit quelle clé ou quel champ est en cause ; corrige dans l'onglet Modèle JSON |
| L'extraction n'y arrive pas | reformule en nommant les classes/entités, leurs attributs, les associations et les multiplicités |
| Tu veux la solution tout de suite | écris « donne-moi la solution » ou « correction complète » (niveau 4) |

### Ajouter un autre fournisseur LLM

Dans `.env`, renseigne une clé **et** le modèle correspondant, par exemple :

```dotenv
# OpenRouter (plusieurs modèles derrière une seule clé)
OPENROUTER_API_KEY=...
MODELE_OPENROUTER=openrouter/auto

# Mistral
MISTRAL_API_KEY=...
MODELE_MISTRAL=mistral-small-latest

# DeepSeek
DEEPSEEK_API_KEY=...
MODELE_DEEPSEEK=deepseek-chat

# OpenAI
OPENAI_API_KEY=...
MODELE_OPENAI=gpt-4o-mini
```

Tous passent par l'API compatible OpenAI déjà utilisée par `llm.py`. Pour
n'utiliser qu'un seul fournisseur, ajoute par exemple `FOURNISSEUR=mistral`.
Un fournisseur sans clé ou sans modèle est simplement ignoré.

### Passer en Ollama (sans internet)

1. Installe Ollama (<https://ollama.com>) puis : `ollama pull qwen2.5:3b`
2. Dans `.env` : `FOURNISSEUR=ollama` et `MODELE=qwen2.5:3b`
3. Relance l'application.

Avec `FOURNISSEUR` renseigné, seul ce fournisseur est utilisé. Sans
`FOURNISSEUR`, l'agent essaie Groq, puis Gemini, OpenRouter, Mistral,
DeepSeek et OpenAI **si leur clé et leur modèle respectifs sont remplis**,
puis Ollama. Les variables sont dans `.env.exemple`.

## 7. Les exemples fournis

Le dossier `exemples/` contient des prompts prêts à coller pour la démo :
bibliothèque, boutique de quartier, notes d'une classe - en UML et en Merise,
avec un modèle volontairement faux. Voir [demo.md](demo.md).

Le dossier `tests_data/` contient les modèles JSON des tests (plusieurs
modèles faux + un correct par méthode).
