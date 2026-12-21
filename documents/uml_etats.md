# Diagramme d'états-transitions

Un diagramme d'états-transitions décrit le cycle de vie d'un objet : les états qu'il peut prendre et les événements qui le font changer d'état. Chaque diagramme ne concerne qu'une seule classe. À chaque instant, un objet est dans un seul état (sauf états concurrents).

## États

Un état est une situation de l'objet : « Créée », « En préparation », « Livrée », « Annulée ». Un état a un nom unique ; un état sans nom ou en double est une erreur.

L'état initial est un pseudo-état : l'objet y entre à sa création. S'il n'est pas indiqué, un avertissement le signale ; s'il ne correspond à aucun état, c'est une erreur. L'état final indique que l'exécution est terminée. Un état final absent donne un avertissement, un état final inconnu une erreur.

Un état inatteignable depuis l'état initial (aucune suite de transitions) est un avertissement.

## Transitions

Une transition est une flèche orientée entre deux états existants. Elle est déclenchée par un événement ; elle peut aussi porter une garde (condition entre crochets) et une action. Une transition qui part ou arrive vers un état inconnu est une erreur.

Une transition sans événement, sans garde et sans action est un avertissement : on se demande ce qui la déclenche. Le cours écrit le format événement [garde] / action.
