"""Une synthèse ne publie ni citations inventées, ni résultats de couples refusés."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import dossiers_questions as dossier


class Dossiers(unittest.TestCase):
    def setUp(self):
        self.tables={k:[] for k in ('questions','publications','liens_candidats','publication_question',
                       'question_sources','enonces','bibliographie_question')+dossier.FACT_TABLES}
        self.tables['questions']=[{'question_id':'Q','etat_question':'active','question':'Test ?'}]
        self.tables['publications']=[{'pub_id':pid,'titre':pid,'doi':'','pmid':'','statut_tri':'indetermine'} for pid in ('P','R','S')]
        self.tables['publication_question']=[{'question_id':'Q','pub_id':'P','etat_lien':'a_evaluer','pertinence':'indirecte','date_lien':'2026-12-18'}]
        self.tables['liens_candidats']=[{'question_id':'Q','pub_id':p,'etat':s} for p,s in [('P','accepte'),('R','rejete')]]
        self.tables['question_sources']=[{'source_id':'SRC','question_id':'Q','pub_id':'S','enonce_id':'E'}]
        self.tables['enonces']=[{'enonce_id':'E','texte':'We suggest treatment.','provenance':'source.txt'}]
        self.document=patch.object(dossier,'publication_document',side_effect=lambda p,d:{'parts':[
            {'champ':'abstract','texte':'Result 12 versus 14.','source':'notice'}] if p['pub_id']=='P' else []})
        self.document.start();self.addCleanup(self.document.stop)

    def value(self):
        return {'etat':'partielle','constats':[{'nature':'resultat','texte':'12 contre 14.',
                'preuves':[{'partie':0,'extrait':'12 versus 14'}]}],
                'limites':['Évaluation méthodologique absente.'],'prochaines_actions':['Lire le texte intégral.']}

    def test_exact_quotes_and_accepted_results_required(self):
        data,_=dossier.evidence('Q',self.tables)
        value=self.value()
        dossier.validate_synthesis(value,data['parties'],{'P','S'},{'P'})
        value['constats'][0]['preuves'][0]['extrait']='inventé'
        with self.assertRaises(ValueError):dossier.validate_synthesis(value,data['parties'],{'P','S'},{'P'})
        with self.assertRaises(ValueError):dossier.validate_synthesis(self.value(),data['parties'],{'P','S'},set())

    def test_rejected_article_never_enters_synthesis_evidence(self):
        data,_=dossier.evidence('Q',self.tables)
        self.assertNotIn('R',{p['pub_id'] for p in data['parties']})

    def test_review_failure_hides_all_proposed_claims(self):
        def reader(task,data,instruction,validate):
            value=self.value() if task=='synthese_question' else {'conforme':False,'raison':'Extrapolation.'}
            validate(value);return value
        with tempfile.TemporaryDirectory() as root:
            result=dossier.generate('Q',reader,self.tables,root)
            self.assertEqual(result['constats'],[])
            self.assertEqual(result['etat'],'insuffisante')

    def test_replay_and_stale_detection_on_changed_decision(self):
        calls=[]
        def reader(task,data,instruction,validate):
            calls.append(task)
            value=self.value() if task=='synthese_question' else {'conforme':True,'raison':'Citations conformes.'}
            validate(value);return value
        with tempfile.TemporaryDirectory() as root:
            dossier.generate('Q',reader,self.tables,root)
            dossier.generate('Q',reader,self.tables,root)
            self.assertEqual(len(calls),2)
            shown=dossier.for_site('Q',self.tables,root)
            self.assertEqual(shown['total'],2)
            self.assertEqual(shown['etats'],{'a_evaluer':1,'rejete':1})
            self.assertTrue(shown['synthese']['actualisee'])
            changed=copy.deepcopy(self.tables)
            changed['publication_question'][0]['pertinence']='directe'
            self.assertFalse(dossier.for_site('Q',changed,root)['synthese']['actualisee'])

    def test_search_coverage_does_not_leak_between_questions(self):
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/'content/automatique/test';folder.mkdir(parents=True)
            (folder/'pubmed.json').write_text(json.dumps({'recherches':[{'question_id':'OTHER','resultats':99}]}))
            self.assertEqual(dossier.for_site('Q',self.tables,root)['recherches'],[])

    def test_published_qualifiers_are_not_inferred_from_suggest(self):
        from importer_source import statement_qualifiers
        self.assertEqual(statement_qualifiers('We suggest treatment.'),{})
        self.assertEqual(statement_qualifiers('(conditional recommendation, very low certainty of evidence)'),
                         {'force':'faible','certitude_grade':'tres_faible'})


if __name__=='__main__':unittest.main()
