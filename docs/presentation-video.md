# Présentation vidéo NEXORA - 5 minutes maximum

Le professeur demande une **petite présentation vidéo de 5 minutes maximum**.
Objectif : se présenter, puis présenter le projet. Cette fiche donne un script
prêt à répéter, les écrans à montrer et la checklist de tournage.

**Cible : 4 min 45 max.** Garder 15 secondes de marge.

## À retenir avant d'enregistrer

- Format vidéo 16:9 (1080p), MP4.
- Commencer par se présenter : nom + niveau de chaque membre.
- Ne pas refaire de développement : le code et la démo sont prêts.
- Ne jamais montrer `.env`, une clé ou un token.
- Parler lentement, faire des pauses, ne pas lire mot à mot d'un ton monotone.
- Prévoir un plan B si l'API d'extraction est lente : coller directement un JSON
  permet de lancer les règles sans IA (le rapport reste construit par le code).
- Enregistrer en une fois, puis couper les hésitations au montage.

## Plan et voix off (à adapter avec vos prénoms)

| Temps | À l'écran | Voix off |
|---|---|---|
| 0:00 - 0:25 | Visages ou vignettes des 4 membres, prénom + niveau | « Bonjour, nous sommes l'équipe NEXORA : [Prénom], L2 ; [Prénom], L2 ; [Prénom], L3 ; Ndeye Arame SECK, L1. Ensemble, nous avons construit un agent mentor de conception UML et Merise. » |
| 0:25 - 1:05 | Titre NEXORA et écran d'accueil | « Le constat : avant de coder, il faut modéliser. Beaucoup d'étudiants copient un diagramme sans pouvoir expliquer leurs choix. NEXORA lit un énoncé, produit un modèle JSON, applique les règles du cours, dessine le diagramme et explique les erreurs avec des indices. Notre règle d'or : l'IA lit et rédige ; c'est le code Python qui décide. » |
| 1:05 - 2:20 | Onglet **1. Audit**, méthode Merise - MCD, coller `exemples/merise_bibliotheque.txt`, puis **Lancer l'audit** ; montrer M7 ; ouvrir **4. MLD & SQL** | « Pour le hackathon, nous avons choisi un MVP : le MCD Merise avec son passage au MLD et au SQL, et trois diagrammes UML : classes, cas d'utilisation, séquence. Démonstration côté Merise : l'audit signale M7, parce que la clé étrangère id_adherent est dessinée dans Livre. C'est la règle M7 qui l'a trouvée, pas l'IA. Dans l'onglet 4, chaque entité devient une table ; l'association Emprunter devient une table de jonction. Le SQL est une proposition à vérifier. » |
| 2:20 - 3:30 | Retour **1. Audit**, méthode UML, type **classes**, coller `exemples/uml_bibliotheque.txt`, **Lancer l'audit**. Montrer U6, puis **Corriger avec le mentor** | « Passons en UML. L'audit détecte U6 : date_emprunt est placée dans Livre alors qu'elle dépend du couple Livre-Adherent. On clique sur Corriger avec le mentor. L'agent montre une seule erreur : d'abord une question pour réfléchir, puis un indice plus précis. La solution complète arrive après deux essais ou sur demande. Il demande ensuite d'expliquer avec ses mots, puis range la notion comme maîtrisée ou à revoir. C'est une boucle pédagogique, pas un chatbot qui donne la réponse. » |
| 3:30 - 4:10 | Ouvrir **3. Diagramme** ; montrer le sélecteur de type ; ouvrir un modèle de cas d'utilisation si le temps le permet | « Le même parcours existe pour le diagramme de cas d'utilisation et le diagramme de séquence. Le sélecteur propose les trois types du MVP. L'onglet 3 affiche le diagramme Mermaid ; pour les cas d'utilisation, les acteurs sont dessinés en stick figures. Les anciens onglets techniques sont maintenant repliés : Modèle JSON dans l'onglet 1, Bilan dans l'onglet 2. » |
| 4:10 - 4:35 | Écran d'accueil ou page du projet | « Nous avons 222 tests automatiques pour sécuriser les règles. Le reste est en perspective : les autres types de diagrammes UML, le diagramme de timing ou l'import de fichiers Word. NEXORA aide à comprendre ; il ne remplace pas le professeur. » |
| 4:35 - 4:45 | Logo ou écran titre | « L'IA lit, le code décide, l'étudiant comprend. Merci. » |

## Phrases à bien articuler

- « L'IA extrait et rédige ; le code Python décide. »
- « 34 codes de règles pour le MVP, dont U6/M7 pour les clés étrangères. »
- « Une erreur à la fois, quatre niveaux d'indice. »
- « Le reste est en perspective. »

## Checklist juste avant d'enregistrer

- [ ] Serveur 7860 relancé, page rechargée.
- [ ] Onglet 1. Audit ouvert, texte d'accueil vierge ou exemple choisi.
- [ ] Les exemples sont prêts : `exemples/merise_bibliotheque.txt` et
      `exemples/uml_bibliotheque.txt`.
- [ ] Notifications coupées, aucun message WhatsApp à l'écran.
- [ ] Onglets du navigateur fermés, aucune clé visible, taille de police lisible.
- [ ] Micro testé ; pas de musique forte derrière la voix.
- [ ] Chronomètre lancé.
- [ ] Le chrono total ne dépasse pas 5:00 (viser 4:45).

## Ordre de travail ce soir

1. Lire le script à voix haute et le raccourcir (30 minutes).
2. Répéter une fois sans enregistrer (10 minutes).
3. Enregistrer la vidéo (20 minutes).
4. Écouter au casque tout le fichier ; vérifier noms, durée et son.
5. Exporter en MP4, puis le partager selon la consigne du professeur.

## Si l'extraction par IA échoue pendant l'enregistrement

Ne pas montrer l'erreur : arrêter, couper au montage et refaire la séquence.
En plan B, coller un **modèle JSON** valide à la place de l'énoncé puis cliquer
sur Lancer l'audit : les règles Python et le diagramme fonctionnent sans appel
d'IA. Le rapport déterministe reste disponible en cas de panne du fournisseur.

## Après la vidéo : questions probables

- **Pourquoi pas ChatGPT ?** Le verdict doit être reproductible : il vient des
  règles Python, pas du modèle de langage.
- **Où l'IA intervient-elle ?** Extraction de l'énoncé, reformulation du
  rapport, explication en mode mentor.
- **Que valide le projet ?** Un MCD et trois diagrammes UML : classes, cas
  d'utilisation, séquence. Le reste est en perspective.
- **Comment savez-vous que c'est fiable ?** 222 tests, sans réseau.
- **Combien de règles ?** 34 pour le MVP ; le moteur en contient 72, dont 38
  sont en perspective.
- **Et si l'extraction se trompe ?** On édite le JSON dans l'onglet 1, puis
  « Valider le modèle et vérifier ».
