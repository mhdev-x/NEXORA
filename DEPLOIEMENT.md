# Déployer NEXORA pour plusieurs utilisateurs

Cette option transforme NEXORA en un site HTTPS accessible depuis un ordinateur ou un téléphone. Le navigateur des utilisateurs n'installe rien : ils ouvrent l'adresse du serveur. L'application reste utilisable sur mobile et peut être ajoutée à l'écran d'accueil.

L'ensemble du parcours fonctionne sur le serveur : page et API FastAPI, audit, mentor, rapport, SQL, jury, chat, import PDF/DOCX, transcription et sélecteur de modèles. La seule nouveauté par rapport à la version locale est que le serveur distant n'a pas Ollama : on utilise un fournisseur cloud configuré dans `.env.production`.

## Ce que fournit le dépôt

- `Dockerfile` : image Python légère qui lance FastAPI avec Uvicorn et un utilisateur non root.
- `requirements-deploy.txt` : dépendances strictement nécessaires au site.
- `docker-compose.production.yml` : l'application et Caddy, avec redémarrage automatique et sonde de santé.
- `deploy/Caddyfile` : certificat HTTPS automatique et proxy vers NEXORA.
- `.env.production.example` : modèle de configuration à copier sur le serveur.
- `.dockerignore` : empêche notamment `.env` et le dossier `docs/` d'entrer dans l'image.

## Prérequis

1. Un serveur Linux public (VPS ou machine dédiée) avec une adresse IP publique et au moins 1 Go de RAM.
2. Un nom de domaine ou sous-domaine, par exemple `nexora.mondomaine.com`, dont l'enregistrement DNS `A` pointe vers l'adresse du serveur.
3. Les ports **80** et **443** ouverts dans le pare-feu du fournisseur.
4. Docker avec le greffon Docker Compose. Vérifie sur le serveur :
   ```bash
   docker --version
   docker compose version
   ```
5. Une clé d'un fournisseur cloud (`GROQ_API_KEY` dans l'exemple) et, si tu veux la dictée, la même clé Groq doit rester active. Les autres fournisseurs sont facultatifs.

## 1. Récupérer le projet sur le serveur

```bash
git clone https://github.com/mhdev-x/NEXORA.git
cd NEXORA
```

## 2. Préparer la configuration

```bash
cp .env.production.example .env.production
chmod 600 .env.production
nano .env.production
```

Renseigne au minimum :

```dotenv
NEXORA_DOMAIN=nexora.mondomaine.com
FOURNISSEUR=groq
MODELE=openai/gpt-oss-20b
GROQ_API_KEY=ta_cle_groq
```

En hébergement, ne força pas `FOURNISSEUR=ollama` sauf si tu installes Ollama sur le serveur. Le serveur distant n'a pas de modèle Ollama par défaut. Le sélecteur de modèles affichera les fournisseurs cloud dont la clé est renseignée ; Ollama local apparaîtra seulement s'il tourne sur la machine qui héberge le site.

## 3. Lancer l'hébergement

```bash
docker compose --env-file .env.production -f docker-compose.production.yml up -d --build
```

Le premier lancement construit l'image et télécharge Caddy. Vérifie ensuite :

```bash
docker compose --env-file .env.production -f docker-compose.production.yml ps
docker compose --env-file .env.production -f docker-compose.production.yml logs -f nexora
```

Caddy obtient le certificat HTTPS automatiquement dès que le DNS pointe sur le serveur et que les ports 80/443 sont ouverts.

Ouvre ensuite :

```text
https://nexora.mondomaine.com
```

## 4. Vérifier que tout est branché

1. `https://nexora.mondomaine.com/api/config` doit renvoyer un JSON avec `fournisseurs` contenant `groq` et le modèle configuré.
2. Dans l'interface, ouvre **Modèle d'IA** en bas de la barre latérale : les fournisseurs cloud configurés sont listés.
3. Lance un audit sur un énoncé court.
4. Ouvre le mentor, envoie une réponse et vérifie le retour coloré.
5. Ouvre le diagramme, le SQL et le jury.
6. Teste l'import d'un PDF ou DOCX.
7. Sur téléphone, autorise le micro et teste la dictée. Le micro nécessite HTTPS, ce que Caddy fournit.

## Mises à jour

```bash
git pull
docker compose --env-file .env.production -f docker-compose.production.yml up -d --build
```

Les données sensibles telles que `.env.production` restent sur le serveur. Ne les copie jamais dans Git, une capture d'écran ou un message.

## Sécurité et limites actuelles

- Le serveur n'a pas de compte utilisateur. Si l'adresse est publique, n'importe qui peut consommer tes clés. Pour un accès privé, décommente le bloc `basic_auth` dans `deploy/Caddyfile` et génère un hash avec `caddy hash-password`. Tu peux aussi restreindre les ports ou l'adresse à ton réseau.
- Garde un seul processus Uvicorn. Les sessions et les travaux d'audit sont en mémoire dans `web_server.py`. Plusieurs instances ne partageraient pas ces sessions. Après un redémarrage du serveur, le navigateur peut restaurer un snapshot via son historique local, mais les sessions non enregistrées côté navigateur sont perdues.
- L'historique est stocké par navigateur, pas dans un compte partagé entre appareils.
- Le mode 100 % hors ligne avec Ollama demande une machine où Ollama tourne. Il n'est pas fourni par cette image.
- La dictée utilise Groq Whisper : elle nécessite internet et une clé Groq active, même lorsque le reste de l'application fonctionne.
- Aucune base de données n'est utilisée dans le MVP. Pour plusieurs centaines d'utilisateurs, il faudra des comptes, une base partagée, une file de tâches et de la supervision.

## Alternative : plateforme Docker gérée

Le même `Dockerfile` peut être déployé sur une plateforme qui construit des images Docker (Render, Railway, Fly.io, etc.). Déclare les mêmes variables `FOURNISSEUR`, `MODELE` et les clés, laisse la plateforme fournir le port `PORT`, mets le disque à une instance et vérifie l'URL HTTPS. Pour une démonstration, une seule instance suffit. N'ajoute pas plusieurs replicas tant que les sessions restent en mémoire.

## Vérification locale de la configuration Compose

Sans rien lancer :

```bash
docker compose --env-file .env.production -f docker-compose.production.yml config --quiet
```

En cas de changement de domaine, redémarre Caddy après modification de `.env.production` :

```bash
docker compose --env-file .env.production -f docker-compose.production.yml up -d
```
