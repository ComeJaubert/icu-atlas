"""Projection du tableau de bord développeur, sans documents bruts ni appels réseau."""
from collections import Counter
from pathlib import Path
import json

from etat_base import etat
from lib_import_publications import pending_work
from lib_notes import ROOT, read_table


def dashboard():
    names = ('publications', 'questions', 'publication_question', 'liens_candidats',
             'question_sources', 'bibliographie_question', 'enonces', 'bibliometrie',
             'physio', 'observationnel', 'essais', 'revues', 'recos', 'decisions')
    tables = {name: read_table(name)[1] for name in names}
    relationships = []
    for table, kind, status in (
        ('publication_question', 'rattachement', 'etat_lien'),
        ('liens_candidats', 'candidature', 'etat'),
        ('question_sources', 'source', None),
        ('bibliographie_question', 'bibliographie', None),
    ):
        relationships.extend({'publication': r['pub_id'], 'question': r['question_id'],
                              'nature': kind, 'etat': r.get(status, '') if status else '',
                              'source': r.get('source_pub_id', ''),
                              **({k: r.get(k, '') for k in ('score', 'justification', 'decision_motif',
                                  'date_proposition', 'date_decision')} if kind == 'candidature' else {})}
                             for r in tables[table])
    status_path = Path(ROOT) / 'content/traitements/etat.json'
    progress = {}
    if status_path.exists():
        raw = json.loads(status_path.read_text())
        progress = {k: raw[k] for k in ('etat', 'etape', 'debut', 'fin') if k in raw}
    return {
        'tables': {name: len(rows) for name, rows in tables.items()},
        'travaux': etat(),
        'questions': {r['question_id']: {'titre': r['question'], 'etat': r['etat_question'],
                                       'thematique': r['thematique']} for r in tables['questions']},
        'relations': relationships,
        'tri': dict(Counter(r['statut_tri'] for r in tables['publications'])),
        'file': pending_work(), 'traitement': progress,
    }
