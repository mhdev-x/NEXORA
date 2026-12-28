# Installer NEXORA sur Windows ou macOS

NEXORA peut fonctionner comme une application de bureau. L'application ouvre sa propre fenêtre et lance son moteur sur l'ordinateur. Il n'y a rien à héberger, aucun serveur à louer et aucun domaine à acheter.

Le moteur d'IA reste nécessaire. L'utilisateur peut choisir :

- **Groq** : rapide, avec un quota gratuit. La même clé sert à l'audit et à la dictée.
- **Google Gemini**, **OpenRouter**, **Mistral AI**, **DeepSeek** ou **OpenAI** : chacun avec sa clé et son modèle.
- **Ollama en local** : fonctionne sans envoyer les énoncés à un fournisseur cloud. Il faut installer Ollama et télécharger un modèle. La dictée reste réseau.

Chaque utilisateur choisit son fournisseur et son modèle au premier lancement. Aucune clé API n'est présente dans l'application distribuée.

## 1. Récupérer l'application

Le workflow GitHub Actions **Application de bureau** produit les versions à chaque modification du projet.

Les deux versions sont publiées dans des releases dédiées : [`NEXORA v1.0.1 - Windows`](https://github.com/mhdev-x/NEXORA/releases/tag/v1.0.1-windows), installateur Windows 64 bits, et [`NEXORA v1.0.0 - macOS`](https://github.com/mhdev-x/NEXORA/releases/tag/v1.0.0-macos), paquet universel Intel et Apple Silicon. La release Windows v1.0.1 contient le choix du fournisseur, du modèle et de la clé API.

1. Ouvrir la page **Actions** du dépôt GitHub.
2. Cliquer sur **Application de bureau**, puis sur la dernière exécution réussie.
3. Télécharger l'artefact correspondant au système :

| Système | Fichier à télécharger | Contenu |
| --- | --- | --- |
| Windows 10/11 64 bits | `NEXORA-Windows` | installateur `.exe` et version portable `.zip` |
| Mac Apple Silicon ou Intel | `NEXORA-macOS-universal` | fichier `.dmg` unique et archive `.zip` |

Les artefacts GitHub Actions sont temporaires. Pour une diffusion longue durée, il faudra les joindre à une version GitHub Releases. Les builds actuels ne sont pas signés avec un certificat payant, voir la section **Points de sécurité**.

## 2. Installer sur Windows 64 bits

Le plus simple est de télécharger directement `NEXORA-Setup.exe` depuis la [release Windows v1.0.1](https://github.com/mhdev-x/NEXORA/releases/tag/v1.0.1-windows). L'artefact GitHub Actions reste disponible comme solution de secours.

1. Télécharger `NEXORA-Setup.exe` (ou décompresser l'artefact Windows).
2. Double-cliquer sur **`NEXORA-Setup.exe`**.
3. Windows peut afficher un avertissement SmartScreen. Cliquer sur **Informations complémentaires**, puis sur **Exécuter quand même**.
4. Suivre l'installateur. NEXORA s'installe dans le dossier personnel de l'utilisateur, sans demander le mot de passe administrateur.
5. Lancer NEXORA depuis le raccourci du Bureau ou du menu Démarrer.

Si SmartScreen bloque l'installateur, la version portable `NEXORA-Windows.zip` contient le dossier `NEXORA` avec `NEXORA.exe`. Elle se lance après extraction.

Le composant **Microsoft Edge WebView2 Runtime** est nécessaire. Il est déjà présent sur la plupart des Windows 11 et sur Windows 10 à jour. S'il manque, NEXORA le signale au démarrage. Il se télécharge chez Microsoft.

## 3. Installer sur macOS

1. Télécharger et ouvrir le fichier `.dmg`. Le même paquet fonctionne sur Apple Silicon et sur Intel.
2. Glisser **NEXORA** dans le dossier **Applications**.
3. Éjecter l'image disque.
4. Ouvrir NEXORA depuis **Applications**.

Si macOS refuse l'application, c'est parce que le paquet n'est pas encore notarié par Apple. Pour cette première ouverture :

1. Dans le Finder, faire un clic droit sur **NEXORA**, puis choisir **Ouvrir**.
2. Si le message réapparaît, ouvrir **Réglages Système > Confidentialité et sécurité** et autoriser NEXORA dans la section Sécurité.
3. En dernier recours, depuis le Terminal :

```bash
xattr -dr com.apple.quarantine /Applications/NEXORA.app
open /Applications/NEXORA.app
```

Ces étapes sont nécessaires pour une version distribuée sans compte Apple Developer. Pour éviter l'avertissement à tous les utilisateurs, il faudra signer et notariser l'application.

## 4. Premier lancement

1. Cliquer sur **Démarrer**.
2. Si aucun modèle n'est disponible, la fenêtre **Paramètres IA** s'ouvre automatiquement. Elle reste accessible à tout moment avec **Paramètres IA** dans la barre latérale.
3. Suivre les trois étapes de la fenêtre : fournisseur, modèle, clé API.

### Choisir le fournisseur

Le sélecteur **Modèle d'IA** de l'application de bureau affiche aussi les fournisseurs cloud qui n'ont pas encore de clé. Cliquer sur l'un d'eux ouvre **Paramètres IA** déjà réglé sur ce fournisseur.

| Fournisseur | Page pour créer la clé | Modèle proposé au départ |
| --- | --- | --- |
| Groq | `https://console.groq.com/keys` | `openai/gpt-oss-20b` |
| Google Gemini | `https://aistudio.google.com/apikey` | `gemini-flash-lite-latest` |
| OpenRouter | `https://openrouter.ai/keys` | `openrouter/auto` |
| Mistral AI | `https://console.mistral.ai/api-keys` | `mistral-small-latest` |
| DeepSeek | `https://platform.deepseek.com/api_keys` | `deepseek-chat` |
| OpenAI | `https://platform.openai.com/api-keys` | `gpt-4o-mini` |
| Ollama local | Aucune clé cloud | Modèles installés sur l'ordinateur |

La liste des modèles proposés sert de raccourci. Elle peut évoluer chez chaque fournisseur. Le champ **Ou autre modèle** permet de saisir le nom exact d'un modèle qui n'apparaît pas dans la liste.

### Choisir le modèle

1. Choisir le fournisseur.
2. Choisir un modèle dans la liste.
3. Si le modèle voulu n'est pas proposé, coller son nom exact dans **Ou autre modèle**. Le nom saisi est prioritaire sur la liste.
4. Pour Ollama, choisir un modèle installé. Ollama doit être lancé.

### Saisir la clé API

1. Cliquer sur le lien de la page des clés affiché dans la fenêtre.
2. Créer ou copier la clé du fournisseur choisi.
3. La coller dans **Clé API**, puis cliquer sur **Enregistrer et utiliser ce modèle**.

La clé reste uniquement sur cet ordinateur et n'est plus réaffichée dans l'interface. Chaque fournisseur garde sa propre clé et son propre modèle : passer de DeepSeek à Gemini puis revenir à DeepSeek ne demande pas de ressaisir la clé. Le choix devient le fournisseur actif. Si la clé d'un fournisseur est déjà enregistrée, laisser le champ vide la conserve.

### Utiliser Ollama

1. Installer Ollama depuis `https://ollama.com/download`.
2. Ouvrir un terminal et télécharger un modèle :

```bash
ollama pull qwen2.5:3b
```

3. Rouvrir **Paramètres IA**, choisir **Ollama local**, sélectionner le modèle installé puis cliquer sur **Enregistrer et utiliser ce modèle**.

Le modèle `qwen2.5:3b` occupe environ 1,9 Go de disque. Ollama doit être lancé. NEXORA ne l'installe pas à ta place.

### Dictée vocale

La dictée utilise Groq Whisper. La fenêtre **Paramètres IA** contient une section **Dictée vocale (Groq)** séparée. Si l'audit utilise Groq, la même clé sert aux deux. Si l'audit utilise DeepSeek, Gemini, OpenAI, Mistral, OpenRouter ou Ollama, il faut ajouter une clé Groq dans cette section pour dicter. Cette clé de dictée ne change pas le fournisseur choisi pour l'audit.

## 5. Où sont les données

NEXORA sépare le programme des données personnelles.

### Windows

- Configuration et journal : `%APPDATA%\NEXORA`
- Profil de la fenêtre et historique : `%APPDATA%\NEXORA\webview`
- Clés API éventuelles : `%APPDATA%\NEXORA\.env`

### macOS

- Configuration et journal : `~/Library/Application Support/NEXORA`
- Clés API éventuelles : `~/Library/Application Support/NEXORA/.env`
- Historique et stockage de la fenêtre WebKit : `~/Library/WebKit/com.nexora.mentor`

L'historique des sessions est conservé dans le stockage du moteur de rendu. NEXORA utilise un port local fixe et un stockage persistant pour le retrouver au prochain lancement.

## 6. Désinstaller

### Windows

1. Paramètres > Applications > NEXORA > Désinstaller.
2. Supprimer `%APPDATA%\NEXORA` si la configuration et les clés doivent aussi disparaître.

### macOS

1. Glisser NEXORA depuis Applications dans la Corbeille.
2. Supprimer `~/Library/Application Support/NEXORA` et `~/Library/WebKit/com.nexora.mentor` pour effacer aussi la configuration et l'historique.

## 7. Points de sécurité

- L'application n'embarque aucune clé API et aucun fichier `.env`.
- Les clés sont stockées en clair dans le dossier personnel de l'utilisateur. Il ne faut pas partager ce dossier.
- La fenêtre locale écoute uniquement sur `127.0.0.1`. Le port par défaut est `17860`.
- Une seule instance peut utiliser ce port à la fois. Un second lancement affiche un message clair.
- Les builds ne sont pas signés. Windows affiche SmartScreen et macOS demande une ouverture manuelle. Une diffusion large demandera un certificat Windows et un compte Apple Developer pour la signature et la notarisation.
- Pour une distribution hors ligne complète, il faut installer Ollama et un modèle sur chaque poste. Cette première version ne les embarque pas.
- Les mises à jour ne sont pas automatiques. Il faut installer une nouvelle version produite par le workflow.

## 8. Construire soi-même

Les étapes suivantes servent aux développeurs. Un utilisateur normal passe par les artefacts du workflow.

### macOS

Python 3.12 ou plus récent est recommandé. Le workflow utilise Python 3.12.

```bash
python3 -m venv .venv-desktop
source .venv-desktop/bin/activate
python -m pip install -r requirements-desktop.txt
python scripts/build_desktop.py
```

Sur macOS, le script produit le dossier `dist/NEXORA.app`, un `.zip` et un `.dmg`.

Le workflow GitHub Actions construit une application macOS **universelle** (Intel et Apple Silicon) sur un runner Intel. Pour la construire localement, il faut utiliser le Python universel officiel de python.org, puis préparer les deux dépendances natives :

```bash
python -m pip install delocate
python scripts/preparer_macos_universel.py
NEXORA_TARGET_ARCH=universal2 python scripts/build_desktop.py
```

Le paquet universel est plus gros, mais un seul fichier fonctionne sur les deux architectures.

### Windows

Dans PowerShell :

```powershell
py -3 -m venv .venv-desktop
.\.venv-desktop\Scripts\python.exe -m pip install -r requirements-desktop.txt
.\.venv-desktop\Scripts\python.exe scripts\build_desktop.py
```

Sur Windows, le script produit `dist\NEXORA\NEXORA.exe`, un `.zip` et, si Inno Setup 6 est installé, `dist\NEXORA-Setup.exe`.

Pour lancer directement depuis les sources :

```bash
python desktop.py
```

## 9. Vérifier une version avant de la distribuer

Sur chaque système :

1. Lancer NEXORA et vérifier que la fenêtre s'ouvre.
2. Ouvrir **Paramètres IA**, choisir un fournisseur, un modèle et saisir la clé.
3. Lancer un audit sur un énoncé court.
4. Vérifier le mentor, le diagramme et le SQL.
5. Fermer puis rouvrir NEXORA et vérifier que l'historique est encore présent.
6. Tester l'export d'un diagramme en SVG et en PNG.
7. Tester la dictée et accepter l'autorisation du microphone.

Sur macOS, si la dictée est refusée, vérifier dans **Réglages Système > Confidentialité et sécurité > Microphone** que NEXORA est autorisé. Le premier refus bloque aussi les tentatives suivantes.

Les tests automatiques peuvent être lancés avec :

```bash
python -m pytest -q tests_desktop.py tests_web.py
```
