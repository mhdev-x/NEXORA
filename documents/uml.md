# UML - le diagramme de classes

*Fiche alignée sur les cours `Introduction UML.docx`, `Diagramme des Classes.pdf` et `uml-cours-slides.pdf` (voir `sources/`).*

## Classe et objet

Une classe est un moule, ou un formulaire vierge : elle décrit ce que possèdent tous les objets d'une même sorte. Un objet est le formulaire rempli. Une classe s'écrit avec un nom au singulier, une majuscule initiale, sans espace ni accent, et un nom unique dans le diagramme. « Client » est un bon nom de classe ; « clients », « client » ou « Client1 » ne le sont pas.

Chaque classe non abstraite a au moins un attribut. Une classe abstraite est un modèle qu'on ne peut pas instancier directement : elle peut rester sans attribut et sert de classe mère à d'autres classes.

## Attribut et type

Un attribut est une information que l'on garde pour chaque objet de la classe : nom, téléphone, date de commande. On note son nom et son type. Les types acceptés dans le projet sont String (texte), Integer (entier), Float (nombre à virgule), Boolean (vrai ou faux) et Date.

## Association et multiplicité

Une association est un lien entre deux classes ; on la nomme par un verbe ou un rôle : passer, contenir, suivre. Chaque extrémité de l'association porte une multiplicité. La multiplicité répond à la question : « pour un objet de l'autre classe, combien d'objets de cette classe peuvent être reliés ? »

En UML, une multiplicité absente vaut 1 d'après le cours (« En l'absence de spécification, la cardinalité vaut 1 »). L'agent pose donc la question avec un avertissement U4, au lieu de mettre une erreur. Une multiplicité écrite mais invalide reste une erreur. Les formes acceptées sont : 1, 0..1, *, 0..*, 1..*, n, n..m (n et m sont des entiers). Cette valeur se lit à côté de la classe qu'elle concerne : entre Client et Commande, on écrit Client « 1 » et Commande « 0..* » quand un client passe zéro ou plusieurs commandes.

Exemple : un Client peut passer de 0 à plusieurs Commandes ; une Commande appartient à un seul Client. On écrit donc multiplicité 1 du côté Client et 0..* du côté Commande.

## Composition et agrégation

Une composition est un lien fort : le tout contient ses parties et si le tout disparaît, ses parties aussi. Une Maison est composée de Pièces. On dessine le tout à gauche avec *--. Une agrégation est un lien plus faible, dessiné avec o--. Dans les deux cas le tout et la partie sont deux classes différentes. En composition, la multiplicité côté tout est 1 ou 0..1.

## Héritage

L'héritage se lit « est un » : un Élève est une Personne. On dessine une flèche à triangle creux du parent vers l'enfant (Personne <|-- Eleve). La classe mère doit exister, une classe ne peut pas hériter d'elle-même, et une chaîne d'héritage ne doit pas former de cycle.

## Plusieurs-à-plusieurs et classe d'association

Quand une association est plusieurs-à-plusieurs (« * » aux deux bouts), une information comme une date, une quantité, un prix, un montant, une note, une heure ou un statut ne dépend pas d'une seule classe : elle dépend du couple. Cette donnée va dans une classe d'association (par exemple Inscription entre Etudiant et Cours), pas dans l'une des deux classes.

On reconnaît là une clé étrangère déguisée en attribut : écrire id_client dans la classe Commande, alors que la classe Client existe, est une erreur. En UML, on ne recopie pas la clé de l'autre classe : on trace une association entre les deux classes, avec ses multiplicités. La clé étrangère n'apparaît qu'au passage au relationnel.

## Récapitulatif des règles UML

- U1 : nom de classe valide (majuscule initiale, singulier, sans doublon, explicite).
- U2 : chaque classe non abstraite a au moins un attribut.
- U3 : chaque association relie au moins deux extrémités, vers des classes qui existent.
- U4 : chaque extrémité porte une multiplicité valide (1, 0..1, *, 0..*, 1..*, n, n..m). Absente : avertissement (elle vaut 1 par défaut selon le cours) ; invalide : erreur.
- U5 : chaque association a un nom (verbe ou rôle), sans doublon.
- U6 : plusieurs-à-plusieurs sans classe d'association avec un attribut typique d'association (date, quantite, prix, montant, note, heure, statut).
- U7 : héritage valide (parent existant, pas de cycle).
- U8 : composition ou agrégation : tout et partie différents ; en composition, multiplicité côté tout = 1 ou 0..1.
- U9 : pas de clé étrangère déguisée (id_client, IDClient, NumCli, CodeCla… dans Commande alors que Client existe).
- U10 : identifiant présent dans chaque classe (règle optionnelle).
- U11 : association n-aire (plus de deux classes) : avertissement, le cours la dit peu fréquente.
