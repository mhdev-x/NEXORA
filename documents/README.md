# documents/ — extraits de cours pour la recherche documentaire

Ces fichiers `.md` sont lus par l'outil `chercher_dans_documents(mots)` de
`outils.py`. Chaque paragraphe (séparé par une ligne vide) est un passage
candidat ; l'outil renvoie les trois passages qui contiennent le plus de mots
de la requête.

- `uml.md` : classe, attribut, association, multiplicité, héritage, composition, classe d'association.
- `uml_cas_utilisation.md` : acteur, cas d'utilisation, inclusion, extension, généralisation.
- `uml_sequence.md` : participant, ligne de vie, message synchrone/asynchrone/retour, fragment.
- `uml_etats.md` : état, transition, événement, garde, état initial/final.
- `uml_activite.md` : action, décision, début/fin, barre, condition.
- `merise.md` : entité, identifiant, patte, cardinalité, réflexive, ternaire, MLD.
- `bases_de_donnees.md` : table, clé primaire, clé étrangère, intégrité référentielle, passage relationnel.
- `sql.md` : CREATE TABLE, SELECT, INSERT, UPDATE, DELETE, contraintes.

Ces textes sont des fiches de révision alignées sur les cours déposés dans
`sources/` (docx/pdf, ignorés par Git). L'outil `chercher_dans_documents` lit
uniquement les `.md` / `.txt` de `documents/`, pas les originaux.
