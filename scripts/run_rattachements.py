#!/usr/bin/env python3
"""Run complet avec appels concurrents, décisions sérialisées et rapport progressif."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
import copy
import csv
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys
from collections import Counter

from arbitrer_liens import resolve
from gerer_questions import TABLES, persist
from lib_execution import database_lock, run_locked
from lib_notes import ROOT, read_table, write_json
from lib_questions import load_config, publication_document, digest


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rapport',required=True)
    parser.add_argument('--workers',type=int,default=8)
    parser.add_argument('--detacher',action='store_true')
    args=parser.parse_args(argv)
    if not 1<=args.workers<=16: parser.error('Entre 1 et 16 workers.')
    folder=Path(args.rapport).resolve(); folder.mkdir(parents=True,exist_ok=True)
    if args.detacher:
        command=[sys.executable,str(Path(__file__).resolve()),'--rapport',str(folder),'--workers',str(args.workers)]
        with (folder/'execution.log').open('a') as log:
            process=subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=log,start_new_session=True,cwd=ROOT)
        write_json(str(folder/'processus.json'),{'pid':process.pid,'commande':command,'lance_utc':now()})
        print(json.dumps({'pid':process.pid,'rapport':str(folder/'rapport.md')},ensure_ascii=False))
        return 0
    with database_lock():
        return execute(folder,args.workers)


def execute(folder,workers):
    tables={t:read_table(t)[1] for t in TABLES}
    pubs={p['pub_id']:p for p in read_table('publications')[1]}
    qs={q['question_id']:q for q in tables['questions']}
    details={}
    for t in ('physio','observationnel','essais','revues','recos'):
        details.update({r['pub_id']:(t,r) for r in read_table(t)[1]})
    docs={pid:publication_document(p,details) for pid,p in pubs.items()}
    config=load_config()
    cmap={(c['pub_id'],c['question_id']):c for c in tables['liens_candidats']}
    accepted={(l['pub_id'],l['question_id']) for l in tables['publication_question'] if l['etat_lien']!='en_conflit'}
    selected=sorted((c for c in tables['liens_candidats'] if c['etat'] in ('propose','a_reexaminer') and
                     (c['pub_id'],c['question_id']) not in accepted and pubs[c['pub_id']]['statut_tri']!='exclu' and
                     qs[c['question_id']]['etat_question'] not in ('fusionnee','abandonnee')),key=lambda c:-float(c['score']))
    all_candidates={c['pub_id'] for c in tables['liens_candidats']}
    no_candidates=[p for pid,p in pubs.items() if pid not in all_candidates]
    with (folder/'publications_sans_candidat.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['pub_id','titre','statut_tri'],delimiter=';',extrasaction='ignore');w.writeheader();w.writerows(no_candidates)
    initial={'publications':len(pubs),'questions':len(qs),'liens_avant_run':len(tables['publication_question']),
             'couples_candidats':len(cmap),'publications_avec_candidat':len(all_candidates),
             'questions_avec_candidat':len({c['question_id'] for c in cmap.values()}),'publications_sans_candidat':len(no_candidates)}
    summary={'debut_utc':now(),'etat':'en_cours','initial':initial,'couples_a_traiter':len(selected),
             'traites':0,'erreurs':0,'decisions':{},'etapes':{},'workers':workers}
    counts=Counter(); stages=Counter(); completed=0; errors=0
    def report(state):
        summary.update(etat=state,actualise_utc=now(),traites=completed,erreurs=errors,
                       decisions=dict(counts),etapes=dict(stages),restants=len(selected)-completed-errors)
        write_json(str(folder/'etat.json'),summary)
        lines=['# Run réel de rattachement — base complète','',f"État : **{state}**. Mise à jour UTC : {summary['actualise_utc']}.",'',
               f"Base : {len(pubs)} publications, {len(qs)} questions, {initial['couples_candidats']} couples candidats.",
               f"{initial['publications_avec_candidat']} publications et {initial['questions_avec_candidat']} questions ont au moins un candidat.",
               f"Publications sans candidat : **{len(no_candidates)}** ; elles ne sont pas assimilées à des rejets.",'',
               f"À traiter au démarrage : **{len(selected)}** couples. Décisions appliquées : **{completed}**. Erreurs techniques : **{errors}**. Restants : **{summary['restants']}**.",'',
               '| Décision | Nombre |','|---|---:|']
        lines += [f'| {key} | {counts[key]} |' for key in ('directe','indirecte','hors_sujet','ambigu')]
        lines += ['', '## Méthode','',
                  'Repérage déterministe sur toute la base, puis lecture PICO sourcée et contre-lecture ; panel de trois rôles pour les ambiguïtés, avec second vote si nécessaire. Les liens déjà acceptés sont conservés. Une publication peut éclairer plusieurs questions. Les cas ambigus sont placés en conflit sans valeur de preuve interprétée. Les erreurs techniques restent à reprendre.', '',
                  'Le dictionnaire de repérage est limité : aucune exhaustivité clinique ne peut être déduite des publications sans candidat. Ce run ne collecte pas de nouvelles publications et ne remplace pas la lecture critique.', '',
                  '## Traces','',
                  '- `decisions.csv` : décisions appliquées, étape et justification.',
                  '- `erreurs.csv` : erreurs techniques.',
                  '- `analyses/` : lectures et votes complets, avec citations.',
                  '- `publications_sans_candidat.csv` : publications non sélectionnées par le repérage.',
                  '- `execution.log` et `etat.json` : suivi du processus.',
                  '- Les fichiers `*_avant.csv` conservent la base avant le repérage complet.']
        target=folder/'rapport.md';tmp=folder/'rapport.md.tmp';tmp.write_text('\n'.join(lines)+'\n');tmp.replace(target)
    def work(candidate):
        c=copy.deepcopy(candidate)
        local=[copy.deepcopy(l) for l in tables['publication_question'] if l['pub_id']==c['pub_id'] and l['question_id']==c['question_id']]
        outcome=resolve(c,qs[c['question_id']],docs[c['pub_id']],local,config)
        return c,local,outcome
    report('en_cours')
    with (folder/'decisions.csv').open('a',newline='',buffering=1) as df, (folder/'erreurs.csv').open('a',newline='',buffering=1) as ef:
        dw=csv.writer(df,delimiter=';');ew=csv.writer(ef,delimiter=';')
        if df.tell()==0:dw.writerow(['pub_id','question_id','etape','decision','justification','analyse'])
        if ef.tell()==0:ew.writerow(['pub_id','question_id','erreur'])
        iterator=iter(selected)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            pending={}
            def submit():
                c=next(iterator,None)
                if c is not None: pending[pool.submit(work,c)]=c
            for _ in range(workers):submit()
            while pending:
                done,_=wait(pending,timeout=30,return_when=FIRST_COMPLETED)
                if not done:
                    report('en_cours');continue
                for future in done:
                    original=pending.pop(future);key=(original['pub_id'],original['question_id'])
                    try:
                        c,local,outcome=future.result()
                        trace='analyses/'+digest(key)+'.json'
                        write_json(str(folder/trace),{'pub_id':key[0],'question_id':key[1],**outcome})
                        # Merge only this pair; workers never mutate the shared base.
                        cmap[key].update(c)
                        tables['publication_question'][:]=[l for l in tables['publication_question'] if (l['pub_id'],l['question_id'])!=key]+local
                        persist(tables)
                        completed+=1;counts[outcome['decision']]+=1;stages[outcome['etape']]+=1
                        dw.writerow([*key,outcome['etape'],outcome['decision'],c.get('decision_motif',''),trace])
                        print(f'{completed+errors}/{len(selected)} {key}: {outcome["decision"]}',flush=True)
                    except Exception as error:
                        errors+=1;ew.writerow([*key,str(error)])
                        print(f'ERREUR {key}: {error}',flush=True)
                    report('en_cours');submit()
    report('construction_site')
    try:
        run_locked([sys.executable,str(Path(ROOT)/'scripts/build.py')],cwd=ROOT,check=True)
        report('termine_avec_erreurs' if errors else 'termine')
    except Exception as error:
        summary['erreur_build']=str(error);report('echec_construction_site');return 1
    return 1 if errors else 0


if __name__=='__main__':
    raise SystemExit(main())
