# Tester NEXORA sur un autre ordinateur

Chaque membre récupère le dépôt et crée son propre environnement. Ne jamais
envoyer ni commiter `.env` : chacun met sa propre clé Groq.

## Option A - installation locale (macOS / Linux)

```bash
git clone https://github.com/mhdev-x/NEXORA.git
cd NEXORA
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.exemple .env
```

Ouvre `.env` et mets sa propre clé gratuite dans `GROQ_API_KEY`
(https://console.groq.com/keys). Le modèle par défaut est déjà
`MODELE=openai/gpt-oss-20b`.

Puis :

```bash
python -m pytest -q
python app.py
```

Ouvrir http://127.0.0.1:7860.

En Windows PowerShell, dans le dossier NEXORA :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.exemple .env
notepad .env
python -m pytest -q
python app.py
```

Si PowerShell refuse `Activate.ps1`, lancer :
`Set-ExecutionPolicy -Scope Process Bypass`.

## Option B - Colab

Ouvrir le notebook depuis GitHub :
https://colab.research.google.com/github/mhdev-x/NEXORA/blob/main/demarrage.ipynb

Ajouter `GROQ_API_KEY` dans les Secrets (icône clé), puis exécuter les
cellules dans l'ordre. Le notebook clone le dépôt complet, installe les
dépendances, charge la clé et lance `demo.launch(share=True)`.

## Ce que le test doit montrer

1. `python -m pytest -q` : **261 tests passent**.
2. Dans l'onglet **1. Audit**, coller le contenu de
   `exemples/uml_bibliotheque.txt`, puis cliquer **Lancer l'audit**.
   Le rapport doit signaler **U6**.
3. Coller le contenu de `exemples/merise_contradiction.txt`. Le rapport doit
   signaler **S1** en tête, avec :
   « Ton énoncé dit « un client passe plusieurs commandes », mais ton MCD
   écrit Client (1,1). Lequel des deux est juste ? »
4. Ouvrir le **2. Mentor** après un audit avec erreur, poser une question
   comme « C'est quoi une clé étrangère ? » : elle ne doit pas faire monter
   le niveau d'indice ni compter comme une correction ratée.
5. Après un audit sans erreur (état BILAN), ouvrir **Bilan** et cliquer
   **Lancer le jury virtuel**. Il pose trois questions sur le modèle.

## Vérifier la version reçue

```bash
git log --oneline -1
git pull origin main
```

La dernière version publiée au moment de ce guide est `d51407f` (le hash
peut avancer ensuite). Si `git pull` est refusé, un clone neuf du dépôt est
la solution la plus simple.
