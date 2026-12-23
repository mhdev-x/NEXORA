# Bases de données - notions essentielles

*Fiche alignée sur `BDR.docx` (voir `sources/`).*

## Définition

Une base de données est un ensemble organisé de données qu'on peut interroger. Le modèle de données décrit la structure avant de stocker les données. En conception, on dessine d'abord le modèle (MCD en Merise, diagramme de classes en UML), puis on le traduit en tables relationnelles.

## Table, clé primaire, clé étrangère

Une table (ou relation, le cours emploie les deux mots) contient des lignes et des colonnes. Une ligne représente une occurrence : un client, une commande. Une colonne représente un attribut.

La clé primaire identifie une ligne de façon unique : aucun doublon, aucune valeur vide ; ses attributs sont soulignés dans le schéma de relation. La clé étrangère est une colonne qui reprend la clé primaire d'une autre table pour créer un lien entre les deux tables (notée parfois #NumCli dans les exemples du cours). Elle doit respecter l'intégrité référentielle : sa valeur doit exister dans la table qu'elle référence, ou être vide.

Une clé étrangère dans une table n'est pas une faute. Au contraire, elle traduit relationnellement une association. Mais dans le MCD (avant le passage au relationnel), on n'écrit pas de clé étrangère : le lien se dessine par une association. En UML, on utilise aussi une association, pas un attribut id_client.

## Cardinalité et sens du lien

La cardinalité indique combien de fois une occurrence peut participer à une association : 0,1 ; 1,1 ; 0,N ; 1,N. Elle se place sur la patte de l'entité concernée. Une multiplicité UML 0..1 correspond à une cardinalité Merise 0,1 ; 0..* correspond à 0,N.

## Plusieurs-à-plusieurs et table de jonction

Quand deux entités sont reliées par une association plusieurs-à-plusieurs (0,N ou 1,N des deux côtés), on crée une table de jonction. Elle contient au moins les clés des deux entités comme clés étrangères et une clé primaire composée de ces clés. Les attributs de l'association (par exemple la date d'emprunt ou la quantité) sont placés dans cette table de jonction.

## Passage au relationnel

Du MCD au MLD : une entité devient une table ; son identifiant devient la clé primaire ; ses autres propriétés deviennent des colonnes. Pour une association 1 à plusieurs, la clé de l'entité côté N migre comme clé étrangère dans la table de l'entité côté 1 (celle qui porte la cardinalité 0,1 ou 1,1). Exemple : un client passe plusieurs commandes se modélise Client (0,N), Commande (1,1), et id_client va dans Commande. Une association plusieurs-à-plusieurs devient une table de jonction qui porte les attributs de l'association.

Du diagramme de classes au relationnel : une classe devient une table, son identifiant devient la clé primaire. Une association 1 à plusieurs met une clé étrangère du côté « plusieurs ». Une association plusieurs-à-plusieurs devient une table de jonction. L'héritage offre plusieurs possibilités, à expliquer : une table par classe, avec ou sans clé du parent, ou une table pour la mère et les enfants.

## Normalisation

Une bonne conception évite de répéter la même information dans plusieurs lignes. Si un nom de client est répété dans chaque commande, il faut le déplacer dans une table Client reliée à Commande par une clé étrangère. On évite ainsi les anomalies de mise à jour et de suppression.
