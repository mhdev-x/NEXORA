## Installation de NEXORA (Windows 64 bits)

1. Télécharge **`NEXORA-Setup.exe`** dans la section **Assets** ci-dessous.
2. Double-clique sur le fichier téléchargé et suis l'assistant (*Suivant → Installer*).
3. Lance **NEXORA** depuis le raccourci créé sur le Bureau ou dans le menu Démarrer.

> **Note Windows SmartScreen :** si Windows affiche *« Windows a protégé votre ordinateur »*, clique sur **Informations complémentaires** → **Exécuter quand même**.

## Choisir son fournisseur, son modèle et sa clé API

NEXORA ne se limite plus à Ollama. Le choix se fait directement dans l'application, sans modifier de fichier :

1. Ouvre **Paramètres IA** dans la barre latérale. L'écran s'ouvre aussi au premier lancement lorsqu'aucune configuration n'est encore enregistrée.
2. Choisis le fournisseur : **Groq**, **Google Gemini**, **OpenRouter**, **Mistral AI**, **DeepSeek**, **OpenAI** ou **Ollama**.
3. Choisis un modèle dans la liste du fournisseur. Pour un fournisseur cloud, tu peux aussi saisir le nom exact d'un autre modèle.
4. Saisis ta clé API, puis clique sur **Enregistrer et utiliser ce modèle**.

Le sélecteur **Modèle d'IA** affiche aussi les fournisseurs cloud qui n'ont pas encore de clé : un clic sur l'un d'eux ouvre directement le bon formulaire.

Chaque fournisseur garde sa propre clé et son propre modèle. Elles sont enregistrées dans le dossier de données de l'utilisateur, hors du paquet installé, et ne sont jamais renvoyées par l'API. La clé Groq de la dictée vocale reste séparée. Ollama fonctionne localement, sans clé cloud.

## Vérifier l'installation

Le fichier `SHA256SUMS-Windows.txt` joint à cette release contient l'empreinte de l'installateur. Le code source et les tests (297 tests) sont dans le dépôt NEXORA.

Ce paquet n'est pas signé par un certificat Windows payant. Windows SmartScreen peut donc afficher un avertissement lors du premier lancement.
