## Installation de NEXORA (macOS)

Le même fichier fonctionne sur les Mac Apple Silicon (M1, M2, M3, M4) et sur les Mac Intel.

1. Télécharge **`NEXORA-macOS-universal.dmg`** dans la section **Assets** ci-dessous.
2. Ouvre le fichier téléchargé.
3. Glisse **NEXORA** dans le dossier **Applications**.
4. Éjecte l'image disque, puis ouvre NEXORA depuis Applications.

> **Note Gatekeeper :** le paquet n'est pas encore signé ni notarié par Apple. Si macOS refuse la première ouverture, fais un clic droit sur NEXORA, choisis **Ouvrir**, puis confirme. Tu peux aussi autoriser l'application dans **Réglages Système > Confidentialité et sécurité**.

En dernier recours, ouvre le Terminal et lance :

```bash
xattr -dr com.apple.quarantine /Applications/NEXORA.app
open /Applications/NEXORA.app
```

## Premier lancement

1. Clique sur **Démarrer**.
2. Ouvre **Paramètres IA** dans la barre latérale.
3. Choisis le fournisseur : Groq, Google Gemini, OpenRouter, Mistral AI, DeepSeek, OpenAI ou Ollama.
4. Choisis le modèle dans la liste, ou saisis son nom exact dans **Ou autre modèle**.
5. Saisis la clé API du fournisseur. Pour Ollama, aucune clé cloud n'est nécessaire.

La dictée vocale utilise Groq Whisper. Sa clé Groq se configure dans la section **Dictée vocale (Groq)** des paramètres, même si l'audit utilise un autre fournisseur.

## Vérifier le téléchargement

Le fichier **`SHA256SUMS-macOS-universal.txt`** contient l'empreinte SHA-256 du DMG. Pour la vérifier :

```bash
shasum -a 256 -c SHA256SUMS-macOS-universal.txt
```

Le dépôt et le guide complet sont disponibles sur `https://github.com/mhdev-x/NEXORA`.
