# Préparer la démo (5 minutes) — cahier §17

## Checklist avant de passer

- [ ] `python -m pytest -q` → 219 tests passent.
- [ ] `python app.py` démarre et la page s'ouvre.
- [ ] Clé Groq dans `.env` (ou Ollama prêt, testé sur ce portable).
- [ ] Les quatorze prompts de `exemples/` et le type UML associé sont prêts.
- [ ] Le lien `*.gradio.live` du notebook Colab est testé (plan B).
- [ ] Les captures de l'écran sont dans `docs/captures/`.
- [ ] Pas de clé, de token ou de `.env` dans le dépôt GitHub.
- [ ] Un second ordinateur a déjà lancé l'app ; partage de connexion prêt.
- [ ] Chacun sait expliquer son fichier en 30 secondes.

## Plan des 5 minutes

| Durée | Qui | Ce qui est dit / fait |
|---|---|---|
| 30 s | L2 | Le problème : en soutenance, on est recalé sur la conception — diagrammes UML, MCD Merise et bases de données — avant même le code |
| 30 s | L1 | La solution : un mentor UML et Merise ; deux modes — autonome pour aller vite, mentor pour comprendre |
| 3 min | L3 puis L2 | La démo en direct (ci-dessous) |
| 30 s | L2 | Ce qui vient ensuite : Module B (MLD/SQL), vrais cours, voix, wolof |
| 30 s | chacun | Qui a fait quoi |

## La démo en direct (3 minutes)

### Cas 1 — le mode autonome (environ 1 min 15)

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
qui ont trouvé U6, pas l'IA. » — « Le rapport ne donne jamais la solution
complète au premier essai. »

### Cas 2 — le mode mentor (environ 1 min)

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

### Cas 3 — la panne ou la question hors sujet (environ 30 s)

- Couper la connexion (ou retirer la clé) : montrer le message clair et la
  bascule vers le fournisseur suivant / Ollama.
- Revenir à une question sans rapport : le prompt système répond poliment et
  ramène vers la conception.

### Cas 4 — les autres diagrammes UML (optionnel, 30 s)

Choisir **Type de diagramme UML** = « Cas d'utilisation », coller
`exemples/uml_cas_utilisation.txt` puis lancer l'audit. Montrer que le code
**UC3/UC5** sort, que le diagramme s'affiche et que le rapport est le même
parcours. Les exemples `uml_sequence.txt`, `uml_etats.txt` et
`uml_activite.txt` montrent respectivement SQ5/SQ6, ET5/ET6 et AC6. Pour
montrer les quatre derniers types : `uml_objets.txt` (OBJ3),
`uml_communication.txt` (COM4), `uml_composants.txt` (CMP5) et
`uml_deploiement.txt` (DEP5).

Le type se change tout en haut ; le prompt détaillé s'adapte tout seul.
Le Module B (tables & SQL) reste réservé au diagramme de classes et au MCD.

## Trois sujets de secours (modèles volontairement faux)

| Sujet | UML | Merise | Erreur à montrer |
|---|---|---|---|
| Bibliothèque | `exemples/uml_bibliotheque.txt` | `exemples/merise_bibliotheque.txt` | U6 / M7 |
| Boutique de quartier | `exemples/uml_boutique.txt` | `exemples/merise_boutique.txt` | U9 + U4 / M7 |
| Notes d'une classe | `exemples/uml_notes.txt` | `exemples/merise_notes.txt` | U6 / M7 |

Pour le jury : sa question peut être collée telle quelle comme **prompt
détaillé** (le modèle de prompt de l'interface est prérempli).

## Questions fréquentes du jury (réponses courtes)

- **« Votre agent est-il un agent ou un chatbot ? »** — Il enchaîne seul des
  étapes (extraire, vérifier, dessiner, chercher dans le cours, rédiger son
  rapport) et affiche son journal ; il utilise des outils Python (règles) et
  décide. Le chat du mode mentor est l'autre façon de l'utiliser.
- **« Qu'est-ce qui garantit que l'IA ne se trompe pas ? »** — Elle ne décide
  pas : `rules.py` est du Python testé (219 tests). L'IA extrait et reformule.
- **« Et si l'extraction se trompe ? »** — Le JSON est validé, on redemande
  deux fois avec l'erreur, on peut coller/modifier le JSON à la main et le
  modèle extrait est affiché.
- **« Montrez-nous une erreur. »** — `id_client` dans `Commande` → U9 (UML)
  ou M7 (MCD) : c'est une clé étrangère déguisée.
- **« Et un étudiant de L1 ? »** — UML s'apprend en L2 et L3 : en L1,
  l'interface ne propose que Merise — MCD ; choisir L1 force la méthode
  Merise et désactive le sélecteur de type UML.
- **« Combien de règles ? »** — 72 codes : 11 pour le diagramme de classes
  (dont U10 optionnelle), 6 cas d'utilisation, 8 séquence, 6 états-transitions,
  7 activité et 9 Merise ; chacun a 4 niveaux d'indice et ses tests.
  Détail : `docs/regles.md` et `docs/autres-diagrammes.md`.
- **« Que se passe-t-il sans internet ? »** — Bascule Groq → Gemini → OpenRouter → Mistral → DeepSeek → OpenAI → Ollama ;
  message clair si rien ne répond ; le plan B textuel du diagramme est toujours là.
