# Les règles de vérification (cahier §8 + cours)

Toutes les règles sont dans `rules.py`. Elles ne dépendent d'aucun modèle d'IA :
elles lisent le JSON pivot et renvoient des constats.

Un constat a exactement quatre clés :

```json
{"code": "U4", "gravite": "avertissement",
 "elements": ["passe", "Commande"],
 "message_technique": "Multiplicité absente (vaut 1 par défaut) ou invalide sur une extrémité"}
```

- `gravite` vaut `erreur` ou `avertissement` ;
- `elements` cite les noms concernés (classe, attribut, association…) ;
- `message_technique` vient de `hints.json` (avec 4 niveaux d'indice).

`outils.verifier_modele(modele)` lit la clé `methode` et appelle soit
`verifier_uml`, soit `verifier_merise`. Les constats sont triés : les
`erreur` d'abord, puis par code.

> **Mise à jour issue des cours.** Les cours ajoutés dans
> `documents/sources/` ont fait ajouter trois règles (U11, M8, M9) et changer
> la gravité de U4 (multiplicité absente = avertissement, car le cours dit
> qu'elle vaut 1 par défaut). Le détail des sources est dans
> [cours-verifies.md](cours-verifies.md). À reporter dans la section 8 du
> cahier lors de la prochaine mise à jour du document.

## UML - codes U1 à U11

| Code | Règle | Gravité | Ce que le code vérifie réellement |
|---|---|---|---|
| U1 | Nom de classe valide : majuscule initiale, singulier, sans doublon, explicite | erreur | longueur ≥ 2, première lettre majuscule, caractères ASCII `[A-Za-z0-9_]` (sans espace ni accent), pas de pluriel (sauf mots tolérés comme Cours, Prix, Temps…), pas de doublon de nom |
| U2 | Chaque classe non abstraite a au moins un attribut | erreur | `abstraite` vrai → la règle ne s'applique pas ; sinon liste d'attributs non vide |
| U3 | Chaque association relie au moins deux extrémités, vers des classes qui existent | erreur | `len(extremites) >= 2` et chaque `classe` existe dans `classes` (auto-lien permis) |
| U4 | Chaque extrémité porte une multiplicité valide | **absente : avertissement ; invalide : erreur** | `1`, `0..1`, `*`, `0..*`, `1..*`, `n`, `n..m` (n,m entiers : `2..5` accepté). **Absente** : le cours dit « en l'absence de spécification, la cardinalité vaut 1 » → avertissement « est-ce voulu ? ». Autre valeur → erreur |
| U5 | Chaque association a un nom (verbe ou rôle), sans doublon exact | avertissement | nom vide ou nom déjà utilisé (comparaison sans tenir compte de la casse) |
| U6 | Association plusieurs-à-plusieurs sans classe d'association + attribut typique d'association | avertissement (heuristique) | deux extrémités dont la multiplicité contient `*`, `classe_association` absent, et une classe porte un attribut dont le nom contient `date`, `quantite`, `prix`, `montant`, `note`, `heure` ou `statut` |
| U7 | Héritage valide : la classe mère existe, pas de cycle, une classe n'hérite pas d'elle-même | erreur | `parent` inconnu, `parent == soi`, ou cycle dans la chaîne des parents |
| U8 | Composition ou agrégation : tout et partie deux classes différentes ; en composition, multiplicité côté tout = 1 ou 0..1 | erreur | `type` ∈ {composition, agregation} ; la première extrémité est le tout ; si composition, `multiplicite` de la première extrémité ∈ {1, 0..1} |
| U9 | Pas de clé étrangère déguisée : `id_client`, `IDClient`, `NumCli`, `CodeCla`… dans Commande alors que Client existe | erreur | attribut qui commence ou finit par `id`, `num` ou `code` suivi d'un nom de classe (même abrégé : `cli` → `Client`), pour une autre classe ; l'identifiant de sa propre classe n'est pas signalé |
| U10 | Identifiant présent dans chaque classe (optionnelle) | avertissement | **désactivée par défaut** : `EXIGER_IDENTIFIANT = True` en tête de `rules.py` pour l'activer. Identifiant = attribut commençant ou finissant par `id` ; hérité du parent accepté |
| U11 | Association n-aire (plus de deux classes) | avertissement | `len(extremites) > 2`. Le cours dit : « les associations n-aires sont peu fréquentes […] on utilisera plus avantageusement des classes-association ou plusieurs relations binaires » |

### Notes utiles

- **U4** : la liste des écritures vient de la section 7. `n` et `n..m` sont
  acceptés ; `2..5` (n et m entiers) aussi. `0..N`, `plusieurs`, `0-1` ne le sont pas.
- **U4 / cours** : `Diagramme des Classes.pdf` p. 7 dit « en l'absence de
  spécification, la cardinalité vaut 1 ». On pose donc la question
  (avertissement) au lieu de mettre une erreur.
- **U6** est une heuristique : elle prévient, elle ne bloque pas. Dès qu'une
  `classe_association` est renseignée, U6 ne se déclenche pas.
- **U8** : la « première extrémité est le tout » vaut pour composition et
  agrégation (convention de la section 7).
- **U9** ne s'applique pas à l'identifiant de la classe elle-même :
  `id_client` dans `Client` est correct ; `id_client` dans `Commande` ne l'est pas.
  Les noms d'identifiants de vos cours (`IDClient`, `NumCli`, `CodeCla`) sont
  reconnus sans tenir compte des majuscules ; les abréviations (`Cli`) aussi.
  Ce sont des noms d'attributs : dans une autre classe que la classe visée,
  ils indiquent une clé étrangère déguisée.
- **U10** est le seul code désactivé par défaut. Le cahier la dit optionnelle.
- **U11** est un ajout issu du cours `uml-cours-slides.pdf` (p. 58) : il ne
  bloque pas, il demande de vérifier si l'association n-aire est nécessaire.

## Merise - codes M1 à M9

| Code | Règle | Gravité | Ce que le code vérifie réellement |
|---|---|---|---|
| M1 | Chaque entité a un identifiant | erreur | au moins un attribut avec `identifiant: true` |
| M2 | Chaque entité a au moins un attribut en plus de l'identifiant | erreur | au moins un attribut non-identifiant |
| M3 | Chaque association relie au moins deux pattes, vers des entités qui existent | erreur | `len(pattes) >= 2` et chaque `entite` existe (réflexive et ternaire permises) |
| M4 | Chaque patte porte une cardinalité valide (0,1 / 1,1 / 0,N / 1,N) | erreur | valeurs exactes, espaces tolérés, casse N/n tolérée ; `0..1` ou `2,5` refusés |
| M5 | Une propriété qui dépend de plusieurs entités va dans l'association | avertissement (heuristique) | l'attribut partage une racine avec le nom de l'association (`date_emprunt` / `Emprunter`), ou une `quantite` dans une association plusieurs-à-plusieurs. Volontairement prudent : `prixUnitaire` dans Produit n'est pas signalé |
| M6 | Noms explicites et sans doublon : entité et propriété au singulier, association qui se lit comme un verbe | avertissement | entité vide, <2 caractères, ou au pluriel ; propriété au pluriel (cours : « un nom de propriété doit toujours être au singulier ») ; association vide ou qui ne finit pas par er/ir/re/oir (quelques verbes irréguliers reconnus) ; doublons d'entité ou d'association |
| M7 | Pas de clé étrangère dans un MCD : `id_client`, `IDClient`, `NumCli`, `CodeCla`… dans Commande alors que Client existe | erreur | même détection que U9, sur les attributs des entités |
| M8 | Une propriété ne peut pas apparaître deux fois dans le MCD | avertissement | le même nom (normalisé) apparaît dans deux entités/associations ; le cours dit « toutes les propriétés d'un MCD doivent être différentes les unes des autres » |
| M9 | Propriété composée ou calculée | avertissement (heuristique) | nom qui contient `adresse`, `nomcomplet`, `montanttotal`, `total`, `nombrede`, `anciennete`, ou vaut `age` ; le cours veut des données élémentaires : ni composées (adresse), ni calculées (montant total) |

### Notes utiles

- **M4** accepte juste les quatre cardinalités du cours. Les espaces et la
  casse (`0,n`) sont tolérés.
- **M5** et **M6** sont des avertissements heuristiques : ils ne bloquent pas.
- **M7** ne signale pas l'identifiant de l'entité elle-même.
- **M8 / M9** sont issus du cours : `SUPPORT-SI-DD-ET-MCD.docx` (propriété unique
  dans tout le MCD ; propriété au singulier ; données élémentaires).
  Le cours montre l'exemple de « Date » présent dans Commande et Facture :
  il faut renommer en `Date_commande` et `Date_facture`.
- Les cours emploient indifféremment **propriété** et **attribut**
  (`MODELE-ENTITE-ASSOCIATION-2.docx`), c'est accepté.

## Comparaison à l'énoncé - code S1

Le LLM extrait les règles de gestion de l'énoncé avec leur phrase littérale.
Une règle dont la phrase ne figure pas mot pour mot dans l'énoncé est refusée.
Python compare ensuite le maximum annoncé (`N` ou `1`) à la cardinalité du MCD
ou à la multiplicité UML. En cas de désaccord, **S1** est une erreur : la
phrase et la cardinalité sont affichées côte à côte, en question, et l'erreur
est placée avant le bloc JSON du rapport.

Pour « un client passe plusieurs commandes » et un MCD qui écrit `Client (1,1)` :
« Ton énoncé dit « un client passe plusieurs commandes », mais ton MCD écrit
Client (1,1). Lequel des deux est juste ? ». S1 a ses quatre niveaux dans
`hints.json`.

## Autres diagrammes UML - 52 règles

En plus du diagramme de classes, le même moteur vérifie :

- **cas d'utilisation** : UC1–UC6 ;
- **séquence** : SQ1–SQ8 ;
- **états-transitions** : ET1–ET6 ;
- **activité** : AC1–AC7 ;
- **objets** : OBJ1–OBJ5 ;
- **communication** : COM1–COM7 ;
- **composants** : CMP1–CMP6 ;
- **déploiement** : DEP1–DEP7.

Le détail des schémas JSON, des règles et du rendu Mermaid est dans
[autres-diagrammes.md](autres-diagrammes.md). Chaque code a aussi quatre
niveaux d'indice dans `hints.json`.

## Les quatre niveaux d'indice (`hints.json`)

Pour chaque code (73 codes : 21 pour les classes/Merise/S1 + 52 pour les huit
autres diagrammes UML) `hints.json` contient :

```json
{
  "U4": {
    "message_technique": "Multiplicité absente (vaut 1 par défaut) ou invalide sur une extrémité",
    "niveau_1": "une question ouverte…",
    "niveau_2": "un indice précis sur l'endroit du problème…",
    "niveau_3": "un exemple sur un cas voisin, avec une analogie du quotidien…",
    "niveau_4": "l'explication complète…"
  }
}
```

Règles pédagogiques (cahier §5) :

1. niveau 1 : question ouverte ;
2. niveau 2 : indice précis ;
3. niveau 3 : exemple sur un cas voisin ;
4. niveau 4 : explication complète - **après trois corrections ratées ou sur
   demande explicite**.

Le rapport du mode autonome ne montre que les niveaux 1 et 2. Il n'affiche le
niveau 4 que si l'étudiant l'a demandé explicitement dans son prompt.

## Comment les tests couvrent les règles

`tests_data/modeles_tests.json` contient, par méthode, un modèle correct et
des modèles faux avec leur champ `attendu`. `tests_rules.py` vérifie :

- le modèle correct de chaque méthode ne déclenche aucun constat ;
- les cas imposés par le cahier :
  - UML : sans multiplicité → U4 (avertissement) ; `id_client` dans Commande →
    U9 ; `date_emprunt` dans Livre → U6 ;
  - Merise : entité sans identifiant → M1 ; patte sans cardinalité → M4 ;
    `id_client` dans Commande → M7 (+ M8 : la propriété est aussi dupliquée) ;
- les autres codes U1–U11 et M1–M9 ;
- les codes UC1–UC6, SQ1–SQ8, ET1–ET6 et AC1–AC7 (dans `tests_autres_diagrammes.py`) ;
- les codes OBJ1–OBJ5, COM1–COM7, CMP1–CMP6 et DEP1–DEP7 (dans `tests_diagrammes_avances.py`) ;
- U10 en activant `EXIGER_IDENTIFIANT` ;
- U4 : absente = avertissement, invalide = erreur ;
- U9 : id_client, clientId, IDClient, NumCli, CodeCla ;
- les multiplicités et cardinalités acceptées/refusées ;
- le format exact des constats et le tri ;
- le format de `hints.json` et `donner_indice`.

Voir [tests.md](tests.md).
