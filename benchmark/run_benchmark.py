"""Mesure de fiabilité NEXORA sur 20 énoncés (vrai LLM).

Usage : .venv/bin/python benchmark/run_benchmark.py
Écrit benchmark/resultats-2026-12-23.json et affiche le tableau.
"""
from __future__ import annotations
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import agent
import llm

ENTREE = Path(__file__).with_name('enonces.json')
SORTIE = Path(__file__).with_name('resultats-2026-12-23.json')


def main():
    enonces = json.loads(ENTREE.read_text(encoding='utf-8'))
    resultats = []
    debut = time.time()
    for index, cas in enumerate(enonces, 1):
        attendu = set(cas.get('attendu') or [])
        t0 = time.time()
        erreur = ''
        obtenu = set()
        modele = ''
        try:
            res = agent.audit_automatique(cas['enonce'], cas['methode'], cas['niveau'])
            obtenu = {e.get('code') for e in res.get('erreurs', []) if e.get('code')}
            modele = llm.DERNIER_MODELE
        except Exception as e:  # on garde l'échec dans le tableau
            erreur = f'{type(e).__name__} : {str(e)[:400]}'
        trouve = sorted(attendu & obtenu)
        manque = sorted(attendu - obtenu)
        invente = sorted(obtenu - attendu)
        ligne = {
            'id': cas['id'], 'methode': cas['methode'], 'niveau': cas['niveau'],
            'attendu': sorted(attendu), 'obtenu': sorted(obtenu),
            'trouves': trouve, 'manques': manque, 'inventes': invente,
            'succes': not manque and not invente and not erreur,
            'modele': modele, 'secondes': round(time.time() - t0, 1), 'erreur': erreur,
        }
        resultats.append(ligne)
        print(f"[{index:02d}/{len(enonces)}] {cas['id']} {cas['methode']:6s} "
              f"attendu={sorted(attendu)} obtenu={sorted(obtenu)} "
              f"manque={manque} invente={invente} erreur={erreur or '-'} "
              f"({ligne['secondes']}s)", flush=True)

    resumes = []
    total_attendus = sum(len(r['attendu']) for r in resultats)
    total_trouves = sum(len(r['trouves']) for r in resultats)
    total_inventes = sum(len(r['inventes']) for r in resultats)
    total_manques = sum(len(r['manques']) for r in resultats)
    succes = sum(1 for r in resultats if r['succes'])
    modele = next((r['modele'] for r in resultats if r.get('modele')), '')
    sortie = {
        'date': '2026-12-23', 'modele': modele,
        'nb_enonces': len(resultats), 'succes_exacts': succes,
        'codes_attendus': total_attendus, 'codes_trouves': total_trouves,
        'codes_manques': total_manques, 'codes_inventes': total_inventes,
        'duree_secondes': round(time.time() - debut, 1), 'resultats': resultats,
    }
    SORTIE.write_text(json.dumps(sortie, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('\nRESUME', {k: v for k, v in sortie.items() if k != 'resultats'}, flush=True)


if __name__ == '__main__':
    main()
