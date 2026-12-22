"""Régressions sur les relations CSV et la restitution des données collectées."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import schema_base as schema
import build


class Integrite(unittest.TestCase):
    def setUp(self):
        self.tables = {t: schema.lire(t) for t in schema.SCHEMA}

    def check(self):
        with patch.object(schema, 'lire', side_effect=lambda t: self.tables[t]), contextlib.redirect_stdout(io.StringIO()):
            return schema.check()

    def test_base_actuelle(self):
        self.assertEqual(self.check(), 0)

    def test_doublons_cles(self):
        for table in ('questions', 'essais', 'bibliometrie', 'publication_question', 'bibliographie_question'):
            with self.subTest(table=table):
                original = copy.deepcopy(self.tables[table])
                self.tables[table].append(self.tables[table][1][:])
                self.assertEqual(self.check(), 1)
                self.tables[table] = original

    def test_ligne_incomplete(self):
        self.tables['questions'][1].pop()
        self.assertEqual(self.check(), 1)

    def test_bibliographie_requires_the_citing_document_and_exact_offsets(self):
        i=self.tables['bibliographie_question'][0].index('preuves')
        original=self.tables['bibliographie_question'][1][i]
        for mutate in (lambda p:p.update(document='OTHER'),lambda p:p.update(fin=p['fin']+1)):
            proofs=json.loads(original);mutate(proofs[0])
            self.tables['bibliographie_question'][1][i]=json.dumps(proofs)
            self.assertEqual(self.check(),1)
        self.tables['bibliographie_question'][1][i]=original

    def test_build_refuse_base_invalide(self):
        with patch.object(schema, 'check', return_value=1), patch.object(build.shutil, 'copyfile') as copier:
            with self.assertRaises(SystemExit):
                build.main()
            copier.assert_not_called()

    def test_references_inconnues(self):
        for table, col in (('questions', 'ma_reference'), ('revues', 'etudes_incluses'), ('recos', 'remplace')):
            with self.subTest(table=table):
                i = self.tables[table][0].index(col)
                before = self.tables[table][1][i]
                self.tables[table][1][i] = 'INCONNU-9999'
                self.assertEqual(self.check(), 1)
                self.tables[table][1][i] = before

    def test_paysage_reutilise_uniquement_si_requete_identique(self):
        q = build.lire('questions')[0]
        q['pubmed_requete'] = 'critical care'
        with tempfile.TemporaryDirectory() as tmp, patch.object(build, 'PAYSAGE_DIR', tmp):
            path = Path(tmp) / (q['question_id'] + '.json')
            for requete, expected in (('critical care', {'total': 42}), ('ancienne requete', {})):
                path.write_text(json.dumps({'requete': requete, 'comptes': {'total': 42}, 'par_annee': {'2026': 3}, 'date': '2026-12-18'}))
                result = build.questions_depuis_csv({}, [q])[0]
                self.assertEqual(result['pubmed']['comptes'], expected)


if __name__ == '__main__':
    unittest.main()
