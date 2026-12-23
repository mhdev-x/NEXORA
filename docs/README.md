# Documentation NEXORA

| Document | Ce qu'il contient |
|---|---|
| [NEXORA_documentation_equipe.docx](NEXORA_documentation_equipe.docx) | **documentation Word complète pour l’équipe** : parcours, architecture, règles, corrections, soutenance |
| [../README.md](../README.md) | présentation, installation, lancement, structure, équipe |
| [mvp.md](mvp.md) | **périmètre MVP du hackathon** et ce qui est en perspective |
| [conception.md](conception.md) | cas d'utilisation, architecture, séquence, états, flux autonome |
| [architecture.md](architecture.md) | détail des modules, contrats, gestion des pannes |
| [regles.md](regles.md) | les règles du diagramme de classes et de Merise, gravités, heuristiques |
| [autres-diagrammes.md](autres-diagrammes.md) | cas d'utilisation, séquence, états, activité, objets, communication, composants, déploiement : schémas, règles, Mermaid |
| [guide-utilisation.md](guide-utilisation.md) | installation pas à pas, modes, dépannage |
| [presentation-classe.md](presentation-classe.md) | **présentation de classe du mercredi** : l’équipe et le choix du projet, 2 min 30, sans démo |
| [NEXORA_presentation_classe.docx](NEXORA_presentation_classe.docx) | fiche Word de la présentation de classe |
| [NEXORA_questions_reponses_jury.docx](NEXORA_questions_reponses_jury.docx) | 20 questions-réponses Word pour préparer l’oral devant le jury |
| [NEXORA_questions_pieges_jury.docx](NEXORA_questions_pieges_jury.docx) | 25 questions pièges très exigeantes, avec réponses honnêtes et une liste de phrases à ne pas dire |
| [NEXORA_comprendre_le_code_pour_le_jury.docx](NEXORA_comprendre_le_code_pour_le_jury.docx) | guide Word du code : trajet d’un énoncé, six fonctions, une fonction par membre |
| [NEXORA_le_code_de_A_a_Z.docx](NEXORA_le_code_de_A_a_Z.docx) | guide Word complet du code : sept modules, données, règles, audit, mentor, tests |
| [presentation-orale.md](presentation-orale.md) | **script de la présentation devant le jury (jeudi) de 5 à 7 minutes**, répartition des voix et questions |
| [NEXORA_presentation_orale.pptx](NEXORA_presentation_orale.pptx) | 8 diapositives pour la version jury (notes de l’orateur incluses) |
| [NEXORA_presentation_orale.docx](NEXORA_presentation_orale.docx) | **cahier de préparation Word de la version jury** : script 6:30, répartition des voix, checklist et Q&A |
| [NEXORA_presentation_orale_3_membres.docx](NEXORA_presentation_orale_3_membres.docx) | version de secours Word à trois voix (absence du L3, après accord du professeur) |
| [NEXORA_presentation_orale_3_membres.pptx](NEXORA_presentation_orale_3_membres.pptx) | version de secours des 8 diapositives, notes réattribuées au capitaine |
| [demo.md](demo.md) | plan de démo de 5 minutes, checklist, sujets de secours |
| [tests.md](tests.md) | les 266 tests, comment en ajouter |
| [benchmark](../benchmark/) | les 20 énoncés, le script et le résultat daté de la mesure de fiabilité |
| [corrections.md](corrections.md) | ce qui a été corrigé depuis la première ébauche |
| [cours-verifies.md](cours-verifies.md) | ce que les cours ont fait changer dans les règles |
| [reference/](reference/) | les documents originaux de l'équipe (cahier v4.0, guide…) |

## Par où commencer (parcours conseillé)

1. **Comprendre le projet en 5 minutes** : la section « Ce que l'agent sait faire »
   du [README](../README.md), puis [mvp.md](mvp.md).
2. **Voir comment on l'utilise** : [guide-utilisation.md](guide-utilisation.md),
   puis [demo.md](demo.md) et [presentation-orale.md](presentation-orale.md).
3. **Comprendre qui fait quoi** : [architecture.md](architecture.md) et
   [conception.md](conception.md).
4. **Comprendre le juge Python** : [regles.md](regles.md), puis [tests.md](tests.md)
   pour vérifier que tout est reproductible.
5. **Tout relire tranquillement** : le
   [document Word d'équipe](NEXORA_documentation_equipe.docx), qui reprend le
   parcours, l'architecture, les règles, les corrections et la préparation de
   la soutenance avec des encadrés « EN CLAIR ».

## En une phrase

L'IA transforme la description en JSON ; `rules.py` décide ce qui est faux
(U1–U11, M1–M9, UC1–UC6, SQ1–SQ8, ET1–ET6, AC1–AC7) ; `agent.py` conduit la session ; `app.py` affiche.
