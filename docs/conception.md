# Conception - diagrammes du projet (cahier §21)

Les diagrammes sont écrits en Mermaid, GitHub les affiche directement.

## 1. Cas d'utilisation

```mermaid
flowchart LR
    Etudiant["Étudiant"]
    Jury["Jury (démonstration)"]

    subgraph SYS["Agent Mentor de Conception"]
        UC1(("Choisir la méthode et le niveau"))
        UC2(("Décrire un sujet ou un modèle"))
        UC3(("Lancer un audit autonome"))
        UC4(("Corriger le modèle JSON"))
        UC5(("Demander un indice"))
        UC6(("Expliquer sa compréhension"))
        UC7(("Voir le bilan et le diagramme"))
    end

    Etudiant --> UC1
    Etudiant --> UC2
    Etudiant --> UC3
    Etudiant --> UC4
    Etudiant --> UC5
    Etudiant --> UC6
    Etudiant --> UC7
    Jury -.-> UC3
    Jury -.-> UC7
```

## 2. Architecture - les fichiers et leurs dépendances

```mermaid
classDiagram
    direction LR

    class App {
        <<module>>
        app.py
        +creer_interface()
        +texte(contenu)
        +demo
    }
    class Agent {
        <<module>>
        agent.py
        +audit_automatique()
        +nouvelle_session()
        +envoyer_message()
        +valider_modele()
        +repondre()
    }
    class Outils {
        <<module>>
        outils.py
        +extraire_modele()
        +verifier_modele()
        +donner_indice()
        +chercher_dans_documents()
        +dessiner_diagramme()
        +proposer_tables()
    }
    class Llm {
        <<module>>
        llm.py
        +appeler_llm()
    }
    class Rules {
        <<module>>
        rules.py
        +verifier_uml()
        +verifier_merise()
    }
    class Prompts {
        <<module>>
        prompts.py
        PROMPT_SYSTEME
        CONSIGNE_EXTRACTION
    }
    class Hints {
        <<fichier>>
        hints.json
        4 niveaux par règle
    }
    class Documents {
        <<dossier>>
        documents/
        cours .md
    }

    App --> Agent : audit_automatique() / envoyer_message()
    App --> Outils : dessiner_diagramme() (affichage)
    App --> Llm : nom du modèle qui répond
    Agent --> Outils : extraire, vérifier, dessiner
    Agent --> Llm : appeler_llm()
    Agent --> Prompts : instructions
    Outils --> Llm : appeler_llm()
    Outils --> Rules : verifier_uml / verifier_merise
    Outils --> Hints : donner_indice()
    Outils --> Documents : chercher_dans_documents()
    Rules --> Hints : message_technique
```

## 3. Comportement - un tour de dialogue mentor

```mermaid
sequenceDiagram
    actor E as Étudiant
    participant A as app.py
    participant G as agent.py
    participant O as outils.py
    participant L as llm.py
    participant R as rules.py

    E->>A: écrit une correction
    A->>G: envoyer_message(session, texte)
    G->>O: extraire_modele(texte, methode, modele_courant)
    O->>L: appeler_llm(messages, json_mode=True)
    L-->>O: JSON du modèle corrigé
    O-->>G: modèle pivot normalisé
    G->>O: verifier_modele(modele)
    O->>R: verifier_uml / verifier_merise
    R-->>O: constats
    O-->>G: liste des erreurs triées

    alt l'erreur courante a disparu
        G-->>E: « Explique-moi avec tes mots pourquoi c'était nécessaire »
    else l'erreur est toujours présente
        G->>O: donner_indice(code, niveau + 1)
        G-->>E: question + indice du niveau suivant
    end

    G-->>A: réponse + session mise à jour
    A-->>E: chat, JSON, diagramme
```

## 4. Comportement - les cinq états de la session

```mermaid
stateDiagram-v2
    [*] --> CLARIFIER
    CLARIFIER --> CLARIFIER : questions / réponses
    CLARIFIER --> MODELISER : l'étudiant a répondu
    MODELISER --> VERIFIER : clic « Valider le modèle et vérifier »
    VERIFIER --> MENTORER : au moins un constat
    VERIFIER --> BILAN : aucun constat
    MENTORER --> MENTORER : erreur toujours là (indice +1)
    MENTORER --> MENTORER : erreur corrigée puis explication
    MENTORER --> BILAN : plus aucune erreur
    BILAN --> [*]

    note right of MENTORER
      audit_automatique ne passe pas par CLARIFIER :
      il fait tout seul puis son rapport invite à MENTORER.
    end note
```

## 5. Le flux du mode autonome (audit_automatique)

```mermaid
flowchart TD
    D["Description de l'étudiant"] --> X["extraire_modele()<br/>l'IA transforme le texte en JSON pivot"]
    X --> Q{"Modèle vide ?"}
    Q -- oui --> P["plan de départ : questions, sans donner les classes"]
    Q -- non --> V["verifier_modele()<br/>rules.py - Python déterministe"]
    V --> G["dessiner_diagramme()<br/>Mermaid, depuis le JSON"]
    V --> I["pour chaque erreur :<br/>donner_indice(1), donner_indice(2),<br/>chercher_dans_documents()"]
    G --> R["rapport<br/>modèle, diagramme, erreurs, indices,<br/>extraits, hypothèses, invitation mentor"]
    I --> R
    R --> S[("modele, erreurs, diagramme,<br/>rapport, journal, hypotheses")]
```

## 6. Données - le JSON pivot

Le contrat complet est dans le cahier §7. Extrait :

```json
{
  "methode": "uml",
  "classes": [
    {"nom": "Client", "abstraite": false, "parent": null,
     "attributs": [{"nom": "nom", "type": "String"}]}
  ],
  "associations": [
    {"nom": "passe", "type": "association",
     "extremites": [
       {"classe": "Client", "multiplicite": "1", "role": "client"},
       {"classe": "Commande", "multiplicite": "0..*", "role": "commandes"}
     ],
     "classe_association": null}
  ]
}
```

Les valeurs normalisées sont celles du cahier :

- méthodes : `uml` ou `merise` ;
- types d'attributs UML : `String`, `Integer`, `Float`, `Boolean`, `Date` ;
- multiplicités UML : `1`, `0..1`, `*`, `0..*`, `1..*`, `n`, `n..m` ;
- cardinalités Merise : `0,1`, `1,1`, `0,N`, `1,N` ;
- type d'association : `association`, `composition`, `agregation`.

Le schéma dépend du type de diagramme UML (`type_diagramme` : `classes` par
défaut, `cas_utilisation`, `sequence`, `etats` ou `activite`). Les schémas
des autres diagrammes, leurs règles UC/SQ/ET/AC et leurs exemples Mermaid sont
décrits dans [autres-diagrammes.md](autres-diagrammes.md).

`hints.json` a aussi un format imposé : pour chaque code U1–U11, UC1–UC6,
SQ1–SQ8, ET1–ET6, AC1–AC7, OBJ1–OBJ5, COM1–COM7, CMP1–CMP6, DEP1–DEP7
et M1–M9,
`message_technique` + `niveau_1`, `niveau_2`, `niveau_3`, `niveau_4`.

## 7. Données - la mémoire de session

| Clé | Rôle |
|---|---|
| `methode` | `uml` ou `merise` |
| `niveau_etudiant` | `L1`, `L2` ou `L3` |
| `etat` | CLARIFIER, MODELISER, VERIFIER, MENTORER, BILAN |
| `modele` | le modèle pivot courant (ou `None`) |
| `erreurs` | les constats de `verifier_modele` |
| `niveau_indice` | clé d'erreur → niveau courant (1 à 4) |
| `essais` | clé d'erreur → nombre d'échecs |
| `notions_maitrisees` | notions que l'étudiant a expliquées |
| `notions_a_revoir` | notions à retravailler |
| `nb_indices_utilises` | compteur pour le bilan |
| `historique` | les dix derniers messages (rôle + contenu) |
| `journal` | les phrases du journal d'actions du mode autonome |

Quelques clés internes préfixées `_` servent au dialogue (sujet, questions
posées, compréhension en attente). Elles ne changent aucun contrat.

## 8. Tests

`tests_data/modeles_tests.json` : un modèle correct par méthode + des
modèles faux avec les codes attendus. `tests_rules.py` les passe dans
`outils.verifier_modele`. Voir [tests.md](tests.md).
