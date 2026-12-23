# NEXORA - Présentation complète devant le jury - jeudi 24 décembre

**Version complète pour la présentation devant le jury (jeudi 24 décembre).**
L’heure et le format seront précisés par le professeur. **Tous les membres doivent être présents.**
Il faut présenter l’équipe, les membres, le capitaine et le projet, en **5 à 7 minutes maximum**.

La présentation de classe du mercredi, courte et sans démonstration, est dans `presentation-classe.md`.

**Capitaine : Mohamed BATHILY (L2).**
**Cible : 6 min 30 max.** Garder 30 secondes de marge.
**Diapositives :** `docs/NEXORA_presentation_orale.pptx` (8 slides, notes de l’orateur incluses).

## À retenir avant la présentation

- Support : le PowerPoint de 8 diapositives et l’application ouverte dans le navigateur.
- Commencer par se présenter : nom + niveau de chaque membre, puis le capitaine.
- Ne pas refaire de développement : le code et la démo sont prêts.
- Ne jamais montrer `.env`, une clé ou un token.
- Parler lentement, faire des pauses, ne pas lire mot à mot d’un ton monotone.
- Prévoir un plan B si l’API d’extraction est lente : coller directement un JSON
  permet de lancer les règles sans IA (le rapport reste construit par le code).
- Répéter la présentation complète, à voix haute et chronométrée, au moins deux fois.
- Prévoir le PowerPoint sur clé USB et téléphone (copie de secours).

## Répartition des voix (proposition à ajuster)

| Membre | Temps | Partie |
|---|---:|---|
| **Mohamed BATHILY**, L2, capitaine | 0:00 - 0:35 | Présentation de l’équipe et du capitaine |
| **Mohamed BATHILY**, L2, capitaine | 0:35 - 1:35 | Le problème et l’idée de NEXORA |
| **Mohamed Dièye TINE**, L3 | 1:35 - 2:55 | Démonstration Merise : MCD → MLD/SQL |
| **El Hadji Mamadou KANE**, L2 | 2:55 - 4:30 | Démonstration UML classes et mentor |
| **Mohamed BATHILY**, L2, capitaine | 4:30 - 5:30 | Interface, diagramme, cas d’utilisation et séquence |
| **Ndeye Arame SECK**, L1 | 5:30 - 6:20 | Tests, limites et perspectives |
| **Mohamed BATHILY**, L2, capitaine | 6:20 - 6:30 | Conclusion |

## Plan et texte à dire

### 0:00 - 0:35 - Mohamed BATHILY (capitaine)

**Écran :** visages ou vignettes des quatre membres, prénom et niveau.

> Bonjour, nous sommes l’équipe NEXORA. Je m’appelle Mohamed BATHILY, je suis en L2 et je suis le capitaine de l’équipe. Voici Mohamed Dièye TINE, en L3 ; El Hadji Mamadou KANE, en L2 ; et Ndeye Arame SECK, en L1. Ensemble, nous avons construit un agent mentor de conception UML et Merise.

### 0:35 - 1:35 - Mohamed BATHILY (capitaine)

**Écran :** slide 2 « Avant de coder, il faut modéliser », puis slide 3 « NEXORA vérifie. Et il explique ».

> Beaucoup d'étudiants en Génie Logiciel, de la L1 à la L3, bloquent en conception : identifiants, associations, cardinalités, passage au MLD. Je l'ai vécu moi-même, et les soutenances auxquelles j'ai assisté l'ont confirmé : le jury s'attardait sur la base de données et l'UML, là où beaucoup peinaient.
> Quand ils bloquent, ils trouvent surtout des corrigés ou des réponses toutes faites, rarement quelqu'un qui démystifie les concepts et explique le raisonnement, à leur rythme.
> C'est pour cela que nous avons créé NEXORA, un agent mentor gratuit. Il vérifie le modèle avec des règles fiables, écrites en Python, puis guide l'étudiant pas à pas par des questions et des indices. L'étudiant comprend enfin la conception, une fois pour toutes, et devient autonome.

### 1:35 - 2:55 - Mohamed Dièye TINE

**Écran :** onglet 1. Audit, méthode Merise - MCD, coller `exemples/merise_bibliotheque.txt`, puis Lancer l’audit ; montrer M7 ; ouvrir 4. MLD & SQL.

> Pour le hackathon, nous avons choisi un MVP : le MCD Merise, avec son passage au MLD et au SQL, et trois diagrammes UML : classes, cas d’utilisation et séquence. Commençons par Merise. Le MCD est le modèle conceptuel : les entités, leurs attributs et leurs associations. Le MLD le traduit en tables. Je choisis Méthode Merise - MCD, je colle l’énoncé de la bibliothèque, puis je lance l’audit. Le journal montre les étapes : lecture, extraction, vérification, diagramme. Le rapport signale M7 : la clé étrangère id_adherent est dessinée dans Livre. C’est la règle M7 qui l’a trouvée, pas l’IA. J’ouvre maintenant l’onglet MLD & SQL. Chaque entité devient une table ; l’association Emprunter, plusieurs-à-plusieurs, devient une table de jonction. Le SQL proposé est à vérifier avec l’étudiant.

### 2:55 - 4:30 - El Hadji Mamadou KANE

**Écran :** onglet 1. Audit, méthode UML, type classes, coller `exemples/uml_bibliotheque.txt`, Lancer l’audit ; montrer U6, puis Corriger avec le mentor.

> Passons en UML, avec le diagramme de classes. Je colle l’énoncé de la bibliothèque, puis je lance l’audit. Ici, la règle U6 signale date_emprunt dans Livre : cette information dépend du couple Livre-Adherent ; elle doit aller dans une classe d’association. Je clique sur Corriger avec le mentor. L’agent traite une seule erreur à la fois. Il me pose d’abord une question, puis me donne un indice plus précis. La solution complète n’arrive qu’après trois essais, ou si je la demande. Après la correction, il me demande d’expliquer avec mes mots pourquoi c’était nécessaire, puis il range la notion dans maîtrisées ou à revoir. C’est le cœur de NEXORA : ce n’est pas un chatbot qui donne la réponse, c’est un mentor qui fait réfléchir.

### 4:30 - 5:30 - Mohamed BATHILY (capitaine)

**Écran :** onglet 3. Diagramme ; montrer le sélecteur de type et un modèle de cas d’utilisation ou de séquence.

> Venons-en à l’interface. Elle tient en quatre onglets : Audit, Mentor, Diagramme, MLD & SQL. Les options techniques sont repliées : le Modèle JSON dans Audit, et le Bilan dans Mentor. Le même parcours existe pour le cas d’utilisation et la séquence. J’ouvre l’onglet Diagramme : il est fabriqué à partir du JSON, jamais directement par l’IA. Pour un cas d’utilisation, les acteurs sont dessinés en stick figures. Si le script Mermaid ne se charge pas, le plan B textuel reste disponible.

### 5:30 - 6:20 - Ndeye Arame SECK

**Écran :** écran d’accueil ou page du projet.

> Nous avons 246 tests automatiques pour sécuriser les règles : un même modèle donne toujours le même verdict. Le moteur contient 72 codes de règles ; pour le MVP, nous en présentons 34. Ce que nous n’avons pas mis dans le MVP reste en perspective : les autres types de diagrammes UML, le diagramme de timing, l’import de fichiers Word. Nous préférons le dire clairement : nous avons choisi de faire moins, mais de le faire bien et de pouvoir l’expliquer. NEXORA ne remplace pas le professeur : il aide l’étudiant à comprendre ses erreurs.

### 6:20 - 6:30 - Mohamed BATHILY (capitaine)

**Écran :** logo ou écran titre.

> Notre règle d’or en une phrase : l’IA lit, le code décide, l’étudiant comprend. Merci de votre attention.

## Introduction de 20 secondes à dire sur place

> Bonjour, nous sommes l’équipe NEXORA, tous les quatre présents. Je suis Mohamed BATHILY, le capitaine. Voici Mohamed Dièye TINE, El Hadji Mamadou KANE et Ndeye Arame SECK. Nous allons vous présenter notre MVP : un agent mentor de conception UML et Merise.

## Pitch de 30 secondes

> Nous sommes l’équipe NEXORA. NEXORA aide les étudiants à vérifier et comprendre leurs diagrammes UML et Merise : l’IA transforme l’énoncé en JSON, le code Python applique les règles et le mentor explique les erreurs avec des indices. Notre MVP couvre le MCD/MLD et trois diagrammes UML, avec 34 règles et 246 tests. L’IA lit, le code décide, l’étudiant comprend.

## Phrases à bien articuler

- « L’IA extrait et rédige ; le code Python décide. »
- « 34 codes de règles pour le MVP, dont U6/M7 pour les clés étrangères. »
- « Une erreur à la fois, quatre niveaux d’indice. »
- « Le reste est en perspective. »

## Checklist juste avant la présentation

- [ ] Serveur 7860 relancé, page rechargée.
- [ ] Onglet 1. Audit ouvert, texte d’accueil vierge ou exemple choisi.
- [ ] Les exemples sont prêts : `exemples/merise_bibliotheque.txt` et `exemples/uml_bibliotheque.txt`.
- [ ] Notifications coupées, aucun message WhatsApp à l’écran.
- [ ] Onglets du navigateur fermés, aucune clé visible, taille de police lisible.
- [ ] Micro testé ; pas de musique forte derrière la voix.
- [ ] Chronomètre lancé.
- [ ] Le chrono total ne dépasse pas 7:00 (viser 6:30).
- [ ] PowerPoint disponible sur clé USB et téléphone (copie de secours).
- [ ] Tous les membres présents au campus avant 12h.

## Ordre de travail ce soir

1. Lire le script à voix haute et le chronométrer (30 minutes).
2. Répéter la démonstration, sans lire, en montrant les bons onglets (15 minutes).
3. Faire une répétition complète et chronométrée avec toutes les voix (20 minutes).
4. Noter les transitions à améliorer, vérifier les noms et la durée.
5. Préparer le PowerPoint sur clé USB et téléphone (copie de secours).
6. Prévoir d’être au campus avant 12h avec tous les membres.

## Si l’extraction par IA échoue pendant la présentation

Ne pas montrer l’erreur : passer tout de suite au plan B.
Coller un **modèle JSON** valide à la place de l’énoncé puis cliquer sur Lancer
l’audit : les règles Python et le diagramme fonctionnent sans appel d’IA.
Le rapport déterministe reste disponible en cas de panne du fournisseur.

## Après la présentation : questions probables

- **Pourquoi pas ChatGPT ?** Le verdict doit être reproductible : il vient des règles Python, pas du modèle de langage.
- **Où l’IA intervient-elle ?** Extraction de l’énoncé, reformulation du rapport, explication en mode mentor.
- **Que valide le projet ?** Un MCD et trois diagrammes UML : classes, cas d’utilisation, séquence. Le reste est en perspective.
- **Comment savez-vous que c’est fiable ?** 246 tests, sans réseau.
- **Combien de règles ?** 34 pour le MVP ; le moteur en contient 72, dont 38 sont en perspective.
- **Et si l’extraction se trompe ?** On édite le JSON dans l’onglet 1, puis « Valider le modèle et vérifier ».

## Cette semaine

- **Mercredi 23 décembre à 12h** : présentation de classe, courte, centrée sur l’équipe et le choix du projet. Voir `presentation-classe.md`. Pas de démonstration.
- **Jeudi 24 décembre** : présentation complète devant le jury (phase de qualification, deux équipes retenues pour ISI Keur Massar). L’heure et le format seront précisés par le professeur.

## Plan B - si Mohamed Dièye TINE est absent

Le professeur a demandé la **présence de tous les membres**. Ne pas laisser
l’absence au hasard : demander à Mohamed Dièye TINE une réponse claire
maintenant, puis prévenir le professeur et demander son accord.

Message possible au professeur :

> Bonsoir Professeur. Je vous informe par avance que notre camarade Mohamed
> Dièye TINE (L3) risque de ne pas pouvoir être présent jeudi. Il fait
> partie de l’équipe NEXORA. Est-ce que la présentation peut se tenir avec les
> trois autres membres, ou peut-il participer à distance ? Merci.

Si le professeur accepte la présentation à trois :

La variante prête est `docs/NEXORA_presentation_orale_3_membres.docx` (script Word) et `docs/NEXORA_presentation_orale_3_membres.pptx` (diapositives). Le texte source est `docs/presentation-orale-3-membres.md`.

- Mohamed BATHILY lit le passage Merise de 1:35 à 2:55 à la place de Mohamed
  Dièye TINE.
- Au début, remplacer « Voici Mohamed Dièye TINE, en L3 » par
  « Notre quatrième membre, Mohamed Dièye TINE, en L3, n’a pas pu être présent
  aujourd’hui ».
- Les diapositives et le reste du script restent identiques. Les notes du
  PowerPoint des slides 4 et 5 peuvent être lues par n’importe quel membre.
- Ne jamais dire qu’un membre est présent s’il ne l’est pas.

Si le professeur refuse : demander la possibilité d’une visio ou d’un
justificatif. Ne pas décider seul de modifier le format demandé.
