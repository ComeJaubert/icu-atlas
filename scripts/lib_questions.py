"""Questions et rattachements : repérage explicable, jamais inférence du sens des résultats."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import yaml

from lib_notes import CONFIG_DIR, ROOT
from lib_pubmed import CACHE_DIR

VERSION = 'questions-v1'
AXES = ('population','intervention','comparateur')


@lru_cache(maxsize=16384)
def norm(value):
    value=unicodedata.normalize('NFKD',str(value or '')).casefold()
    return re.sub(r'[^a-z0-9]+',' ', ''.join(c for c in value if not unicodedata.combining(c))).strip()


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def load_config():
    with open(Path(CONFIG_DIR)/'rapprochement.yaml',encoding='utf-8') as f:
        config=yaml.safe_load(f)
        config['_empreinte']=digest(config)
        return config


def concepts(text, vocabulary):
    text=norm(text)
    found=set()
    for key,terms in vocabulary.items():
        for term in terms:
            pattern=r'\b'+re.escape(norm(term.rstrip('*')))+(r'\w*' if term.endswith('*') else r'\b')
            if re.search(pattern,text):
                found.add(key)
                break
    return found


def publication_document(pub, details, cache_dir=None):
    table,detail=details.get(pub['pub_id'],('',{}))
    parts=[{'source':'data/publications.csv','champ':'titre','texte':pub['titre']}]
    for field in AXES+('critere_principal',):
        text=detail.get(field) or (detail.get('exposition','') if field=='intervention' else '')
        if text:
            parts.append({'source':'data/'+table+'.csv','champ':field,
                          'colonne':'exposition' if field=='intervention' and not detail.get('intervention') and detail.get('exposition') else field,'texte':text})
    nonhuman=detail.get('modele') in ('animal','in_vitro')
    cache=Path(cache_dir or CACHE_DIR)/'records'/(pub.get('pmid','')+'.json')
    if pub.get('pmid') and cache.exists():
        try:
            record=json.loads(cache.read_text())['record']
            mesh=set(record.get('mesh') or [])
            nonhuman=nonhuman or ('Animals' in mesh and 'Humans' not in mesh)
            if record.get('abstract'):
                parts.append({'source':str(cache.relative_to(ROOT)) if cache.is_relative_to(Path(ROOT)) else str(cache),
                              'champ':'abstract','texte':record['abstract']})
        except (OSError,ValueError,KeyError,TypeError):
            pass
    dossier=Path(ROOT)/'content/publications'/('publication_'+hashlib.sha256(pub['pub_id'].encode()).hexdigest()+'.json')
    if dossier.exists():
        enriched=json.loads(dossier.read_text())
        if enriched.get('identite')=={'doi':pub.get('doi',''),'pmid':pub.get('pmid','')} and not enriched.get('quarantaine'):
            seen={p['texte'] for p in parts}
            acquired=list(enriched.get('parties',[]))
            full=enriched.get('sources',{}).get('texte_integral',{})
            # Keep protocol/results sections within the semantic reader's document budget.
            if full.get('etat') in ('erreur','absent') and full.get('dernier_succes'):full=full['dernier_succes']
            if full.get('etat')=='disponible':
                budget=60000
                for section in full.get('donnees',[]):
                    if len(section['texte'])<=budget:
                        acquired.append(section);budget-=len(section['texte'])
            for number,part in enumerate(acquired):
                if part['texte'] not in seen:
                    # Point to the stored passage, not to the citing guideline's argument.
                    parts.append(dict(part,source=str(dossier.relative_to(Path(ROOT)))+'#document/'+str(number)))
                    seen.add(part['texte'])
    return {'pub_id':pub['pub_id'],'non_humain':nonhuman,'parts':parts,'pico':{a:next((p['texte'] for p in parts if p['champ']==a),'') for a in AXES+('critere_principal',)},
            'texte':'\n'.join(p['texte'] for p in parts),'empreinte':digest({'parts':parts,'non_humain':nonhuman})}


def prepare_question(q, config):
    return dict(q,_concepts={a:concepts(q.get(a,''),config['populations' if a=='population' else 'interventions']) for a in AXES})


def prepare_document(doc, config):
    return dict(doc,_concepts={a:concepts(doc['pico'].get(a) or doc['texte'],config['populations' if a=='population' else 'interventions']) for a in AXES})


def evidence(doc, axis, targets, vocabulary):
    parts=sorted(doc['parts'],key=lambda x:x['champ']!=axis)
    for part in parts:
        for sentence in re.split(r'(?<=[.!?])\s+|\n+',part['texte']):
            if (targets and concepts(sentence,vocabulary)&targets) or (part['champ']==axis and sentence):
                start=part['texte'].find(sentence)
                return {'source':part['source'],'champ':part['champ'],'colonne':part.get('colonne',part['champ']),'passage':sentence,'debut':start,'fin':start+len(sentence)}
    return None


def phase(text):
    value=norm(text)
    if re.search(r'\b(arret\w*|arreter|sevr\w*|discontinu\w*|stopping|withdraw\w*)\b',value):
        return 'arret'
    if re.search(r'\b(debut\w*|initier|initiat\w*|starting|commencer)\b',value):
        return 'initiation'
    return ''


def assess(q, doc, config, with_evidence=True):
    evaluations,proofs={},{}
    for axis in AXES:
        wanted,actual=norm(q.get(axis)),norm(doc['pico'].get(axis))
        expected=q['_concepts'][axis]
        observed=doc['_concepts'][axis]
        if axis=='population' and doc.get('non_humain') and not re.search(r'\b(animal\w*|souris|rat\w*|in vitro)\b',wanted):
            state='indirecte_non_humaine'
        elif wanted and actual and wanted==actual:
            state='confirme'
        elif expected and expected&observed:
            state='compatible'
        elif axis=='population' and expected and observed and not expected&observed:
            state='different'
        else:
            state='non_documente'
        evaluations[axis]=state
        proof=evidence(doc,axis,expected,config['populations' if axis=='population' else 'interventions']) if with_evidence and state in ('confirme','compatible') else None
        if proof and state in ('confirme','compatible'):
            proofs[axis]=proof
    weights={'population':30,'intervention':50,'comparateur':20}
    score=sum(weights[a]*(1 if s=='confirme' else .7 if s=='compatible' else 0) for a,s in evaluations.items())
    if evaluations['population']=='different' or evaluations['intervention']=='non_documente':
        score=0
    # A title match improves ranking, never acceptance.
    if q['_concepts']['intervention'] & concepts(doc['parts'][0]['texte'],config['interventions']):
        score+=10 if score else 0
    qphase=phase(q.get('question','')+' '+q.get('intervention',''))
    if qphase:
        dphase=phase(doc['pico'].get('intervention',''))
        evaluations['phase_decision']='confirme' if dphase==qphase else 'different' if dphase else 'non_documente'
    if score and re.search(r'\b(versus|randomly assigned|randomised|randomized|placebo)\b',doc['texte'],re.I):
        score+=5
    if q.get('critere_principal'):
        actual=doc['pico'].get('critere_principal','')
        evaluations['critere_principal']='confirme' if norm(actual)==norm(q['critere_principal']) else 'different' if actual else 'non_documente'
    direct=all(s=='confirme' for s in evaluations.values())
    return {'score':min(100,round(score)), 'evaluation_pico':evaluations,'preuves':proofs,'direct_structurel':direct,
            'justification':'; '.join('%s : %s' % (a,evaluations[a]) for a in AXES)+'. Vocabulaire compatible ≠ correspondance clinique validée.',
            'empreinte':digest({'version':VERSION,'config':config.get('_empreinte') or digest(config),'question':{a:q.get(a,'') for a in AXES+('critere_principal',) if q.get(a) or a in AXES},'document':doc['empreinte']})}


def canonical_id(qid, questions):
    seen=set()
    while questions[qid].get('etat_question')=='fusionnee':
        if qid in seen:
            raise ValueError('Cycle d’alias de question')
        seen.add(qid); qid=questions[qid]['question_canonique']
    return qid


def consolidation(questions):
    groups={}
    for q in questions:
        if q.get('etat_question') not in ('fusionnee','abandonnee'):
            key=tuple(norm(q.get(a)) for a in AXES)
            if all(key):
                groups.setdefault(key,[]).append(q['question_id'])
    by_id={q['question_id']:q for q in questions}
    result=[]
    for ids in groups.values():
        if len(ids)<2: continue
        phases={phase(by_id[q]['question']) for q in ids}-{''}
        family=all(by_id[q].get('question_parent') in ids or any(by_id[x].get('question_parent')==q for x in ids) for q in ids)
        nature='famille_existante' if family else 'decisions_distinctes' if len(phases)>1 else 'doublon_a_examiner'
        result.append({'questions':ids,'nature':nature,'raison':'Comparer la décision et la phase ; un PICO identique ne suffit pas à fusionner.'})
    return result


def novelty(pico, questions, config):
    exact=[]; variants=[]; close=[]
    for q in questions:
        if q.get('etat_question') in ('fusionnee','abandonnee'):
            continue
        matches={a:bool(norm(pico.get(a))) and norm(pico[a])==norm(q.get(a)) for a in AXES}
        pphase=phase(pico.get('question','')+' '+pico.get('intervention',''))
        qphase=phase(q.get('question','')+' '+q.get('intervention',''))
        same_outcome=not pico.get('critere_principal') or not q.get('critere_principal') or norm(pico['critere_principal'])==norm(q['critere_principal'])
        if all(matches.values()) and (not qphase or pphase==qphase) and same_outcome:
            exact.append(q['question_id'])
        elif matches['intervention'] and matches['comparateur']:
            variants.append(q['question_id'])
        else:
            left=concepts(pico.get('intervention',''),config['interventions'])
            right=concepts(q.get('intervention',''),config['interventions'])
            if left and left&right:
                close.append(q['question_id'])
    if exact:
        return 'doublon',exact
    if variants:
        return 'variante',variants
    if close:
        return 'a_arbitrer',close
    return 'nouvelle',[]


def propose_questions(publications,documents,questions,links,config,previous=None):
    linked={l['pub_id'] for l in links}
    out=[]; incomplete=[]
    previous={p['candidat_id']:p for p in (previous or [])}
    for pub in publications:
        if pub['pub_id'] in linked or pub.get('statut_tri')=='exclu':
            continue
        doc=documents[pub['pub_id']]
        if not all(doc['pico'].get(a) for a in AXES):
            incomplete.append(pub['pub_id']); continue
        decision,near=novelty(doc['pico'],questions,config)
        cid='QC-'+digest({'pub_id':pub['pub_id'],'pico':doc['pico']})[:16]
        row={'candidat_id':cid,'pub_id':pub['pub_id'],'question':'Chez %s, %s plutôt que %s ?' % tuple(doc['pico'][a] for a in AXES),
             **doc['pico'],'decision':decision,'questions_proches':near,'etat':'proposee',
             'justification':'Formulation issue des champs PICO structurés ; aucune création à partir du seul titre.',
             'preuves':[p for p in doc['parts'] if p['champ'] in AXES]}
        if cid in previous:
            row['etat']=previous[cid].get('etat','proposee')
        out.append(row)
    return out,incomplete
