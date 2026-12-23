"""Projection de consultation : corpus, recommandations et citations, sans jugement nouveau."""
import re

from importer_source import statement_qualifiers
from lib_questions import canonical_id

FACT_TABLES = ('physio', 'observationnel', 'essais', 'revues', 'recos')


def catalogue(tables):
    facts = {r['pub_id']: (name, r) for name in FACT_TABLES for r in tables[name]}
    result = {}
    for p in tables['publications']:
        name, detail = facts.get(p['pub_id'], ('', {}))
        result[p['pub_id']] = {k: p.get(k, '') for k in ('pub_id', 'titre', 'type', 'annee', 'revue',
                              'premier_auteur', 'acronyme', 'doi', 'pmid', 'nct', 'statut_tri', 'verifie')}
        from lib_identite_publications import editions
        result[p['pub_id']].update(faits=detail, table_faits=name, editions=editions(p['pub_id']))
    return result


def corpus(qid, tables):
    qmap = {q['question_id']: q for q in tables['questions']}
    belongs = lambda r: canonical_id(r['question_id'], qmap) == qid
    records = {}
    def entry(pid):
        return records.setdefault(pid, {'pub_id': pid, 'etat': 'non_evalue', 'pertinence': '',
                                       'source_question': False, 'cite_dans_source': False})
    for c in tables['liens_candidats']:
        if belongs(c): entry(c['pub_id']).update(etat=c['etat'], justification=c.get('decision_motif', ''))
    for l in tables['publication_question']:
        if belongs(l): entry(l['pub_id']).update(etat=l['etat_lien'], pertinence=l.get('pertinence', ''),
                                               justification=l.get('justification', ''))
    for s in tables['question_sources']:
        if belongs(s): entry(s['pub_id'])['source_question'] = True
    for b in tables['bibliographie_question']:
        if belongs(b): entry(b['pub_id'])['cite_dans_source'] = True
    return [records[k] for k in sorted(records)]


def position(text):
    """Seulement une formulation explicite de position, sans inférence sur l'efficacité."""
    text = ' '.join(text.lower().split())
    if re.search(r'insufficient evidence to (?:make|issue) a recommendation|no recommendation can be made', text):
        return 'pas_de_recommandation'
    if re.search(r'we (?:suggest|recommend) (?:against|not\b)|nous (?:suggérons|recommandons) de ne pas', text):
        return 'contre'
    if re.search(r'we (?:suggest|recommend) (?:using|the use of|use of)|nous (?:suggérons|recommandons) d.utiliser', text):
        return 'pour'
    return 'non_precisee'


def recommandations(question):
    """Sources exactes, liens interprétés, puis propos sourcés de synthèse, sans doublon."""
    result = []
    for s in question.get('sources_question', []):
        e = s.get('enonce')
        if e and not any(r['pub_id']==s['pub_id'] and r['texte']==e['texte'] for r in result):
            result.append({'pub_id': s['pub_id'], 'texte': e['texte'], 'force': e.get('force', ''),
                           'certitude': e.get('certitude_grade', ''), 'position': position(e['texte']),
                           'origine': 'Énoncé à l’origine de la question', 'localisation': s['localisation'],
                           'provenance': e['provenance'], 'preuves': []})
    for r in question.get('recommandations', []):
        existing=next((s for s in result if s['pub_id']==r['pub_id'] and s['texte']==r['texte_court']),None)
        if existing:
            existing['force']=existing['force'] or r.get('force','')
            existing['certitude']=existing['certitude'] or r.get('certitude_grade','')
        else:
            result.append({'pub_id': r['pub_id'], 'texte': r['texte_court'], 'force': r.get('force', ''),
                           'certitude': r.get('certitude_grade',''), 'position': position(r['texte_court']),
                           'origine': 'Recommandation rattachée et interprétée', 'preuves': []})
    synth = question.get('dossier', {}).get('synthese')
    if synth and synth.get('actualisee'):
        for c in synth['constats']:
            if c['nature'] != 'recommandation': continue
            proofs = [dict(synth['parties'][p['partie']], texte=p['extrait']) for p in c['preuves']]
            for pid in sorted({p['pub_id'] for p in proofs}):
                if any(r['pub_id'] == pid for r in result): continue
                local = [p for p in proofs if p['pub_id'] == pid]
                qualifiers = {}
                for p in local:
                    qualifiers.update(statement_qualifiers('(' + p['texte'].strip().strip('()') + ')'))
                result.append({'pub_id': pid, 'texte': c['texte'], 'force': qualifiers.get('force', ''),
                               'certitude': qualifiers.get('certitude_grade', ''),
                               'position': position(' '.join(p['texte'] for p in local)),
                               'origine': 'Propos attribués à la source dans la synthèse', 'preuves': local,
                               'publications_citees': sorted({p['pub_id'] for p in proofs})})
    return result
