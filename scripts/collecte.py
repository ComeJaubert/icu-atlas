#!/usr/bin/env python3
"""Collecte séquentielle. Cascade de rattachement automatique après chaque import ; aucun commit ni push."""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from lib_execution import database_lock, run_locked
from lib_notes import ROOT, read_table


def configured_sources():
    path=Path(ROOT)/'config/sources_automatiques.json'
    return json.loads(path.read_text()).get('sources',[]) if path.exists() else []


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', action='append', default=[], help='Manifeste question–bibliographie à importer avant la veille ; répétable.')
    parser.add_argument('--sans-sources', action='store_true', help='Désactiver explicitement les sources configurées pour ce passage.')
    parser.add_argument('--sources-seulement', action='store_true', help='Traiter seulement les manifestes --source, sans collecte générale.')
    parser.add_argument('--pubmed-sources-depuis', type=dt.date.fromisoformat, help='Compléter les imports sources par PubMed depuis cette date.')
    parser.add_argument('--lecture-pico', action='store_true', help='Lecture sémantique externe limitée aux trois publications autorisées du pilote.')
    parser.add_argument('--rattacher-publications', action='store_true', help='Compatibilité : les nouveaux lots sont désormais traités automatiquement.')
    parser.add_argument('--jours', type=int, default=7)
    parser.add_argument('--global', dest='global_scope', action='store_true', help='Ajouter la veille générale au pilote.')
    refs = parser.add_mutually_exclusive_group()
    refs.add_argument('--references', dest='references', action='store_true', help='Explorer les bibliographies (activé par défaut).')
    refs.add_argument('--sans-references', dest='references', action='store_false', help='Ne pas explorer les bibliographies pour ce passage.')
    parser.set_defaults(references=True)
    parser.add_argument('--bibliometrie', action='store_true', help='Actualiser les publications retenues éligibles.')
    parser.add_argument('--paysage', action='store_true', help='Actualiser aussi le paysage (cache 30 jours).')
    parser.add_argument('--organiser', action='store_true', help='Appeler le panel uniquement pour les questions à ranger.')
    args = parser.parse_args(argv)
    if not args.source and not args.sans_sources:
        args.source=configured_sources()
    if (args.sources_seulement or args.pubmed_sources_depuis) and not args.source:
        parser.error('Ces options exigent au moins un --source.')
    if args.jours < 1:
        parser.error('--jours doit être positif')
    scripts = os.path.join(ROOT, 'scripts')
    def run(script, *options):
        print('→ ' + script, flush=True)
        run_locked([sys.executable, os.path.join(scripts, script), *options], cwd=ROOT, check=True)
    with database_lock():
        run('schema_base.py', '--check')
        for manifest in args.source:
            options = ['--depuis', str(args.pubmed_sources_depuis)] if args.pubmed_sources_depuis else []
            run('pipeline_source.py', manifest, *options)
        if args.sources_seulement:
            print('Imports documentaires terminés ; site reconstruit localement.')
            return 0
        run('recherches.py', '--check')
        run('veille_pubmed.py', str(args.jours), *(['--global'] if args.global_scope else []))
        run('notices_pubmed.py')
        run('verify_pubmed.py')
        run('fetch_ct.py')
        if args.references:
            run('collecter_references.py', '--appliquer')
        if args.bibliometrie:
            run('bibliometrie.py')
        if args.paysage or dt.date.today().day <= 7:
            run('paysage_pubmed.py')
        pending = [q['question_id'] for q in read_table('questions')[1] if not q['thematique']]
        if args.organiser and pending:
            run('panel_agents.py', '--questions', ','.join(pending), '--appliquer')
        run('gerer_questions.py', '--appliquer')
        if args.lecture_pico:
            run('pico_semantique.py', '--publications', 'GORDON-2016,ALHAZZANI-2013,CHAUDHURI-2021', '--limite', '3', '--completer-ambigus', '--appliquer')
        run('build.py')
        run('etat_base.py')
    print('Collecte terminée ; site reconstruit localement. Publication séparée.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
