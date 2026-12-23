"""Import documentaire : citation localisée, portée, identité, refus et atomicité."""
import contextlib
import copy
import datetime as dt
import io
import json
from pathlib import Path
import sys
import tempfile
import shutil
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import importer_source as flow
import collecte
import gerer_questions
import lib_notes
import schema_base
from lib_questions import load_config, prepare_document, publication_document

TEXT='''Table of Contents
SCREENING AND EARLY MANAGEMENT ................ 1
Vasopressors ................ 1
Other care ................ 2
REFERENCES ................ 3
SCREENING AND EARLY MANAGEMENT
Vasopressors
1. For adults, we suggest one treatment.
(conditional recommendation, low certainty)
New
2. For adults, we suggest another treatment.
(conditional recommendation, low certainty)
New

The shared rationale cites trials.[1-2]

Other care
3. For adults, we suggest usual care.
(conditional recommendation, low certainty)
New

This different rationale cites only the second trial.[2]

REFERENCES
1.
Author, A., et al., First trial. JAMA, 2024. 1: p. 414–
417.
2.
Author, B., et al., Second trial. JAMA, 2024. 2: p. 1–2.
'''


def tables():
    return {'questions':[{'question_id':'Q','etat_question':'active','question':'Vasopressin?',
                         'population':'Adultes avec choc septique','intervention':'Vasopressine','comparateur':'Noradrénaline'}],
            'publications':[{'pub_id':'SOURCE','type':'reco','titre':'Guideline','annee':'2026','revue':'JAMA','statut_tri':'retenu'},
                            {'pub_id':'P1','type':'essai','titre':'First trial.','annee':'2024','revue':'JAMA','statut_tri':'a_trier','pmid':'1'},
                            {'pub_id':'P2','type':'essai','titre':'Second trial.','annee':'2024','revue':'JAMA','statut_tri':'a_trier','pmid':'2'}],
            'enonces':[],'question_sources':[],'liens_candidats':[]}


def manifest():
    return {'lot':'TEST','adaptateur':'ssc','source':{'pub_id':'SOURCE','texte':'local.txt'},
            'attendus':{'expected_statements':3,'expected_references':2},'rattachements':{'1':['Q'],'2':['Q']}}


class SourceImport(unittest.TestCase):
    def prepare(self,m=None,t=None):
        with patch.object(flow,'read_table',return_value=([],[])):
            return flow.prepare(m or manifest(),TEXT,t or tables())

    def test_extract_keeps_shared_scope_and_offsets(self):
        x=flow.extract_ssc(TEXT,3,2)
        self.assertEqual(len(x['sections']),2)
        self.assertEqual(set(x['references']),{'1','2'})
        self.assertEqual([c['reference_id'] for c in x['sections'][0]['citations']],['1','2'])
        for sec in x['sections']:
            for citation in sec['citations']:
                proof=citation['preuve']
                self.assertEqual(TEXT[proof['debut']:proof['fin']],proof['passage'])
        # Wrapped journal pagination must not create reference 417.
        self.assertIn('417.',x['references']['1']['reference'])

    def test_truncated_source_is_rejected(self):
        with self.assertRaises(ValueError):
            flow.extract_ssc(TEXT.replace('2. For adults','4. For adults'),3,2)
        with self.assertRaises(ValueError):
            flow.extract_ssc(TEXT,3,3)

    def test_hash_is_enforced(self):
        m=manifest();m['source']['sha256']='bad'
        with self.assertRaises(ValueError):self.prepare(m)

    def test_import_never_accepts_a_scientific_link(self):
        out,report=self.prepare()
        self.assertNotIn('publication_question',out)
        self.assertEqual(len(out['liens_candidats']),2)
        self.assertEqual(report['bilan']['enonces_sans_question'],1)
        c=out['liens_candidats'][0]
        self.assertEqual(c['etat'],'propose')
        self.assertEqual(c['score'],'0')
        self.assertEqual(json.loads(c['preuves'])['citations_source'][0]['portee'],'section_partagee')

    def test_rerun_is_idempotent_and_preserves_refusal(self):
        first,_=self.prepare()
        second,_=self.prepare(t=first)
        self.assertEqual(first,second)
        first['liens_candidats'][0].update(etat='rejete',decision_motif='Population différente')
        third,_=self.prepare(t=first)
        self.assertEqual(first,third)

    def test_nonmatching_journal_and_duplicate_titles_stay_unresolved(self):
        x=flow.extract_ssc(TEXT,3,2)
        t=tables();t['publications'][1]['revue']='Other journal'
        t['publications'].append(dict(t['publications'][2],pub_id='DUP'))
        resolved,pending,added=flow.resolve_references(x['references'],t['publications'])
        self.assertFalse(resolved);self.assertEqual(len(pending),2);self.assertFalse(added)

    def test_new_question_requires_explicit_pico_and_validation(self):
        m=manifest();m['nouvelles_questions']=[{'enonces':['3'],'pico':{'question_id':'NEW'}}]
        with self.assertRaises(ValueError):self.prepare(m)

    def test_alias_points_to_canonical_question(self):
        t=tables();t['questions'].append({'question_id':'ALIAS','etat_question':'fusionnee','question_canonique':'Q'})
        m=manifest();m['rattachements']={'1':['ALIAS']}
        out,_=self.prepare(m,t)
        self.assertTrue(all(c['question_id']=='Q' for c in out['liens_candidats']))

    def test_rejected_new_source_does_not_change_base_on_network_error(self):
        pm=Mock();pm.search.side_effect=RuntimeError('network')
        with self.assertRaises(RuntimeError):
            flow.resolve_references({'1':{'titre':'Missing','annee':'2024','revue':'JAMA'}},[],pm)

    def test_csv_rollback_when_schema_check_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'data').mkdir()
            for name in flow.TABLES:(root/'data'/(name+'.csv')).write_text('before-'+name)
            before={name:[] for name in flow.TABLES};out=copy.deepcopy(before);out['questions']=[{'q':'changed'}]
            def write(name,*args):(root/'data'/(name+'.csv')).write_text('changed')
            with patch.object(flow,'ROOT',root),patch.object(flow,'write_table',side_effect=write), \
                 patch.object(flow,'read_table',return_value=([],[])),patch.object(flow,'check',return_value=1):
                with self.assertRaises(ValueError):flow.apply(out,before)
            for name in flow.TABLES:self.assertEqual((root/'data'/(name+'.csv')).read_text(),'before-'+name)

    def test_pubmed_absent_strategy_is_visible_and_hits_are_candidates(self):
        report={'dossiers':[{'question_id':'Q'},{'question_id':'Q2'}],
                'preuves_couples':[{'pub_id':'P1','question_id':'Q'}]}
        pm=Mock();pm.search.return_value={'ids':['1','9'],'count':2,'translation':'term','warnings':{}}
        pm.match.return_value={'1'};pm.records.return_value={'9':{'title':'New trial','abstract':'abstract'}}
        with patch.object(flow,'strategies',return_value={'Q':{'requete':'term','validee':False}}):
            r=flow.complement(report,[],tables()['publications'],pm,dt.date(2025,1,1),dt.date(2026,1,1))
        self.assertEqual(r[0]['absents_base'],['9']);self.assertEqual(r[0]['etat'],'a_trier')
        self.assertEqual(r[1]['etat'],'strategie_absente')

    def test_daily_candidate_refresh_preserves_documentary_evidence(self):
        out,_=self.prepare();config=load_config()
        out['publications'][1]['titre']='Vasopressin versus norepinephrine in adults with septic shock'
        docs={p['pub_id']:prepare_document(publication_document(p,{}),config) for p in out['publications']}
        result,ranking=gerer_questions.candidates(out['questions'],out['publications'],docs,[],out['liens_candidats'],config)
        self.assertEqual(result,out['liens_candidats'])
        self.assertTrue(ranking['Q']['classement'])

    def test_collecte_source_only_does_not_start_global_collection(self):
        with patch.object(collecte,'database_lock',contextlib.nullcontext),patch.object(collecte,'run_locked') as run,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(collecte.main(['--source','source.json','--sources-seulement']),0)
        calls=[c.args[0] for c in run.call_args_list]
        self.assertEqual([Path(c[1]).name for c in calls],['schema_base.py','pipeline_source.py','traiter_lot.py','etat_base.py'])
        self.assertEqual(Path(calls[1][1]).name,'pipeline_source.py')
        self.assertNotIn('--selection-pubmed',calls[1])

    def test_pubmed_shared_doi_is_quarantined_for_all_affected_records(self):
        pm=Mock()
        base={'title':'A new trial','pubdate':'2025','source':'JAMA','sortfirstauthor':'Author A',
              'pubtype':['Randomized Controlled Trial'],'articleids':[{'idtype':'doi','value':'10.1234/shared'}]}
        pm.records.return_value={'8':dict(base,pmid='8'),'9':dict(base,pmid='9')}
        t=tables();before=copy.deepcopy(t)
        results=[{'question_id':'Q','absents_base':['8','9'],'pmids_candidats':['8','9']}]
        with patch.object(flow,'read_table',return_value=([],[])):
            conflicts=flow.stage_search_results(t,results,pm)
        self.assertEqual(len(conflicts),2)
        self.assertEqual(t,before)

    def test_pubmed_complement_imports_unclassified_records_without_clinical_link(self):
        pm=Mock();pm.records.return_value={'9':{'pmid':'9','title':'A recent finding','pubdate':'2025',
            'source':'JAMA','sortfirstauthor':'Author A','pubtype':['Journal Article'],
            'articleids':[{'idtype':'doi','value':'10.1234/unique'}]}}
        t=tables();results=[{'question_id':'Q','absents_base':['9'],'pmids_candidats':['9'],
            'requete':'term','depuis':'2025-01-01','jusqua':'2026-01-01','translation':'term','avertissements':{}}]
        with patch.object(flow,'read_table',return_value=([],[])):
            self.assertEqual(flow.stage_search_results(t,results,pm),[])
            flow.stage_search_results(t,results,pm)
        self.assertEqual(len(t['publications']),4)
        self.assertEqual(t['publications'][-1]['type'],'non_classe')
        self.assertEqual(t['publications'][-1]['statut_tri'],'a_trier')
        self.assertEqual(len(t['liens_candidats']),1)
        self.assertNotIn('publication_question',t)

    def test_import_passes_real_schema_in_isolated_database(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)
            shutil.copytree(root/'data',target/'data')
            shutil.copytree(root/'config',target/'config')
            with patch.object(flow,'ROOT',target),patch.object(lib_notes,'DATA_DIR',str(target/'data')), \
                 patch.object(schema_base,'ROOT',str(target)),patch.object(schema_base,'DATA',str(target/'data')), \
                 contextlib.redirect_stdout(io.StringIO()):
                before={name:lib_notes.read_table(name)[1] for name in flow.TABLES}
                working=copy.deepcopy(before)
                for p in tables()['publications'][1:]:
                    working['publications'].append(dict(p,source_entree='reco',verifie='non',date_entree='2026-12-18'))
                m=manifest();m['source']['pub_id']='SSC-2026';m['rattachements']={'1':['SSC26-01']}
                out,_=flow.prepare(m,TEXT,working)
                flow.apply(out,before)
                self.assertEqual(schema_base.check(),0)
                self.assertEqual((target/'data/publication_question.csv').read_bytes(),(root/'data/publication_question.csv').read_bytes())

    def test_selection_rejects_pmids_outside_the_question_search(self):
        rows=[{'question_id':'Q','pmids_candidats':['1','2'],'absents_base':['2']}]
        selected=flow.select_search_results(rows,{'Q':['2']})
        self.assertEqual(selected[0]['absents_base'],['2'])
        for invalid in ({'Q':['9']},{'OTHER':['1']},{'Q':[2]}):
            with self.assertRaises(ValueError):flow.select_search_results(rows,invalid)


if __name__=='__main__':unittest.main()
