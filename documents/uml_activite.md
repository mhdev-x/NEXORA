# Diagramme d'activité

Le diagramme d'activité représente un traitement ou un processus, avec des actions, des décisions et des flots parallèles. Il montre une vision transversale des traitements, contrairement au diagramme d'états qui est défini pour une seule classe.

## Nœuds

Les types de nœud sont :

- debut : le nœud initial, un disque plein, qui lance le flot ;
- fin : le nœud final, un disque entouré, qui termine le flot ;
- action : une étape du traitement (« Recevoir la commande ») ;
- decision : un losange qui aiguille le flot selon une condition ;
- barre : une barre de synchronisation (fork ou join).

Un nœud a un nom unique. Un nœud sans nom ou en double, ou avec un type de nœud inconnu, est une erreur. Un diagramme d'activité doit avoir un nœud de début et un nœud de fin ; s'il en manque un, c'est un avertissement.

## Transitions et conditions

Une transition est une flèche entre deux nœuds existants. Une transition vers un nœud inconnu est une erreur. Une transition qui part d'un nœud final est une erreur.

Une décision a plusieurs branches sortantes : chaque branche doit porter une condition (une garde entre crochets, par exemple [solde suffisant] et [non]). Une décision avec une branche sans condition est un avertissement.

Un nœud sans chemin depuis le nœud de début est inatteignable : il ne s'exécutera jamais. C'est un avertissement.
