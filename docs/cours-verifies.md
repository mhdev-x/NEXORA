# Vérification des règles avec les cours

Les cours ont été déposés dans `documents/sources/` (dossier ignoré par Git).
Ils ont été lus, comparés à `rules.py` / `hints.json`, puis les écarts
suivants ont été appliqués.

## Sources lues

| Fichier | Contenu utilisé |
|---|---|
| `Diagramme des Classes.pdf` (12 pages) | multiplicités, absence de spécification = 1, navigabilité, associations |
| `uml-cours-slides.pdf` (365 pages) | associations n-aires (p. 58), navigabilité, classe-association |
| `SUPPORT-SI-DD-ET-MCD.docx` | entité, identifiant, propriété unique, singulier, données élémentaires |
| `MODELE-ENTITE-ASSOCIATION-2.docx` | vocabulaire attribut/propriété, identifiants `IDClient`, `NumCli`, `CodeCla`, MCD → MLD |
| `BDR.docx` | relation/table, clé primaire, clé étrangère, modèle relationnel |
| `INTRODUCTION-AU-SQL.docx` | CREATE TABLE, SELECT, INSERT, UPDATE |
| `Diagramme des Cas d’Utilisation.pdf`, `Diagramme de Séquence.pdf` | vocabulaire UML général |

## Ce qui était déjà cohérent

- Les cardinalités Merise du cours sont bien les mêmes : `0,1`, `1,1`, `0,N`, `1,N`.
- Les multiplicités UML `1`, `0..1`, `*`, `0..*`, `1..*`, `n..m` sont celles du cours.
- Le cours dit que la navigabilité d'une association est **bidirectionnelle par
  défaut** : notre Mermaid utilise `--` (pas `-->`) pour une association simple.
- Le vocabulaire Merise est bien **entité, association, propriété/attribut,
  cardinalité** ; l'identifiant est souligné en tête de l'entité.
- Le cours utilise indifféremment **attribut** et **propriété** : on accepte les deux.
- Le cours dit qu'une association peut être réflexive ou ternaire ; M3 accepte
  déjà ces cas (elle exige au moins deux pattes et des entités existantes).

## Changements appliqués

### 1. U4 - multiplicité absente (cours : elle vaut 1)

`Diagramme des Classes.pdf` (p. 7/12) : « *En l'absence de spécification, la
cardinalité vaut 1.* »

- **Avant** : une multiplicité vide était une erreur U4.
- **Après** : une multiplicité **absente** donne un **avertissement** (question :
  « le cours dit 1, est-ce voulu ? ») ; une multiplicité **invalide** (ex.
  `plusieurs`) reste une **erreur**.
- Testé : `test_u4_multiplicite_absente_est_un_avertissement`,
  `test_u4_multiplicite_invalide_reste_une_erreur`.

### 2. M8 - propriété unique dans tout le MCD

`SUPPORT-SI-DD-ET-MCD.docx` : « *une propriété ne peut pas apparaître plusieurs
fois dans un MCD. Autrement dit, toutes les propriétés d'un MCD doivent être
différentes les unes des autres.* » L'exemple du cours est `Date` dans COMMANDE
et FACTURE, à renommer `Date_commande` et `Date_facture`.

- **Ajout** : règle **M8** (avertissement) quand le même nom de propriété
  apparaît deux fois dans le MCD (entités et associations).
- Conséquence sur les tests : le modèle faux « id_client dans Commande » produit
  maintenant **M7 + M8** (la propriété `id_client` existe aussi dans Client).
- Testé : `merise_propriete_en_double`.

### 3. M6 - propriétés au singulier, et M9 - propriétés élémentaires

`SUPPORT-SI-DD-ET-MCD.docx` : « *un nom de propriété doit toujours être au
singulier* » et « *données élémentaires, c'est-à-dire non composées (comme
adresse) et non calculées (comme Montant total de la commande)* ».

- **M6 étendue** : en plus des entités et associations, elle signale maintenant
  une **propriété au pluriel** (`telephones`).
- **Nouvelle règle M9** (avertissement heuristique) : `adresse`, `nom_complet`,
  `montant_total`, `total`, `nombre_de`, `anciennete`, `age` → demander de
  découper ou de recalculer la donnée.
- Testé : `merise_propriete_au_pluriel`, `merise_propriete_non_elementaire`.

### 4. U9 / M7 - identifiants du cours : `IDClient`, `NumCli`, `CodeCla`

Les cours utilisent des identifiants sans `_` et abrégés :
`IDClient`, `NumCli`, `CodeCla` (`MODELE-ENTITE-ASSOCIATION-2.docx`, exemples
du MCD et `BDR.docx`, relations).

- **Avant** : on ne détectait que `id` + nom complet (`id_client`).
- **Après** : détection de `id`, `num`, `code`, en préfixe ou en suffixe, sans
  tenir compte des majuscules, avec tolérance d'abréviation (`cli` → `Client`).
  L'identifiant de sa propre classe n'est pas signalé.
- Testé : `test_u9_detecte_les_formes_de_cle_etrangere` avec `id_client`,
  `clientId`, `IDClient`, `NumCli`, `CodeCla`.

### 5. U11 - association n-aire

`uml-cours-slides.pdf` p. 58 : « *Les associations n-aires sont peu fréquentes
et concernent surtout les cas où les multiplicités sont toutes « * ». Dans la
plupart des cas, on utilisera plus avantageusement des classes-association ou
plusieurs relations binaires.* »

- **Ajout** : règle **U11** (avertissement) pour une association de plus de
  deux classes. Elle ne bloque pas : elle invite à vérifier / décomposer.
- Testé : `uml_association_naire`.

### 6. M5 - heuristic revue pour éviter un faux positif

Le cours exige de placer dans l'association une propriété qui dépend de
plusieurs entités (« date d'emprunt », « quantité »).

- La première heuristique signalait aussi `prixUnitaire` dans Produit.
- Après revue : M5 ne signale plus que si l'attribut partage une racine avec
  le nom de l'association (`date_emprunt` / `Emprunter`) ou pour une
  `quantite` dans une association plusieurs-à-plusieurs. `prixUnitaire` n'est
  plus signalé.
- Testé : `test_m5_ne_signale_pas_un_prix_unitaire_ou_une_date_de_l_entite`.

### 7. Vocabulaire et MLD

- Le cours utilise « relation » et « table » pour la même chose
  (`BDR.docx` : « les tables […] encore appelées relations »), et « propriété »
  / « attribut » pour le MCD. Les deux sont acceptés.
- `BDR.docx` : la clé primaire est soulignée, la clé étrangère reprend une clé
  primaire d'une autre relation. C'est le vocabulaire du Module B.
- Le cours de Merise dit « la clé du père migre vers le fils » et « les
  associations plusieurs-à-plusieurs deviennent des relations avec comme
  identifiant la concaténation des identifiants » : `proposer_tables` suit ces
  règles. La clé de l'entité côté N migre vers la table de l'entité côté 1
  (cardinalité 0,1 ou 1,1), pas l'inverse. Pour « un client passe plusieurs
  commandes » : Client (0,N) et Commande (1,1) ; id_client va dans Commande.
- Le cours emploie le symbole `#` devant une clé étrangère dans certains
  exemples relationnels (`#NumCli`). Ce n'est pas imposé par le cahier : le JSON
  et le SQL du projet n'utilisent pas ce symbole.

## Reste à valider avec le professeur / l'équipe

- Reporter ces changements (U11, M8, M9 + la nouvelle gravité U4) dans la
  section 8 du cahier v4.0 : le cahier s'arrêtait à U10 et M7.
- U8 (composition côté tout = 1 ou 0..1) est une règle du cahier ; le cours dit
  seulement qu'une partie n'appartient qu'à un seul composite. On a gardé U8.
- Les heuristiques U6, M5, M6, M9 ne sont pas des vérités mathématiques : ce
  sont des avertissements à confirmer en classe.
