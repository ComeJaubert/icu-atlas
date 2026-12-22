#!/usr/bin/env python3
"""Liste les travaux nécessaires sans déduire une stratégie ou un jugement clinique."""
import argparse
import json
from collections import Counter

from lib_recherches import strategies
from lib_notes import read_table


def etat():
    publications = read_table('publications')[1]
    questions = [q for q in read_table('questions')[1] if q.get('etat_question') not in ('fusionnee','abandonnee')]
    candidates = read_table('liens_candidats')[1]
    links = read_table('publication_question')[1]
    specs = strategies(questions)
    linked = {l['question_id'] for l in links}
    by_pub = Counter(l['pub_id'] for l in links)
    return {
        'liens_candidats_a_examiner': [c['pub_id']+'/'+c['question_id'] for c in candidates if c['etat'] in ('propose','a_reexaminer')],
        'rattachements_sans_interpretation': [l['pub_id']+'/'+l['question_id'] for l in links if l.get('etat_lien')=='a_evaluer'],
        'publications_a_trier': [p['pub_id'] for p in publications if p['statut_tri'] == 'a_trier'],
        'publications_documentation_insuffisante': [p['pub_id'] for p in publications if p['statut_tri'] == 'indetermine'],
        'publications_retenues_sans_question': [p['pub_id'] for p in publications if p['statut_tri'] == 'retenu' and not by_pub[p['pub_id']]],
        'strategies_a_evaluer': [qid for qid, spec in specs.items() if not spec['validee']],
        'questions_a_ranger': [q['question_id'] for q in questions if not q['thematique']],
        'questions_sans_requete': [q['question_id'] for q in questions if q['question_id'] not in specs],
        'questions_avec_publications_sans_statut': [q['question_id'] for q in questions if q['question_id'] in linked and not q['statut']],
        'questions_sans_publication': [q['question_id'] for q in questions if q['question_id'] not in linked],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)
    report = etat()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for key, ids in report.items():
            print('%s : %d' % (key.replace('_', ' '), len(ids)))
            if ids:
                print('  ' + ', '.join(ids))
    return 0


if __name__ == '__main__':
    from lib_execution import database_lock
    with database_lock():
        main()
