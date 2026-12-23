# Les autres diagrammes UML

> **Hors périmètre MVP depuis le recentrage hackathon :** seuls le diagramme de classes, les cas d'utilisation et la séquence sont proposés dans l'interface. Ce document décrit le moteur complet et sert de perspective.

En plus du diagramme de classes (U1–U11), le moteur NEXORA vérifie huit autres
diagrammes UML du cours. Dans le moteur complet, le type se choisit par
**Méthode = UML** puis **Type de diagramme UML** :

| Type (valeur JSON) | Diagramme | Règles |
|---|---|---|
| `classes` (défaut) | diagramme de classes | U1–U11 |
| `cas_utilisation` | cas d'utilisation | UC1–UC6 |
| `sequence` | séquence | SQ1–SQ8 |
| `etats` | états-transitions | ET1–ET6 |
| `activite` | activité | AC1–AC7 |
| `objets` | objets | OBJ1–OBJ5 |
| `communication` | communication | COM1–COM7 |
| `composants` | composants | CMP1–CMP6 |
| `deploiement` | déploiement | DEP1–DEP7 |

NEXORA couvre ainsi les **neuf types du cours** : classes, cas d'utilisation,
séquence, états-transitions, activité, objets, communication, composants et
déploiement.

Le type est noté dans le JSON par `"type_diagramme"`. S'il est absent,
NEXORA considère que c'est le diagramme de classes : les anciens modèles
continuent donc de fonctionner. `outils.extraire_modele` accepte un
paramètre optionnel `type_diagramme` (défaut `"classes"`), et une session
garde le type choisi dans `session["type_diagramme"]`.

Le mode mentor, le mode autonome, le JSON modifiable, le diagramme Mermaid,
les indices à 4 niveaux et le bilan fonctionnent avec ces huit autres types.
Le **Module B (tables & SQL)** reste réservé au diagramme de classes et au
MCD Merise : il ne s'applique pas aux autres diagrammes UML.

## Coller un énoncé d'exercice

On peut coller directement un énoncé, sans le transformer en modèle. Pour le
diagramme de cas d'utilisation, si l'énoncé donne seulement des acteurs et des
cas d'utilisation, l'agent propose les associations et relations
vraisemblables :

- il associe les acteurs aux cas de premier niveau qu'ils utilisent ;
- il met les variantes évidentes en **généralisation** (une opération
  spécialise un cas « Gérer », Mastère/Doctorat spécialisent « Ajouter un
  étudiant ») ;
- il ose une **inclusion** pour l'authentification nécessaire et une
  **extension** pour le mot de passe oublié ;
- il ne crée aucun nouvel acteur ni cas d'utilisation ;
- il évite les liens redondants et les explique dans le champ `hypotheses`
  du JSON, repris dans la section **Hypothèses faites** du rapport.

L'agent ne prétend pas que ces liens sont dans l'énoncé : ce sont des
propositions à valider avec l'enseignant. La consigne générique
`CONSIGNE_SOLUTION_EXERCICE` permet la même déduction prudente pour les autres
types de diagrammes (par exemple une multiplicité ou une cardinalité implicite)
et ajoute aussi ses hypothèses.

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
- Une **association** relie un acteur et un cas : `{"acteur", "cas"}`. C'est un trait plein sans flèche. On l'appelle aussi relation de communication. Elle peut porter le stéréotype facultatif `{"stereotype": "communicate"}` (affiché « communicate »). Deux acteurs ne sont jamais reliés par une simple association : seule une généralisation est permise entre deux acteurs (ou deux cas).
- Les **relations** acceptent trois types :
  - `inclusion` : de la source (cas de base) vers la cible (cas inclus) ;
  - `extension` : de la source (cas optionnel qui étend) vers la cible (cas de base étendu) ;
  - `generalisation` : entre deux acteurs ou entre deux cas.
- Le rendu utilise le type Mermaid natif `usecase` (Mermaid 13) : les
  **acteurs y sont dessinés en stick figures**, les cas d'utilisation en
  ellipses dans une frontière « système », les associations en traits et les
  relations en pointillés étiquetés « include » / « extend ». Une
  généralisation est une flèche à triangle creux.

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

## Diagramme d'objets

```json
{
  "methode": "uml", "type_diagramme": "objets", "nom": "Exemple de bibliothèque",
  "objets": [
    {"nom": "client1", "classe": "Client",
     "attributs": [{"nom": "nom", "valeur": "Awa"}]},
    {"nom": "livre1", "classe": "Livre",
     "attributs": [{"nom": "titre", "valeur": "UML"}]}
  ],
  "liens": [{"nom": "emprunte", "source": "client1", "cible": "livre1"}]
}
```

- Un **objet** est une instance d'une classe : `nom` de l'instance (souligné
  dans le diagramme) et `classe` dont il est l'instance ; ses attributs portent
  une `valeur`.
- Un **lien** est une instance d'association entre deux objets ; son nom est
  facultatif.
- Au niveau des objets, on ne représente pas de multiplicités.
- Si `nom` s'écrit `client1 : Client` et que `classe` est vide, le normaliseur
  sépare les deux (tolérance).
- Rendu : `flowchart LR` ; les liens `---` portent leur nom s'il y en a un.

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| OBJ1 | objet sans nom ou en double | erreur |
| OBJ2 | objet sans classe | erreur |
| OBJ3 | lien vers un objet inconnu | erreur |
| OBJ4 | attribut d'objet sans nom ou en double dans le même objet | erreur |
| OBJ5 | même lien (mêmes extrémités et même nom) répété | avertissement |

## Diagramme de communication

```json
{
  "methode": "uml", "type_diagramme": "communication", "nom": "Retirer de l'argent",
  "roles": [
    {"nom": "Client", "classe": "Client", "type": "acteur"},
    {"nom": "dab", "classe": "DAB", "type": "objet"}
  ],
  "connecteurs": [{"source": "Client", "cible": "dab"}],
  "messages": [
    {"numero": "1", "de": "Client", "vers": "dab", "nom": "insererCarte()",
     "type": "synchrone", "condition": ""}
  ]
}
```

- Un **rôle** correspond à une ligne de vie de séquence ; il a un nom unique
  et une `classe` (`nomRole : nomClasseur`).
- Un **connecteur** relie deux rôles.
- Un **message** porte un numéro de séquence, un émetteur, un destinataire,
  un nom et un type (`synchrone` ou `asynchrone`) ; `condition` peut contenir
  une garde ou une itération.
- Les numéros acceptent les emboîtements : `1`, `1.1`, `2.a.1`, et les
  messages simultanés `1.a`, `1.b`.
- Le cours le rappelle : un connecteur sans message est possible, mais un
  message doit avoir un connecteur entre ses deux rôles.
- Rendu : `flowchart LR` ; les rôles portent `nom : classe`, les connecteurs
  sans message sont des traits et les messages des flèches numérotées.

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| COM1 | rôle sans nom ou en double | erreur |
| COM2 | rôle sans classeur | erreur |
| COM3 | connecteur vers un rôle inconnu | erreur |
| COM4 | message vers un rôle inconnu ou sans connecteur | erreur |
| COM5 | message sans nom | avertissement |
| COM6 | numéro de séquence invalide ou en double | avertissement |
| COM7 | diagramme sans rôle ou sans message | avertissement |

## Diagramme de composants

```json
{
  "methode": "uml", "type_diagramme": "composants", "nom": "Architecture de la bibliothèque",
  "composants": [
    {"nom": "IHM", "fournit": [], "requiert": ["IEmprunt"]},
    {"nom": "ServiceEmprunt", "fournit": ["IEmprunt"], "requiert": []}
  ],
  "dependances": [
    {"source": "IHM", "cible": "ServiceEmprunt", "interface": "IEmprunt"}
  ]
}
```

- Un **composant** est une unité logicielle autonome ; il **fournit** et/ou
  **requiert** des interfaces.
- Une **dépendance** relie deux composants différents via une interface :
  la cible la fournit, la source la requiert.
- Rendu : `flowchart LR` ; chaque composant est une boîte avec ses interfaces,
  les dépendances sont des flèches pointillées libellées par l'interface.
- Limite : les sous-composants et les connecteurs de délégation ne sont pas
  encore représentés dans le JSON.

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| CMP1 | composant sans nom ou en double | erreur |
| CMP2 | interface sans nom ou en double dans un composant | erreur |
| CMP3 | dépendance vers un composant inconnu ou vers lui-même | erreur |
| CMP4 | dépendance sans interface | avertissement |
| CMP5 | interface de dépendance non fournie par la cible ou non requise par la source | erreur |
| CMP6 | interface requise sans aucun composant qui la fournit | avertissement |

## Diagramme de déploiement

```json
{
  "methode": "uml", "type_diagramme": "deploiement", "nom": "Déploiement de la bibliothèque",
  "noeuds": [
    {"nom": "Poste client", "type": "dispositif",
     "artefacts": [{"nom": "ihm.exe", "type": "executable"}]},
    {"nom": "Serveur", "type": "serveur",
     "artefacts": [{"nom": "bibliotheque.jar", "type": "executable"}]}
  ],
  "communications": [{"source": "Poste client", "cible": "Serveur", "protocole": "HTTPS"}]
}
```

- Un **nœud** est une ressource matérielle ou un environnement d'exécution
  (type libre : dispositif, serveur…) ; il héberge des **artefacts**.
- Types d'artefact du cours : `document`, `executable`, `fichier`,
  `librairie`, `source`.
- Une **communication** relie deux nœuds et indique son `protocole`.
- Rendu : `flowchart LR` ; nœuds et artefacts sont des boîtes, les
  communications des flèches étiquetées par le protocole.
- Limite : les stéréotypes d'instances et les dépendances d'exécution
  (« capacité d'un nœud à prendre en charge un composant ») ne sont pas encore
  modélisés.

| Code | Ce qui est signalé | Gravité |
|---|---|---|
| DEP1 | nœud sans nom ou en double | erreur |
| DEP2 | artefact sans nom ou en double dans un nœud | erreur |
| DEP3 | type d'artefact inconnu | avertissement |
| DEP4 | communication vers un nœud inconnu | erreur |
| DEP5 | communication sans protocole | avertissement |
| DEP6 | nœud sans artefact | avertissement |
| DEP7 | déploiement sans nœud | avertissement |

## Ce qui reste hors de cette extension

Le **diagramme de timing**, seulement mentionné dans les slides, n'est pas
couvert. Les sous-composants, connecteurs de délégation et dépendances
d'exécution ne sont pas encore décrits dans les schémas JSON. Le socle
(`type_diagramme`, normalisation, rendu Mermaid, règles) permet de les ajouter
de la même façon.