# NEXORA - fiche de révision pour la finale

## 1. En une phrase

NEXORA est un agent mentor gratuit qui aide les étudiants en Génie Logiciel à
vérifier et comprendre leurs modèles UML et Merise. L'IA lit l'énoncé et rédige ;
les règles Python décident et expliquent l'erreur.

## 2. Pourquoi ce projet ?

Beaucoup d'étudiants bloquent sur la conception : identifiants, associations,
cardinalités, passage au MLD. Ils trouvent des corrigés, rarement une explication
adaptée. NEXORA vérifie le modèle, montre une question et des indices, puis
demande d'expliquer la correction avec ses propres mots.

## 3. Qui fait quoi ?

| Étape | Rôle |
|---|---|
| Le LLM (`llm.py`) | transforme un texte en JSON, reformule, répond aux questions |
| `outils.py` | appelle les traitements : extraire, vérifier, comparer, dessiner |
| `rules.py` et `regles_autres_uml.py` | appliquent les règles du cours en Python |
| `agent.py` | orchestre l'audit, le mentor, la mémoire et le jury virtuel |
| `app.py` | interface Gradio à quatre onglets |
| `hints.json` et `documents/` | explications progressives et extraits de cours |
| `tests_*.py` | 267 tests automatiques, sans clé d'API |

Phrase à retenir : **l'IA extrait et rédige ; le code Python décide.**

## 4. Le parcours à raconter

1. L'étudiant colle un énoncé et choisit le type de diagramme.
2. Le LLM choisit ses outils : extraire, vérifier, comparer à l'énoncé,
   chercher un cours, dessiner, proposer les tables. Le journal montre chaque choix.
3. `extraire_modele` produit un modèle JSON.
4. `verifier_modele` applique les règles Python et produit les constats.
5. `comparer_modele_enonce` extrait les règles de gestion avec une phrase exacte
   et compare les maxima aux cardinalités. Le code S1 signale une contradiction.
6. L'étudiant corrige dans le mentor : une erreur à la fois, quatre niveaux
   d'indice, puis une question de compréhension.
7. Après le bilan, le jury virtuel pose trois questions sur le modèle.

Si la boucle d'agent échoue (clé, réseau, fournisseur), le parcours fixe prend
le relais.

## 5. Trois démonstrations à savoir expliquer

### U6 : `date_emprunt` dans Livre

`date_emprunt` dépend du couple Livre-Adherent, pas du livre seul. Elle doit
aller dans une classe d'association. C'est une suggestion (avertissement), pas
une erreur bloquante. Le rapport affiche la question, puis l'indice de niveau 2.

### S1 : l'énoncé contredit le modèle

Avec `exemples/merise_contradiction.txt`, l'énoncé dit « un client passe
plusieurs commandes » mais le MCD écrit `Client (1,1)`. NEXORA affiche la phrase
et la cardinalité côte à côte, en tête du rapport, avant le JSON.

### MLD : le sens de la clé étrangère

Pour `Client (0,N)` et `Commande (1,1)`, la clé `id_client` va dans la table
`Commande`. Avant correction, le code faisait l'inverse. Un test de régression
protège maintenant ce comportement.

## 6. Les preuves

- **267 tests passent**, sans clé d'API ni réseau.
- Sur 20 énoncés avec un vrai LLM : **20/20 réussites exactes**, 0 code manqué,
  0 code inventé.
- Le même LLM sans les outils Python obtient seulement **13/20** : 6 codes
  manqués et 8 inventés.
- Sur le diagramme de classes, les pseudo-positifs `Devis`, `Colis` et `Campus`
  (U1) et `id_compte` hérité (U9) ont été corrigés.

## 7. Ta partie, Mohamed BATHILY, capitaine

| Temps | Sujet |
|---|---|
| 0:00 - 0:35 | Présentation des quatre membres et du capitaine |
| 0:35 - 1:35 | Le problème vécu et l'idée de NEXORA |
| 4:30 - 5:30 | Interface : quatre onglets et comparaison du modèle à l'énoncé |
| 6:20 - 6:30 | Conclusion : « L'IA lit, le code décide, l'étudiant comprend. » |

Script complet : [presentation-orale.md](presentation-orale.md).

## 8. Questions probables du jury

- **Pourquoi pas ChatGPT ?** Le verdict vient de règles Python testées, pas du
  modèle de langage. Pour le même modèle, le verdict est reproductible.
- **Qu'est-ce que la boucle d'agent ?** Le LLM reçoit des outils, choisit lesquels
  appeler, et le journal montre sa raison. Le code garde le dernier mot.
- **Que fait S1 ?** Il compare une règle citée dans l'énoncé à la cardinalité du
  modèle. Une phrase inventée par le LLM est refusée.
- **Que se passe-t-il sans IA ?** L'audit peut échouer, mais un message clair
  s'affiche. Le mode mentor peut continuer avec le plan B textuel et le JSON.
- **Pourquoi U6 est seulement un avertissement ?** Les règles M5, M6 et U6 sont
  des heuristiques : elles servent à faire réfléchir, pas à bloquer à tort.
- **Comment le mentor enseigne-t-il ?** Une erreur à la fois, une question, quatre
  niveaux d'indice, puis une explication demandée à l'étudiant.
- **Pourquoi 267 tests ?** Ils couvrent les règles, l'orchestration, les
  fournisseurs LLM en secours, les diagrammes, la comparaison à l'énoncé et le
  mentor. Ils n'appellent pas vraiment l'API.
- **Quelle est la limite ?** La pertinence métier d'une relation (par exemple un
  `include`) demande une compréhension du contexte. Elle ne doit pas être
  déclarée fausse sur un simple nom.

## 9. Si tu es perdu pendant la démo

Retiens cette phrase :

> On transforme d'abord le texte en modèle JSON, puis le code Python applique les
> règles du cours. Le mentor ne donne pas la réponse tout de suite : il pose une
> question, donne un indice, puis vérifie ce que l'étudiant a compris.

Ne dis pas « l'IA vérifie » : **l'IA extrait, le code vérifie**.
