import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import arbitrer_liens as arbitration
from gerer_questions import accept_link, decisions
from test_pico_semantique import result


class Arbitration(unittest.TestCase):
    def setUp(self):
        self.c = {'pub_id':'P','question_id':'Q','etat':'propose'}
        self.q = {'question_id':'Q'}
        self.doc = {'pub_id':'P','parts':[{'source':'test','champ':'abstract','texte':'Patients received A or B.'}]}

    def resolve(self, decision, links=None):
        links = links if links is not None else []
        with patch.object(arbitration,'assess',return_value={'direct_structurel':False}), \
             patch.object(arbitration,'prepare_question'), patch.object(arbitration,'prepare_document'), \
             patch.object(arbitration,'panel',return_value={'decision':decision,'tours':[{}]}):
            out = arbitration.resolve(self.c,self.q,self.doc,links,{},semantic=lambda *a,**k:{'decision':'ambigu'})
        return links,out

    def test_conflict_then_human_acceptance(self):
        links,out = self.resolve('ambigu')
        self.assertEqual(links[0]['etat_lien'],'en_conflit')
        self.assertEqual(links[0]['pertinence'],'a_confirmer')
        self.assertEqual(self.c['etat'],'en_conflit')
        accept_link(self.c,links,'indirecte','Restriction explicite','humain')
        self.assertEqual(len(links),1)
        self.assertEqual(links[0]['etat_lien'],'a_evaluer')
        self.assertEqual(links[0]['par'],'humain')

    def test_rejection_and_multiple_questions(self):
        links,out=self.resolve('hors_sujet')
        self.assertEqual(links,[])
        self.assertEqual(self.c['etat'],'rejete')
        links=[]
        for qid in ('Q','Q2'):
            accept_link({'pub_id':'P','question_id':qid},links,'directe','PICO compatible')
        self.assertEqual(len(links),2)

    def test_structural_rule_skips_models(self):
        links=[]
        with patch.object(arbitration,'assess',return_value={'direct_structurel':True}), \
             patch.object(arbitration,'prepare_question'), patch.object(arbitration,'prepare_document'):
            out=arbitration.resolve(self.c,self.q,self.doc,links,{},semantic=lambda *a,**k:self.fail('lecture inutile'))
        self.assertEqual(out['etape'],'deterministe')
        self.assertEqual(links[0]['etat_lien'],'a_evaluer')

    def test_existing_decision_preserved(self):
        links=[{'pub_id':'P','question_id':'Q','etat_lien':'interprete','par':'humain'}]
        original=copy.deepcopy(links)
        out=arbitration.resolve(self.c,self.q,self.doc,links,{})
        self.assertEqual(out['etape'],'conserve')
        self.assertEqual(links,original)

    def test_technical_error_does_not_create_conflict(self):
        links=[]
        with patch.object(arbitration,'assess',return_value={'direct_structurel':False}), \
             patch.object(arbitration,'prepare_question'), patch.object(arbitration,'prepare_document'):
            def failed(*a,**k): raise RuntimeError('offline')
            with self.assertRaises(RuntimeError):
                arbitration.resolve(self.c,self.q,self.doc,links,{},semantic=failed)
        self.assertEqual(links,[])
        self.assertEqual(self.c['etat'],'propose')

    def test_panel_second_vote_majority_and_cache(self):
        states=iter(['directe','hors_sujet','ambigu','directe','directe','hors_sujet'])
        def reader(*args):
            r=result(); r['decision']=next(states)
            if r['decision']=='ambigu': r['motifs_ambiguite']=['Doute']
            return {'resultat':r}
        with tempfile.TemporaryDirectory() as tmp, patch.object(arbitration,'ROOT',tmp):
            out=arbitration.panel(self.q,self.doc,{'decision':'ambigu'},reader)
            self.assertEqual(out['decision'],'directe')
            self.assertEqual(len(out['tours']),2)
            cached=arbitration.panel(self.q,self.doc,{'decision':'ambigu'},lambda *a: self.fail('cache ignoré'))
            self.assertEqual(cached,out)

    def test_panel_no_majority_conflict(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(arbitration,'ROOT',tmp):
            r=result(); r['decision']='ambigu'; r['motifs_ambiguite']=['Contrôle non décrit']
            out=arbitration.panel(self.q,self.doc,{},lambda *a:{'resultat':copy.deepcopy(r)})
            self.assertEqual(out['decision'],'ambigu')
            self.assertEqual(len(out['tours']),2)

    def test_human_can_reject_conflict_without_interpretation(self):
        links,_=self.resolve('ambigu')
        decisions([{'action':'rejeter','pub_id':'P','question_id':'Q','justification':'Autre indication'}],
                  [self.q],links,[self.c],[],[])
        self.assertEqual(links,[])
        self.assertEqual(self.c['etat'],'rejete')

if __name__=='__main__': unittest.main()
