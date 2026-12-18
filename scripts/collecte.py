#!/usr/bin/env python3
"""Collecte séquentielle. Pas de commit, push ni appel d'agent par défaut."""
import argparse
import datetime as dt
import os
import sys

from lib_execution import database_lock, run_locked
from lib_notes import ROOT, read_table


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jours', type=int, default=7)
    parser.add_argument('--global', dest='global_scope', action='store_true', help='Ajouter la veille générale au pilote.')
    parser.add_argument('--bibliometrie', action='store_true', help='Actualiser les publications retenues éligibles.')
    parser.add_argument('--paysage', action='store_true', help='Actualiser aussi le paysage (cache 30 jours).')
    parser.add_argument('--organiser', action='store_true', help='Appeler le panel uniquement pour les questions à ranger.')
    args = parser.parse_args(argv)
    if args.jours < 1:
        parser.error('--jours doit être positif')
    scripts = os.path.join(ROOT, 'scripts')
    def run(script, *options):
        print('→ ' + script, flush=True)
        run_locked([sys.executable, os.path.join(scripts, script), *options], cwd=ROOT, check=True)
    with database_lock():
        run('schema_base.py', '--check')
        run('recherches.py', '--check')
        run('veille_pubmed.py', str(args.jours), *(['--global'] if args.global_scope else []))
        run('fetch_ct.py')
        if args.bibliometrie:
            run('bibliometrie.py')
        if args.paysage or dt.date.today().day <= 7:
            run('paysage_pubmed.py')
        pending = [q['question_id'] for q in read_table('questions')[1] if not q['thematique']]
        if args.organiser and pending:
            run('panel_agents.py', '--questions', ','.join(pending), '--appliquer')
        run('build.py')
        run('etat_base.py')
    print('Collecte terminée ; site reconstruit localement. Publication séparée.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
