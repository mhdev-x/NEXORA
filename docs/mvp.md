# Périmètre MVP NEXORA - décision d'équipe

> **Décision :** pour le hackathon, nous montrons moins de fonctionnalités, mais nous les montrons bien.
> Le reste est notre **perspective**, pas notre promesse du jour.

## Ce que nous démontrons

| Bloc | Ce que nous montrons | Règles |
|---|---|---:|
| Merise | un MCD vérifié, puis le MLD et un SQL simple dans l'onglet **MLD & SQL (Module B)** | M1-M9 |
| UML - classes | le diagramme de classes, le plus complet du cours | U1-U11 |
| UML - cas d'utilisation | acteurs, cas, inclusion, extension, généralisation | UC1-UC6 |
| UML - séquence | participants, messages, fragments alt / opt / loop | SQ1-SQ8 |
| Photo | une photo ou capture du diagramme est transcrite en JSON, puis passe les mêmes règles | 34 (mêmes) |

**34 codes de règles** sont au cœur du MVP. Pour chacun, l'agent peut expliquer :
- ce qui est faux ou à vérifier ;
- où cela se trouve ;
- une question, puis un indice plus précis ;
- un exemple voisin ou la solution complète, si l'étudiant a essayé ou le demande.

Le **MLD** n'est pas un dessin séparé : l'onglet **MLD & SQL (Module B)** transforme
le MCD (ou le diagramme de classes) en tables, clés primaires, clés étrangères et
tables de jonction, puis propose un `CREATE TABLE` simple. C'est une proposition à
relire, pas une correction automatique.

## La photo d'un diagramme : comment ça marche

1. L'étudiant écrit l'énoncé de l'exercice.
2. Il ajoute une photo ou une capture de son diagramme.
3. Un modèle de vision (Gemini ou OpenAI) transcrit l'image dans le JSON pivot.
4. Une hypothèse « Lecture automatique d'une image : vérifie ce modèle » est ajoutée.
5. Les **mêmes règles Python** rendent le verdict : ce qui est correct, ce qui est
   à corriger, les avertissements.
6. Le bouton **Passer en mode mentor** traite ensuite les erreurs une par une.

L'IA ne décide pas si le diagramme est correct : elle décrit ce qu'elle lit.
Le verdict vient des règles. Le lecteur d'image doit être Gemini ou OpenAI
(par exemple `MODELE_GEMINI=gemini-flash-lite-latest` ou `MODELE_OPENAI=gpt-4o-mini`). Si Gemini renvoie 503, l'agent retente avec `gemini-flash-lite-latest` avant OpenAI.

## Ce qui est mis en perspective

Pour le hackathon, nous ne montrons pas : états-transitions, activité, objets,
communication, composants, déploiement, ni le diagramme de timing. Ces types ont
été étudiés ou prototypés, mais ils ne sont pas notre promesse de démonstration.
Ils restent dans le code et les tests comme **extension**, et ne sont plus proposés
dans le sélecteur de type de l'interface.

Sont aussi en perspective : les sous-composants et connecteurs de délégation, les
dépendances d'exécution, la vérification automatique de cohérence entre un diagramme
d'objets et un diagramme de classes, ainsi qu'un vrai dépôt de plusieurs diagrammes liés.

## Pourquoi ce choix

1. **Nous devons pouvoir expliquer chaque écran.** Un membre de l'équipe doit
   répondre aux questions du jury sans lire une fiche.
2. **Un bug sur le chemin principal est plus grave qu'une fonctionnalité manquante.**
   Le temps restant est mieux utilisé à sécuriser l'audit, le mentor et le MLD.
3. **Le jury évalue un MVP, pas un catalogue.** Mieux vaut montrer 4 blocs solides
   que 9 types dont les derniers n'ont pas été vus en cours.
4. **Le code reste disponible pour la suite.** Les types hors MVP ne sont pas jetés ;
   ils sont simplement hors de la démonstration.

## Les trois idées à savoir expliquer

1. **L'IA lit et rédige, le code Python décide.** Les règles sont déterministes et
   testées. Un même modèle donne toujours le même constat.
2. **Le mentor procède par étapes.** Une erreur à la fois, quatre niveaux d'indice,
   une question de compréhension après correction, puis le bilan.
3. **Le MLD se déduit du MCD.** Chaque entité devient une table, la clé du père migre
   vers le fils, une association plusieurs-à-plusieurs devient une table de jonction
   avec un identifiant concaténé.

## Comment se déroule une démonstration

1. **Merise :** choisir Merise - MCD, coller `exemples/merise_bibliotheque.txt`,
   lancer l'audit. Le rapport signale M7 (`id_adherent` dans Livre). Ouvrir l'onglet
   **MLD & SQL (Module B)** pour montrer les tables proposées.
2. **Cas d'utilisation :** choisir UML puis « Diagramme de cas d'utilisation », coller
   l'énoncé « Gestion des étudiants ». Le modèle est cohérent ; le diagramme s'ouvre
   automatiquement. Poser ensuite une question au mentor.
3. **Séquence ou classes, au choix :** `exemples/uml_sequence.txt` pour SQ5 et SQ6,
   ou `exemples/uml_bibliotheque.txt` pour U6. Passer en mode mentor, corriger
   l'erreur, répondre à la question de compréhension, montrer le bilan.
4. **Question libre après le bilan :** demander « Explique-moi comment on résout
   l'exercice ». L'agent répond à partir du modèle final et du cours.
5. **Photo d'un diagramme :** coller l'énoncé de `exemples/photo_distributeur_enonce.txt`,
   ajouter `exemples/photo_distributeur.png`, cliquer sur **Lire la photo et
   vérifier le diagramme**. L'agent lit le cas d'utilisation, vérifie et affiche
   le verdict et les points corrects.

## Règles de discipline jusqu'à la soutenance

- **Pas de nouvelle fonctionnalité hors MVP.** On termine d'abord le chemin principal.
- **Un bug du chemin principal passe avant tout.** On le reproduit, on le corrige,
  on ajoute un test si possible.
- **On n'ajoute pas de règles ni de fournisseurs pour le plaisir.** Les 231 tests
  existants restent comme filet de sécurité ; on ne les supprime pas.
- **Chaque membre sait expliquer le MVP avec ses mots.** Le reste de la documentation
  est disponible, mais on ne le récite pas pendant la démo.
- **Avant de présenter :** redémarrer le serveur, faire le tour complet en moins de
  10 minutes, vérifier la page `http://127.0.0.1:7860`.

## Communication aux examinateurs

> « Pour ce hackathon, nous avons choisi un MVP : le MCD Merise avec son passage au
> MLD et au SQL, et trois diagrammes UML, les classes, les cas d'utilisation et la
> séquence. Le reste (états, activité, objets, communication, composants, déploiement)
> est en perspective. Nous avons préféré garantir un parcours complet, fiable et
> compréhensible plutôt que d'annoncer toute l'étendue d'UML. »
