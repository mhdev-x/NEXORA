# exemples/ - prompts prêts à coller pour la démonstration

Six sujets de secours demandés par le cahier (§17) : trois sujets, chacun en
UML (diagramme de classes) et en Merise, avec un modèle **volontairement faux**
à corriger. S'y ajoutent huit exemples pour les autres diagrammes UML.

Pour la **vérification par photo**, utiliser `photo_distributeur_enonce.txt` comme
énoncé et `photo_distributeur.png` comme image du diagramme de cas d'utilisation.

| Fichier | Méthode | Sujet | Erreur principale à montrer |
|---|---|---|---|
| `uml_bibliotheque.txt` | UML | bibliothèque | `date_emprunt` dans Livre, association 0..* des deux côtés → U6 |
| `merise_bibliotheque.txt` | Merise | bibliothèque | `id_adherent` dans Livre → M7 |
| `uml_boutique.txt` | UML | boutique de quartier | `id_client` dans Commande → U9 ; multiplicités absentes → U4 |
| `merise_boutique.txt` | Merise | boutique de quartier | `id_client` dans Commande → M7 ; entité avec attribut `date` → avertissement M5 |
| `uml_notes.txt` | UML | notes d'une classe | `note` dans Etudiant sur un 0..*–0..* → U6 |
| `merise_notes.txt` | Merise | notes d'une classe | `id_etudiant` dans Matiere → M7 |
| `uml_cas_utilisation.txt` | UML - cas d'utilisation | bibliothèque | cas « Retrait d'un livre » sans verbe ni lien → UC3, UC5 |
| `uml_sequence.txt` | UML - séquence | emprunt d'un livre | numéros 1…6 puis 8 → SQ5 ; fragment `alt` sans condition → SQ6 |
| `uml_etats.txt` | UML - états-transitions | cycle d'un emprunt | état « Reserve » inatteignable → ET5 ; transition sans déclencheur → ET6 |
| `uml_activite.txt` | UML - activité | emprunt d'un livre | branche de décision sans condition → AC6 |
| `uml_objets.txt` | UML - objets | bibliothèque | lien vers l'objet inconnu `ouvrage1` → OBJ3 |
| `uml_communication.txt` | UML - communication | retrait d'argent | message entre `Client` et `compte` sans connecteur → COM4 |
| `uml_composants.txt` | UML - composants | bibliothèque | dépendance IHM → ServiceEmprunt via `ICompte` qui n'est pas fournie par la cible → CMP5 |
| `uml_deploiement.txt` | UML - déploiement | bibliothèque | communication sans protocole → DEP5 |

Utilisation : choisis la méthode et, pour UML, le **Type de diagramme UML**,
copie tout le texte dans le champ du mode autonome, puis clique sur
**Lancer l'audit**.

Ces fichiers sont des prompts en langage naturel. Les modèles JSON des tests
sont dans `tests_data/modeles_tests.json`.
