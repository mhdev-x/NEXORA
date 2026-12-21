# Les autres diagrammes UML

En plus du diagramme de classes (U1–U11), NEXORA vérifie quatre autres
diagrammes UML du cours. Le choix se fait dans l'interface : **Méthode = UML**
puis **Type de diagramme UML** :

| Type (valeur JSON) | Diagramme | Règles |
|---|---|---|
| `classes` (défaut) | diagramme de classes | U1–U11 |
| `cas_utilisation` | cas d'utilisation | UC1–UC6 |
| `sequence` | séquence | SQ1–SQ8 |
| `etats` | états-transitions | ET1–ET6 |
| `activite` | activité | AC1–AC7 |

Le type est noté dans le JSON par `"type_diagramme"`. S'il est absent,
NEXORA considère que c'est le diagramme de classes : les anciens modèles
continuent donc de fonctionner. `outils.extraire_modele` accepte un
paramètre optionnel `type_diagramme` (défaut `"classes"`), et une session
garde le type choisi dans `session["type_diagramme"]`.

Le mode mentor, le mode autonome, le JSON modifiable, le diagramme Mermaid,
les indices à 4 niveaux et le bilan fonctionnent avec ces quatre types.
Le **Module B (tables & SQL)** reste réservé au diagramme de classes et au
MCD Merise : il ne s'applique pas aux diagrammes comportementaux.

## Cas d'utilisation

```json
{
  "methode": "uml", "type_diagramme": "cas_utilisation",
  "systeme": "Distributeur automatique de billets",
  "acteurs": [{"nom": "Client"}],
  "cas_utilisation": [{"nom": "Retirer de l'argent"}, {"nom": "Verifier la carte"}],
  "associations": [{"acteur": "Client", "cas": "Retirer de l'argent"}],
  "relations": [
    {"type": "inclusion", "source": "Retirer de l'argent", "cible": "Verifier la carte"}
  ]
}
```

- Le **système** est délimité par son nom ; un acteur est externe au système.
- Un **cas d'utilisation** s'écrit comme une phrase commençant par un verbe à
  l'infinitif (cours : « Retirer de l'argent »).
- Une **association** relie un acteur et un cas : `{"acteur", "cas"}`.
- Les **relations** acceptent trois types :
  - `inclusion` : de la source (cas de base) vers la cible (cas inclus) ;
  - `extension` : de la source (cas qui étend) vers la cible (cas étendu) ;
  - `generalisation` : entre deux acteurs ou entre deux cas.
- Le rendu Mermaid est un `flowchart LR` : acteurs en forme de stade, cas
  d'utilisation dans un sous-graphe « système », associations en trait,
  relations en pointillés étiquetés « include » / « extend ».

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| UC1 | acteur sans nom ou en double | erreur |
| UC2 | cas d'utilisation sans nom ou en double | erreur |
| UC3 | nom de cas qui ne commence pas par un verbe à l'infinitif | avertissement |
| UC4 | association ou relation qui cite un élément inconnu, relie mal ses deux bouts (ou source = cible) | erreur |
| UC5 | acteur ou cas d'utilisation isolé (aucun lien) | avertissement |
| UC6 | cycle dans une généralisation d'acteurs ou de cas | erreur |

## Diagramme de séquence

```json
{
  "methode": "uml", "type_diagramme": "sequence", "nom": "Retirer de l'argent",
  "participants": [
    {"nom": "Client", "type": "acteur"},
    {"nom": "DAB", "type": "objet"}
  ],
  "messages": [
    {"numero": 1, "de": "Client", "vers": "DAB", "nom": "insererCarte()", "type": "synchrone"},
    {"numero": 2, "de": "DAB", "vers": "Client", "nom": "ok", "type": "retour"}
  ],
  "fragments": [
    {"type": "alt", "condition": "carte valide", "debut": 1, "fin": 2}
  ]
}
```

- Les **participants** sont un acteur ou un objet ; leur nom doit être unique.
- Un **message** a un numéro (l'ordre du temps est de haut en bas), un
  expéditeur `de`, un destinataire `vers`, un nom et un type :
  `synchrone`, `asynchrone` ou `retour`.
- Un **retour** doit répondre à un appel `synchrone` antérieur dans l'autre
  sens.
- Les **fragments** acceptent `alt`, `opt` ou `loop`. `condition` est
  obligatoire pour `alt` et `opt`. `debut` et `fin` sont les numéros des
  messages encadrés (`debut <= fin`).
- Le rendu Mermaid est un `sequenceDiagram` (flèches `->>`, `-)` et `-->>`).

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| SQ1 | participant sans nom ou en double | erreur |
| SQ2 | message qui cite un participant inconnu | erreur |
| SQ3 | message sans nom | avertissement |
| SQ4 | type de message inconnu | erreur |
| SQ5 | numérotation des messages qui n'est pas 1, 2, 3… | avertissement |
| SQ6 | fragment invalide (type, condition ou bornes) | erreur |
| SQ7 | message de retour sans appel synchrone antérieur | avertissement |
| SQ8 | moins de deux participants ou aucun message | avertissement |

## Diagramme d'états-transitions

```json
{
  "methode": "uml", "type_diagramme": "etats",
  "nom": "Cycle de vie d'une commande", "classe": "Commande",
  "etats": [{"nom": "Creee"}, {"nom": "En preparation"}, {"nom": "Livree"}],
  "initial": "Creee",
  "finaux": ["Livree"],
  "transitions": [
    {"de": "Creee", "vers": "En preparation", "evenement": "preparer",
     "garde": "", "action": ""}
  ]
}
```

- Un diagramme d'états ne concerne **qu'une seule classe** (`classe`).
- Un **état** a un nom unique.
- `initial` est le nom de l'état initial ; `finaux` est la liste des noms
  d'états finaux.
- Une **transition** relie deux états existants ; `evenement`, `garde` et
  `action` sont facultatifs.
- Le rendu Mermaid est un `stateDiagram-v2`, avec `[*] --> E…` pour l'état
  initial et `E… --> [*]` pour les états finaux.

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| ET1 | état sans nom ou en double | erreur |
| ET2 | transition vers un état inconnu | erreur |
| ET3 | état initial manquant (avertissement) ou inconnu (erreur) | selon le cas |
| ET4 | état final manquant (avertissement) ou inconnu (erreur) | selon le cas |
| ET5 | état inatteignable depuis l'état initial | avertissement |
| ET6 | transition sans événement, sans garde et sans action | avertissement |

## Diagramme d'activité

```json
{
  "methode": "uml", "type_diagramme": "activite", "nom": "Traiter une commande",
  "noeuds": [
    {"nom": "Debut", "type": "debut"},
    {"nom": "Recevoir la commande", "type": "action"},
    {"nom": "Commande valide ?", "type": "decision"},
    {"nom": "Fin", "type": "fin"}
  ],
  "transitions": [
    {"de": "Debut", "vers": "Recevoir la commande", "condition": ""},
    {"de": "Recevoir la commande", "vers": "Commande valide ?", "condition": ""},
    {"de": "Commande valide ?", "vers": "Fin", "condition": "oui"}
  ]
}
```

- Types de nœud acceptés : `debut`, `fin`, `action`, `decision`, `barre`.
- Chaque transition relie deux nœuds existants ; `condition` est une garde
  affichée sur la flèche.
- Une `decision` à plusieurs branches doit porter une condition sur chaque
  branche.
- Le rendu Mermaid est un `flowchart TD` : début/fin en cercles, décision en
  losange, action en rectangle.

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| AC1 | nœud sans nom ou en double | erreur |
| AC2 | type de nœud inconnu | erreur |
| AC3 | transition vers un nœud inconnu | erreur |
| AC4 | nœud de début ou de fin manquant | avertissement |
| AC5 | nœud inatteignable depuis le début | avertissement |
| AC6 | décision sans condition sur une branche | avertissement |
| AC7 | transition qui part d'un nœud final | erreur |

## Ce qui reste hors de cette extension

Les diagrammes d'**objets**, de **communication**, de **composants** et de
**déploiement** ne sont pas encore vérifiés. Ils figurent dans les slides du
cours mais n'avaient pas de schéma JSON défini. Le socle (`type_diagramme`,
normalisation, rendu Mermaid, règles) permet de les ajouter de la même façon.
