# Merise - le modèle conceptuel de données (MCD)

*Fiche alignée sur les cours `SUPPORT-SI-DD-ET-MCD.docx` et `MODELE-ENTITE-ASSOCIATION-2.docx` (voir `sources/`).*

## Entité, propriété, identifiant

Le MCD décrit les données d'un domaine avec des entités et des associations. Une entité est une fiche d'un classeur : la fiche d'un élève, la fiche d'un livre. Elle porte des propriétés (on dit aussi attributs), qui sont les informations écrites sur la fiche : nom, téléphone, titre.

Chaque entité a un identifiant. L'identifiant est la propriété soulignée qui distingue chaque occurrence de l'entité : c'est comme le numéro d'une carte d'identité ou le numéro de la fiche dans le classeur. Il est souvent écrit id_client, id_livre… Dans le JSON, on marque identifiant: true sur cette propriété.

Chaque entité a au moins un attribut en plus de l'identifiant : une fiche ne contient pas seulement son numéro, elle donne aussi le nom, le téléphone, le titre, etc. Une entité sans identifiant est une erreur ; une entité sans autre attribut que l'identifiant est une erreur aussi.

## Association, patte et cardinalité

Une association relie des entités. On la nomme par un verbe à l'infinitif : Emprunter, Passer, Contenir. Chaque lien entre l'association et une entité s'appelle une patte. Une association relie au moins deux pattes, vers des entités qui existent dans le MCD. Une association réflexive cite deux fois la même entité ; une association ternaire a trois pattes.

Chaque patte porte une cardinalité, écrite du côté de l'entité qu'elle décrit : 0,1 ; 1,1 ; 0,N ; 1,N.

- 0,1 : zéro ou une fois ;
- 1,1 : exactement une fois ;
- 0,N : zéro ou plusieurs fois ;
- 1,N : une ou plusieurs fois.

Exemple : Adherent (0,N) --- Emprunter --- (0,N) Livre. Un adhérent peut emprunter zéro ou plusieurs livres, et un livre peut être emprunté zéro ou plusieurs fois. Une cardinalité absente ou invalide sur une patte est une erreur.

Attention : en Merise la cardinalité se lit du côté de l'entité qui participe ; en UML la multiplicité se lit du côté de la classe d'en face. Les deux notations sont inversées d'un bout à l'autre.

## Propriété portée par une association

Une propriété qui dépend de plusieurs entités à la fois va dans l'association, pas dans une seule entité. La date d'emprunt dépend à la fois de l'adhérent et du livre : elle s'écrit dans le carnet de la bibliothèque, c'est-à-dire dans l'association Emprunter. De même, une quantité dépend de la commande et du produit : elle appartient à l'association.

Si une entité porte une propriété comme date_emprunt, quantite, prix, montant, note, heure ou statut alors qu'elle participe à une association, il faut se demander si elle ne devrait pas être dans l'association. Cette règle est une heuristique : elle donne un avertissement, pas une faute certaine.

## Pas de clé étrangère dans le MCD

Dans un MCD, on n'écrit pas de clé étrangère. Écrire id_client dans l'entité Commande alors que l'entité Client existe est une erreur : c'est l'association qui porte le lien entre les deux entités. La clé étrangère apparaît seulement au passage au modèle logique (MLD), plus tard.

## Noms et propriétés

Une entité se nomme au singulier : on écrit Client, pas Clients. Une association se lit comme un verbe : Emprunter, Passer, Contenir. Les noms doivent être explicites et sans doublon. Cette règle donne un avertissement.

Le cours ajoute que **chaque propriété doit être au singulier** et qu'**une propriété ne peut pas apparaître plusieurs fois dans tout le MCD** : `Date` dans Commande et dans Facture doit devenir `Date_commande` et `Date_facture`. Une propriété doit aussi être **élémentaire** : ni composée (adresse), ni calculée (montant total). Ces règles donnent les avertissements M6, M8 et M9.

## Du MCD au MLD

Au passage au relationnel, chaque entité devient une table (ou relation) avec une clé primaire. Pour une association 1 à plusieurs, la clé de l'entité côté N migre comme clé étrangère dans la table de l'entité côté 1 (celle qui porte la cardinalité 0,1 ou 1,1). Exemple : « un client passe plusieurs commandes » s'écrit Client (0,N), Commande (1,1), et id_client va dans Commande. Pour une association 0,N ou 1,N des deux côtés (plusieurs-à-plusieurs), on crée une table de jonction qui porte les clés des deux entités et les attributs de l'association. Une association réflexive demande une table de jonction avec deux rôles distincts.

## Récapitulatif des règles Merise

- M1 : chaque entité a un identifiant.
- M2 : chaque entité a au moins un attribut en plus de l'identifiant.
- M3 : chaque association relie au moins deux pattes vers des entités qui existent.
- M4 : chaque patte porte une cardinalité valide (0,1 ; 1,1 ; 0,N ; 1,N).
- M5 : une propriété qui dépend de plusieurs entités va dans l'association (avertissement heuristique).
- M6 : noms explicites et sans doublon : entité et propriété au singulier, association qui se lit comme un verbe (avertissement).
- M7 : pas de clé étrangère dans un MCD (id_client dans Commande alors que Client existe).
- M8 : une propriété ne peut pas apparaître deux fois dans le MCD (avertissement).
- M9 : propriété composée ou calculée (adresse, montant total) : avertissement heuristique.
