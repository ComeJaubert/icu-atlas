"""La bibliographie documentaire existe avant l'évaluation et survit à ses décisions."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from lib_bibliographie import merge, for_site
import test_importer_source as fixtures


def proof(source='SOURCE',text='Cited here.'):
    return {'document':source,'passage':text,'debut':0,'fin':len(text),'sha256':'a'*64,
            'section':'Blood pressure monitoring','enonce':'42','reference_id':'1'}


def publications():
    return {'P':{'pub_id':'P','titre':'A cited trial','statut_tri':'a_trier'},
            'SOURCE':{'pub_id':'SOURCE','titre':'A guideline','acronyme':'SSC 2026'}}


class Bibliographie(unittest.TestCase):
    def test_import_persists_citation_without_accepting_clinical_link(self):
        data,report=fixtures.SourceImport().prepare()
        self.assertEqual(len(data['bibliographie_question']),2)
        self.assertNotIn('publication_question',data)
        self.assertEqual({r['source_pub_id'] for r in data['bibliographie_question']},{'SOURCE'})

    def test_clinical_rejection_does_not_remove_citation(self):
        data=fixtures.tables();data['publications'][1]['statut_tri']='exclu'
        data['publications'][1]['motif_exclusion']='pediatrie'
        data['liens_candidats']=[{'pub_id':'P2','question_id':'Q','etat':'rejete','empreinte':'old',
                                 'decision_motif':'Autre comparaison','date_proposition':'2026-01-01'}]
        out,_=fixtures.SourceImport().prepare(t=data)
        self.assertEqual({r['pub_id'] for r in out['bibliographie_question']},{'P1','P2'})
        self.assertFalse(any(c['pub_id']=='P1' for c in out['liens_candidats']))
        self.assertEqual(next(c for c in out['liens_candidats'] if c['pub_id']=='P2')['etat'],'rejete')

    def test_multiple_documents_and_passages_are_deduplicated(self):
        rows=merge([], {('P','Q'):[proof(),proof()]})
        self.assertEqual(len(rows),1);self.assertEqual(len(json.loads(rows[0]['preuves'])),1)
        self.assertEqual(rows,merge(rows,{('P','Q'):[proof()]}))
        extended=merge(rows,{('P','Q'):[proof(text='New citation.'),proof('OTHER')]})
        self.assertEqual(len(extended),2)
        self.assertEqual(len(json.loads(extended[0]['preuves'])),2)

    def test_view_status_is_independent_and_keeps_excluded_publications(self):
        rows=merge([],{('P','Q'):[proof()]});pubs=publications()
        result=for_site(rows,pubs,[],[])['Q'][0]
        self.assertEqual(result['evaluation']['etat'],'non_evalue')
        pubs['P'].update(statut_tri='exclu',motif_exclusion='pediatrie')
        candidates=[{'pub_id':'P','question_id':'Q','etat':'rejete','decision_motif':'Pédiatrie.'}]
        result=for_site(rows,pubs,candidates,[])['Q'][0]
        self.assertEqual(result['evaluation']['etat'],'rejete')
        self.assertEqual(result['motif_exclusion'],'pediatrie')
        self.assertEqual(result['source']['nom'],'SSC 2026')

    def test_canonical_aliases_combine_the_same_documentary_relation(self):
        rows=merge([],{('P','OLD'):[proof()],('P','Q'):[proof()]})
        links=[{'pub_id':'P','question_id':'Q','etat_lien':'a_evaluer','pertinence':'indirecte','justification':'Population plus large.'}]
        before=copy.deepcopy(links)
        result=for_site(rows,publications(),[],links,{'OLD':'Q'})
        self.assertEqual(len(result['Q']),1)
        self.assertEqual(len(result['Q'][0]['preuves']),1)
        self.assertEqual(result['Q'][0]['evaluation']['pertinence'],'indirecte')
        self.assertEqual(links,before)


if __name__=='__main__':unittest.main()
