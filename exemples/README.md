# exemples/ — prompts prêts à coller pour la démonstration

Six sujets de secours demandés par le cahier (§17) : trois sujets, chacun en
UML et en Merise, avec un modèle **volontairement faux** à corriger.

| Fichier | Méthode | Sujet | Erreur principale à montrer |
|---|---|---|---|
| `uml_bibliotheque.txt` | UML | bibliothèque | `date_emprunt` dans Livre, association 0..* des deux côtés → U6 |
| `merise_bibliotheque.txt` | Merise | bibliothèque | `id_adherent` dans Livre → M7 |
| `uml_boutique.txt` | UML | boutique de quartier | `id_client` dans Commande → U9 ; multiplicités absentes → U4 |
| `merise_boutique.txt` | Merise | boutique de quartier | `id_client` dans Commande → M7 ; entité avec attribut `date` → avertissement M5 |
| `uml_notes.txt` | UML | notes d'une classe | `note` dans Etudiant sur un 0..*–0..* → U6 |
| `merise_notes.txt` | Merise | notes d'une classe | `id_etudiant` dans Matiere → M7 |

Utilisation : choisis la méthode, copie tout le texte dans le champ du mode
autonome, puis clique sur **Lancer l'audit**.

Ces fichiers sont des prompts en langage naturel. Les modèles JSON des tests
sont dans `tests_data/modeles_tests.json`.
