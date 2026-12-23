# Tests

## Lancer les tests

```bash
cd NEXORA
python -m pytest -q
```

Résultat attendu : **266 tests passent** en moins d'une seconde, **sans clé
d'API et sans réseau**.

| Fichier | Tests | Ce qu'il vérifie |
|---|---:|---|
| `tests_rules.py` | 78 | les règles U1–U11 / M1–M9, le format des constats, les multiplicités et cardinalités, `hints.json`, Mermaid, Module B (`proposer_tables` + SQL) |
| `tests_agent.py` | 53 | la boucle d'états, `audit_automatique`, la comparaison à l'énoncé, la boucle d'agent, la classification des questions, la suppression protégée, le jury virtuel, la mémoire de session et l'extraction simulée |
| `tests_llm.py` | 17 | ordre des fournisseurs, nouveaux fournisseurs optionnels, `FOURNISSEUR`, bascule, erreurs, repli JSON |
| `tests_acces_niveaux.py` | 10 | en L1, UML est refusé et l'interface bascule sur Merise - MCD ; en L2/L3, UML est autorisé |
| `tests_autres_diagrammes.py` | 66 | cas d'utilisation (UC1–UC6, associations et stéréotype communicate), séquence (SQ1–SQ8), états (ET1–ET6), activité (AC1–AC7) : modèles, normalisation, Mermaid, audit |
| `tests_diagrammes_avances.py` | 42 | objets (OBJ1–OBJ5), communication (COM1–COM7), composants (CMP1–CMP6), déploiement (DEP1–DEP7) : modèles corrects/faux, normalisation, Mermaid, audit |

`pytest.ini` déclare `python_files = tests_*.py test_*.py` : le cahier impose
le nom `tests_rules.py` (au pluriel), que pytest ne découvrirait pas avec
son motif par défaut.

## Les modèles de test

`tests_data/modeles_tests.json` a cette forme :

```json
{
  "uml": {
    "correct": { … un modèle UML correct … },
    "faux": [
      {"nom": "uml_sans_multiplicite", "attendu": ["U4"], "modele": { … }},
      {"nom": "uml_cle_etrangere", "attendu": ["U9"], "modele": { … }},
      {"nom": "uml_date_emprunt_dans_livre", "attendu": ["U6"], "modele": { … }}
    ]
  },
  "merise": { "correct": { … }, "faux": [ … ] }
}
```

Pour chaque méthode :

- 1 modèle **correct** : aucun constat (ni erreur, ni avertissement) ;
- des modèles **faux** avec la liste `attendu` des codes.

Les autres diagrammes UML ont leurs modèles corrects et faux dans
`tests_autres_diagrammes.py` : les fabriques `CAS_UTILISATION`, `SEQUENCE`,
`ETATS` et `ACTIVITE`, puis une trentaine de variantes fausses, une par code.

Les trois modèles faux exigés par le cahier (§8) sont :

| Méthode | Modèle faux | Code attendu |
|---|---|---|
| UML | sans multiplicité | U4 |
| UML | `id_client` dans `Commande` | U9 |
| UML | `date_emprunt` dans `Livre` | U6 |
| Merise | entité sans identifiant | M1 |
| Merise | patte sans cardinalité | M4 |
| Merise | `id_client` dans `Commande` | M7 |

D'autres modèles faux couvrent U1, U2, U3, U5, U7, U8, U11 et M2, M3, M5, M6, M8, M9.
U10 (optionnelle) est testée en mettant `EXIGER_IDENTIFIANT = True` pendant
le test.

## Idées de tests et pièges

- Les tests **n'appellent jamais un vrai fournisseur** : `llm.appeler_llm` est
  remplacé par une fonction qui lève une erreur ou qui rend une réponse
  fabriquée (`extraction simulée`).
- `tests_llm.py` remplace seulement `_appeler_un_fournisseur`.
- Les tests vérifient aussi que le **rapport** est dans l'ordre du cahier
  (modèle, diagramme, erreurs, extraits, hypothèses, mentor), qu'il ne
  contient pas le niveau 4 sans demande explicite, et qu'il le contient
  quand on le demande.
- Le mode mentor est testé en simulant la correction : on remplace
  `outils.extraire_modele` par un retour du modèle corrigé.
- `tests_rules.py` vérifie qu'un modèle correct ne déclenche **aucun constat**.

## Tests des autres diagrammes UML

`tests_autres_diagrammes.py` vérifie les 27 codes UC1–UC6, SQ1–SQ8, ET1–ET6
et AC1–AC7. `tests_diagrammes_avances.py` vérifie les 25 codes OBJ1–OBJ5,
COM1–COM7, CMP1–CMP6 et DEP1–DEP7. Chaque code a au moins un modèle faux ;
les huit modèles corrects ne déclenchent aucun constat. On y teste aussi la
normalisation du `type_diagramme`, la conservation du type dans l'audit et la
session, le début du code Mermaid pour chaque type, et le refus du Module B
hors classes.
Aucun test n'appelle le fournisseur : `llm.appeler_llm` est remplacé par
une fonction qui refuse.

## Ajouter un test pour une nouvelle règle

1. Ajouter le modèle faux et son `attendu` dans `tests_data/modeles_tests.json`.
2. Vérifier que le code apparaît dans `rules.CODES_UML` / `CODES_MERISE`, ou dans `regles_autres_uml.py` pour UC/SQ/ET/AC.
3. Ajouter le texte `message_technique` et les 4 niveaux dans `hints.json`.
4. Lancer `python -m pytest -q`.

## Test manuel de la démo (avant le jury)

```bash
python app.py
```

1. Charger un exemple de `exemples/` dans le mode autonome, lancer l'audit.
2. Vérifier le journal qui se remplit, le rapport, le diagramme et le plan B.
3. Cliquer sur « Passer en mode mentor », proposer une correction, répondre à
   la question de compréhension, lire le bilan.
4. Couper la connexion : message clair, pas de page de traceback.
5. Vérifier que `python -m pytest -q` passe toujours sur l'autre ordinateur.
