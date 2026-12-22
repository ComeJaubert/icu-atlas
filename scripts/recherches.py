#!/usr/bin/env python3
"""Contrôler la configuration ou évaluer rappel connu et échantillon de bruit.

Sans --check, crée content/recherches/latest.json. Aucun statut validé n'est
attribué automatiquement. L'échantillon doit être relu pour mesurer la précision.
"""
import json
import argparse
import datetime as dt
import os
import yaml
from lib_notes import CONFIG_DIR, ROOT, read_table, write_json
from lib_pubmed import client
from lib_recherches import load_config, strategies, discovery, groups


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evaluer', help='Calculer la précision sur un rapport dont les échantillons sont annotés pertinent: true/false.')
    parser.add_argument('--check', action='store_true', help='Contrôle local sans réseau.')
    parser.add_argument('--echantillon', type=int, default=10)
    args = parser.parse_args(argv)
    if not 1 <= args.echantillon <= 100:
        parser.error('--echantillon doit être compris entre 1 et 100')
    if args.evaluer:
        with open(args.evaluer, encoding='utf-8') as f:
            report = json.load(f)
        for entry in report['strategies']:
            sample = entry['echantillon_a_relire']
            annotations = [x['pertinent'] for x in sample if type(x.get('pertinent')) is bool]
            entry['precision'] = {'examines':len(annotations), 'total':len(sample), 'retenus':sum(annotations),
                                  'fraction':sum(annotations)/len(annotations) if annotations else None}
        write_json(os.path.abspath(args.evaluer), report)
        print('Précision recalculée sur les annotations ; aucune stratégie validée automatiquement.')
        return 0
    config = load_config()
    questions = read_table('questions')[1]
    specs = strategies(questions, config, strict=True)
    with open(os.path.join(CONFIG_DIR, 'taxonomie.yaml'), encoding='utf-8') as f:
        tax = yaml.safe_load(f)
    themes = {p['code'] for d in tax['domaines'] for p in d['problematiques']}
    if set(discovery(config))-themes:
        raise ValueError('Thématique de recherche inconnue de la taxonomie.')
    if args.check:
        print('%d thématiques, %d questions couvertes, %d stratégies ciblées distinctes.' % (len(discovery(config)), len(specs), len(groups(specs))))
        return 0
    pubs = {p['pub_id']: p for p in read_table('publications')[1]}
    links = read_table('publication_question')[1]
    entries = []
    # The broad discovery strategies are audited too, without declaring any precision from counts alone.
    candidates = [(req, qids, 'question') for req,qids in groups(specs).items()]
    candidates += [(req, [theme], 'thematique') for theme,req in discovery(config).items()]
    by_q = {q['question_id']: q for q in questions}
    for req, identifiers, level in candidates:
        relevant = set(identifiers) if level=='question' else {q['question_id'] for q in questions if q['thematique'] in identifiers or any(t in identifiers for t in q['thematiques_liees'].split('|'))}
        known = sorted({pubs[l['pub_id']]['pmid'] for l in links if l['question_id'] in relevant and pubs[l['pub_id']].get('pmid')})
        hits = client().match(req, known)
        # Sample only recent records: unlimited historical retrieval can exceed ESearch's cap.
        end = dt.date.today()
        search = client().search(req, end-dt.timedelta(days=30), end)
        sample = client().records(search['ids'][:args.echantillon])
        entries.append({'niveau': level, 'identifiants': identifiers, 'requete': req,
                        'translation_pubmed': search['translation'], 'avertissements': search['warnings'],
                        'rappel_connu': {'trouves':len(hits), 'total':len(known), 'manquants':sorted(set(known)-hits)},
                        'resultats_31_jours':search['count'], 'precision':None,
                        'echantillon_a_relire':[{'pmid':pid,'titre':n['title'],'resume':n['abstract'],'pertinent':None} for pid,n in sample.items()],
                        'validee':False})
    path = os.path.join(ROOT,'content','recherches','latest.json')
    write_json(path, {'date':str(dt.date.today()),'strategies':entries,'statistiques':client().stats})
    print(path)
    return 0


if __name__ == '__main__':
    from lib_execution import database_lock
    with database_lock():
        main()
