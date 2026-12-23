#!/usr/bin/env python3
"""Enrichissement commun avant rattachement, quelle que soit la porte d’import.

Notices, résumés, méthodes ouvertes, bibliométrie et références brutes sont
conservés avec leurs états de source. Le graphe relie les publications déjà
présentes ; il ne déclenche pas une expansion récursive de toute la littérature.
Une citation documentaire ne vaut jamais acceptation clinique.
"""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import bibliometrie as bib
from collecter_references import OpenAlex, work_id
from lib_execution import database_lock
from lib_notes import ROOT, read_table, write_table, write_json
from lib_pubmed import client, fresh, normalize_doi, stamp
from pico_textes import methods, full_sections

VERSION = 2


def dossier_path(pub_id, root=ROOT):
    return Path(root)/'content/publications'/('publication_'+hashlib.sha256(pub_id.encode()).hexdigest()+'.json')


def load_dossier(pub_id, root=ROOT):
    path = dossier_path(pub_id, root)
    return json.loads(path.read_text()) if path.exists() else {}


def plain_text(value):
    if not value:
        return ''
    try:
        return ' '.join(ET.fromstring('<root>'+value+'</root>').itertext()).strip()
    except ET.ParseError:
        return re.sub('<[^>]+>', ' ', value).strip()


def abstract_openalex(index):
    tokens = {}
    for word, positions in (index or {}).items():
        for position in positions:
            tokens[int(position)] = word
    return ' '.join(tokens[p] for p in sorted(tokens))


def identity_problem(pub, sources):
    """Les réponses incompatibles sont conservées en quarantaine, jamais exploitées."""
    conflicts = []
    for name, item in sources.items():
        data = item.get('donnees')
        if not isinstance(data, dict):
            continue
        doi = pmid = ''
        if name == 'openalex':
            doi = normalize_doi(data.get('doi'))
            pmid = bib.extraire_pmid((data.get('ids') or {}).get('pmid'))
        elif name == 'crossref':
            doi = normalize_doi(data.get('DOI'))
        elif name == 'pubmed':
            pmid = str(data.get('pmid') or '')
            doi = next((normalize_doi(x['value']) for x in data.get('articleids', []) if x['idtype']=='doi'), '')
        if ((pub.get('doi') and doi and normalize_doi(pub['doi']) != doi) or
                (pub.get('pmid') and pmid and pub['pmid'] != pmid)):
            item['etat'] = 'quarantaine'
            conflicts.append(name)
    return conflicts


def parts_from_sources(sources):
    parts = []
    for name in ('pubmed', 'openalex', 'crossref'):
        item = sources.get(name, {})
        if item.get('etat') != 'disponible':
            continue
        data = item['donnees']
        abstract = (data.get('abstract', '') if name=='pubmed' else
                    abstract_openalex(data.get('abstract_inverted_index')) if name=='openalex' else
                    plain_text(data.get('abstract', '')))
        if abstract:
            parts.append({'source': name, 'champ': 'abstract', 'texte': abstract})
    item = sources.get('methodes', {})
    if item.get('etat') == 'disponible':
        parts.extend(item['donnees'])
    return parts


def source_references(sources):
    refs = []
    def add(source, **values):
        refs.append(dict(source=source, **values))
    item = sources.get('references_openalex', {})
    if item.get('etat') == 'disponible':
        for ref in item['donnees']:
            add('openalex', openalex_id=ref.get('work_id') or '', doi=normalize_doi(ref.get('raw_doi')),
                texte=ref.get('raw_reference_string') or '', reference=ref)
    item = sources.get('crossref', {})
    if item.get('etat') == 'disponible':
        for ref in item['donnees'].get('reference') or []:
            add('crossref', doi=normalize_doi(ref.get('DOI')), texte=ref.get('unstructured') or '', reference=ref)
    item = sources.get('pubmed', {})
    if item.get('etat') == 'disponible':
        record = item['donnees']
        # Older notice caches retain the raw XML, even before the reference parser existed.
        references = record.get('references')
        if references is None and record.get('xml'):
            from lib_pubmed import parse_records
            references = parse_records('<PubmedArticleSet>'+record['xml']+'</PubmedArticleSet>').get(record['pmid'], {}).get('references', [])
        for ref in references or []:
            ids = {x['type']: x['valeur'] for x in ref['identifiants']}
            add('pubmed', doi=ids.get('doi', ''), pmid=ids.get('pubmed', ''), texte=ref['texte'], reference=ref)
    return refs


def build_graph(publications, dossiers, documentary):
    """Réconciliation sans similarité de titre : identifiants exacts ou preuve source."""
    from lib_identite_publications import editions
    indices = {key: {} for key in ('doi', 'pmid', 'openalex_id')}
    def index(key, value, pid):
        if value:
            indices[key].setdefault(value, set()).add(pid)
    nodes = {}
    for pub in publications:
        pid = pub['pub_id']; nodes[pid] = {'pub_id': pid, 'titre': pub['titre'], 'doi': pub.get('doi', ''), 'pmid': pub.get('pmid', '')}
        index('doi', normalize_doi(pub.get('doi')), pid)
        index('pmid', pub.get('pmid'), pid)
        for edition in editions(pid):
            index('doi', normalize_doi(edition.get('doi')), pid)
            index('pmid', edition.get('pmid'), pid)
        item = dossiers.get(pid, {}).get('sources', {}).get('openalex', {})
        if item.get('etat')=='erreur': item=item.get('dernier_succes',{})
        if item.get('etat') == 'disponible':
            data = item['donnees']
            index('openalex_id', work_id(data['id']), pid)
            index('doi', normalize_doi(data.get('doi')), pid)
            index('pmid', bib.extraire_pmid((data.get('ids') or {}).get('pmid')), pid)
    edges, unresolved = {}, []
    def edge(a, b, proof):
        if a == b or a not in nodes or b not in nodes:
            return
        row = edges.setdefault((a,b), {'citant': a, 'cite': b, 'preuves': []})
        if proof not in row['preuves']:
            row['preuves'].append(proof)
    for relation in documentary:
        edge(relation['source_pub_id'], relation['pub_id'],
             {'source':'bibliographie_question', 'question_id':relation['question_id'], 'preuves':json.loads(relation['preuves'])})
    for pid, dossier in sorted(dossiers.items()):
        for ref in dossier.get('references', []):
            matches = []
            for key in indices:
                value = ref.get(key)
                if key == 'doi': value = normalize_doi(value)
                if key == 'openalex_id' and value:
                    value = work_id(value)
                if value and value in indices[key]:
                    matches.append(indices[key][value])
            targets = set().union(*matches) if matches else set()
            if len(targets) == 1:
                edge(pid, next(iter(targets)), ref)
            else:
                unresolved.append({'citant':pid, 'raison':'identifiants_ambigus' if targets else 'cible_absente_ou_non_identifiee', **ref})
    return {'version':VERSION, 'date':stamp(), 'noeuds':nodes,
            'liens':[edges[k] for k in sorted(edges)], 'non_resolues':unresolved,
            'couverture':'Citations documentées disponibles ; absence de lien ne signifie pas absence de citation.'}


def propose_documentary_links(graph, publications, sources, bibliography, candidates, links, questions, search_origins=()):
    """Proposer depuis une origine explicite ; ne jamais accepter sur une citation."""
    memory={(c['pub_id'],c['question_id']):c for c in candidates}
    accepted={(l['pub_id'],l['question_id']) for l in links}
    pubs={p['pub_id']:p for p in publications}
    active={q['question_id'] for q in questions if q['etat_question'] not in ('abandonnee','fusionnee')}
    origins={}
    for source in sources:
        origins.setdefault(source['pub_id'],set()).add(source['question_id'])
    proposals=[]
    for pid,qids in origins.items():
        for qid in qids:
            proposals.append((pid,qid,{'nature':'origine_question','source_pub_id':pid}))
    for origin in search_origins:
        pid=origin['pub_id']
        if pid in pubs and not identity_problem(pubs[pid],{'pubmed':{'donnees':{'pmid':origin.get('pmid',''),'articleids':[{'idtype':'doi','value':origin.get('doi','')}]}}}):
            proposals.append((pid,origin['question_id'],dict(origin,nature='recherche_question')))
    for b in bibliography:
        proposals.append((b['pub_id'],b['question_id'],{'nature':'citation_contextualisee','source_pub_id':b['source_pub_id']}))
    for edge in graph['liens']:
        # A guideline's whole bibliography cannot be assigned to each of its recommendations.
        if pubs[edge['citant']]['type'] in ('reco','revue'):
            continue
        for qid in origins.get(edge['citant'],set()):
            proposals.append((edge['cite'],qid,{'nature':'reference_de_publication_source','source_pub_id':edge['citant'],'preuves':edge['preuves']}))
    added=[]
    for pid,qid,proof in proposals:
        key=pid,qid
        if key in memory or key in accepted or qid not in active or pubs[pid]['statut_tri']=='exclu':
            continue
        evidence=json.dumps(proof,ensure_ascii=False,sort_keys=True)
        row={'pub_id':pid,'question_id':qid,'etat':'propose','score':'0',
             'empreinte':'citation-question-v1:'+hashlib.sha256(evidence.encode()).hexdigest(),
             'justification':'Origine documentaire explicite ; pertinence clinique à évaluer.',
             'evaluation_pico':json.dumps(dict.fromkeys(('population','intervention','comparateur'),'non_documente')),
             'preuves':json.dumps({'origine_documentaire':proof},ensure_ascii=False),
             'decision_motif':'','date_decision':'','date_proposition':str(dt.date.today())}
        memory[key]=row;added.append(row)
    return candidates+added,added


def enrich(publication_ids=None, *, force=False, max_age=30, pubmed=None, provider=None, root=None):
    import pico_textes
    previous_force=bib._FORCE,pico_textes._FORCE
    try:
        bib._FORCE=pico_textes._FORCE=force
        with bib.source_backoff():
            return _enrich(publication_ids,force=force,max_age=max_age,pubmed=pubmed,provider=provider,root=root)
    finally:
        bib._FORCE,pico_textes._FORCE=previous_force


def due_ids(publications,root=ROOT,max_age=30,force=False):
    selected=[]
    for pub in publications:
        old=load_dossier(pub['pub_id'],root)
        age=1 if old.get('etat')=='partiel' else max_age
        if force or old.get('version')!=VERSION or old.get('identite')!={'doi':pub.get('doi',''),'pmid':pub.get('pmid','')} or not fresh(dossier_path(pub['pub_id'],root),age):
            selected.append(pub['pub_id'])
    return set(selected)


def _enrich(publication_ids=None, *, force=False, max_age=30, pubmed=None, provider=None, root=None):
    root = Path(root or ROOT)
    publications = read_table('publications')[1]
    selected = set(publication_ids) if publication_ids is not None else {p['pub_id'] for p in publications}
    unknown = selected-{p['pub_id'] for p in publications}
    if unknown:
        raise ValueError('Publications inconnues : '+', '.join(sorted(unknown)))
    dossiers = {p['pub_id']: load_dossier(p['pub_id'], root) for p in publications}
    due=due_ids(publications,root,max_age,force)
    todo=[p for p in publications if p['pub_id'] in selected & due]
    pubmed=pubmed or client();provider=provider or OpenAlex()
    identity_recovery={}
    for pub in todo:
        if pub.get('doi') or pub.get('pmid') or pub.get('type')=='essai_en_cours':continue
        if not all(pub.get(k) for k in ('titre','annee','revue')):continue
        from verify_pubmed import verify_by_title
        try:
            found=verify_by_title(pub,pubmed)
            if found:
                duplicate=next((p for p in publications if p['pub_id']!=pub['pub_id'] and
                    (p.get('pmid')==found['pmid'] or (found.get('doi') and normalize_doi(p.get('doi'))==normalize_doi(found['doi'])))),None)
                if duplicate:raise ValueError('Identité déjà attribuée à '+duplicate['pub_id'])
                pub['pmid']=found['pmid']
                if found.get('doi'):pub['doi']=normalize_doi(found['doi'])
                if 'verifie' in pub:pub['verifie']='oui'
        except (RuntimeError,OSError,ValueError) as error:
            identity_recovery[pub['pub_id']]={'etat':'erreur','date':stamp(),'erreur':str(error)}
    eligible = [p for p in todo if (p.get('doi') or p.get('pmid')) and p.get('type') != 'essai_en_cours']
    bib.prefetch(eligible)
    fields, rows = read_table('bibliometrie'); metrics = {r['pub_id']:r for r in rows}
    pubmed = pubmed or client(); provider = provider or OpenAlex()
    notices, failures = {}, {}
    def fetch_notices(pmids):
        if not pmids: return
        try:
            notices.update(pubmed.records(pmids, force=force))
        except (RuntimeError, OSError, ValueError) as error:
            if len(pmids)>1:
                middle=len(pmids)//2; fetch_notices(pmids[:middle]); fetch_notices(pmids[middle:])
            else:
                failures[pmids[0]]=str(error)
    fetch_notices(sorted({p['pmid'] for p in eligible if p.get('pmid')}))
    for pub in todo:
        pid = pub['pub_id']; sources = {}; limits = []
        if pid in identity_recovery:sources['identification']=identity_recovery[pid]
        is_article = (pub.get('doi') or pub.get('pmid')) and pub.get('type') != 'essai_en_cours'
        if is_article:
            row, limits = bib.traiter(pub, dt.date.today().year, sources)
            pmid = pub.get('pmid') or bib.extraire_pmid((sources.get('openalex', {}).get('donnees') or {}).get('ids', {}).get('pmid'))
            if pmid and pmid not in notices and pmid not in failures:
                fetch_notices([pmid])
            if pmid:
                sources['pubmed'] = ({'etat':'disponible', 'date':stamp(), 'donnees':notices[pmid]} if pmid in notices else
                                     {'etat':'erreur', 'date':stamp(), 'erreur':failures.get(pmid,'Notice non retournée')})
            for name in ('icite','semantic_scholar','crossref','pubmed','methodes'):
                sources.setdefault(name,{'etat':'non_applicable','date':stamp(),
                    'detail':'Identifiant ou notice nécessaire non disponible.'})
            conflicts = identity_problem(pub, sources)
            record=sources.get('pubmed',{}).get('donnees') or {}
            if sources.get('pubmed',{}).get('etat')=='disponible' and record.get('title') and record.get('pubdate'):
                from verify_pubmed import check_summary
                if check_summary(record,pub):
                    if 'verifie' in pub:pub['verifie']='oui'
                else:
                    sources['pubmed']['etat']='quarantaine'
                    conflicts.append('pubmed_titre_revue_annee')
            oa = sources.get('openalex', {})
            if oa.get('etat') == 'disponible':
                try:
                    references, coverage = provider.references(oa['donnees'], full=True)
                    sources['references_openalex'] = {'etat':'disponible', 'date':stamp(), 'donnees':references, 'couverture':coverage}
                except (RuntimeError, OSError, ValueError) as error:
                    sources['references_openalex'] = {'etat':'erreur', 'date':stamp(), 'erreur':str(error)}
                    # Preserve the work’s matched references even when the fuller endpoint is unavailable.
                    sources['references_openalex_repli'] = {'etat':'disponible', 'date':stamp(), 'donnees':oa['donnees'].get('referenced_works', [])}
            if sources.get('pubmed', {}).get('etat') == 'disponible':
                try:
                    sections,section_status=full_sections(dict(pub,pmid=pmid))
                    sources['texte_integral']={'etat':'disponible' if sections else 'absent','date':stamp(),'donnees':sections,'detail':section_status}
                except (RuntimeError,OSError,ValueError) as error:
                    sources['texte_integral']={'etat':'erreur','date':stamp(),'erreur':str(error)}
                try:
                    parts, status = methods(dict(pub, pmid=pmid))
                    sources['methodes'] = {'etat':'disponible' if parts else 'absent', 'date':stamp(), 'donnees':parts, 'detail':status}
                except (RuntimeError, OSError, ValueError) as error:
                    sources['methodes'] = {'etat':'erreur', 'date':stamp(), 'erreur':str(error)}
            if not conflicts:
                previous = metrics.get(pid, {})
                meaningful = any(v != '' for k,v in row.items() if k not in ('pub_id','date_maj','age_ans'))
                if not meaningful: row.pop('date_maj', None)
                merged = {k:row.get(k,'') if row.get(k,'') != '' else previous.get(k,'') for k in fields}
                # A failed acquisition is tracked in the dossier, never as an undated metric row.
                if merged.get('date_maj'):
                    metrics[pid] = merged
        else:
            conflicts = []
            sources['bibliometrie'] = {'etat':'non_applicable', 'date':stamp(),
                                       'detail':'Enregistrement de registre ou publication sans DOI/PMID.'}
        references = source_references(sources)
        for wid in sources.get('references_openalex_repli', {}).get('donnees', []):
            references.append({'source':'openalex_repli', 'openalex_id':wid})
        parts = parts_from_sources(sources)
        # An outage must not erase the previously acquired document and reference evidence.
        old = dossiers.get(pid, {})
        if not conflicts and old.get('identite') == {'doi':pub.get('doi',''), 'pmid':pub.get('pmid','')}:
            for ref in old.get('references', []):
                if ref not in references: references.append(ref)
            for part in old.get('parties', []):
                if part not in parts: parts.append(part)
        links = [{'question_id':q['question_id'], 'nature':'origine_question', 'localisation':q['localisation']}
                 for q in read_table('question_sources')[1] if q['pub_id']==pid]
        links += [{'question_id':q['question_id'], 'nature':'citation_source', 'source_pub_id':q['source_pub_id']}
                  for q in read_table('bibliographie_question')[1] if q['pub_id']==pid]
        error = conflicts or any(v['etat']=='erreur' for v in sources.values())
        dossier = {'version':VERSION, 'fetched_at':stamp(), 'pub_id':pid,
                   'identite':{'doi':pub.get('doi',''), 'pmid':pub.get('pmid','')},
                   'etat':'partiel' if error else 'collecte_effectuee' if is_article else 'non_applicable',
                   'bibliometrie':metrics.get(pid,{}), 'sources':sources, 'limites':limits, 'quarantaine':conflicts, 'parties':parts,
                   'references':references, 'questions_documentaires':links,
                   'texte_disponible_pour_pico':bool(parts), 'pertinence_clinique':'evaluation_separee'}
        if old.get('identite') == dossier['identite'] and not conflicts:
            for name,item in sources.items():
                previous=old.get('sources',{}).get(name,{})
                if item['etat'] in ('erreur','absent'):
                    valid=previous if previous.get('etat')=='disponible' else previous.get('dernier_succes')
                    if valid: item['dernier_succes']=valid
        dossiers[pid] = dossier
        write_json(str(dossier_path(pid, root)), dossier)
        # Commit each completed publication, so an interrupted large batch can resume safely.
        write_table('bibliometrie', fields, list(metrics.values()))
        print(pid+' : '+dossier['etat']+' ; '+str(len(references))+' références', flush=True)
    if any('verifie' in p for p in publications) or identity_recovery or any(p.get('pmid') for p in todo):
        write_table('publications',read_table('publications')[0],publications)
    graph = build_graph(publications, dossiers, read_table('bibliographie_question')[1])
    write_json(str(root/'content/citations/latest.json'), graph)
    candidate_fields,candidates=read_table('liens_candidats')
    origins_path=root/'content/veille/origines_questions.json'
    search_origins=json.loads(origins_path.read_text()) if origins_path.exists() else []
    candidates,added=propose_documentary_links(graph,publications,read_table('question_sources')[1],
        read_table('bibliographie_question')[1],candidates,read_table('publication_question')[1],read_table('questions')[1],search_origins)
    # A targeted import must not enqueue unrelated historical bibliography.
    kept=[c for c in added if c['pub_id'] in selected or
          json.loads(c['preuves']).get('origine_documentaire',{}).get('source_pub_id') in selected]
    rejected_ids={(c['pub_id'],c['question_id']) for c in added if c not in kept}
    candidates=[c for c in candidates if (c['pub_id'],c['question_id']) not in rejected_ids]
    added=kept
    if added: write_table('liens_candidats',candidate_fields,candidates)
    summary = {'date':stamp(), 'selection':len(selected), 'traitees':len(todo), 'publications_traitees':[p['pub_id'] for p in todo],
               'en_cache':len(selected)-len(todo), 'dossiers':sum(bool(d) for d in dossiers.values()),
               'partiels':[pid for pid in sorted(selected) if dossiers[pid].get('etat')=='partiel'],
               'publications_candidates_ajoutees':sorted({c['pub_id'] for c in added}), 'candidats_documentaires_ajoutes':len(added), 'liens_citation':len(graph['liens']), 'references_non_resolues':len(graph['non_resolues'])}
    write_json(str(root/'content/publications/latest.json'), summary)
    return summary


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('publications', nargs='*')
    parser.add_argument('--all', action='store_true', help='Toutes les publications, quel que soit leur tri ou canal d’entrée.')
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--max-age', type=int, default=30)
    args=parser.parse_args(argv)
    if args.max_age<0: parser.error('--max-age doit être positif ou nul')
    if not args.all and not args.publications: parser.error('Donner des pub_id ou --all.')
    if args.all and args.publications: parser.error('Choisir --all ou une liste de pub_id.')
    with database_lock():
        previous_force=bib._FORCE
        try:
            bib._FORCE=args.force
            print(json.dumps(enrich(None if args.all else args.publications, force=args.force, max_age=args.max_age), ensure_ascii=False))
        finally:
            bib._FORCE=previous_force
    return 0


if __name__=='__main__':
    raise SystemExit(main())
