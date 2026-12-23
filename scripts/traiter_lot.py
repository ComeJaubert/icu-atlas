#!/usr/bin/env python3
"""Orchestrateur commun : compléter → analyser → synthétiser → un build.

Les adaptateurs d’import ne font que déposer le travail dans la file durable.
Le succès du build acquitte la file ; toute erreur laisse le lot rejouable.
"""
import argparse
import datetime as dt
import json
from pathlib import Path
import sys

from lib_notes import ROOT, read_table, write_json
from lib_execution import database_lock, run_locked
from lib_import_publications import pending_work, queue_path, enqueue


def refresh_statements(root):
    """Compléter les qualificatifs publiés depuis la source locale vérifiée."""
    import hashlib
    import re
    from importer_source import statement_qualifiers
    from pipeline_source import transaction
    enonces=read_table('enonces')[1];before=json.dumps(enonces,sort_keys=True)
    for e in enonces:
        if '#sha256=' not in e['provenance']:continue
        filename,sha=e['provenance'].split('#sha256=',1);path=Path(root)/filename
        if not path.is_file():continue
        text=path.read_text()
        if hashlib.sha256(text.encode()).hexdigest()!=sha or text.count(e['texte'])!=1:continue
        end=text.index(e['texte'])+len(e['texte'])
        grade=re.match(r'\s*\((?:strong|conditional|weak) recommendation,[^)]*\)',text[end:],re.I)
        if grade:e['texte']+=grade[0]
        e.update(statement_qualifiers(e['texte']))
    if json.dumps(enonces,sort_keys=True)!=before:transaction({'enonces':enonces})


def process(*,root=None,refresh=False,reader=None,workers=4,preview=False,question_scope=None):
    from enrichir_publications import enrich, due_ids
    from pipeline_source import Reader, analyse_lot, organise_and_search, transaction, complete_source_searches, source_job_paths
    from dossiers_questions import acquire_support, generate
    root=Path(root or ROOT);reader=reader or Reader()
    from lib_identite_publications import reconcile
    reconcile(root)
    folder=root/'content/traitements';path=folder/'etat.json';work=pending_work(root)
    status={'etat':'en_cours','debut':dt.datetime.now(dt.timezone.utc).isoformat(),'etapes':{},'travail':work}
    def progress(stage,**values):
        status['etape']=stage;status['etapes'][stage]=values;write_json(str(path),status)
    try:
        pubs={p['pub_id']:p for p in read_table('publications')[1]}
        if set(work['publications'])-set(pubs):raise ValueError('La file référence des publications supprimées ; réconciliation requise.')
        if not refresh and not work['publications'] and not work['questions']:
            return {'etat':'termine','couples_restants':0,'decisions':{},'sans_travail':True}
        progress('completer')
        complete_source_searches(root,reader)
        reconcile(root)
        work=pending_work(root)
        qs=read_table('questions')[1]
        affected=set(work['questions'])|{r['question_id'] for t in ('liens_candidats','publication_question','question_sources')
            for r in read_table(t)[1] if r['pub_id'] in set(work['publications'])}
        affected&={q['question_id'] for q in qs if q['etat_question'] not in ('fusionnee','abandonnee')}
        from lib_recherches import strategies
        specs=strategies(qs)
        organize=[q for q in qs if q['question_id'] in affected and (not q.get('thematique') or q['question_id'] not in specs)]
        if organize:
            missing_query={q['question_id'] for q in organize if q['question_id'] not in specs}
            updates,journal,traces=organise_and_search(organize,reader)
            by_id={q['question_id']:q for q in updates}
            transaction({'questions':[by_id.get(q['question_id'],q) for q in qs],'decisions':journal})
            write_json(str(folder/'organisation_requetes.json'),traces)
            if missing_query:
                from pipeline_source import search_questions
                from importer_source import TABLES, stage_search_results
                from lib_pubmed import client
                api=client();tables={t:read_table(t)[1] for t in TABLES}
                report={'dossiers':[{'question_id':qid} for qid in sorted(missing_query)],'preuves_couples':read_table('bibliographie_question')[1]}
                end=dt.date.today();start=dt.date(end.year-1,1,1)
                search_folder=root/'content/automatique/requetes_nouvelles';search_folder.mkdir(parents=True,exist_ok=True)
                results=search_questions(report,tables,api,start,end,reader,search_folder)
                quarantine=stage_search_results(tables,results,api);transaction(tables)
                write_json(str(search_folder/'pubmed.json'),{'recherches':results,'quarantaine_identite':quarantine})
                enqueue({c['pub_id'] for c in tables['liens_candidats'] if c['question_id'] in missing_query},missing_query,root=root)
        work=pending_work(root);status['travail']=work
        pubs={p['pub_id']:p for p in read_table('publications')[1]}
        planned=set(work['publications']) | (due_ids(list(pubs.values()),root) if refresh else set())
        enqueue(planned,work['questions'],root=root)
        acquired=enrich(None if refresh else work['publications'],root=root)
        selected=planned|set(acquired.get('publications_traitees',[]))|set(acquired.get('publications_candidates_ajoutees',[]))
        if refresh:selected|={c['pub_id'] for c in read_table('liens_candidats')[1] if c['etat'] in ('propose','a_reexaminer')}
        affected|={r['question_id'] for t in ('liens_candidats','publication_question','question_sources')
            for r in read_table(t)[1] if r['pub_id'] in selected}
        affected&={q['question_id'] for q in read_table('questions')[1] if q['etat_question'] not in ('fusionnee','abandonnee')}
        refresh_statements(root)
        for qid in sorted(affected):acquire_support(qid,root=root)
        if preview:
            run_locked([sys.executable,'-B',str(root/'scripts/build.py')],cwd=str(root),check=True)
        enqueue(selected,affected,root=root)
        progress('analyser',publications=len(selected),questions=len(affected))
        # Selection is by publication; compare against every active question, so source provenance
        # never prevents an article from contributing to another question already in the database.
        analysis=analyse_lot(selected,qids=question_scope,folder=folder/'analyses',workers=workers,reader=reader,root=root)
        if analysis['etat']!='termine':
            status.update(analysis);write_json(str(path),status)
            raise RuntimeError('Analyse incomplète : lot conservé dans la file.')
        affected|=set(analysis['questions'])
        progress('synthetiser',questions=len(affected))
        # Syntheses consume the final decisions; no acquisition, tri or arbitration occurs here.
        for qid in sorted(affected):
            acquire_support(qid,root=root)  # local selection only; incorporate newly accepted studies
            generate(qid,reader,root=root)
        progress('construire')
        run_locked([sys.executable,'-B',str(root/'scripts/build.py')],cwd=str(root),check=True)
        # Acknowledgement is last; replay never loses a failed synthesis/build.
        for job_path in source_job_paths(root):
            job=json.loads(job_path.read_text())
            if job.get('traitement_a_faire') and not job.get('recherche_a_faire'):
                job['traitement_a_faire']=False;write_json(str(job_path),job)
                source_state=job_path.parent/'etat.json'
                if source_state.exists():
                    source_status=json.loads(source_state.read_text());source_status.update(etat='termine',traitement_commun=str(path.relative_to(root)))
                    write_json(str(source_state),source_status)
        write_json(str(queue_path(root)),{'publications':[],'questions':[]})
        status.update(analysis,etat='termine',fin=dt.datetime.now(dt.timezone.utc).isoformat())
        write_json(str(path),status)
        return status
    except BaseException as error:
        status.update(etat='a_reprendre',erreur=str(error));write_json(str(path),status)
        raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--actualiser-base',action='store_true',help='Vérifier aussi les dossiers absents/périmés de toute la base.')
    parser.add_argument('--apercu-documentaire',action='store_true',help='Un build supplémentaire avant les lectures longues.')
    parser.add_argument('--workers',type=int,default=4)
    args=parser.parse_args(argv)
    if not 1<=args.workers<=8:parser.error('Entre 1 et 8 workers.')
    with database_lock():process(refresh=args.actualiser_base,workers=args.workers,preview=args.apercu_documentaire)
    return 0


if __name__=='__main__':raise SystemExit(main())
