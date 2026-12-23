#!/usr/bin/env python3
"""Consolider, proposer et décider des liens ; séparer rattachement et interprétation.

Sans --appliquer : rapport seulement. Aucun appel réseau ni modèle. Les passages
proviennent des sous-tables et du cache PubMed, jamais de résumés inventés.
"""
import copy
import argparse
import datetime as dt
import json
from pathlib import Path
import re

from lib_notes import ROOT, DATA_DIR, read_table, write_table, write_json
from lib_questions import (AXES, load_config, prepare_question, publication_document,
                          prepare_document, assess, digest, consolidation, propose_questions, canonical_id, norm)
from schema_base import entetes, check, PRIMARY_KEYS

REPORT_DIR=Path(ROOT)/'content'/'questions'
PROPOSALS=Path(DATA_DIR)/'propositions'/'questions_cliniques.json'
TABLES=('questions','publication_question','liens_candidats','enonces','question_sources')


def provenance(questions,publications,links,enonces,sources):
    enonces={x['enonce_id']:dict(x) for x in enonces}
    sources={x['source_id']:dict(x) for x in sources}
    pubs={p['pub_id']:p for p in publications}
    pmids={p.get('pmid'):p['pub_id'] for p in publications if p.get('pmid')}
    qmap={q['question_id']:q for q in questions}
    def source(qid,pub_id,localisation,enonce_id='',origin='questions.csv:source_question'):
        sid='SRC-'+digest([qid,pub_id,localisation,enonce_id])[:20]
        sources.setdefault(sid,{'source_id':sid,'question_id':qid,'pub_id':pub_id,'enonce_id':enonce_id,
                                'localisation':localisation,'provenance':origin})
    for link in links:
        if link.get('enonce') and pubs[link['pub_id']]['type']=='reco':
            location=link['enonce'].split(':',1)[0] if ':' in link['enonce'] else qmap[link['question_id']]['source_question']
            eid='EN-'+digest([link['pub_id'],location,link['enonce']])[:20]
            enonces.setdefault(eid,{'enonce_id':eid,'pub_id':link['pub_id'],'localisation':location,
                                    'texte':link['enonce'],'force':link.get('force',''),'certitude_grade':link.get('certitude_grade',''),
                                    'provenance':'data/publication_question.csv:enonce (formulation locale historique)'})
            source(link['question_id'],link['pub_id'],location,eid,'publication_question.csv:enonce')
    for q in questions:
        match=re.search(r'PMID\s*[: ]\s*(\d+)',q.get('source_question',''),re.I)
        if match and match.group(1) in pmids:
            source(q['question_id'],pmids[match.group(1)],q['source_question'])
    return list(enonces.values()),list(sources.values())


def candidates(questions,publications,documents,links,existing,config,top=15):
    accepted={(x['pub_id'],x['question_id']) for x in links}
    memory={(x['pub_id'],x['question_id']):dict(x) for x in existing}
    report={}; today=str(dt.date.today())
    intervention_index={}; structured_index={}; accepted_index={}
    for key in accepted:
        accepted_index.setdefault(key[1],set()).add(key[0])
    for pub in publications:
        doc=documents[pub['pub_id']]
        for concept in doc['_concepts']['intervention']:
            intervention_index.setdefault(concept,set()).add(pub['pub_id'])
        if doc['pico'].get('intervention'):
            structured_index.setdefault(norm(doc['pico']['intervention']),set()).add(pub['pub_id'])
    for raw in questions:
        if raw['etat_question'] in ('fusionnee','abandonnee'):
            continue
        q=prepare_question(raw,config)
        ranking=[]
        possible=set(accepted_index.get(q['question_id'],set())) | structured_index.get(norm(q['intervention']),set())
        for concept in q['_concepts']['intervention']:
            possible.update(intervention_index.get(concept,set()))
        for pub in publications:
            if pub['pub_id'] not in possible or pub['statut_tri']=='exclu':
                continue
            result=assess(q,documents[pub['pub_id']],config,with_evidence=False)
            if result['score']>=40 or (pub['pub_id'],q['question_id']) in accepted:
                ranking.append(dict(result,pub_id=pub['pub_id'],titre=pub['titre']))
        ranking.sort(key=lambda x:(-x['score'],x['pub_id']))
        for row in ranking[:max(top,30)]:
            row.update(assess(q,documents[row['pub_id']],config))
        proposed=0
        for row in ranking:
            key=row['pub_id'],q['question_id']
            row['lien_existant']=key in accepted
            old=memory.get(key)
            if old and old.get('empreinte','').startswith(('source-question-v1:','citation-question-v1:')):
                # L'import documentaire porte une citation localisée, indépendante
                # du classement lexical. Seul un nouvel import la rafraîchit.
                continue
            if key in accepted:
                if not row['preuves']:
                    row.update(assess(q,documents[row['pub_id']],config))
                link=next(l for l in links if (l['pub_id'],l['question_id'])==key)
                state='a_reexaminer' if old and old['empreinte']!=row['empreinte'] else old['etat'] if old else 'en_conflit' if link['etat_lien']=='en_conflit' else 'accepte'
                memory[key]={'pub_id':key[0],'question_id':key[1],'etat':state,'score':str(row['score']),
                             'empreinte':row['empreinte'],'justification':row['justification'],
                             'evaluation_pico':json.dumps(row['evaluation_pico'],ensure_ascii=False),
                             'preuves':json.dumps(row['preuves'],ensure_ascii=False),
                             'decision_motif':old.get('decision_motif','') if old else 'Lien historique conservé sans réinterprétation.',
                             'date_decision':old.get('date_decision','') if old else link['date_lien'],
                             'date_proposition':old['date_proposition'] if old else today}
                continue
            if old and old['empreinte']==row['empreinte'] and old['etat'] in ('rejete','accepte','en_conflit'):
                continue
            if proposed>=top:
                continue
            if not row['preuves']:
                row.update(assess(q,documents[row['pub_id']],config))
            state='a_reexaminer' if old and old['etat'] in ('rejete','accepte','a_reexaminer','en_conflit') else 'propose'
            memory[key]={'pub_id':key[0],'question_id':key[1],'etat':state,'score':str(row['score']),
                         'empreinte':row['empreinte'],'justification':row['justification'],
                         'evaluation_pico':json.dumps(row['evaluation_pico'],ensure_ascii=False),
                         'preuves':json.dumps(row['preuves'],ensure_ascii=False),
                         'decision_motif':old.get('decision_motif','') if old else '',
                         'date_decision':old.get('date_decision','') if old else '',
                         'date_proposition':old['date_proposition'] if old else today}
            proposed+=1
        report[q['question_id']]={'question':q['question'],'classement':ranking[:max(top,30)],
            'liens_existants_evalues':[x for x in ranking if x['lien_existant']],
            'limites':'Classement documentaire ; les mentions PICO compatibles ne prouvent ni correspondance clinique ni sens du résultat.'}
    return list(memory.values()),report


def accept_link(candidate, links, pertinence, justification, actor='cartographe'):
    key=candidate['pub_id'],candidate['question_id']
    if not any((l['pub_id'],l['question_id'])==key for l in links):
        links.append({'pub_id':key[0],'question_id':key[1],'etat_lien':'a_evaluer','sens':'indetermine',
                      'role':'a_evaluer','pertinence':pertinence,'justification':justification,
                      'date_lien':str(dt.date.today()),'par':actor})
    else:
        link = next(l for l in links if (l['pub_id'],l['question_id'])==key)
        if link['etat_lien']=='en_conflit':
            link.update(etat_lien='a_evaluer',pertinence=pertinence,justification=justification,par=actor)
    candidate.update(etat='accepte',decision_motif=justification,date_decision=str(dt.date.today()))


def decisions(actions, questions, links, candidate_rows, proposals, sources, enonces=None):
    qmap={q['question_id']:q for q in questions}
    cmap={(c['pub_id'],c['question_id']):c for c in candidate_rows}
    pmap={p['candidat_id']:p for p in proposals}
    for action in actions:
        kind=action['action']; reason=action.get('justification','').strip()
        if not reason:
            raise ValueError('Chaque décision exige une justification.')
        if kind in ('accepter','rejeter','retirer','interpreter'):
            key=action['pub_id'],action['question_id']
            candidate=cmap.get(key)
            link=next((x for x in links if (x['pub_id'],x['question_id'])==key),None)
            if kind=='accepter':
                if not candidate or action.get('pertinence') not in ('directe','indirecte'):
                    raise ValueError('Candidat et pertinence directe/indirecte requis.')
                accept_link(candidate,links,action['pertinence'],reason,'humain')
            elif kind in ('rejeter','retirer'):
                if kind=='rejeter' and link and link.get('etat_lien')!='en_conflit':
                    raise ValueError('Un lien accepté exige une action explicite retirer.')
                if not candidate:
                    raise ValueError('Candidat absent ; analyser d’abord le couple.')
                if link:
                    links.remove(link)
                candidate.update(etat='rejete',decision_motif=reason,date_decision=str(dt.date.today()))
            else:
                if not link or link['etat_lien']=='en_conflit' or action.get('sens') not in ('pour','contre','neutre') or action.get('role') not in ('fondateur','pivot','confirmatoire','renversant','signal','consensus','contexte'):
                    raise ValueError('Lien accepté, sens et rôle explicites requis pour interpréter.')
                link.update(etat_lien='interprete',sens=action['sens'],role=action['role'],justification=reason)
        elif kind=='rattacher_enonce':
            if enonces is None or not action.get('texte') or not action.get('localisation') or not action.get('provenance') or action.get('pertinence') not in ('directe','indirecte'):
                raise ValueError('Texte, localisation, provenance et pertinence explicites requis.')
            qid=action['question_id']; pub_id=action['pub_id']
            if qid not in qmap: raise ValueError('Question inconnue.')
            eid='EN-'+digest([pub_id,action['localisation'],action['texte']])[:20]
            if not any(e['enonce_id']==eid for e in enonces):
                enonces.append({'enonce_id':eid,'pub_id':pub_id,'localisation':action['localisation'],
                                'texte':action['texte'],'force':action.get('force',''),'certitude_grade':action.get('certitude_grade',''),
                                'provenance':action['provenance']})
            sid='SRC-'+digest([qid,pub_id,action['localisation'],eid])[:20]
            if not any(s['source_id']==sid for s in sources):
                sources.append({'source_id':sid,'question_id':qid,'pub_id':pub_id,'enonce_id':eid,
                                'localisation':action['localisation'],'provenance':action['provenance']})
            temp={'pub_id':pub_id,'question_id':qid}
            accept_link(temp,links,action['pertinence'],reason,'humain')
        elif kind=='etat_question':
            q=qmap[action['question_id']]
            if action['etat'] not in ('active','proposee','abandonnee'):
                raise ValueError('État non autorisé.')
            if q['etat_question']=='fusionnee':
                raise ValueError('Un alias fusionné doit être résolu avant changement d’état.')
            q['etat_question']=action['etat']
        elif kind=='fusionner_question':
            q=qmap[action['question_id']]; target=qmap[action['cible']]
            if q is target or target['etat_question']!='active' or q.get('question_parent') or any(x.get('question_parent')==q['question_id'] for x in questions):
                raise ValueError('Fusion de variantes/parents à arbitrer avant application.')
            q.update(etat_question='fusionnee',question_canonique=target['question_id'])
        elif kind=='rejeter_question_candidate':
            pmap[action['candidat_id']].update(etat='rejetee',decision_motif=reason)
        elif kind=='integrer_question':
            proposal=pmap[action['candidat_id']]
            if proposal['decision']!='nouvelle' or proposal['etat']!='proposee':
                raise ValueError('Doublon, variante ou proximité à arbitrer : pas de création automatique.')
            # Recheck novelty against the current base, including earlier decisions in this batch.
            from lib_questions import novelty
            if novelty(proposal,questions,load_config())[0]!='nouvelle':
                raise ValueError('La question est devenue proche d’une question existante.')
            qid=proposal['candidat_id']
            if qid in qmap:
                raise ValueError('Identifiant déjà présent.')
            q={'question_id':qid,'question':proposal['question'],'etat_question':'proposee',
               **{a:proposal[a] for a in AXES},'critere_principal':proposal.get('critere_principal',''),'thematique':action.get('thematique',''),
               'source_question':'PICO structuré de '+proposal['pub_id'],'origine_question':'autre','ajoutee_le':str(dt.date.today()),
               'ajoutee_par':'automatique','lot':'questions_cliniques'}
            questions.append(q); qmap[qid]=q; proposal['etat']='integree'
            sid='SRC-'+digest([qid,proposal['pub_id']])[:20]
            sources.append({'source_id':sid,'question_id':qid,'pub_id':proposal['pub_id'],'enonce_id':'',
                            'localisation':'PICO structuré','provenance':json.dumps(proposal['preuves'],ensure_ascii=False)})
        else:
            raise ValueError('Action inconnue : '+kind)


def persist(tables):
    """Tous les fichiers sont restaurés si le contrôle global refuse les changements."""
    paths={t:Path(DATA_DIR)/(t+'.csv') for t in tables}
    before={t:p.read_bytes() for t,p in paths.items()}
    try:
        for t,rows in tables.items():
            write_table(t,entetes(t),rows)
        if check():
            raise ValueError('Modifications refusées par le contrôle de base.')
    except BaseException:
        for t,content in before.items():
            paths[t].write_bytes(content)
        raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--questions',help='Identifiants séparés par des virgules ; défaut : toutes.')
    parser.add_argument('--publications', help='Limiter le repérage aux pub_id du lot, séparés par des virgules.')
    parser.add_argument('--pilote',action='store_true')
    parser.add_argument('--top',type=int,default=15)
    parser.add_argument('--decisions',help='Fichier JSON : liste de décisions explicites.')
    parser.add_argument('--appliquer',action='store_true')
    args=parser.parse_args(argv)
    if not 0<=args.top<=100:
        parser.error('--top doit être compris entre 0 et 100 (0 : tous les candidats du lot)')
    config=load_config()
    tables={t:read_table(t)[1] for t in TABLES}
    original=copy.deepcopy(tables)
    questions=tables['questions']; publications=read_table('publications')[1]; links=tables['publication_question']
    selected=set(args.questions.split(',')) if args.questions else set(config['pilote']) if args.pilote else {q['question_id'] for q in questions}
    if selected-{q['question_id'] for q in questions}:
        parser.error('Question inconnue.')
    details={}
    for table in ('physio','observationnel','essais','revues','recos'):
        details.update({r['pub_id']:(table,r) for r in read_table(table)[1]})
    pub_selection=set(args.publications.split(',')) if args.publications else {p['pub_id'] for p in publications}
    if pub_selection-{p['pub_id'] for p in publications}:
        parser.error('Publication inconnue.')
    lot=[p for p in publications if p['pub_id'] in pub_selection]
    documents={p['pub_id']:prepare_document(publication_document(p,details),config) for p in publications}
    tables['enonces'],tables['question_sources']=provenance(questions,publications,links,tables['enonces'],tables['question_sources'])
    tables['liens_candidats'],ranking=candidates([q for q in questions if q['question_id'] in selected],lot,documents,links,tables['liens_candidats'],config,args.top or max(1,len(lot)))
    prior=json.loads(PROPOSALS.read_text()).get('candidats',[]) if PROPOSALS.exists() else []
    proposals,incomplete=propose_questions(publications,documents,questions,links,config,prior)
    applied=[]
    # Only literal equality of all three structured PICO fields is eligible for automatic attachment.
    pmap={p['pub_id']:p for p in publications}
    for candidate in tables['liens_candidats']:
        if candidate['pub_id'] not in pub_selection or candidate['question_id'] not in selected or candidate['etat']!='propose' or pmap[candidate['pub_id']]['statut_tri']!='retenu':
            continue
        q=next(q for q in questions if q['question_id']==candidate['question_id'])
        current=assess(prepare_question(q,config),documents[candidate['pub_id']],config,with_evidence=False)
        if current['direct_structurel']:
            accept_link(candidate,links,'directe','P, I et C identiques dans les champs structurés ; résultat non interprété.')
            applied.append({'action':'rattachement_structurel','pub_id':candidate['pub_id'],'question_id':candidate['question_id']})
    if args.decisions:
        actions=json.loads(Path(args.decisions).read_text())
        decisions(actions,questions,links,tables['liens_candidats'],proposals,tables['question_sources'],tables['enonces'])
        applied.extend(actions)
    changes=[]
    for table,rows in tables.items():
        keys=PRIMARY_KEYS[table]
        key=lambda row:tuple(row.get(k,'') for k in keys)
        before={key(row):row for row in original[table]}; after={key(row):row for row in rows}
        for k in sorted(before.keys()|after.keys()):
            if before.get(k)!=after.get(k):
                changes.append({'table':table,'cle':list(k),'avant':before.get(k),'apres':after.get(k)})
    report={'date':str(dt.date.today()),'applique':False,'questions':ranking,'consolidation':consolidation(questions),
            'modifications':changes,'decisions':applied,'questions_candidates':proposals,'publications_sans_pico_structure':incomplete,
            'methodologie':'Repérage déterministe FR/EN ; champs structurés pour confirmer, mots-clés pour proposer seulement. Aucun sens de résultat inféré.'}
    path=REPORT_DIR/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%f.json')
    if args.appliquer:
        persist(tables)
        report['applique']=True
        write_json(str(PROPOSALS),{'candidats':proposals})
    write_json(str(path),report); write_json(str(REPORT_DIR/'latest.json'),report)
    print('%d questions analysées ; %d candidats en mémoire ; %d énoncés ; %d provenances ; %d propositions de questions.' % (
        len(ranking),len(tables['liens_candidats']),len(tables['enonces']),len(tables['question_sources']),len(proposals)))
    print(path)
    return 0


if __name__=='__main__':
    from lib_execution import database_lock
    with database_lock():
        main()
