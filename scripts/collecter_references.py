#!/usr/bin/env python3
"""Explore les références sortantes, au maximum jusqu'au niveau 3.

Recommandations/revues : budget 3 ; autres publications : 1 ; physio : 0.
Aperçu par défaut, --appliquer ajoute seulement des publications à trier.
"""
import argparse
import datetime as dt
import os
import re
import urllib.parse

from bibliometrie import _get_json, SourceRequestError
from lib_notes import ROOT, read_table, write_table, write_json, slug_id
from lib_pubmed import client, normalize_doi, IncompletePubMedRecords
from veille_pubmed import kind, AUTO_TYPE

REPORT_DIR = os.path.join(ROOT, 'content', 'references')
API = 'https://api.openalex.org/works'


class IdentityConflict(ValueError):
    pass


def work_id(value):
    value = (value or '').rstrip('/').split('/')[-1]
    if not re.fullmatch(r'W\d+', value):
        raise ValueError('Identifiant OpenAlex invalide.')
    return value


class OpenAlex:
    def seed(self, publication):
        for field in ('doi', 'pmid'):
            value = publication.get(field)
            if value:
                value = normalize_doi(value) if field == 'doi' else value
                result = _get_json(API+'/'+field+':'+urllib.parse.quote(value, safe=''))
                if result:
                    return result
        return None

    def works(self, identifiers):
        out = {}
        ids = sorted(set(map(work_id, identifiers)))
        for i in range(0, len(ids), 50):
            params = {'filter':'openalex_id:'+'|'.join(ids[i:i+50]), 'per-page':100}
            data = _get_json(API+'?'+urllib.parse.urlencode(params))
            if not isinstance(data, dict) or 'results' not in data:
                raise RuntimeError('Lot OpenAlex incomplet.')
            for work in data['results']:
                out[work_id(work['id'])] = work
        return out

    def references(self, work, full=True):
        if not full:
            return [{'work_id':x,'raw_doi':None,'raw_reference_string':None} for x in work.get('referenced_works',[])], 'referenced_works_reutilises'
        data = _get_json(API+'/'+work_id(work['id'])+'/references')
        if data is None:  # Older/unknown records: preserve the coverage limitation explicitly.
            return [{'work_id':x,'raw_doi':None,'raw_reference_string':None} for x in work.get('referenced_works',[])], 'referenced_works_seulement'
        if 'references' not in data:
            raise RuntimeError('Liste de références OpenAlex invalide.')
        references = data['references']
        dois = sorted({normalize_doi(r['raw_doi']) for r in references if not r.get('work_id') and r.get('raw_doi')})
        resolved = {}
        simple = [d for d in dois if re.fullmatch(r'10\.\d{4,9}/[a-z0-9._/-]+',d)]
        complex_dois = sorted(set(dois)-set(simple))
        def resolve_batch(batch):
            params = {'filter':'doi:'+'|'.join('https://doi.org/'+d for d in batch),'per-page':100}
            try:
                result = _get_json(API+'?'+urllib.parse.urlencode(params))
            except SourceRequestError as error:
                if error.status != 400:
                    raise
                if len(batch)>1:
                    middle=len(batch)//2
                    resolve_batch(batch[:middle]); resolve_batch(batch[middle:])
                else:
                    complex_dois.extend(batch)
                return
            if not isinstance(result,dict) or 'results' not in result:
                raise RuntimeError('Résolution DOI OpenAlex incomplète.')
            resolved.update({normalize_doi(w.get('doi')):w['id'] for w in result['results'] if w.get('doi')})
        for i in range(0,len(simple),50):
            resolve_batch(simple[i:i+50])
        # Raw bibliographies sometimes concatenate DOI and PMID, or use punctuation
        # interpreted as filter syntax. Resolve these by exact path, never by title guess.
        for doi in sorted(set(complex_dois)):
            try:
                result=_get_json(API+'/doi:'+urllib.parse.quote(doi,safe=''))
            except SourceRequestError as error:
                if error.status not in (400,422):
                    raise
                result=None
            if result and normalize_doi(result.get('doi'))==doi:
                resolved[doi]=result['id']
        references = [dict(r,work_id=r.get('work_id') or resolved.get(normalize_doi(r.get('raw_doi')))) for r in references]
        return references, 'liste_complete_fournie_par_openalex' 


def metadata(work, notice=None):
    ids = work.get('ids') or {}
    pmid = str(ids.get('pmid') or '').rstrip('/').split('/')[-1]
    pmid = pmid if pmid.isdigit() else ''
    doi = normalize_doi(work.get('doi'))
    if notice:
        notice_doi = next((x['value'] for x in notice['articleids'] if x['idtype']=='doi'), '')
        if doi and notice_doi and normalize_doi(notice_doi) != doi:
            raise IdentityConflict('DOI OpenAlex/PubMed contradictoires pour '+pmid)
        return {'pmid':pmid, 'doi':doi or normalize_doi(notice_doi), 'titre':notice['title'],
                'annee':notice['pubdate'], 'premier_auteur':notice['sortfirstauthor'], 'revue':notice['source'],
                'type':AUTO_TYPE.get(kind(notice['pubtype'],notice['title']), 'non_classe')}
    authors = work.get('authorships') or []
    source = ((work.get('primary_location') or {}).get('source') or {})
    return {'pmid':pmid, 'doi':doi, 'titre':work.get('title') or '', 'annee':str(work.get('publication_year') or ''),
            'premier_auteur':((authors[0].get('author') or {}).get('display_name') or '') if authors else '',
            'revue':source.get('display_name') or '', 'type':'revue' if work.get('type')=='review' else 'non_classe'}


def explore(publications, seeds, provider, pubmed, depth=3, primary_depth=1, physio_depth=0, max_nodes=2000):
    """Parcours en largeur, dédoublonné ; les chemins restent dans les arêtes du rapport."""
    from lib_identite_publications import identity_indexes, known_edition
    by_pmid, by_doi = identity_indexes(publications)
    identifiers = {p['pub_id'] for p in publications}
    rows, nodes, edges, stops, unresolved, missing = [], {}, [], [], [], []
    report = {'date':dt.datetime.now(dt.timezone.utc).isoformat(), 'racines':[p['pub_id'] for p in seeds],
              'profondeur_max':depth, 'limite_noeuds':max_nodes, 'noeuds':nodes, 'liens':edges,
              'arrets':stops, 'non_resolues':unresolved, 'absentes_openalex':missing, 'limite_atteinte':False,
              'couverture':'références disponibles chez OpenAlex ; pas une garantie d’exhaustivité'}

    def budget(type_):
        return min(depth, physio_depth if type_=='physio' else depth if type_ in ('reco','revue') else primary_depth)

    def register_checked(work, level, notice=None, seed=None):
        wid = work_id(work['id'])
        if wid in nodes:
            return nodes[wid]
        if len(nodes) >= max_nodes:
            report['limite_atteinte'] = True
            return None
        data = metadata(work, notice)
        pid_match, doi_match = by_pmid.get(data['pmid']), by_doi.get(data['doi'])
        if pid_match and doi_match and pid_match['pub_id'] != doi_match['pub_id']:
            raise IdentityConflict('Conflit PMID/DOI dans la base ; fusion à examiner.')
        existing = seed or pid_match or doi_match
        edition = existing and known_edition(existing, data['pmid'], data['doi'])
        if existing and not edition and data['pmid'] and existing.get('pmid') and data['pmid'] != existing['pmid']:
            raise IdentityConflict('Correspondance OpenAlex/PMID contradictoire.')
        if existing and not edition and data['doi'] and existing.get('doi') and data['doi'] != normalize_doi(existing['doi']):
            raise IdentityConflict('Correspondance OpenAlex/DOI contradictoire.')
        if existing:
            data['type'] = existing['type']
            pub_id = existing['pub_id']
            status = existing.get('statut_tri')
        elif (data['doi'] or data['pmid']) and data['titre'] and re.fullmatch(r'\d{4}',data['annee']):
            pub_id = slug_id(data['premier_auteur'].split(' ')[0] or 'REFERENCE',data['annee'],identifiers)
            identifiers.add(pub_id)
            row = dict(data, pub_id=pub_id, statut_tri='a_trier',source_entree='citations',date_entree=str(dt.date.today()),verifie='non')
            rows.append(row)
            if data['pmid']:
                by_pmid[data['pmid']] = row
            if data['doi']:
                by_doi[data['doi']] = row
            status = 'a_trier'
        else:
            pub_id, status = None, None
            unresolved.append({'work_id':wid,'raison':'identifiant, titre ou année manquant','metadata':data})
        node = dict(data, work_id=wid, pub_id=pub_id, niveau=level, statut_tri=status)
        nodes[wid] = node
        return node

    quarantined = set()
    def register(work, level, notice=None, seed=None):
        wid = work_id(work['id'])
        if wid in quarantined:
            return None
        try:
            return register_checked(work,level,notice,seed)
        except IdentityConflict as error:
            quarantined.add(wid)
            unresolved.append({'work_id':wid,'niveau':level,'raison':'conflit_identifiants',
                               'detail':str(error),'openalex_doi':work.get('doi'),
                               'openalex_ids':work.get('ids'),
                               'pubmed_identifiants':notice.get('articleids') if notice else None})
            stops.append({'work_id':wid,'raison':'conflit_identifiants'})
            return None

    works, frontier = {}, []
    print('Résolution de %d racines…' % len(seeds), flush=True)
    for seed in seeds:
        if seed.get('statut_tri') == 'exclu':
            stops.append({'pub_id':seed['pub_id'],'raison':'publication_exclue'})
            continue
        if not budget(seed['type']):
            stops.append({'pub_id':seed['pub_id'],'raison':'budget_type_nul'})
            continue
        work = provider.seed(seed)
        if not work:
            missing.append(seed['pub_id'])
            continue
        wid = work_id(work['id'])
        node = register(work,0,seed=seed)
        if node:
            works[wid] = work
            frontier.append((wid,budget(seed['type'])))
    expanded = {}
    for level in range(1, depth+1):
        print('Niveau %d : %d bibliographies à explorer, %d notices connues.' % (level,len(frontier),len(nodes)), flush=True)
        pending, next_edges = {}, []
        for wid, remaining in frontier:
            if remaining <= expanded.get(wid,0):
                continue
            expanded[wid] = remaining
            references, coverage = provider.references(works[wid], full=nodes[wid]['type'] in ('reco','revue'))
            nodes[wid]['bibliographie_source'] = coverage
            if not references:
                stops.append({'work_id':wid,'raison':'aucune_reference_disponible'})
            for ref in references:
                target = ref.get('work_id')
                if target:
                    target = work_id(target)
                    next_edges.append({'citant':wid,'cite':target,'niveau':level, 'reference':ref})
                    pending[target] = max(pending.get(target,0),remaining-1)
                else:
                    unresolved.append(dict(ref,citant=wid,niveau=level,raison='reference_non_identifiee_par_openalex'))
        if not pending:
            break
        unseen = sorted(set(pending)-set(works))
        room = max_nodes-len(nodes)
        if len(unseen) > room:
            report['limite_atteinte'] = True
            for wid in unseen[room:]:
                stops.append({'work_id':wid,'raison':'limite_noeuds'})
                pending.pop(wid)
            unseen = unseen[:room]
        print('Niveau %d : récupération de %d notices OpenAlex nouvelles.' % (level,len(unseen)), flush=True)
        found = provider.works(unseen) if unseen else {}
        for wid in set(unseen)-set(found):
            missing.append(wid)
            pending.pop(wid,None)
        # Shared PubMed cache, only PMID candidates not already in the base.
        pmids = {metadata(w)['pmid'] for w in found.values() if metadata(w)['pmid'] and metadata(w)['pmid'] not in by_pmid}
        print('Niveau %d : %d notices à résoudre dans PubMed.' % (level,len(pmids)), flush=True)
        unavailable = set()
        def fetch_notices(ids):
            if not ids:
                return {}
            try:
                return pubmed.records(ids)
            except IncompletePubMedRecords as error:
                if len(ids) == 1:
                    unavailable.add(ids[0])
                    unresolved.append({'pmid':ids[0],'niveau':level,'raison':'notice_pubmed_incomplete','detail':str(error)})
                    return {}
                middle = len(ids)//2
                return dict(fetch_notices(ids[:middle]), **fetch_notices(ids[middle:]))
        notices = fetch_notices(sorted(pmids))
        works.update(found)
        frontier = []
        for wid, remaining in pending.items():
            if metadata(works[wid])['pmid'] in unavailable:
                stops.append({'work_id':wid,'raison':'notice_pubmed_incomplete'})
                continue
            node = register(works[wid],level,notices.get(metadata(works[wid])['pmid']))
            if not node:
                continue
            remaining = min(remaining,budget(node['type']))
            if node['statut_tri']=='exclu':
                remaining = 0
            if remaining:
                frontier.append((wid,remaining))
            else:
                stops.append({'work_id':wid,'raison':'profondeur_ou_type_ou_exclusion'})
        edges.extend(next_edges)
    report['ajouts'] = rows
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('publications',nargs='*',help='pub_id racines ; défaut : recommandations et revues retenues.')
    parser.add_argument('--profondeur',type=int,choices=(1,2,3),default=3)
    parser.add_argument('--profondeur-etudes',type=int,choices=(0,1,2,3),default=1)
    parser.add_argument('--profondeur-physio',type=int,choices=(0,1),default=0)
    parser.add_argument('--max-noeuds',type=int,default=2000)
    parser.add_argument('--appliquer',action='store_true')
    args = parser.parse_args(argv)
    if args.max_noeuds < 1:
        parser.error('--max-noeuds doit être positif')
    fields, publications = read_table('publications')
    by_id = {p['pub_id']:p for p in publications}
    if set(args.publications)-set(by_id):
        parser.error('pub_id inconnu')
    seeds = [by_id[p] for p in dict.fromkeys(args.publications)] if args.publications else [p for p in publications if p['type'] in ('reco','revue') and p['statut_tri']=='retenu']
    report = explore(publications,seeds,OpenAlex(),client(),args.profondeur,args.profondeur_etudes,args.profondeur_physio,args.max_noeuds)
    report['applique'] = False
    # Keep a versioned discovery path even if the subsequent CSV write fails.
    path = os.path.join(REPORT_DIR,dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'.json')
    write_json(path,report)
    if args.appliquer and report['ajouts']:
        write_table('publications',fields,publications+report['ajouts'])
    report['applique'] = args.appliquer
    write_json(path,report)
    write_json(os.path.join(REPORT_DIR,'latest.json'),report)
    print('%d racines, %d noeuds, %d ajouts%s, %d références non résolues ; limite atteinte : %s.' % (
        len(seeds),len(report['noeuds']),len(report['ajouts']), ' appliqués' if args.appliquer else ' proposés',len(report['non_resolues']),report['limite_atteinte']))
    return 0


if __name__ == '__main__':
    from lib_import_publications import run_publication_import
    import sys
    sys.exit(run_publication_import(main))
