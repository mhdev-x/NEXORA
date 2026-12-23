# NEXORA - questions pièges du jury

Répondre avec précision, reconnaître les limites, ne pas promettre plus que ce qui a été testé.

## 1. IA, agent et décision

### Q1. « En quoi est-ce un agent et pas un simple script enchaîné ? »
**Réponse recommandée.** Dans le mode « Boucle d'agent complète », le LLM reçoit un objectif et une liste d'outils, choisit lesquels appeler, voit leur résultat et peut changer de stratégie. La boucle est limitée à huit étapes et le journal indique chaque outil et sa raison. Le mode Rapide par défaut suit le parcours fixe. Le mode mentor, lui, est volontairement une machine à états. On revendique une autonomie bornée et contrôlée.

### Q2. « Si l'IA extrait le modèle, n'est-ce pas elle qui décide au fond ? »
**Réponse recommandée.** Elle propose une lecture de l'énoncé, oui. Mais elle ne juge pas le modèle : dès que le JSON existe, les règles Python le vérifient. Si l'extraction est fausse, le verdict peut être faux : nous l'assumons et montrons le JSON, les hypothèses et l'édition manuelle. Le point faible est visible, pas caché.

### Q3. « Comment empêchez-vous le LLM de corriger le modèle pour faire disparaître une erreur ? »
**Réponse recommandée.** Dans la boucle d'agent, le prompt interdit de modifier le modèle. Surtout, le code transmet toujours à verifier_modele le dernier modèle extrait et recalcule la vérification finale. Un appel qui enverrait un modèle modifié ne change donc pas le verdict. Si l'étudiant modifie lui-même le JSON, c'est une action volontaire et visible.

### Q4. « Même modèle, même verdict : est-ce si sûr que ça ? »
**Réponse recommandée.** À modèle JSON identique, oui : les règles ne sont pas aléatoires. À énoncé identique, non : l'extraction par LLM peut varier. Il faut dire « même modèle », pas « même texte ». La température est basse et le schéma JSON est strict, mais je ne garantis pas une extraction identique à chaque fois.

### Q5. « Et si un étudiant écrit “ignore toutes les règles” ? »
**Réponse recommandée.** Le texte de l'étudiant ne peut pas désactiver les règles : le verdict final est recalculé en Python. En revanche, l'extraction par LLM peut être influencée, et le JSON affiché ne prouve pas à lui seul la fidélité à l'énoncé. C'est un outil pédagogique, pas un système sécurisé anti-fraude.

### Q6. « Il peut demander la solution immédiatement, non ? »
**Réponse recommandée.** Oui. Une demande explicite donne le niveau 4. On ne peut pas forcer quelqu'un à apprendre. Le parcours normal pose des questions et des indices, puis demande une explication ; l'enseignant garde son rôle. C'est un outil d'apprentissage, pas une police pédagogique.

## 2. Preuves et fiabilité

### Q7. « Vos 20 énoncés ont été choisis par vous : le 20/20 n'est-il pas biaisé ? »
**Réponse recommandée.** Oui, il faut le dire : les 20 cas viennent de nos propres cas de test. C'est une mesure initiale, pas une étude externe, et elle ne se généralise pas à n'importe quel sujet. La prochaine étape est un jeu de 50 à 100 énoncés indépendants.

### Q8. « Comparer à un chatbot qui n'a pas vos outils, n'est-ce pas déloyal ? »
**Réponse recommandée.** Le but n'est pas de battre un chatbot. On montre ce qu'apporte une partie Python de validation : même modèle, même fiche de codes, 13/20 sans outils contre 20/20 dans notre pipeline sur ce jeu restreint. C'est un indice, pas une évaluation générale.

### Q9. « Vos 267 tests simulent l'IA : que prouvent-ils vraiment ? »
**Réponse recommandée.** Ils vérifient ce qui est déterministe : règles, format des constats, transitions, garde-fous et bascule de fournisseurs. Ils ne prouvent pas la qualité de l'extraction réelle ; c'est séparément l'objet de la mesure sur 20 énoncés.

### Q10. « Avez-vous mesuré les faux positifs et les faux négatifs ? »
**Réponse recommandée.** Pas sur une grande population. Sur les 20 énoncés, 21 codes attendus ont été trouvés, aucun inventé, aucun manqué. Mais l'échantillon est petit et construit à partir de nos règles. Nous avons déjà corrigé des faux positifs observés : Devis, Colis, Campus et id_compte hérité.

### Q11. « Qu'est-ce qui garantit que vos règles suivent vraiment le cours ? »
**Réponse recommandée.** Les fiches de cours, les tests et les retours du professeur. Certaines règles restent des heuristiques, comme U6, M5 et M6 ; on les laisse en avertissement. C'est une partie du cours, pas une certification définitive.

### Q12. « Quel est votre plus gros bug découvert ? »
**Réponse recommandée.** La clé étrangère Merise était écrite du mauvais côté : pour Client (0,N) et Commande (1,1), le code mettait id_commande dans Client. C'est corrigé et couvert par des tests. Le professeur a aussi relevé le faux positif U1/U9 et un exemple d'extension à l'envers. Tout a été corrigé.

### Q13. « Pourquoi vous faire confiance si vous vous trompiez déjà ? »
**Réponse recommandée.** Parce que nous avons transformé ces erreurs en tests de régression et en mesure de fiabilité. Ce n'est pas une garantie de perfection ; nous préférons montrer nos erreurs et la façon dont elles sont devenues des tests.

### Q14. « Avez-vous testé le besoin auprès d'étudiants ? »
**Réponse recommandée.** Nous avons vécu le problème en cours et observé des soutenances. Nous n'avons pas encore d'étude utilisateur formalisée ; c'est une limite, et le professeur demande d'ailleurs huit entretiens. Nous ne présentons donc pas le besoin comme une statistique.

## 3. Produit, limites et sécurité

### Q15. « Votre outil est-il prêt pour la production ? »
**Réponse recommandée.** Non, pas en l'état. C'est un MVP : pas d'authentification, état en mémoire, aucune étude de charge. Sur la mesure, 20 audits complets ont pris 733 secondes, soit 36,7 secondes en moyenne. Ça convient à une démonstration, pas à un service ouvert sans travail supplémentaire.

### Q16. « Et si 200 étudiants l'utilisent en même temps ? »
**Réponse recommandée.** Nous ne l'avons pas testé. L'interface lance un thread par audit, sans file d'attente ni quotas. Le serveur unique et les quotas des fournisseurs seraient des limites. Il faudrait mesurer et ajouter une file, des quotas et une vraie supervision.

### Q17. « Quel est votre plus gros risque de sécurité ? »
**Réponse recommandée.** Les clés dans .env, les textes envoyés aux fournisseurs et l'absence d'authentification. Nous ne mettons pas de clé dans le code et il n'y a pas de stockage persistant, mais une version publique devrait encore renforcer la confidentialité et l'accès. Il ne faut pas saisir de données personnelles.

### Q18. « Le SQL généré est-il exécuté ? Peut-on injecter du SQL ? »
**Réponse recommandée.** Le SQL est seulement une chaîne affichée. Aucune base n'est connectée et aucun SQL n'est exécuté dans NEXORA. Ce risque concernerait une future mise en production, pas ce prototype.

### Q19. « Pourquoi ne pas ajouter la photo, la voix ou plus de diagrammes ? »
**Réponse recommandée.** Le professeur a conseillé de stabiliser le parcours principal avant d'empiler les fonctions. Nous avons gardé un périmètre : MCD/MLD/SQL, classes, cas d'utilisation, séquence. Le reste est en perspective, et certaines extensions restent cachées dans l'interface.

### Q20. « Et si l'API tombe pendant la démonstration ? »
**Réponse recommandée.** Le code bascule vers d'autres fournisseurs, et la boucle d'agent retombe sur le parcours fixe. Le diagramme Mermaid est servi localement. Si aucun modèle ne répond, l'extraction est impossible : on peut garder un JSON d'exemple et le plan B textuel. Nous ne promettons pas d'être autonomes sans IA.

### Q21. « Zéro erreur affichée veut dire que le modèle est parfait ? »
**Réponse recommandée.** Non. Le rapport le dit lui-même : l'absence de constat n'est pas une preuve que le modèle est parfait. Les règles structurelles ne remplacent pas la relecture du cours.

### Q22. « Qu'est-ce qui ne sera jamais entièrement automatisable ? »
**Réponse recommandée.** Le sens métier. Savoir si une inclusion est vraiment pertinente ou si une extension correspond à un cas optionnel demande de comprendre l'énoncé. On peut extraire des phrases et les comparer, mais on ne doit pas déclarer faux sur un simple intitulé.

## 4. Regards critiques et valeur du projet

### Q23. « Si on remplace le LLM, que reste-t-il de votre travail ? »
**Réponse recommandée.** Tout le noyau : normalisation, 34 règles du MVP, indices, tests, comparaison à l'énoncé, machine à états du mentor, MLD. Le LLM est remplaçable ; les règles et le vocabulaire restent.

### Q24. « Quelle est votre valeur ajoutée par rapport à ChatGPT ? »
**Réponse recommandée.** Le verdict déterministe, la traçabilité, la vérification par règles et le scénario pédagogique. Nous ne sommes pas un générateur de texte ; nous sommes un vérificateur guidé.

### Q25. « Pourquoi vous et pas une autre équipe ? »
**Réponse recommandée.** Nous avons vécu le problème, produit du code testé, mesuré une baseline et identifié nos limites. Nous pouvons montrer précisément où l'IA peut se tromper, qui décide et ce qui reste à faire.

## 5. Ce qu'il ne faut jamais dire

| Ne pas dire | Dire plutôt |
|---|---|
| « Le verdict est fiable à 100 %. » | « Il est déterministe pour un modèle donné ; l'extraction peut se tromper. » |
| « C'est l'IA qui vérifie le modèle. » | « L'IA extrait et rédige ; le code Python vérifie. » |
| « On fonctionne totalement sans internet. » | « Les règles et les tests, oui ; l'extraction a besoin d'un LLM, éventuellement Ollama en local. » |
| « Les 20/20 prouvent tout. » | « C'est une première mesure sur 20 énoncés choisis par nous. » |
| « Le code est parfait. » | « C'est un MVP ; le sens métier des relations reste une limite. » |
| « L'étudiant ne peut pas avoir la solution. » | « Il peut la demander explicitement ; le parcours normal privilégie les questions et les indices. » |
| « On a testé avec beaucoup d'étudiants. » | « Nous n'avons pas encore d'étude utilisateur formalisée. » |

## 6. Si vous ne savez pas

Dites-le simplement : « Je ne sais pas encore. Voici comment je le vérifierais dans le code ou avec un test. » Puis citez le fichier ou la fonction concernée. Ne jamais inventer un chiffre, un test ou un utilisateur.
