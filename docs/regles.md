# Les règles de vérification (cahier §8)

Toutes les règles sont dans `rules.py`. Elles ne dépendent d'aucun modèle d'IA :
elles lisent le JSON pivot et renvoient des constats.

Un constat a exactement quatre clés :

```json
{"code": "U4", "gravite": "erreur",
 "elements": ["passe", "Commande"],
 "message_technique": "Multiplicité absente ou invalide sur une extrémité"}
```

- `gravite` vaut `erreur` ou `avertissement` ;
- `elements` cite les noms concernés (classe, attribut, association…) ;
- `message_technique` vient de `hints.json` (avec 4 niveaux d'indice).

`outils.verifier_modele(modele)` lit la clé `methode` et appelle soit
`verifier_uml`, soit `verifier_merise`. Les constats sont triés : les
`erreur` d'abord, puis par code.

## UML — codes U1 à U10

| Code | Règle (cahier) | Gravité | Ce que le code vérifie réellement |
|---|---|---|---|
| U1 | Nom de classe valide : majuscule initiale, singulier, sans doublon, explicite | erreur | longueur ≥ 2, première lettre majuscule, caractères ASCII `[A-Za-z0-9_]` (sans espace ni accent), pas de pluriel (sauf mots tolérés comme Cours, Prix, Temps…), pas de doublon de nom |
| U2 | Chaque classe non abstraite a au moins un attribut | erreur | `abstraite` vrai → la règle ne s'applique pas ; sinon liste d'attributs non vide |
| U3 | Chaque association relie au moins deux extrémités, vers des classes qui existent | erreur | `len(extremites) >= 2` et chaque `classe` existe dans `classes` (auto-lien permis) |
| U4 | Chaque extrémité porte une multiplicité valide (liste §7) | erreur | `1`, `0..1`, `*`, `0..*`, `1..*`, `n`, `n..m` (n,m entiers : `2..5` accepté) ; vide ou autre → U4 |
| U5 | Chaque association a un nom (verbe ou rôle), sans doublon exact | avertissement | nom vide ou nom déjà utilisé (comparaison sans tenir compte de la casse) |
| U6 | Association plusieurs-à-plusieurs sans classe d'association + attribut typique d'association | avertissement (heuristique) | deux extrémités dont la multiplicité contient `*`, `classe_association` absent, et une classe porte un attribut dont le nom contient `date`, `quantite`, `prix`, `montant`, `note`, `heure` ou `statut` |
| U7 | Héritage valide : la classe mère existe, pas de cycle, une classe n'hérite pas d'elle-même | erreur | `parent` inconnu, `parent == soi`, ou cycle dans la chaîne des parents |
| U8 | Composition ou agrégation : tout et partie deux classes différentes ; en composition, multiplicité côté tout = 1 ou 0..1 | erreur | `type` ∈ {composition, agregation} ; la première extrémité est le tout ; si composition, `multiplicite` de la première extrémité ∈ {1, 0..1} |
| U9 | Pas de clé étrangère déguisée : `id_client` ou `clientId` dans Commande alors que Client existe | erreur | attribut dont la forme normalisée vaut `id`+nom de classe ou nom de classe+`id`, pour une autre classe ; l'identifiant de sa propre classe n'est pas signalé |
| U10 | Identifiant présent dans chaque classe (optionnelle) | avertissement | **désactivée par défaut** : `EXIGER_IDENTIFIANT = True` en tête de `rules.py` pour l'activer. Identifiant = attribut commençant ou finissant par `id` ; hérité du parent accepté |

### Notes utiles

- **U4** : la liste des écritures vient de la section 7. `n` et `n..m` sont
  acceptés ; `2..5` (n et m entiers) aussi. `0..N`, `plusieurs`, `0-1` ne le sont pas.
- **U6** est une heuristique : elle prévient, elle ne bloque pas. Dès qu'une
  `classe_association` est renseignée, U6 ne se déclenche pas.
- **U8** : la « première extrémité est le tout » vaut pour composition et
  agrégation (convention de la section 7).
- **U9** ne s'applique pas à l'identifiant de la classe elle-même :
  `id_client` dans `Client` est correct ; `id_client` dans `Commande` ne l'est pas.
- **U10** est le seul code désactivé par défaut. Le cahier la dit optionnelle.

## Merise — codes M1 à M7

| Code | Règle (cahier) | Gravité | Ce que le code vérifie réellement |
|---|---|---|---|
| M1 | Chaque entité a un identifiant | erreur | au moins un attribut avec `identifiant: true` |
| M2 | Chaque entité a au moins un attribut en plus de l'identifiant | erreur | au moins un attribut non-identifiant |
| M3 | Chaque association relie au moins deux pattes, vers des entités qui existent | erreur | `len(pattes) >= 2` et chaque `entite` existe (réflexive et ternaire permises) |
| M4 | Chaque patte porte une cardinalité valide (0,1 / 1,1 / 0,N / 1,N) | erreur | valeurs exactes, espaces tolérés, casse N/n tolérée ; `0..1` ou `2,5` refusés |
| M5 | Une propriété qui dépend de plusieurs entités va dans l'association | avertissement (heuristique) | entité participant à une association avec (au moins 2 pattes) et portant un attribut dont le nom contient `date`, `quantite`, `prix`, `montant`, `note`, `heure`, `statut` |
| M6 | Noms explicites et sans doublon : entité au singulier, association qui se lit comme un verbe | avertissement | entité vide, <2 caractères, ou au pluriel ; association vide ou qui ne finit pas par er/ir/re/oir (quelques verbes irréguliers sont reconnus) ; doublons d'entité ou d'association |
| M7 | Pas de clé étrangère dans un MCD : `id_client` dans Commande alors que Client existe | erreur | même détection que U9, sur les attributs des entités |

### Notes utiles

- **M4** accepte juste les quatre cardinalités du cours. Les espaces et la
  casse (`0,n`) sont tolérés.
- **M5** et **M6** sont des avertissements heuristiques : ils ne bloquent pas.
- **M7** ne signale pas l'identifiant de l'entité elle-même.

## Les quatre niveaux d'indice (`hints.json`)

Pour chaque code (17 codes) `hints.json` contient :

```json
{
  "U4": {
    "message_technique": "Multiplicité absente ou invalide sur une extrémité",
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
4. niveau 4 : explication complète — **seulement après deux essais ou sur
   demande explicite**.

Le rapport du mode autonome ne montre que les niveaux 1 et 2. Il n'affiche le
niveau 4 que si l'étudiant l'a demandé explicitement dans son prompt.

## Comment les tests couvrent les règles

`tests_data/modeles_tests.json` contient, par méthode, un modèle correct et
des modèles faux avec leur champ `attendu`. `tests_rules.py` vérifie :

- le modèle correct de chaque méthode ne déclenche aucun constat ;
- les trois cas imposés par le cahier :
  - UML : sans multiplicité → U4 ; `id_client` dans Commande → U9 ;
    `date_emprunt` dans Livre → U6 ;
  - Merise : entité sans identifiant → M1 ; patte sans cardinalité → M4 ;
    `id_client` dans Commande → M7 ;
- les autres codes U1–U9 et M1–M7 ;
- U10 en activant `EXIGER_IDENTIFIANT` ;
- les multiplicités et cardinalités acceptées/refusées ;
- le format exact des constats et le tri ;
- le format de `hints.json` et `donner_indice`.

Voir [tests.md](tests.md).
