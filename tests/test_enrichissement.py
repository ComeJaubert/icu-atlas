"""Collecte commune, provenance et graphe : aucun réseau ni changement de production."""
import copy
import contextlib
import datetime as dt
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import enrichir_publications as enrich
import lib_questions
import lib_pubmed


def pub(pid, doi, status='a_trier', typ='essai'):
    return {'pub_id':pid,'doi':doi,'pmid':'','titre':'Study '+pid,'annee':'2025','type':typ,'statut_tri':status}


def source(data):
    return {'etat':'disponible','donnees':data}


class Enrichment(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.tables={
            'publications':[pub('A','10.1000/a','a_trier','reco'),pub('B','10.1000/b','exclu'),pub('NCT','','a_trier','essai_en_cours')],
            'bibliometrie':[], 'question_sources':[{'pub_id':'A','question_id':'Q','localisation':'Section 1'}],
            'bibliographie_question':[{'source_pub_id':'A','pub_id':'B','question_id':'Q','preuves':'[{"passage":"Study B"}]'}],
            'liens_candidats':[], 'publication_question':[], 'questions':[{'question_id':'Q','etat_question':'active'}]}
        self.fields={'bibliometrie':['pub_id','date_maj','citations','rcr']}
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(enrich,'read_table',side_effect=self.read))
        self.stack.enter_context(patch.object(enrich,'write_table',side_effect=self.write))
        self.stack.enter_context(patch.object(enrich.bib,'prefetch'))
        self.stack.enter_context(patch.object(enrich.bib,'fetch_openalex',side_effect=lambda doi,pmid:{'id':'https://openalex.org/W'+('1' if doi.endswith('/a') else '2'),'doi':doi,'ids':{},'cited_by_count':7,'abstract_inverted_index':{'Adults':[0],'randomized.':[1]},'referenced_works':[]}))
        self.stack.enter_context(patch.object(enrich.bib,'fetch_icite',return_value=None))
        self.stack.enter_context(patch.object(enrich.bib,'fetch_source_citedness',return_value=None))
        self.stack.enter_context(patch.object(enrich.bib,'fetch_semantic_scholar',return_value={'influentialCitationCount':1}))
        self.stack.enter_context(patch.object(enrich.bib,'fetch_crossref',side_effect=lambda doi:{'DOI':doi,'abstract':'<p>Patients received treatment.</p>','reference':[{'DOI':'10.1000/b'}] if doi.endswith('/a') else []}))
        self.stack.enter_context(patch.object(enrich,'methods',return_value=([],'PMCID inconnu')))
        self.stack.enter_context(patch.object(enrich,'full_sections',return_value=([],'PMCID inconnu')))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.provider=Mock();self.provider.references.return_value=([{'work_id':'https://openalex.org/W2','raw_doi':'10.1000/b','raw_reference_string':'Study B'}],'liste_complete_fournie_par_openalex')
        self.pm=Mock();self.pm.records.return_value={}

    def read(self,name):
        return self.fields.get(name,[]),copy.deepcopy(self.tables[name])

    def write(self,name,fields,rows):
        self.tables[name]=copy.deepcopy(rows)

    def run_enrichment(self,ids=None,**kwargs):
        return enrich.enrich(ids,root=self.root,pubmed=self.pm,provider=self.provider,**kwargs)

    def test_all_channels_all_tri_states_and_not_a_result_for_registry(self):
        result=self.run_enrichment()
        self.assertEqual(result['traitees'],3)
        self.assertEqual({r['pub_id'] for r in self.tables['bibliometrie']},{'A','B'})
        self.assertEqual(enrich.load_dossier('NCT',self.root)['etat'],'non_applicable')
        dossier=enrich.load_dossier('A',self.root)
        self.assertEqual(dossier['sources']['crossref']['donnees']['DOI'],'10.1000/a')
        self.assertTrue(dossier['texte_disponible_pour_pico'])
        self.assertEqual(dossier['parties'][0]['texte'],'Adults randomized.')
        graph=json.loads((self.root/'content/citations/latest.json').read_text())
        edge=next(e for e in graph['liens'] if e['citant']=='A' and e['cite']=='B')
        self.assertEqual({p['source'] for p in edge['preuves']},{'bibliographie_question','openalex','crossref'})
        self.assertFalse(any(e['citant']==e['cite'] for e in graph['liens']))
        self.assertEqual(self.tables['publication_question'],[])  # No clinical acceptance from citations.
        self.assertTrue(all(c['etat']=='propose' for c in self.tables['liens_candidats']))

    def test_cached_replay_and_new_target_resolve_old_unresolved_reference(self):
        self.run_enrichment(['A'])
        graph=json.loads((self.root/'content/citations/latest.json').read_text())
        self.assertFalse(any(r.get('openalex_id') for r in graph['non_resolues'])) # DOI already identifies B.
        before=copy.deepcopy(self.tables)
        with patch.object(enrich.bib,'traiter',side_effect=AssertionError('must reuse cache')):
            summary=self.run_enrichment(['A'])
        self.assertEqual(summary['traitees'],0)
        self.assertEqual(before,self.tables)
        self.run_enrichment(['B'])
        self.assertTrue(enrich.load_dossier('B',self.root))

    def test_error_preserves_metrics_evidence_and_identity_mapping(self):
        self.run_enrichment()
        with patch.object(enrich.bib,'fetch_openalex',side_effect=RuntimeError('HTTP 503')),patch.object(enrich.bib,'fetch_crossref',side_effect=RuntimeError('HTTP 503')):
            summary=self.run_enrichment(['A'],force=True)
        self.assertEqual(summary['partiels'],['A'])
        self.assertEqual(next(r['citations'] for r in self.tables['bibliometrie'] if r['pub_id']=='A'),'7')
        dossier=enrich.load_dossier('A',self.root)
        self.assertEqual(dossier['sources']['openalex']['etat'],'erreur')
        self.assertEqual(dossier['sources']['openalex']['dernier_succes']['donnees']['id'],'https://openalex.org/W1')
        self.assertTrue(dossier['parties']);self.assertTrue(dossier['references'])

    def test_identity_conflict_is_quarantined_not_used_as_text_or_citation(self):
        with patch.object(enrich.bib,'fetch_openalex',return_value={'id':'https://openalex.org/W99','doi':'10.9999/wrong','ids':{},'cited_by_count':500,'abstract_inverted_index':{'Wrong':[0]}}):
            summary=self.run_enrichment(['A'])
        dossier=enrich.load_dossier('A',self.root)
        self.assertIn('openalex',dossier['quarantaine'])
        self.assertNotIn('Wrong',[p['texte'] for p in dossier['parties']])
        self.assertEqual(self.tables['bibliometrie'],[])
        self.assertEqual(summary['partiels'],['A'])
        self.provider.references.assert_not_called()

    def test_new_abstract_and_methods_are_read_by_question_matching(self):
        self.tables['publications'][0]['pmid']='1'
        self.pm.records.return_value={'1':{'pmid':'1','articleids':[],'abstract':'Adults randomized to A or B.'}}
        self.stack.enter_context(patch.object(enrich,'methods',return_value=([{'source':'https://pmc.example','champ':'methodes_section_0','texte':'Adults with sepsis received treatment A versus placebo.'}],'Méthodes ouvertes')))
        self.run_enrichment(['A'])
        with patch.object(lib_questions,'ROOT',self.root):
            doc=lib_questions.publication_document(self.tables['publications'][0],{},cache_dir=self.root/'empty')
        self.assertIn('Adults with sepsis',doc['texte'])
        self.assertTrue(any('content/publications/' in p['source'] for p in doc['parts']))
        self.pm.records.assert_called_once_with(['1'],force=False)

    def test_all_source_apis_are_attempted_including_icite_when_pmid_known(self):
        self.tables['publications'][0]['pmid']='1'
        self.pm.records.return_value={'1':{'pmid':'1','articleids':[],'abstract':'Adults randomized.'}}
        with patch.object(enrich.bib,'fetch_icite',return_value={'relative_citation_ratio':2.5,'cited_by_clin':[2,3]}) as icite:
            self.run_enrichment(['A'])
        icite.assert_called_once_with('1')
        self.assertEqual(self.tables['bibliometrie'][0]['rcr'],'2.5')

    def test_doc_source_candidates_preserve_refusals_and_limit_guideline_propagation(self):
        publications=[pub('A','a',typ='reco'),pub('B','b'),pub('C','c')]
        graph={'liens':[{'citant':'A','cite':'C','preuves':[]},{'citant':'B','cite':'C','preuves':[]}]}
        origins=[{'pub_id':'A','question_id':'QA'},{'pub_id':'B','question_id':'QB'}]
        old=[{'pub_id':'C','question_id':'QB','etat':'rejete'}]
        qs=[{'question_id':q,'etat_question':'active'} for q in ['QA','QB']]
        candidates,added=enrich.propose_documentary_links(graph,publications,origins,[],old,[],qs)
        self.assertFalse(any(c['pub_id']=='C' and c['question_id']=='QA' for c in candidates))
        self.assertEqual(next(c['etat'] for c in candidates if c['pub_id']=='C'),'rejete')
        self.assertEqual({(c['pub_id'],c['question_id']) for c in added},{('A','QA'),('B','QB')})
        rows,new=enrich.propose_documentary_links(graph,publications,origins,[],[],[],qs)
        self.assertIn(('C','QB'),{(c['pub_id'],c['question_id']) for c in new})
        self.assertEqual(next(c['etat'] for c in new if c['pub_id']=='C'),'propose')

    def test_watch_query_origin_is_kept_as_candidate_without_clinical_acceptance(self):
        self.tables['question_sources']=[];self.tables['bibliographie_question']=[]
        path=self.root/'content/veille/origines_questions.json';path.parent.mkdir(parents=True)
        path.write_text(json.dumps([{'pub_id':'A','question_id':'Q','requete':'sepsis[tiab]',
                                    'pmid':'','doi':'10.1000/a','source':'veille_pubmed'}]))
        self.run_enrichment(['A'])
        candidate=self.tables['liens_candidats'][0]
        self.assertEqual((candidate['pub_id'],candidate['question_id'],candidate['etat']),('A','Q','propose'))
        proof=json.loads(candidate['preuves'])['origine_documentaire']
        self.assertEqual(proof['requete'],'sepsis[tiab]')
        self.assertEqual(self.tables['publication_question'],[])

    def test_ambiguous_identifiers_never_create_edge(self):
        pubs=[pub('A','10.1000/a'),pub('B','10.1000/b'),dict(pub('C','10.1000/c'),pmid='3')]
        dossiers={'A':{'references':[{'source':'test','doi':'10.1000/b','pmid':'3'},{'source':'test','doi':'10.1000/external'}]}}
        graph=enrich.build_graph(pubs,dossiers,[])
        self.assertEqual(graph['liens'],[])
        self.assertEqual({r['raison'] for r in graph['non_resolues']},{'identifiants_ambigus','cible_absente_ou_non_identifiee'})

    def test_pubmed_reference_doi_is_separate_from_article_identity(self):
        xml=(Path(__file__).parent/'fixtures/pubmed.xml').read_text()
        record=lib_pubmed.parse_records(xml)['1']
        refs=enrich.source_references({'pubmed':source(record)})
        self.assertEqual(refs[0]['doi'],'10.1000/not-the-article')
        self.assertNotIn(refs[0]['doi'],[x['value'] for x in record['articleids']])


if __name__=='__main__':unittest.main()
