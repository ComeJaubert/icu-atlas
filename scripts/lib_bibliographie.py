"""Relations documentaires : citer pour une question n'est pas valider une preuve clinique."""
import datetime as dt
import json
from lib_questions import digest


def merge(rows, evidence_by_pair):
    """Ajoute les citations sans perdre les anciennes sources, versions ou décisions."""
    memory={(r['question_id'],r['pub_id'],r['source_pub_id']):dict(r) for r in rows}
    for (pid,qid),proofs in evidence_by_pair.items():
        by_source={}
        for proof in proofs:
            by_source.setdefault(proof['document'],[]).append(proof)
        for source,items in by_source.items():
            key=qid,pid,source
            old=memory.get(key)
            known={digest(p):p for p in (json.loads(old['preuves']) if old else [])}
            known.update({digest(p):p for p in items})
            memory[key]={'question_id':qid,'pub_id':pid,'source_pub_id':source,
                         'preuves':json.dumps(list(known.values()),ensure_ascii=False),
                         'ajoute_le':old['ajoute_le'] if old else str(dt.date.today())}
    return list(memory.values())


def for_site(rows, publications, candidates, links, aliases=None):
    """Regroupe les alias et enrichit l'affichage par l'état clinique courant, sans le modifier."""
    aliases=aliases or {}
    grouped={}
    for row in rows:
        qid=aliases.get(row['question_id'],row['question_id'])
        key=qid,row['pub_id'],row['source_pub_id']
        grouped.setdefault(key,{})
        grouped[key].update({digest(p):p for p in json.loads(row['preuves'])})
    cmap={(aliases.get(c['question_id'],c['question_id']),c['pub_id']):c for c in candidates}
    lmap={(aliases.get(l['question_id'],l['question_id']),l['pub_id']):l for l in links}
    result={}
    for (qid,pid,source_id),proofs in grouped.items():
        pub,source=publications[pid],publications[source_id]
        key=qid,pid;link=lmap.get(key);candidate=cmap.get(key)
        evaluation={'etat':link['etat_lien'] if link else candidate['etat'] if candidate else 'non_evalue',
                    'pertinence':link.get('pertinence','') if link else '',
                    'justification':link.get('justification','') if link else candidate.get('decision_motif','') if candidate else ''}
        result.setdefault(qid,[]).append({
            'pub_id':pid,'titre':pub['titre'],'pmid':pub.get('pmid',''),'doi':pub.get('doi',''),
            'annee':pub.get('annee',''),'revue':pub.get('revue',''),
            'statut_tri':pub.get('statut_tri',''),'motif_exclusion':pub.get('motif_exclusion',''),
            'source_pub_id':source_id,'source':{'pub_id':source_id,'titre':source['titre'],
                'nom':source.get('acronyme') or source['titre'],'pmid':source.get('pmid',''),'doi':source.get('doi','')},
            'evaluation':evaluation,'preuves':list(proofs.values())})
    return result
