import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_rattachements as runner


class Run(unittest.TestCase):
    def test_completed_run_records_applied_decisions_and_errors_separately(self):
        rows={'publications':[{'pub_id':p,'titre':p,'statut_tri':'a_trier'} for p in ('P1','P2','P3')],
              'questions':[{'question_id':'Q','etat_question':'active'}],
              'liens_candidats':[{'pub_id':p,'question_id':'Q','etat':'propose','score':'70'} for p in ('P1','P2')],
              'publication_question':[],'enonces':[],'question_sources':[]}
        def resolve(c,q,doc,links,config):
            if c['pub_id']=='P2': raise RuntimeError('network unavailable')
            c.update(etat='en_conflit',decision_motif='Comparateur non documenté')
            links.append({'pub_id':'P1','question_id':'Q','etat_lien':'en_conflit'})
            return {'decision':'ambigu','etape':'panel'}
        with tempfile.TemporaryDirectory() as tmp,patch.object(runner,'read_table',side_effect=lambda t:([],rows.get(t,[]))), \
             patch.object(runner,'publication_document',side_effect=lambda p,d:p),patch.object(runner,'load_config',return_value={}), \
             patch.object(runner,'resolve',side_effect=resolve),patch.object(runner,'persist') as persist,patch.object(runner,'run_locked'):
            self.assertEqual(runner.execute(Path(tmp),2),1)
            status=json.loads((Path(tmp)/'etat.json').read_text())
            self.assertEqual(status['etat'],'termine_avec_erreurs')
            self.assertEqual(status['traites'],1)
            self.assertEqual(status['erreurs'],1)
            self.assertEqual(status['restants'],0)
            self.assertEqual(status['initial']['publications_sans_candidat'],1)
            persist.assert_called_once()
            self.assertEqual(rows['liens_candidats'][1]['etat'],'propose')
            self.assertTrue((Path(tmp)/'rapport.md').exists())

if __name__=='__main__':unittest.main()
