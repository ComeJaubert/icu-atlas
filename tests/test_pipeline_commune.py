"""Quatre phases, reprise durable, lecture unique et synthèse sans effets de bord."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pipeline_source as flow
REAL_TRI=flow.tri_publication
import traiter_lot as common
import enrichir_publications as enrichment
import dossiers_questions as dossiers
from lib_import_publications import enqueue, pending_work


def q(qid='Q'):
    return {'question_id':qid,'question':'A versus B ?','etat_question':'active','thematique':'T',
            'population':'Adults','intervention':'A','comparateur':'B','pubmed_requete':'a[tiab]'}


def pub():
    return {'pub_id':'P','titre':'Study','type':'essai','statut_tri':'a_trier','doi':'','pmid':''}


def candidate(state='propose'):
    return {'pub_id':'P','question_id':'Q','etat':state,'preuves':'{}','decision_motif':'',
            'evaluation_pico':'{}','empreinte':'source-question-v1:fixture'}


class CommonEngine(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.tables={t:[] for t in flow.ALL_TABLES}
        self.tables.update(publications=[pub()],questions=[q()],liens_candidats=[candidate()])
        self.text='Adults allocated to A or B.'
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.stack.enter_context(patch.object(flow,'read_table',side_effect=lambda t:([],copy.deepcopy(self.tables[t]))))
        self.stack.enter_context(patch.object(flow,'transaction',side_effect=self.persist))
        self.stack.enter_context(patch.object(flow,'load_config',return_value={}))
        self.stack.enter_context(patch.object(flow,'publication_document',side_effect=self.document))
        self.stack.enter_context(patch.object(flow,'prepare_document_for_analysis',side_effect=lambda doc,config:doc))
        self.stack.enter_context(patch('gerer_questions.candidates',side_effect=lambda qs,ps,ds,ls,cs,config,top:(cs,{})))
        self.stack.enter_context(patch.object(flow,'prescreen',return_value={}))
        self.tri=self.stack.enter_context(patch.object(flow,'tri_publication',return_value={'etat':'indetermine','raison':'Effectif absent.'}))
        self.review=self.stack.enter_context(patch.object(flow,'review_candidate',side_effect=self.reject))

    def persist(self,tables):
        self.tables.update(copy.deepcopy(tables))

    def document(self,p,details):
        return {'pub_id':p['pub_id'],'parts':[{'source':'notice','champ':'abstract','texte':self.text}],
                'pico':dict.fromkeys(('population','intervention','comparateur','critere_principal'),''),
                'texte':self.text,'empreinte':flow.digest(self.text)}

    def reject(self,c,q,doc,links,config,**kwargs):
        self.assertTrue(doc['acquisition_complete'])
        c.update(etat='rejete',decision_motif='Population différente',date_decision='2026-12-23')
        return {'decision':'hors_sujet'}

    def run_engine(self):return flow.analyse_lot({'P'},root=self.root,reader=Mock(),workers=1)

    def test_unchanged_replay_does_not_reread_indeterminate_facts_or_rejected_pair(self):
        self.assertEqual(self.run_engine()['etat'],'termine')
        self.run_engine()
        self.assertEqual(self.tri.call_count,1);self.assertEqual(self.review.call_count,1)
        self.assertEqual(self.tables['liens_candidats'][0]['etat'],'rejete')

    def test_new_document_reopens_only_recorded_automatic_decision(self):
        self.run_engine();self.text+=' New methods.';self.run_engine()
        self.assertEqual(self.tri.call_count,2);self.assertEqual(self.review.call_count,2)

    def test_human_refusal_never_reopened_without_automatic_memory(self):
        self.tables['liens_candidats']=[dict(candidate('rejete'),decision_motif='Décision humaine')]
        self.run_engine();self.text+=' New methods.';self.run_engine()
        self.review.assert_not_called()
        self.assertEqual(self.tables['liens_candidats'][0]['decision_motif'],'Décision humaine')

    def test_source_statement_is_used_only_for_its_own_publication(self):
        self.tables['question_sources']=[{'pub_id':'P','question_id':'Q','enonce_id':'E'},
            {'pub_id':'OTHER','question_id':'Q','enonce_id':'OTHER_E'}]
        self.tables['enonces']=[{'enonce_id':'E','provenance':'source','texte':'Own source statement.'},
            {'enonce_id':'OTHER_E','provenance':'source','texte':'Other paper argument.'}]
        def compare(c,q,doc,links,config,**kwargs):
            self.assertIn('Own source statement.',doc['texte'])
            self.assertNotIn('Other paper argument.',doc['texte'])
            return self.reject(c,q,doc,links,config,**kwargs)
        self.review.side_effect=compare;self.run_engine()

    def test_publication_characterized_once_for_two_questions(self):
        self.tables['questions'].append(q('Q2'))
        self.tables['liens_candidats'].append(dict(candidate(),question_id='Q2'))
        self.run_engine()
        self.tri.assert_called_once();self.assertEqual(self.review.call_count,2)

    def test_unmatched_publication_is_still_characterized(self):
        self.tables['liens_candidats']=[]
        result=self.run_engine()
        self.tri.assert_called_once();self.review.assert_not_called()
        self.assertEqual(result['publications_caracterisees'],1)

    def test_error_in_one_pair_restores_all_decisions_for_that_publication(self):
        self.tables['questions'].append(q('Q2'))
        self.tables['liens_candidats'].append(dict(candidate(),question_id='Q2'))
        self.review.side_effect=[{'decision':'ambigu'},RuntimeError('reader failed')]
        result=self.run_engine()
        self.assertEqual(result['etat'],'a_reprendre')
        self.assertTrue(all(c['etat']=='propose' for c in self.tables['liens_candidats']))

    def test_analysis_never_fetches_methods(self):
        with patch.object(flow,'methods',side_effect=AssertionError('hidden acquisition')):
            doc=self.document(pub(),{});doc['acquisition_complete']=True
            def reader(task,data,instruction,validate):
                result={'etat':'indetermine','raison':'Documentation insuffisante'};validate(result);return result
            result=REAL_TRI(pub(),doc,reader)
        self.assertEqual(result['etat'],'indetermine')



class GroupedReading(unittest.TestCase):
    def test_missing_question_and_fabricated_quote_are_rejected(self):
        from evaluer_lecture_groupee import grouped_reading
        doc={'parts':[{'source':'notice','champ':'abstract','texte':'Adults compared A with B.'}]}
        def bad_reader(task,data,instruction,validate):
            value={'faits':{'etat':'indetermine','raison':'Inconnu'},'comparaisons':[]}
            validate(value);return value
        with self.assertRaises(ValueError):grouped_reading(pub(),[q()],doc,bad_reader)

    def test_joint_contract_reads_once_and_matches_a_known_pico_case(self):
        from evaluer_lecture_groupee import grouped_reading,compare
        from pico_semantique import AXES
        text='Adults compared A with B.';calls=[]
        def reader(task,data,instruction,validate):
            calls.append(task)
            lecture={'decision':'directe','pico_publication':dict.fromkeys(AXES,''),
                'axes':{axis:{'etat':'equivalent' if axis in AXES[:3] else 'non_applicable',
                    'raison':'Comparaison documentée','citations':[{'partie':0,'extrait':text}] if axis in AXES[:3] else []} for axis in AXES},
                'restrictions':[],'motifs_ambiguite':[]}
            value={'faits':{'etat':'indetermine','raison':'Effectif absent'},'comparaisons':[{'question_id':'Q','lecture':lecture}]}
            validate(value);return value
        result=grouped_reading(pub(),[q()],{'parts':[{'texte':text}]},reader)
        self.assertEqual(calls,['lecture_groupee_experimentale'])
        self.assertEqual(compare(result,{'Q':'directe'})['accords'],1)
        result['comparaisons'][0]['lecture']['axes']['population']['citations'][0]['extrait']='Invented'
        with self.assertRaises(ValueError):
            grouped_reading(pub(),[q()],{'parts':[{'texte':text}]},lambda *a:result)


class CommonOrchestrator(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        enqueue({'P'},{'Q'},root=self.root)
        self.tables={'publications':[pub()],'questions':[q()],'liens_candidats':[candidate()],
                     'publication_question':[],'question_sources':[]}
        self.events=[];self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(common,'read_table',side_effect=lambda t:([],self.tables[t])))
        self.stack.enter_context(patch.object(common,'refresh_statements'))
        self.stack.enter_context(patch.object(enrichment,'enrich',side_effect=lambda *a,**k:self.event('acquire',{'publications_traitees':['P']})))
        self.stack.enter_context(patch.object(flow,'analyse_lot',side_effect=lambda *a,**k:self.event('analyse',{'etat':'termine','questions':['Q'],'decisions':{},'couples_restants':0})))
        self.stack.enter_context(patch.object(dossiers,'acquire_support',side_effect=lambda *a,**k:self.event('support',{})))
        self.synthesis=self.stack.enter_context(patch.object(dossiers,'generate',side_effect=lambda *a,**k:self.event('synthese',{})))
        self.build=self.stack.enter_context(patch.object(common,'run_locked',side_effect=lambda *a,**k:self.event('build',None)))

    def event(self,name,value):self.events.append(name);return value

    def test_one_acquisition_one_analysis_one_synthesis_one_build_and_final_ack(self):
        common.process(root=self.root,reader=Mock())
        self.assertEqual([e for e in self.events if e!='support'],['acquire','analyse','synthese','build'])
        self.assertEqual(pending_work(self.root),{'publications':[],'questions':[]})
        self.assertEqual(json.loads((self.root/'content/traitements/etat.json').read_text())['etat'],'termine')

    def test_failed_synthesis_preserves_work_and_prevents_build(self):
        self.synthesis.side_effect=RuntimeError('synthesis failed')
        with self.assertRaises(RuntimeError):common.process(root=self.root,reader=Mock())
        self.assertEqual(pending_work(self.root)['publications'],['P']);self.build.assert_not_called()
        self.assertEqual(json.loads((self.root/'content/traitements/etat.json').read_text())['etat'],'a_reprendre')

    def test_failed_final_build_preserves_work_for_replay(self):
        self.build.side_effect=RuntimeError('build failed')
        with self.assertRaises(RuntimeError):common.process(root=self.root,reader=Mock())
        self.assertEqual(pending_work(self.root)['publications'],['P'])
        self.build.side_effect=lambda *a,**k:self.event('build',None)
        common.process(root=self.root,reader=Mock())
        self.assertEqual(pending_work(self.root)['publications'],[])

    def test_synthesis_compatibility_entry_only_generates(self):
        with patch.object(dossiers,'generate',return_value={'etat':'partielle'}) as generate, \
             patch.object(dossiers,'acquire_support',side_effect=AssertionError('no acquisition')), \
             patch.object(flow,'tri_publication',side_effect=AssertionError('no tri')), \
             patch.object(flow,'review_candidate',side_effect=AssertionError('no arbitration')):
            result=dossiers.complete_question('Q',Mock(),root=self.root)
        self.assertEqual(result['etat'],'partielle');generate.assert_called_once()


if __name__=='__main__':unittest.main()
