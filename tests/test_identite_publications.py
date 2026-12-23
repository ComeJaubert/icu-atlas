import contextlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import lib_notes
import lib_identite_publications as identity
from schema_base import SCHEMA, entetes


TITLE = 'Surviving sepsis campaign: international guidelines for management of sepsis and septic shock 2021.'


def publication(pid, journal, **kw):
    return dict(pub_id=pid, type='reco', titre=TITLE, premier_auteur='Evans L',
                annee='2021', revue=journal, doi='10.1000/'+pid, pmid=pid,
                statut_tri=kw.pop('statut_tri', 'a_trier'), **kw)


class PublicationIdentity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root/'data').mkdir()
        self.patch = patch.object(lib_notes, 'DATA_DIR', str(self.root/'data'))
        self.patch.start(); self.addCleanup(self.patch.stop)
        root_patch = patch.object(identity, 'ROOT', str(self.root))
        root_patch.start(); self.addCleanup(root_patch.stop)
        for name in SCHEMA: lib_notes.write_table(name, entetes(name), [])

    def put(self, name, rows):
        lib_notes.write_table(name, entetes(name), rows)

    def test_joint_publication_has_one_work_and_retains_editions_and_evidence(self):
        a = publication('A', 'Intensive Care Med', statut_tri='retenu')
        b = publication('B', 'Crit Care Med')
        self.put('publications', [b, a])
        self.put('recos', [dict(pub_id='A')])
        self.put('publication_question', [dict(pub_id='A', question_id='Q', justification='original'),
                                          dict(pub_id='B', question_id='Q', justification='secondaire')])
        self.put('liens_candidats', [dict(pub_id='B', question_id='Q', preuves=json.dumps({'pub_id':'B'}))])
        identity.reconcile(self.root)
        self.assertEqual([p['pub_id'] for p in lib_notes.read_table('publications')[1]], ['A'])
        self.assertEqual(len(identity.editions('A', self.root)), 2)
        self.assertEqual(identity.canonical('B', self.root), 'A')
        links = lib_notes.read_table('publication_question')[1]
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]['justification'], 'original')
        candidate = lib_notes.read_table('liens_candidats')[1][0]
        self.assertEqual(json.loads(candidate['preuves'])['pub_id'], 'A')
        self.assertEqual(identity.registry(self.root)['lignes_archivees']['publication_question'][0]['pub_id'], 'B')
        pi, di = identity.identity_indexes(lib_notes.read_table('publications')[1], self.root)
        self.assertEqual(pi['B']['pub_id'], 'A')
        self.assertEqual(di['10.1000/b']['pub_id'], 'A')
        self.assertTrue(identity.known_edition(a, 'B', '10.1000/B', self.root))
        before = {p: p.read_bytes() for p in (self.root/'data').glob('*.csv')}
        identity.reconcile(self.root)
        self.assertTrue(all(p.read_bytes() == raw for p, raw in before.items()))
        # Re-importing the second journal creates no new canonical work.
        self.put('publications', [a, b])
        identity.reconcile(self.root)
        self.assertEqual(len(lib_notes.read_table('publications')[1]), 1)
        self.assertEqual(len(identity.editions('A', self.root)), 2)

    def test_different_year_author_type_or_journal_are_not_merged(self):
        for field, value in [('annee','2026'), ('premier_auteur','Rhodes A'),
                             ('type','essai'), ('revue','Intensive Care Med'),
                             ('titre', TITLE+' Updated guideline')]:
            with self.subTest(field=field):
                a = publication('A', 'Intensive Care Med')
                b = publication('B', 'Crit Care Med'); b[field] = value
                self.put('publications', [a, b])
                self.assertEqual(identity.reconcile(self.root), {})
                self.assertEqual(len(lib_notes.read_table('publications')[1]), 2)

    def test_reimport_does_not_launch_processing(self):
        import lib_import_publications as imports
        a = publication('A', 'ICM', statut_tri='retenu')
        b = publication('B', 'CCM')
        self.put('publications', [a])
        def importer():
            self.put('publications', [a, b])
            return 0
        with patch.object(imports, 'QUEUE', self.root/'queue.json'), \
             patch.object(imports, 'database_lock', contextlib.nullcontext), \
             patch.object(imports, 'run_locked') as run:
            imports.run_publication_import(importer)
            imports.run_publication_import(importer)
            run.assert_not_called()
        self.assertEqual(len(lib_notes.read_table('publications')[1]), 1)

    def test_synthesis_is_reused_only_with_identical_grounding(self):
        from lib_notes import write_json
        import dossiers_questions as dossiers
        path = self.root/'synthesis.json'
        base = {'parties':[{'texte':'exact proof'}], 'publications':[],
                'rattachements':[], 'sources':[], 'candidats':['A','B']}
        merged = dict(base, candidats=['A'])
        tables = {'questions':[{'question_id':'Q'}]}
        for changed in (False, True):
            write_json(str(path), {'empreinte':'old', 'constats':[]})
            current = dict(merged, parties=[{'texte':'changed proof'}]) if changed else merged
            with patch.object(dossiers,'path_for',return_value=path), \
                 patch.object(dossiers,'evidence',side_effect=[(base,'old'),(current,'new')]):
                identity.preserve_syntheses(tables, tables, self.root)
            self.assertEqual(json.loads(path.read_text())['empreinte'], 'old' if changed else 'new')

    def test_citations_are_merged_with_all_proofs_and_without_self_edges(self):
        self.put('publications', [publication('A','ICM'),publication('B','CCM')])
        identity.reconcile(self.root)
        graph = {'liens':[{'citant':'X','cite':'A','preuves':[{'texte':'first'}]},
                          {'citant':'X','cite':'B','preuves':[{'texte':'second'}]},
                          {'citant':'A','cite':'B','preuves':[]}]}
        result = identity.canonical_graph(graph, self.root)
        self.assertEqual(len(result['liens']), 1)
        self.assertEqual(result['liens'][0]['cite'], 'A')
        self.assertEqual(len(result['liens'][0]['preuves']), 2)

    def test_pending_queue_uses_canonical_id(self):
        self.put('publications', [publication('A','ICM'),publication('B','CCM')])
        queue = self.root/'content/rattachements/lots_en_attente.json'
        lib_notes.write_json(str(queue), {'publications':['A','B'], 'questions':['Q']})
        identity.reconcile(self.root)
        self.assertEqual(json.loads(queue.read_text()), {'publications':['A'], 'questions':['Q']})


if __name__ == '__main__': unittest.main()
