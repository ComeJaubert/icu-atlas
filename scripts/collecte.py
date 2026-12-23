#!/usr/bin/env python3
"""Quatre phases communes : importer, compléter, analyser, synthétiser et construire."""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from lib_execution import database_lock, run_locked
from lib_notes import ROOT


def configured_sources():
    path=Path(ROOT)/'config/sources_automatiques.json'
    return json.loads(path.read_text()).get('sources',[]) if path.exists() else []


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',action='append',default=[])
    parser.add_argument('--sans-sources',action='store_true')
    parser.add_argument('--sources-seulement',action='store_true',help='Importer seulement les sources, puis les traiter par le moteur commun.')
    parser.add_argument('--pubmed-sources-depuis',type=dt.date.fromisoformat)
    parser.add_argument('--jours',type=int,default=7)
    parser.add_argument('--global',dest='global_scope',action='store_true')
    refs=parser.add_mutually_exclusive_group()
    refs.add_argument('--references',dest='references',action='store_true')
    refs.add_argument('--sans-references',dest='references',action='store_false')
    parser.set_defaults(references=True)
    parser.add_argument('--bibliometrie',action='store_true',help='Compatibilité : bibliométrie toujours systématique.')
    parser.add_argument('--rattacher-publications',action='store_true',help='Compatibilité : analyse commune systématique.')
    parser.add_argument('--lecture-pico',action='store_true',help='Compatibilité : le moteur commun traite tous les couples ; aucun pilote codé en dur.')
    parser.add_argument('--organiser',action='store_true',help='Compatibilité : les nouvelles questions sont rangées si nécessaire.')
    parser.add_argument('--paysage',action='store_true')
    parser.add_argument('--apercu-documentaire',action='store_true')
    args=parser.parse_args(argv)
    if args.sans_sources and args.source:parser.error('--source et --sans-sources sont incompatibles.')
    if not args.source and not args.sans_sources:args.source=configured_sources()
    if (args.sources_seulement or args.pubmed_sources_depuis) and not args.source:parser.error('Au moins une source est nécessaire.')
    if args.jours<1:parser.error('--jours doit être positif')
    scripts=Path(ROOT)/'scripts'
    def run(script,*options,defer=False):
        env=dict(os.environ)
        if defer:env['ICU_ATLAS_DEFER_PROCESSING']='1'
        else:env.pop('ICU_ATLAS_DEFER_PROCESSING',None)
        print('→ '+script,flush=True)
        run_locked([sys.executable,str(scripts/script),*options],cwd=ROOT,env=env,check=True)
    with database_lock():
        run('schema_base.py','--check')
        # Phase 1: all adapters import and enqueue, without analysis, synthesis or intermediate build.
        for manifest in args.source:
            options=['--depuis',str(args.pubmed_sources_depuis)] if args.pubmed_sources_depuis else []
            run('pipeline_source.py',manifest,'--import-seulement',*options,defer=True)
        if not args.sources_seulement:
            run('recherches.py','--check')
            run('veille_pubmed.py',str(args.jours),*(['--global'] if args.global_scope else []),defer=True)
            run('fetch_ct.py',defer=True)
            if args.references:run('collecter_references.py','--appliquer',defer=True)
        if not args.sources_seulement and (args.paysage or dt.date.today().day<=7):
            run('paysage_pubmed.py')
        # Phases 2–4: a single acquisition, analysis, synthesis and final build.
        run('traiter_lot.py','--actualiser-base',*(['--apercu-documentaire'] if args.apercu_documentaire else []))
        run('etat_base.py')
    print('Collecte terminée ; site local construit. Publication distante séparée.')
    return 0


if __name__=='__main__':raise SystemExit(main())
