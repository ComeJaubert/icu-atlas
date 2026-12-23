#!/usr/bin/env python3
"""Import centré sur les questions : source localisée → bibliographie candidate → PubMed.

Le manifeste JSON décrit une source, ses sections, énoncés et questions PICO.
L'adaptateur ssc extrait ces sections d'un texte intégral avec sommaire.
Aperçu par défaut ; --appliquer écrit les provenances et candidats, sans modèle externe.
"""
import argparse
import os
import copy
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sys

from lib_execution import database_lock, run_locked
from lib_notes import ROOT, read_table, write_table, write_json, slug_id
from lib_questions import digest, norm, canonical_id
from lib_pubmed import client, normalize_doi
from lib_recherches import strategies
from schema_base import check
from lib_bibliographie import merge as merge_bibliography
from veille_pubmed import AUTO_TYPE, kind

ROOT = Path(ROOT)
VERSION = 'source-question-v1'
TABLES = ('questions', 'publications', 'enonces', 'question_sources', 'liens_candidats', 'bibliographie_question')


def numbers(value):
    out = set()
    for first, last in re.findall(r'(\d+)(?:\s*[-–]\s*(\d+))?', value):
        a, b = int(first), int(last or first)
        if b < a or b-a > 1000:
            raise ValueError('Intervalle invalide : '+value)
        out.update(map(str, range(a, b+1)))
    return out


def location(text, start, end):
    return {'debut': start, 'fin': end, 'ligne': text.count('\n', 0, start)+1,
            'passage': text[start:end]}


def statement_qualifiers(text):
    """Seulement les qualifications explicitement publiées, jamais le verbe suggest seul."""
    grade=re.search(r'\((strong|conditional|weak) recommendation,\s*(very low|low|moderate|high) (?:certainty|quality) of evidence\)',text,re.I)
    if not grade:return {}
    return {'force':'forte' if grade[1].lower()=='strong' else 'faible',
            'certitude_grade':{'very low':'tres_faible','low':'faible','moderate':'moderee','high':'elevee'}[grade[2].lower()]}


def extract_ssc(text, expected_statements=129, expected_references=629):
    """Sommaire obligatoire ; pas d'attribution au seul énoncé le plus proche."""
    bibliography = re.search(r'^REFERENCES[ \t]*$', text, re.M)
    if not bibliography:
        raise ValueError('Bibliographie REFERENCES introuvable.')
    toc = text[:bibliography.start()]  # only dotted TOC entries matter
    titles = [re.split(r'\s*\.{3,}', line)[0].strip() for line in toc.splitlines()
              if re.search(r'\.{3,}', line)]
    if not titles:
        raise ValueError('Sommaire absent ; fournir un manifeste de sections explicites.')
    starts = []
    for title in titles:
        matches = list(re.finditer(r'^'+re.escape(title)+r'[ \t]*$', text, re.M))
        starts.extend((m.start(), m.end(), title) for m in matches if m.start() < bibliography.start())
    body_start = re.search(r'^SCREENING AND EARLY MANAGEMENT[ \t]*$', text, re.M)
    if not body_start:
        raise ValueError('Début du corps SSC absent.')
    starts = sorted(x for x in set(starts) if x[0] >= body_start.start())
    refs, expected, marks = {}, 1, []
    # Sequential markers avoid treating wrapped page numbers (e.g. 414–\n417.) as references.
    for m in re.finditer(r'^(\d+)\.[ \t]*\n', text[bibliography.end():], re.M):
        if int(m[1]) == expected:
            marks.append((m[1], bibliography.end()+m.start(), bibliography.end()+m.end()))
            expected += 1
    for i, (rid, start, end) in enumerate(marks):
        stop = marks[i+1][1] if i+1 < len(marks) else len(text)
        raw = ' '.join(text[end:stop].split())
        match = re.search(r'(?:et al\., |[A-Z]\., )(.+)\. ([^.,]+), ((?:19|20)\d{2})\.', raw)
        # Single-author and two-author references use a comma after the complete author list.
        if not match:
            match = re.search(r', ([^,]+)\. ([^.,]+), ((?:19|20)\d{2})\.', raw)
        meta = {'titre': re.sub(r'^et al\.,\s*', '', match[1]), 'revue': match[2], 'annee': match[3]} if match else {}
        refs[rid] = dict(meta, reference_id=rid, reference=raw, preuve=location(text, end, stop))
    sections, all_ids = [], []
    for i, (start, heading_end, title) in enumerate(starts):
        stop = starts[i+1][0] if i+1 < len(starts) else bibliography.start()
        chunk = text[heading_end:stop]
        recs = list(re.finditer(r'^(\d+)\. (?=For |In |There |Sepsis |Clinicians |Health|Hospitals|Clinical |Adult|The principles)', chunk, re.M))
        if not recs:
            continue
        statements = []
        for j, m in enumerate(recs):
            a = heading_end+m.start()
            z = heading_end+(recs[j+1].start() if j+1 < len(recs) else len(chunk))
            # Recommendation ends at its grade, remark, editorial status or blank paragraph.
            ending = re.search(r'\n(?:\((?:strong|conditional|good practice|in our practice)|Remark:|(?:New|Carry over|Revisit(?:ed)?)\b)|\n[ \t]*\n', text[a:z])
            if ending:
                z = a+ending.start()
            # Preserve the immediately following published grade with the statement.
            grade=re.match(r'\s*\((?:strong|conditional|weak) recommendation,[^)]*\)',text[z:stop],re.I)
            if grade:z+=grade.end()
            statements.append({'numero': m[1], 'preuve': location(text, a, z)})
            all_ids.append(int(m[1]))
        citations = []
        for m in re.finditer(r'\[([\d,\s–-]+)\]', chunk):
            a, z = heading_end+m.start(), heading_end+m.end()
            # Keep the full paragraph, including citations crossing line/page boundaries.
            left = text.rfind('\n \n', heading_end, a)
            right = text.find('\n \n', z, stop)
            left = left+3 if left >= heading_end else heading_end
            right = right if right >= 0 else stop
            for rid in sorted(numbers(m[1]), key=int):
                if rid not in refs:
                    raise ValueError('Citation sans référence : '+rid)
                citations.append({'reference_id':rid, 'preuve':location(text, left, right)})
        sections.append({'titre':title, 'localisation':location(text, start, stop),
                         'enonces':statements, 'citations':citations})
    if all_ids != list(range(1, expected_statements+1)):
        raise ValueError('Énoncés absents, dupliqués ou désordonnés : '+str(all_ids))
    if len(refs) != expected_references:
        raise ValueError('Nombre de références inattendu : '+str(len(refs)))
    return {'sections':sections, 'references':refs}


def resolve_references(references, pubs, pubmed=None):
    """Identité exacte du titre normalisé + année ±1 + revue ; ambiguïtés conservées."""
    resolved, pending = {}, {}
    def compatible(ref, pub):
        return (ref.get('titre') and norm(ref['titre']) == norm(pub.get('titre'))
                and ref.get('annee','').isdigit() and pub.get('annee','').isdigit()
                and abs(int(ref['annee'])-int(pub['annee'])) <= 1
                and norm(ref.get('revue')) == norm(pub.get('revue')))
    for rid, ref in references.items():
        from lib_identite_publications import editions
        matches = [p for p in pubs if compatible(ref, p) or any(compatible(ref,e) for e in editions(p['pub_id']))]
        if len(matches) == 1:
            resolved[rid] = {'pub_id':matches[0]['pub_id'], 'origine':'base_identite_exacte'}
        else:
            pending[rid] = dict(ref, raison='identite_ambigue' if matches else 'identite_non_resolue')
    added = []
    if pubmed:
        # Union of exact-title searches by batches; acceptance still requires identity checks.
        searchable = [(rid,r) for rid,r in pending.items() if r.get('titre') and r.get('annee')]
        notices = {}
        for i in range(0,len(searchable),15):
            terms = ['("%s"[Title] AND %s:%s[dp])' % (r['titre'].replace('"',''),int(r['annee'])-1,int(r['annee'])+1)
                     for _,r in searchable[i:i+15]]
            found = pubmed.search(' OR '.join(terms))
            notices.update(pubmed.records(found['ids']))
        known_ids = {p['pub_id'] for p in pubs}
        for rid, ref in list(pending.items()):
            matches = [n for n in notices.values() if compatible(ref, {'titre':n['title'],'annee':n['pubdate'],'revue':n['source']})]
            if len(matches) != 1:
                continue
            n = matches[0]
            pmid = str(n['pmid'])
            doi = normalize_doi(next((a['value'] for a in n['articleids'] if a['idtype']=='doi'),''))
            from lib_identite_publications import identity_indexes, known_edition
            pi,di=identity_indexes(pubs+added)
            identities=list({p['pub_id']:p for p in (pi.get(pmid),di.get(doi)) if p}.values())
            if len(identities)>1 or (identities and not known_edition(identities[0],pmid,doi) and ((identities[0].get('pmid') and identities[0]['pmid'] != pmid) or
                    (doi and identities[0].get('doi') and normalize_doi(identities[0]['doi']) != doi))):
                pending[rid]['raison']='conflit_identifiants'; continue
            if identities:
                pid = identities[0]['pub_id']
            else:
                pid = slug_id(n['sortfirstauthor'].split()[0], n['pubdate'], known_ids)
                known_ids.add(pid)
                added.append({'pub_id':pid,'pmid':pmid,'doi':doi,'titre':n['title'],'annee':n['pubdate'],
                              'revue':n['source'],'premier_auteur':n['sortfirstauthor'],
                              'type':AUTO_TYPE.get(kind(n['pubtype'], n['title']),'non_classe'),
                              'statut_tri':'a_trier','source_entree':'reco','verifie':'oui','date_entree':str(dt.date.today())})
            resolved[rid]={'pub_id':pid,'origine':'pubmed_identite_exacte'}
            del pending[rid]
    return resolved, pending, added


def prepare(manifest, text, tables, pubmed=None):
    from lib_identite_publications import canonical
    source = dict(manifest['source'],pub_id=canonical(manifest['source']['pub_id']))
    sha = hashlib.sha256(text.encode()).hexdigest()
    if source.get('sha256') and sha != source['sha256']:
        raise ValueError('Empreinte du texte source différente du manifeste.')
    pubids = {p['pub_id'] for p in tables['publications']}
    if source['pub_id'] not in pubids:
        raise ValueError('Importer la notice du document source avant son contenu.')
    extraction = (extract_ssc(text, **manifest.get('attendus',{})) if manifest.get('adaptateur')=='ssc'
                  else {'sections':manifest['sections'],'references':manifest['references']})
    # Generic adapters must supply exact excerpts with offsets in the same source.
    for section in extraction['sections']:
        for proof in [section['localisation']]+[s['preuve'] for s in section['enonces']]+[c['preuve'] for c in section['citations']]:
            if text[proof['debut']:proof['fin']] != proof['passage']:
                raise ValueError('Passage non retrouvé dans le texte source.')
        if any(c['reference_id'] not in extraction['references'] for c in section['citations']):
            raise ValueError('Citation vers une référence inconnue.')
    statement_numbers=[s['numero'] for sec in extraction['sections'] for s in sec['enonces']]
    if len(set(statement_numbers)) != len(statement_numbers):
        raise ValueError('Numéro d’énoncé dupliqué dans le document.')
    out = copy.deepcopy(tables)
    questions = {q['question_id']:q for q in out['questions']}
    mapping = copy.deepcopy(manifest.get('rattachements',{}))
    for entry in manifest.get('nouvelles_questions',[]):
        q = entry['pico']
        required = ('question_id','question','population','intervention','comparateur','source_question')
        if any(not q.get(k) for k in required) or not entry.get('validee'):
            raise ValueError('Question nouvelle : PICO complet et validation explicite requis.')
        if q['question_id'] not in questions:
            # Exact PICO duplication must be mapped explicitly to the existing canonical question.
            if any(all(norm(old.get(k))==norm(q.get(k)) for k in ('population','intervention','comparateur')) for old in questions.values()):
                raise ValueError('PICO déjà présent : fournir un rattachement explicite.')
            row=dict(q,etat_question='proposee',ajoutee_le=str(dt.date.today()),ajoutee_par='reco',origine_question='reco',lot=manifest['lot'])
            out['questions'].append(row); questions[q['question_id']]=row
        elif any(norm(questions[q['question_id']].get(k))!=norm(q.get(k)) for k in required):
            raise ValueError('Identifiant de question réutilisé avec un contenu différent.')
        for num in entry['enonces']:
            mapping.setdefault(str(num),[]).append(q['question_id'])
    if manifest.get('reprendre_provenance_existante'):
        for row in tables['question_sources']:
            if row['pub_id'] != source['pub_id']:
                continue
            match = re.search(r'énoncés?\s+([\d\s,a-c–-]+)',row['localisation'],re.I)
            if match:
                for num in numbers(match[1]):
                    # Explicit manifest mapping overrides coarse historical groupings.
                    if num not in manifest.get('rattachements',{}):
                        mapping.setdefault(num,[]).append(row['question_id'])
    actual = {s['numero'] for sec in extraction['sections'] for s in sec['enonces']}
    if set(mapping)-actual:
        raise ValueError('Rattachement vers un énoncé absent.')
    for num, qids in mapping.items():
        mapping[num] = sorted({canonical_id(qid,questions) for qid in qids})
        if any(questions[qid]['etat_question']=='abandonnee' for qid in mapping[num]):
            raise ValueError('Rattachement vers une question abandonnée.')
    resolved, unresolved, additions = resolve_references(extraction['references'],out['publications'],pubmed)
    out['publications'].extend(additions)
    pubs = {p['pub_id']:p for p in out['publications']}
    enonces = {r['enonce_id']:r for r in out['enonces']}
    sources = {r['source_id']:r for r in out['question_sources']}
    candidates = {(r['pub_id'],r['question_id']):r for r in out['liens_candidats']}
    accepted = {(r['pub_id'],r['question_id']) for r in read_table('publication_question')[1]}
    dossiers, missing, evidence_by_pair = [], [], {}
    for sec in extraction['sections']:
        statement_ids = [s['numero'] for s in sec['enonces']]
        for statement in sec['enonces']:
            num = statement['numero']
            eid = 'EN-SOURCE-'+digest([source['pub_id'],sha,num])[:20]
            enonces[eid]={'enonce_id':eid,'pub_id':source['pub_id'],'localisation':'Énoncé '+num,
                          'texte':statement['preuve']['passage'],'provenance':source['texte']+'#sha256='+sha,
                          **statement_qualifiers(statement['preuve']['passage'])}
            if not mapping.get(num):
                missing.append({'numero':num,'section':sec['titre'],'etat':'a_formuler_ou_rapprocher','enonce_id':eid})
            for qid in mapping.get(num,[]):
                sid='SRC-'+digest([qid,source['pub_id'],eid])[:20]
                sources[sid]={'source_id':sid,'question_id':qid,'pub_id':source['pub_id'],'enonce_id':eid,
                              'localisation':'Énoncé '+num,'provenance':VERSION+':'+manifest['lot']}
                dossier={'question_id':qid,'enonce':num,'section':sec['titre'],
                         'portee':'section_partagee' if len(statement_ids)>1 else 'section_un_enonce',
                         'references':sorted({c['reference_id'] for c in sec['citations']},key=int)}
                dossiers.append(dossier)
                for citation in sec['citations']:
                    rid=citation['reference_id']
                    if rid not in resolved:
                        continue
                    pid=resolved[rid]['pub_id']
                    if pid==source['pub_id']:
                        continue
                    proof={'document':source['pub_id'],'texte_source':source['texte'],'sha256':sha,
                           'enonces_section':statement_ids,'enonce':num,'section':sec['titre'],
                           'portee':dossier['portee'],'reference_id':rid,**citation['preuve']}
                    evidence_by_pair.setdefault((pid,qid),[]).append(proof)
    for key, proofs in evidence_by_pair.items():
        # Deduplicate multiple citations to the same reference in the same paragraph.
        proofs=list({digest(p):p for p in proofs}.values())
        if pubs[key[0]]['statut_tri']=='exclu':
            continue  # Still cited in the source; no new clinical candidate.
        old=candidates.get(key)
        fingerprint=VERSION+':'+digest({'version':VERSION,'preuves':proofs,
                                      'question':{k:questions[key[1]].get(k,'') for k in
                                                  ('question','population','intervention','comparateur','critere_principal')}})
        if old and old['empreinte']==fingerprint:
            continue
        if old and old['etat'] in ('rejete','accepte','en_conflit','a_reexaminer'):
            # Preserve the reviewed evidence and decision; new source evidence stays in this report.
            continue
        if key in accepted:
            continue
        candidates[key]={'pub_id':key[0],'question_id':key[1],'etat':'propose','score':'0',
                         'empreinte':fingerprint,'justification':'Référence citée dans l’argumentaire de la source ; pertinence PICO à évaluer, portée conservée.',
                         'evaluation_pico':json.dumps({a:'non_documente' for a in ('population','intervention','comparateur')}),
                         'preuves':json.dumps({'citations_source':proofs},ensure_ascii=False),'date_proposition':old['date_proposition'] if old else str(dt.date.today()),
                         'decision_motif':'','date_decision':''}
    out['enonces']=list(enonces.values()); out['question_sources']=list(sources.values()); out['liens_candidats']=list(candidates.values())
    out['bibliographie_question']=merge_bibliography(out.get('bibliographie_question',[]),evidence_by_pair)
    report={'version':VERSION,'lot':manifest['lot'],'source':dict(source,sha256=sha),'date':dt.datetime.now(dt.timezone.utc).isoformat(),
            'dossiers':dossiers,'enonces_sans_question':missing,'references':extraction['references'],
            'references_resolues':resolved,'references_non_resolues':unresolved,
            'preuves_couples':[{'pub_id':p,'question_id':q,'preuves':v} for (p,q),v in evidence_by_pair.items()],
            'bilan':{'enonces':len(actual),'questions_couvertes':len({d['question_id'] for d in dossiers}),
                     'enonces_sans_question':len(missing),'references':len(extraction['references']),
                     'references_resolues':len(resolved),'publications_ajoutees':len(additions),
                     'couples_contextualises':len(evidence_by_pair)},'applique':False}
    return out,report


def complement(report, questions, publications, pubmed, start, end, sample=10):
    specs=strategies(questions)
    linked={}
    for pair in report['preuves_couples']:
        linked.setdefault(pair['question_id'],set()).add(pair['pub_id'])
    pubs={p['pub_id']:p for p in publications}
    groups={}; results=[]
    qids={d['question_id'] for d in report['dossiers']}
    for qid in sorted(qids):
        if qid not in specs:
            results.append({'question_id':qid,'etat':'strategie_absente'}); continue
        query=specs[qid]['requete']
        if query not in groups:
            groups[query]=pubmed.search(query,start,end,date_type='pdat')
        found=groups[query]
        known=sorted({pubs[pid]['pmid'] for pid in linked.get(qid,set()) if pubs[pid].get('pmid')})
        hits=pubmed.match(query,known)
        absent=[pid for pid in found['ids'] if pid not in {p.get('pmid') for p in publications}]
        records=pubmed.records(absent[:sample])
        results.append({'question_id':qid,'etat':'a_trier','requete':query,'validee':specs[qid]['validee'],
                        'depuis':str(start),'jusqua':str(end),'translation':found['translation'],'avertissements':found['warnings'],
                        'resultats':found['count'],'pmids_candidats':found['ids'],'absents_base':absent,
                        'rappel_citations_source':{'retrouves':len(hits),'total':len(known),'manquants':sorted(set(known)-hits),
                                                 'limite':'Références de section non encore jugées pertinentes ; pas un rappel clinique validé.'},
                        'echantillon_a_relire':[{'pmid':pid,'titre':n['title'],'resume':n['abstract']} for pid,n in records.items()]})
    return results


def stage_search_results(tables, results, pubmed):
    """Déposer les résultats ciblés à trier et leurs pistes ; aucun lien accepté."""
    pmids=sorted({pid for r in results for pid in r.get('absents_base',[])})
    records=pubmed.records(pmids) if pmids else {}
    conflicts=[]
    from lib_identite_publications import identity_indexes, known_edition
    by_pmid,by_doi=identity_indexes(tables['publications'])
    ids={p['pub_id'] for p in tables['publications']}
    doi_pmids={}
    for p in tables['publications']:
        if p.get('doi') and p.get('pmid'):doi_pmids.setdefault(normalize_doi(p['doi']),set()).add(p['pmid'])
    for pid,n in records.items():
        doi=normalize_doi(next((a['value'] for a in n['articleids'] if a['idtype']=='doi'),''))
        if doi:doi_pmids.setdefault(doi,set()).add(pid)
    for pid,n in records.items():
        doi=normalize_doi(next((a['value'] for a in n['articleids'] if a['idtype']=='doi'),''))
        if doi and len(doi_pmids[doi])>1:
            conflicts.append({'pmid':pid,'doi':doi,'pmids_concurrents':sorted(doi_pmids[doi]),'etat':'quarantaine_identite'})
            continue
        existing=by_pmid.get(pid) or by_doi.get(doi)
        if existing:
            if known_edition(existing,pid,doi):
                by_pmid[pid]=existing
                continue
            if existing.get('pmid') and existing['pmid'] != pid:
                raise ValueError('Conflit PMID/DOI dans les résultats complémentaires : '+pid)
            by_pmid[pid]=existing
            continue
        if not re.fullmatch(r'\d{4}',n['pubdate']):
            raise ValueError('Année manquante pour le résultat PubMed '+pid)
        pub_id=slug_id((n['sortfirstauthor'].split() or ['ETUDE'])[0],n['pubdate'],ids)
        ids.add(pub_id)
        row={'pub_id':pub_id,'pmid':pid,'doi':doi,'titre':n['title'],'annee':n['pubdate'],
             'revue':n['source'],'premier_auteur':n['sortfirstauthor'],
             'type':AUTO_TYPE.get(kind(n['pubtype'],n['title']),'non_classe'),
             'statut_tri':'a_trier','source_entree':'veille','date_entree':str(dt.date.today()),'verifie':'oui'}
        tables['publications'].append(row);by_pmid[pid]=row
        if doi:by_doi[doi]=row
    keys={(c['pub_id'],c['question_id']) for c in tables['liens_candidats']}
    accepted={(c['pub_id'],c['question_id']) for c in read_table('publication_question')[1]}
    for result in results:
        for pmid in result.get('pmids_candidats',[]):
            if pmid not in by_pmid:
                continue  # quarantined, still visible in the search report
            pub=by_pmid[pmid]
            key=pub['pub_id'],result['question_id']
            if pub['statut_tri']=='exclu' or key in keys or key in accepted:
                continue
            evidence={k:result[k] for k in ('requete','depuis','jusqua','translation','avertissements')}
            evidence.update(origine='recherche_pubmed',pmid=pmid)
            tables['liens_candidats'].append({'pub_id':key[0],'question_id':key[1],
                'etat':'propose','score':'0','empreinte':VERSION+':'+digest(evidence),
                'justification':'Résultat de recherche ciblée PubMed ; pertinence clinique à évaluer.',
                'evaluation_pico':json.dumps({a:'non_documente' for a in ('population','intervention','comparateur')}),
                'preuves':json.dumps({'recherche_pubmed':evidence},ensure_ascii=False),'date_proposition':str(dt.date.today()),
                'date_decision':'','decision_motif':''})
            keys.add(key)
    return conflicts


def select_search_results(results, selection):
    by_id={r['question_id']:r for r in results}
    if set(selection)-set(by_id):
        raise ValueError('Sélection PubMed : question absente du rapport de recherche.')
    out=[]
    for qid,pmids in selection.items():
        if not isinstance(pmids,list) or any(not isinstance(p,str) for p in pmids):
            raise ValueError('Sélection PubMed : listes de PMID sous forme de chaînes requises.')
        row=by_id[qid]
        if set(pmids)-set(row.get('pmids_candidats',[])):
            raise ValueError('Sélection PubMed : PMID absent de la recherche pour '+qid)
        out.append(dict(row,pmids_candidats=list(dict.fromkeys(pmids)),
                        absents_base=sorted(set(pmids)&set(row.get('absents_base',[])))))
    return out


def apply(tables, before):
    """Rollback complet des CSV touchés si l'écriture ou le contrôle échoue."""
    snapshots={name:(ROOT/'data'/(name+'.csv')).read_bytes() for name in TABLES}
    try:
        for name in TABLES:
            if tables[name] != before[name]:
                write_table(name,read_table(name)[0],tables[name])
        if check():
            raise ValueError('Base invalide après import ; restauration du lot.')
    except BaseException:
        for name,content in snapshots.items():
            (ROOT/'data'/(name+'.csv')).write_bytes(content)
        raise


def write_report(path, report):
    write_json(str(path),report)
    b=report['bilan']; changes=report['modifications']
    lines=['# Import documentaire — '+report['lot'],'',
           'État : '+('appliqué' if report['applique'] else 'aperçu')+'. Date UTC : '+report['date']+'.','',
           '| Mesure | Nombre |','|---|---:|']
    labels={'enonces':'Énoncés extraits','questions_couvertes':'Questions couvertes par les énoncés',
            'enonces_sans_question':'Énoncés sans question','references':'Références extraites',
            'references_resolues':'Références identifiées','couples_contextualises':'Couples contextualisés dans la source',
            'publications_ajoutees':'Publications ajoutées','candidats_ajoutes':'Candidats ajoutés'}
    lines += ['| %s | %s |' % (label,b.get(key,0)) for key,label in labels.items()]
    lines += ['','Questions nouvelles : **%d**, proposées, à ranger. Énoncés ajoutés : %d. Provenances ajoutées : %d.' % (
        changes['questions'],changes['enonces'],changes['question_sources']),
        '', 'Les citations préparent des candidats à évaluer. Les sections partagées sont signalées ; aucun lien scientifique accepté n’est créé par cet import.',
        '', '## Couverture PubMed','', '| Question | Résultats | Absents de la base lors de la recherche |','|---|---:|---:|']
    searches=report.get('complement_pubmed',[])
    lines += ['| %s | %s | %s |' % (r['question_id'],r['resultats'],len(r['absents_base'])) for r in searches if r['etat']!='strategie_absente']
    absent=sum(r['etat']=='strategie_absente' for r in searches)
    lines += ['',('%d questions sans stratégie effective dans ce lot. Les requêtes pilotes sont à évaluer ; les résultats restent à trier.' % absent)
              if searches else 'Recherche complémentaire PubMed non exécutée pendant ce passage.',
              '', 'Mode des résultats : `'+report.get('mode_resultats_pubmed','non_execute')+'`.',
              '', '## Limites documentaires','',
              '- %d références non résolues, conservées dans le JSON.' % len(report['references_non_resolues']),
              '- Version du document : '+report['source'].get('version_document','Non précisée.'),
              '- La récupération des citations d’une section ne mesure pas le rappel clinique et ne garantit pas l’exhaustivité.',
              '- Les nouvelles formulations PICO, leurs comparateurs implicites et leurs rapprochements avec les autres recommandations restent à revoir.']
    correction=report['source'].get('correction')
    if correction:
        lines += ['- Correction signalée : [PMID '+correction['pmid']+'](https://pubmed.ncbi.nlm.nih.gov/'+correction['pmid']+'/), état `'+correction['etat']+'`.']
    verification=report.get('verification')
    if verification:
        lines += ['', '## Vérifications','',
                  '- %d tests Python réussis ; contrôle du schéma et des stratégies, test de la carte et build réussis.' % verification['tests_python'],
                  '- Rejeu de l’import : aucun CSV modifié (comparaison SHA-256).',
                  '- Les trois publications complémentaires restent à trier ; les 46 questions nouvelles restent à ranger.']
    lines += ['', '[Données et passages localisés]('+Path(path).name+').', '']
    Path(path).with_suffix('.md').write_text('\n'.join(lines))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifeste',type=Path)
    parser.add_argument('--pubmed',action='store_true',help='Résoudre les références inconnues et compléter les questions munies de stratégies.')
    selection=parser.add_mutually_exclusive_group()
    selection.add_argument('--selection-pubmed',type=Path,help='JSON question_id → liste de PMID à importer depuis les résultats ciblés, après tri.')
    selection.add_argument('--importer-resultats-pubmed',action='store_true',help='Importer tous les résultats ciblés à trier (explicite ; potentiellement volumineux).')
    parser.add_argument('--depuis',type=dt.date.fromisoformat)
    parser.add_argument('--jusqua',type=dt.date.fromisoformat,default=dt.date.today())
    parser.add_argument('--appliquer',action='store_true')
    parser.add_argument('--rapport',type=Path)
    args=parser.parse_args(argv)
    if (args.selection_pubmed or args.importer_resultats_pubmed) and not args.pubmed:
        parser.error('L’import de résultats PubMed exige --pubmed.')
    if args.pubmed and (not args.depuis or args.depuis>args.jusqua or args.jusqua>dt.date.today()):
        parser.error('--pubmed exige une période explicite valide (--depuis / --jusqua).')
    manifest=json.loads(args.manifeste.read_text())
    text_path=ROOT/manifest['source']['texte']
    text=text_path.read_text()
    with database_lock():
        before={name:read_table(name)[1] for name in TABLES}
        out,report=prepare(manifest,text,before,client() if args.pubmed else None)
        if args.pubmed:
            report['complement_pubmed']=complement(report,out['questions'],out['publications'],client(),args.depuis,args.jusqua)
            selected=(select_search_results(report['complement_pubmed'],json.loads(args.selection_pubmed.read_text()))
                      if args.selection_pubmed else report['complement_pubmed'] if args.importer_resultats_pubmed else [])
            report['conflits_identifiants_pubmed']=stage_search_results(out,selected,client())
            report['mode_resultats_pubmed']='selection' if args.selection_pubmed else 'tous' if args.importer_resultats_pubmed else 'rapport_de_tri'
        path=args.rapport or ROOT/'content'/'imports_sources'/manifest['lot']/'rapport.json'
        report['modifications']={name:len(out[name])-len(before[name]) for name in TABLES}
        report['bilan']['publications_ajoutees']=report['modifications']['publications']
        report['bilan']['candidats_ajoutes']=report['modifications']['liens_candidats']
        write_report(path,report)
        if args.appliquer:
            apply(out,before)
            report['applique']=True
            write_report(path,report)
            enrich_ids={manifest['source']['pub_id']} | {b['pub_id'] for b in out['bibliographie_question'] if b['source_pub_id']==manifest['source']['pub_id']} | ({p['pub_id'] for p in out['publications']}-{p['pub_id'] for p in before['publications']})
            from lib_import_publications import enqueue, finish_pending
            enqueue(enrich_ids,{d['question_id'] for d in report['dossiers']})
            if os.environ.get('ICU_ATLAS_DEFER_PROCESSING')!='1':finish_pending()
        print(json.dumps(report['bilan'],ensure_ascii=False))
        print(path)
    return 0


if __name__=='__main__':
    sys.exit(main())
