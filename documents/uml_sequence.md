# Diagramme de séquence

Le diagramme de séquence est un diagramme d'interaction : il montre les échanges entre des objets et des acteurs, dans l'ordre du temps (de haut en bas). Il illustre généralement un cas d'utilisation.

## Participants et lignes de vie

Un participant est un acteur ou un objet. Chaque participant a un nom unique. Un participant sans nom ou en double est signalé comme erreur. Chaque participant a une ligne de vie verticale ; le temps s'écoule du haut vers le bas.

Un message qui cite un participant inconnu est une erreur : il faut que l'expéditeur et le destinataire existent dans la liste des participants.

## Messages

Un message s'écrit avec un numéro, un expéditeur, un destinataire et un nom : par exemple « insererCarte() ». Un message sans nom reçoit un avertissement.

Les types de message du cours sont :

- synchrone : appel de méthode, l'expéditeur attend la réponse ;
- asynchrone : signal, l'expéditeur continue sans attendre ;
- retour : réponse en pointillés à un appel synchrone.

Un type de message inconnu est une erreur. Un message de retour doit répondre à un appel synchrone antérieur, dans l'autre sens ; sinon il est signalé comme orphelin.

Les numéros des messages suivent l'ordre du temps : 1, 2, 3… Une numérotation avec trou ou doublon donne un avertissement.

## Fragments d'interaction

Un fragment d'interaction encadre des messages. Les opérateurs sont alt (alternatives), opt (optionnel) et loop (boucle). alt et opt ont une condition (garde) non vide. Les champs debut et fin donnent les numéros des premiers et derniers messages encadrés. Un fragment avec un type inconnu, une condition manquante ou des bornes invalides est une erreur.

Un diagramme de séquence a au moins deux participants et un message ; sinon il reçoit un avertissement.
