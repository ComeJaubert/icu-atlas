"""Projection de consultation : citations et états ne deviennent pas des preuves nouvelles."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from lib_vue_question import catalogue, corpus, recommandations, position, FACT_TABLES


class QuestionView(unittest.TestCase):
    def test_corpus_deduplicates_roles_and_keeps_rejected_citations(self):
        tables={name:[] for name in FACT_TABLES}
        tables.update(questions=[{'question_id':'Q','etat_question':'active'}],
            publications=[{'pub_id':'P','type':'essai','titre':'Trial'}],
            liens_candidats=[{'question_id':'Q','pub_id':'P','etat':'rejete'}],
            publication_question=[],question_sources=[{'question_id':'Q','pub_id':'S'}],
            bibliographie_question=[{'question_id':'Q','pub_id':'P'}])
        rows=corpus('Q',tables)
        self.assertEqual(len(rows),2)
        p=next(r for r in rows if r['pub_id']=='P')
        self.assertEqual(p['etat'],'rejete')
        self.assertTrue(p['cite_dans_source'])
        self.assertTrue(next(r for r in rows if r['pub_id']=='S')['source_question'])
        self.assertNotIn('randomise',catalogue(tables)['P']['faits'])

    def test_no_recommendation_is_not_a_negative_recommendation(self):
        self.assertEqual(position('There is insufficient evidence to make a recommendation.'),'pas_de_recommandation')
        self.assertEqual(position('We suggest against using treatment.'),'contre')
        self.assertEqual(position('We suggest using treatment.'),'pour')
        self.assertEqual(position('Treatment is discussed.'),'non_precisee')

    def test_stale_synthesis_cannot_supply_recommendations(self):
        q={'dossier':{'synthese':{'actualisee':False,'constats':[{'nature':'recommandation','texte':'Old'}]}}}
        self.assertEqual(recommandations(q),[])

    def test_source_statement_is_not_duplicated_by_synthesis(self):
        q={'sources_question':[{'pub_id':'S','localisation':'Statement 1','enonce':{
            'texte':'We suggest using treatment.','force':'','certitude_grade':'','provenance':'source'}}],
            'dossier':{'synthese':{'actualisee':True,'parties':[{'pub_id':'S','texte':'We suggest using treatment.'}],
            'constats':[{'nature':'recommandation','texte':'Reformulation','preuves':[{'partie':0,'extrait':'We suggest using treatment.'}]}]}}}
        rows=recommandations(q)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['force'],'')
        self.assertEqual(rows[0]['position'],'pour')


if __name__=='__main__':unittest.main()
