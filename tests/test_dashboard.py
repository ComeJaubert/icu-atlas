import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from lib_dashboard import dashboard
from lib_notes import read_table


class DashboardTests(unittest.TestCase):
    def test_snapshot_preserves_relationship_types_and_states(self):
        data = dashboard()
        self.assertEqual(data['tables']['publications'], len(read_table('publications')[1]))
        for name, kind in [('publication_question', 'rattachement'), ('liens_candidats', 'candidature'),
                           ('question_sources', 'source'), ('bibliographie_question', 'bibliographie')]:
            self.assertEqual(len([r for r in data['relations'] if r['nature'] == kind]), len(read_table(name)[1]))
        candidate = next(r for r in read_table('liens_candidats')[1] if r['etat'] == 'rejete')
        self.assertTrue(any(r['publication'] == candidate['pub_id'] and r['question'] == candidate['question_id']
                            and r['nature'] == 'candidature' and r['etat'] == 'rejete' for r in data['relations']))
        exported = next(r for r in data['relations'] if r['nature'] == 'candidature' and r['publication'] == candidate['pub_id'] and r['question'] == candidate['question_id'])
        self.assertEqual(exported['justification'], candidate['justification'])
        self.assertEqual(exported['decision_motif'], candidate['decision_motif'])
        self.assertEqual(exported['score'], candidate['score'])
        self.assertTrue(any(not q['thematique'] for q in data['questions'].values()))
        self.assertNotIn('preuves', data)


if __name__ == '__main__':
    unittest.main()
