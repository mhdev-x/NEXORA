# NEXORA - questions et réponses pour le jury

Fiche de préparation orale. Réponses courtes, à dire avec ses propres mots.

## 1. Le projet en 60 secondes

**En une phrase, que fait NEXORA ?**

NEXORA est un agent mentor gratuit qui aide les étudiants en Génie Logiciel à vérifier et comprendre leurs modèles UML et Merise. L'étudiant décrit son exercice ; l'IA transforme le texte en modèle JSON ; les règles Python du cours vérifient ce modèle ; le mentor explique chaque erreur par des questions et des indices.

**Quel problème concret résout-il ?**

Beaucoup d'étudiants, de la L1 à la L3, bloquent en conception : identifiants, associations, cardinalités, passage au MLD. Quand ils cherchent de l'aide, ils trouvent surtout des corrigés ou des réponses toutes faites, rarement une explication du raisonnement. NEXORA ne donne pas seulement le résultat : il montre ce qui est faux et pousse l'étudiant à comprendre.

**Pourquoi avoir choisi ce projet ?**

Nous l'avons vécu pendant nos cours. Nous avons aussi vu, lors de soutenances, que le jury revient souvent sur la base de données et l'UML, là où les étudiants hésitent. Nous avons donc choisi un projet utile pour notre propre formation, pas un projet artificiel.

**À qui s'adresse NEXORA et quel est le périmètre du MVP ?**

Aux étudiants de L1 à L3. En L1, seul Merise MCD est proposé, car UML s'apprend en L2 et L3. Le MVP couvre le MCD Merise avec son passage au MLD et au SQL, et trois diagrammes UML : classes, cas d'utilisation et séquence. Le reste est en perspective.

## 2. Fonctionnement et code

**Pourquoi NEXORA n'est-il pas simplement ChatGPT ?**

Parce que le verdict ne vient pas du modèle de langage. Un LLM peut se tromper ou répondre différemment à la même question. Dans NEXORA, l'IA transforme l'énoncé en JSON et rédige ; les règles Python appliquent toujours les mêmes contrôles. Le même modèle donne donc le même verdict, et ce verdict est testé.

**Où intervient l'IA, et où est-ce le code qui décide ?**

L'IA intervient pour comprendre l'énoncé, remplir le modèle JSON, reformuler le rapport et répondre aux questions dans le mode mentor. Le verdict, le niveau de gravité, le choix de l'indice et la progression sont décidés par le code Python et par les données de hints.json.

**Qu'est-ce qu'une vraie boucle d'agent dans NEXORA ?**

Le LLM reçoit un objectif et une liste d'outils : extraire, vérifier, comparer à l'énoncé, chercher un document, dessiner, proposer des tables, demander un indice. Il choisit lui-même les outils utiles. Le journal affiche l'outil, sa raison et le résultat appris. La boucle est limitée à huit étapes, verifier_modele est obligatoire avant de conclure et le code refait la vérification finale. Si la boucle échoue, le parcours fixe reprend.

**Comment se déroule un audit ?**

L'étudiant colle un énoncé et choisit le type de diagramme. L'agent extrait un modèle JSON, le code le vérifie, il compare ensuite le modèle aux règles de gestion de l'énoncé, dessine le diagramme et rédige le rapport. Le rapport donne les erreurs, une question et un indice. Si des erreurs existent, on peut passer au mentor pour les corriger une par une.

**Comment vérifiez-vous que le modèle est cohérent avec l'énoncé (S1) ?**

Le LLM extrait les règles de gestion en JSON avec la phrase exacte qui les justifie. Une phrase qui ne figure pas mot pour mot dans l'énoncé est refusée. Python compare ensuite le maximum annoncé à la cardinalité ou à la multiplicité écrite. En cas de désaccord, le code S1 affiche la phrase et la cardinalité côte à côte, avant le bloc JSON. Par exemple : « un client passe plusieurs commandes » alors que le MCD écrit Client (1,1).

**Comment le mentor fait-il réfléchir ?**

Il traite une seule erreur à la fois. Il pose d'abord une question, puis donne des indices de plus en plus précis : niveau 1 question, niveau 2 indice ciblé, niveau 3 exemple, niveau 4 solution complète. La solution complète arrive après trois corrections ratées, ou sur demande explicite. Quand l'erreur disparaît, il demande à l'étudiant d'expliquer pourquoi la correction était nécessaire, puis garde la notion comme maîtrisée ou à revoir.

**Comment gère-t-il les questions et les mauvaises réponses ?**

Une question ou un message hors sujet ne fait pas monter le niveau d'indice. Seule une tentative de correction ratée le fait. Si l'étudiant supprime l'élément concerné, l'agent compare l'ancien et le nouveau modèle et refuse de compter cela comme une correction. Sans IA, l'explication n'est jamais validée par sa longueur : la notion reste « à revoir ».

## 3. Démonstration

**Que montrer avec l'exemple de la bibliothèque (U6) ?**

On décrit un diagramme de classes avec Livre, Adherent et l'association Emprunter plusieurs-à-plusieurs. La date d'emprunt est mise dans Livre. Le code signale U6 : cette date dépend du couple Livre-Adherent, elle doit aller dans une classe d'association. C'est un avertissement, donc une piste à discuter, pas un blocage. On montre ensuite la question du mentor sur cette erreur.

**Comment passe-t-on du MCD au MLD ?**

Chaque entité devient une table avec sa clé primaire. Pour une association un-à-plusieurs, la clé de l'entité côté N migre vers la table de l'entité côté 1. Par exemple, avec Client (0,N) et Commande (1,1), id_client va dans Commande. Une association plusieurs-à-plusieurs devient une table de jonction. Nous avons corrigé cette règle et elle est protégée par des tests.

**Que faire si l'extraction par IA se trompe ?**

Le modèle extrait est affiché en JSON dans l'onglet Audit. On peut le modifier puis cliquer sur « Valider le modèle et vérifier » : le code Python reprend alors tout le contrôle. Pour les règles de l'énoncé, S1 refuse déjà une phrase inventée par le LLM. On peut aussi relancer l'extraction ou reformuler la description.

**Que se passe-t-il sans clé ou sans internet ?**

NEXORA essaie les fournisseurs configurés puis Ollama. Si aucun ne répond, un message clair remplace une trace d'erreur trop technique. La boucle d'agent revient au parcours fixe. Le diagramme a un plan B textuel et Mermaid est servi localement. Sans IA, l'extraction s'arrête, mais l'étudiant peut continuer avec un modèle JSON fourni ou corrigé.

## 4. Fiabilité, limites et équipe

**Comment savez-vous que c'est fiable ?**

Le dépôt contient 259 tests automatiques, sans réseau, qui couvrent les règles, les parcours, les pannes de fournisseur et les diagrammes. Nous avons aussi mesuré avec un vrai LLM : 20 énoncés, 20 résultats exacts, 0 code manqué et 0 code inventé. Le même LLM sans nos outils Python réussit seulement 13/20. Ces chiffres valent pour notre jeu de test, pas pour n'importe quel énoncé.

**Combien de règles et combien de tests ?**

Le MVP présente 34 codes de règles : U1 à U11 pour les classes, UC1 à UC6 pour les cas d'utilisation, SQ1 à SQ8 pour la séquence et M1 à M9 pour Merise. Le dépôt en contient 72 au total ; les 38 autres sont en perspective. S1 ajoute une comparaison du modèle à l'énoncé. La suite compte 259 tests.

**Pourquoi U6 est-il un avertissement et pas une erreur ?**

U6 est une règle heuristique, comme M5 et M6. Elle signale un endroit suspect : une date ou une quantité placée dans une classe alors que l'association est plusieurs-à-plusieurs. Comme le nom ou le contexte peut tromper, le moteur préfère signaler une piste à justifier plutôt que déclarer à tort que le modèle est faux.

**Quelle est la principale limite ?**

La validation fonctionnelle ne peut pas être entièrement automatisée. Le code peut vérifier la structure : type de relation, éléments existants, acteur contre cas. Mais savoir si une inclusion est pertinente ou si une extension correspond vraiment à un comportement optionnel demande de comprendre le contexte de l'exercice. On ne peut pas déclarer une relation fausse simplement parce que son intitulé est inhabituel.

**Comment le travail est-il réparti dans l'équipe ?**

Le capitaine est Mohamed BATHILY, L2. Mohamed Dièye TINE, L3, s'occupe du modèle, de l'extraction, du mode autonome et de la bascule entre fournisseurs. Mohamed BATHILY s'occupe des règles UML et de leurs tests. El Hadji Mamadou KANE s'occupe des indices, des diagrammes et des exemples. Ndeye Arame SECK, L1, s'occupe de Merise, de l'interface, des cours et du README.

## Dernier contrôle

- Je peux expliquer la différence entre l’IA et le code Python.
- Je sais dérouler un audit : extraire, vérifier, comparer, expliquer.
- Je peux raconter l’exemple U6.
- Je peux expliquer S1 et le sens de la clé étrangère au MLD.
- Je connais 259 tests et le résultat du benchmark 20/20.
- Je sais dire que la pertinence métier d’une relation demande du contexte.
- Je peux citer la répartition du travail des quatre membres.
