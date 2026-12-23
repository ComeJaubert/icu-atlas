import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from lib_analytics import cell, datasets, export, missing, profile


class AnalyticsTests(unittest.TestCase):
    def test_missingness_keeps_zero_and_explicit_unknown(self):
        for value in ('', '  ', '{}', '[]', 'null', None):
            self.assertTrue(missing(value))
        for value in ('0', 'non', 'indetermine', 'false'):
            self.assertFalse(missing(value))
        report = profile(['n'], [{'n': '0'}, {'n': ''}, {'n': '2,5'}])['colonnes'][0]
        self.assertEqual((report['presents'], report['manquants']), (2, 1))
        self.assertTrue(report['numerique'])
        self.assertEqual(report['minimum'], 0)
        self.assertEqual(report['maximum'], 2.5)
        self.assertEqual(profile(['n'], [])['colonnes'][0]['manquants'], 0)

    def test_structured_evidence_is_not_exported_raw(self):
        self.assertEqual(cell('{"passage":"raw document"}'), '[JSON : 1 élément(s)]')
        self.assertEqual(cell('[]'), '')
        self.assertEqual(cell('normal text'), 'normal text')

    def test_discovers_csv_and_crosses_publication_tables(self):
        with tempfile.TemporaryDirectory() as root:
            data = Path(root)/'data'; data.mkdir()
            def write(name, fields, rows):
                with (data/(name+'.csv')).open('w', newline='') as handle:
                    writer = csv.DictWriter(handle, fieldnames=fields, delimiter=';')
                    writer.writeheader(); writer.writerows(rows)
            write('publications', ['pub_id','type','titre','doi'], [{'pub_id':'P','type':'essai','titre':'Trial','doi':'123'}, {'pub_id':'U','type':'non_classe','titre':'Unknown'}])
            write('essais', ['pub_id','n'], [{'pub_id':'P','n':'0'}])
            write('nouveau_csv', ['id','valeur'], [{'id':'A','valeur':'0'}])
            tables = datasets(root)
            self.assertIn('nouveau_csv', tables)
            rows = tables['couverture_publications']['lignes']
            self.assertEqual(rows[0]['fiche_structuree'], 'présente')
            self.assertEqual(rows[0]['bibliometrie'], 'absente')
            self.assertEqual(rows[1]['fiche_structuree'], 'type à classer')
            folder = Path(root)/'export'; export(folder, root)
            self.assertTrue((folder/'nouveau_csv.js').exists())
            summary = json.loads((folder/'profils.js').read_text().split(' = ', 1)[1].strip().rstrip(';'))
            self.assertEqual(summary['nouveau_csv']['lignes'], 1)
            self.assertEqual(summary['nouveau_csv']['colonnes'][1]['presents'], 1)


if __name__ == '__main__':
    unittest.main()
