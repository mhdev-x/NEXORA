# Préparer la démo MVP (5 minutes) - cahier §17

> **Périmètre du hackathon :** MCD Merise, MLD/SQL, diagramme de classes, cas d'utilisation, séquence. Le reste est en perspective. Voir [`mvp.md`](mvp.md).

## Checklist avant de passer

- [ ] `python -m pytest -q` → 231 tests passent.
- [ ] `python app.py` démarre et la page s'ouvre.
- [ ] Clé Groq dans `.env` (ou Ollama prêt, testé sur ce portable).
- [ ] Les prompts du MVP dans `exemples/` sont prêts (classes, cas d'utilisation, séquence, Merise).
- [ ] Le lien `*.gradio.live` du notebook Colab est testé (plan B).
- [ ] Les captures de l'écran sont dans `docs/captures/`.
- [ ] Pas de clé, de token ou de `.env` dans le dépôt GitHub.
- [ ] Un second ordinateur a déjà lancé l'app ; partage de connexion prêt.
- [ ] Chacun sait expliquer son fichier en 30 secondes.

## Plan des 5 minutes (à répartir)

| Durée | Ce qui est dit ou fait |
|---|---|
| 30 s | Le problème : on est souvent évalué sur la conception avant le code. |
| 30 s | La solution : un mentor UML et Merise ; mode autonome puis mode mentor. |
| 3 min | La démo en direct (ci-dessous). |
| 30 s | Le MLD et SQL (Module B), puis ce qui est en perspective. |
| 30 s | La conclusion : l'IA lit et rédige, le code Python décide. |

## La démo en direct (3 minutes)

### Cas 1 - le mode autonome (environ 1 min 15)

1. Onglet **Mode autonome**, méthode UML, type « Diagramme de classes », niveau L2.
2. Coller `exemples/uml_bibliotheque.txt` (ou la question du jury, traduite
   dans le même format).
3. Cliquer **Lancer l'audit** : montrer le **journal qui se remplit** (lecture,
   modèle extrait, vérification, diagramme, indices, rapport).
4. Lire à voix haute un point du rapport : le modèle compris, le code **U6**
   (date_emprunt dans Livre), la question (niveau 1) et l'indice (niveau 2).
5. Montrer l'onglet **Diagramme** et le plan B textuel.
6. Ne pas montrer le JSON en entier : juste l'onglet **Modèle JSON** pour
   prouver qu'il est éditable.

Phrases clés : « L'IA a extrait le modèle. Mais ce sont les règles Python
qui ont trouvé U6, pas l'IA. » - « Le rapport ne donne jamais la solution
complète au premier essai. »

### Cas 2 - le mode mentor (environ 1 min)

1. Cliquer sur **Passer en mode mentor**.
2. L'agent affiche l'erreur U6 et sa question. Proposer une correction
   (l'étudiant / le présentateur) : « déplacer date_emprunt dans l'association
   Emprunter ».
3. L'agent vérifie, puis demande d'expliquer avec ses mots. Répondre.
4. Montrer le **Bilan** : notions maîtrisées, nombre d'indices utilisés,
   diagramme final.
   (Si la correction suffit à tout résoudre, le bilan arrive tout de suite.)

Phrases clés : « L'agent pose une question avant de donner un indice. Le
niveau 4 n'arrive qu'après deux essais ou si l'étudiant le demande. »

### Cas 3 - la panne ou la question hors sujet (environ 30 s)

- Couper la connexion (ou retirer la clé) : montrer le message clair et la
  bascule vers le fournisseur suivant / Ollama.
- Revenir à une question sans rapport : le prompt système répond poliment et
  ramène vers la conception.

### Cas 4 - le cas d'utilisation et la séquence (environ 1 min)

Choisir **Type de diagramme UML** = « Diagramme de cas d'utilisation », coller
`exemples/uml_cas_utilisation.txt` puis lancer l'audit. Le code **UC3/UC5** sort,
le diagramme s'affiche et le rapport suit le même parcours. Faire de même avec
`uml_sequence.txt` pour SQ5/SQ6.

Les autres types (états, activité, objets, communication, composants,
déploiement) sont **en perspective** : le code et les tests existent, mais
l'interface ne les propose plus et nous ne les montrons pas.

### Cas 5 - la photo d'un diagramme (environ 1 min)

1. Choisir UML et **Diagramme de cas d'utilisation**, niveau L2.
2. Coller l'énoncé `exemples/photo_distributeur_enonce.txt` dans le champ
   **Énoncé ou modèle actuel**.
3. Ajouter l'image `exemples/photo_distributeur.png` dans la zone photo.
4. Cliquer sur **Lire la photo et vérifier le diagramme**.
5. Montrer le JSON lu, le **verdict** et la ligne **Ce qui est correct**.
   Passer en mode mentor : les erreurs sont traitées une par une.

La clé de démo doit être Gemini (`MODELE_GEMINI=gemini-flash-lite-latest`) ou
OpenAI (`MODELE_OPENAI=gpt-4o-mini`). L'agent ajoute toujours l'hypothèse
« Lecture automatique d'une image » : on ne présente pas la transcription
comme une vérité.

## Trois sujets de secours (modèles volontairement faux)

| Sujet | UML | Merise | Erreur à montrer |
|---|---|---|---|
| Bibliothèque | `exemples/uml_bibliotheque.txt` | `exemples/merise_bibliotheque.txt` | U6 / M7 |
| Boutique de quartier | `exemples/uml_boutique.txt` | `exemples/merise_boutique.txt` | U9 + U4 / M7 |
| Notes d'une classe | `exemples/uml_notes.txt` | `exemples/merise_notes.txt` | U6 / M7 |

Pour le jury : sa question peut être collée telle quelle comme **prompt
détaillé** (le modèle de prompt de l'interface est prérempli).

## Questions fréquentes du jury (réponses courtes)

- **« Votre agent est-il un agent ou un chatbot ? »** - Il enchaîne seul des
  étapes (extraire, vérifier, dessiner, chercher dans le cours, rédiger son
  rapport) et affiche son journal ; il utilise des outils Python (règles) et
  décide. Le chat du mode mentor est l'autre façon de l'utiliser.
- **« Qu'est-ce qui garantit que l'IA ne se trompe pas ? »** - Elle ne décide
  pas : `rules.py` est du Python testé (231 tests). L'IA extrait et reformule.
- **« Et si l'extraction se trompe ? »** - Le JSON est validé, on redemande
  deux fois avec l'erreur, on peut coller/modifier le JSON à la main et le
  modèle extrait est affiché.
- **« Montrez-nous une erreur. »** - `id_client` dans `Commande` → U9 (UML)
  ou M7 (MCD) : c'est une clé étrangère déguisée.
- **« Et un étudiant de L1 ? »** - UML s'apprend en L2 et L3 : en L1,
  l'interface ne propose que Merise - MCD ; choisir L1 force la méthode
  Merise et désactive le sélecteur de type UML.
- **« Combien de règles ? »** - 34 codes pour le MVP : 11 classes, 6 cas
  d'utilisation, 8 séquence et 9 Merise. Le moteur en contient 72 au total ;
  les 38 autres sont en perspective. Chacun a 4 niveaux d'indice.
  Détail : `docs/regles.md` et `docs/autres-diagrammes.md`.
- **« Que se passe-t-il sans internet ? »** - Bascule Groq → Gemini → OpenRouter → Mistral → DeepSeek → OpenAI → Ollama ;
  message clair si rien ne répond ; le plan B textuel du diagramme est toujours là.
