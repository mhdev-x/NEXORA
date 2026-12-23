"""Comparatif simple : le même LLM, sans outils Python, sur les mêmes 20 énoncés.

La consigne est constante : trouver les codes de la fiche de règles qui
s'appliquent. Le résultat est une mesure indicative, pas une vérité générale.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import llm
import rules
import outils

CAS = Path(__file__).with_name('enonces.json')
SORTIE = Path(__file__).with_name('resultats_chatbot_2026-12-23.json')
MESSAGE_SYSTEME = (
    "Tu es un correcteur de modèles UML et Merise. Pour chaque énoncé, cite tous les codes "
    "de la fiche suivante dont la règle s'applique, y compris les avertissements. "
    "Réponds uniquement par un objet JSON de la forme {\"codes\": [\"U1\"]}.\n"
    "FICHE DES CODES :\n" + "\n".join(
        f"{code} : {entree['message_technique']}" for code, entree in rules.HINTS.items()
    )
)


def main():
    cas = json.loads(CAS.read_text(encoding='utf-8'))
    resultats = []
    for i, c in enumerate(cas, 1):
        attendu = set(c['attendu'])
        t0 = time.time()
        obtenu = set()
        erreur = ''
        modele = ''
        try:
            texte, modele = llm.appeler_llm([
                {'role': 'system', 'content': MESSAGE_SYSTEME},
                {'role': 'user', 'content': c['enonce']},
            ], json_mode=True)
            donnees = outils._lire_json(texte)
            if isinstance(donnees, dict):
                obtenu = {str(x).upper() for x in donnees.get('codes', []) if str(x)}
        except Exception as e:
            erreur = f'{type(e).__name__} : {str(e)[:300]}'
        trouve, manque, invente = sorted(attendu & obtenu), sorted(attendu - obtenu), sorted(obtenu - attendu)
        ligne = {'id': c['id'], 'attendu': sorted(attendu), 'obtenu': sorted(obtenu),
                 'trouves': trouve, 'manques': manque, 'inventes': invente,
                 'succes': not manque and not invente and not erreur,
                 'erreur': erreur, 'secondes': round(time.time() - t0, 1), 'modele': modele}
        resultats.append(ligne)
        print(f"[{i:02d}/{len(cas)}] {c['id']} obt={sorted(obtenu)} manque={manque} invente={invente} {erreur or ''}", flush=True)
    sortie = {
        'date': '2026-12-23', 'modele': next((r['modele'] for r in resultats if r['modele']), ''),
        'nb_enonces': len(resultats), 'succes_exacts': sum(r['succes'] for r in resultats),
        'codes_attendus': sum(len(r['attendu']) for r in resultats),
        'codes_trouves': sum(len(r['trouves']) for r in resultats),
        'codes_manques': sum(len(r['manques']) for r in resultats),
        'codes_inventes': sum(len(r['inventes']) for r in resultats),
        'resultats': resultats,
    }
    SORTIE.write_text(json.dumps(sortie, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('RESUME', {k: v for k, v in sortie.items() if k != 'resultats'})


if __name__ == '__main__':
    main()
