"""Chaîne autonome : pas de sélection manuelle, contrôles et reprise des erreurs."""
import contextlib
import copy
import datetime as dt
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pipeline_source as flow
import importer_source
import lib_notes
import schema_base
from test_importer_source import TEXT


class AutomaticSource(unittest.TestCase):
    def test_unseen_source_formulates_without_prepared_question_list(self):
        rows={'questions':[],'question_sources':[]}
        m={'lot':'NEW','adaptateur':'ssc','source':{'pub_id':'SOURCE','texte':'test.txt'},
           'attendus':{'expected_statements':3,'expected_references':2}}
        def reader(task,data,instruction,validate):
            if task=='contre_formuler':value={'conforme':True}
            else:
                value={'questions':[{'numero':s['numero'],'question_id':'','question':'Traitement '+s['numero']+' ?',
                    'population':'Adultes','intervention':'Traitement '+s['numero'],'comparateur':'Soins usuels',
                    'comparateur_implicite':True,'raison':'Comparateur éditorial explicité.',
                    'preuves':{'population':'adults','intervention':'treatment' if 'treatment' in s['preuve']['passage'] else 'care'}} for s in data['enonces']]}
            validate(value);return value
        with patch.object(flow,'read_table',side_effect=lambda name:([],rows[name])):
            out=flow.scoped_manifest(m,TEXT,reader)
        self.assertEqual(len(out['nouvelles_questions']),3)
        self.assertEqual(set(out['rattachements']),{'1','2','3'})
        self.assertTrue(all(q['validee'] for q in out['nouvelles_questions']))

    def test_reader_revalidates_cache_and_retries_malformed_output(self):
        def validate(v):
            if v.get('ok') is not True:raise ValueError('bad')
        caller=Mock(side_effect=[{'resultat':{}},{'resultat':{'ok':True},'modele':'test'}])
        with tempfile.TemporaryDirectory() as tmp,patch.object(flow.time,'sleep'):
            r=flow.Reader(caller,tmp)
            self.assertEqual(r('task',{},'instruction',validate),{'ok':True})
            self.assertEqual(r('task',{},'instruction',validate),{'ok':True})
            self.assertEqual(caller.call_count,2)

    def test_exact_statement_provenance_wins_over_historical_ranges(self):
        qs=[{'question_id':'Q1','etat_question':'active'},{'question_id':'Q2','etat_question':'active'}]
        rows={'questions':qs,'question_sources':[
            {'question_id':'Q1','pub_id':'SOURCE','localisation':'Énoncés 1-3'},
            {'question_id':'Q2','pub_id':'SOURCE','localisation':'Énoncé 2'}]}
        m={'lot':'TEST','adaptateur':'ssc','source':{'pub_id':'SOURCE'},'attendus':{'expected_statements':3,'expected_references':2}}
        with patch.object(flow,'read_table',side_effect=lambda name:([],rows[name])):
            out=flow.scoped_manifest(m,TEXT,lambda *a:self.fail('Aucune formulation nécessaire'))
        self.assertEqual(out['rattachements']['2'],['Q2'])

    def test_rangement_and_missing_query_have_no_human_gate(self):
        q={'question_id':'Q','question':'Test ?','population':'P','intervention':'I','comparateur':'C','etat_question':'proposee','thematique':''}
        tax={'domaines':[{'code':'D','problematiques':[{'code':'D-A','nom':'A','type':'traitement'},{'code':'D-B','nom':'B','type':'traitement'},{'code':'D-C','nom':'C','type':'traitement'}]}]}
        def reader(task,data,instruction,validate):
            code={'organisation_A':'D-A','organisation_B':'D-B','organisation_C':'D-C'}[task]
            out={'questions':[{'question_id':'Q','thematique':code,'requete':'test[tiab]','raison':'Décision thérapeutique.'}]}
            validate(out);return out
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'config').mkdir();(root/'config/taxonomie.yaml').write_text(json.dumps(tax))
            with patch.object(flow,'ROOT',root),patch.object(flow,'strategies',return_value={}),patch.object(flow,'read_table',return_value=([],[])):
                qs,journal,traces=flow.organise_and_search([q],reader)
        self.assertEqual(len(traces[0]['votes']),1)
        self.assertEqual(qs[0]['thematique'],'D-B')
        self.assertEqual(qs[0]['pubmed_requete'],'test[tiab]')
        self.assertEqual(qs[0]['etat_question'],'active')
        self.assertEqual(journal[0]['conflit'],'')

    def test_pubmed_warning_is_repaired_automatically(self):
        good={'question_id':'Q','etat':'a_trier','avertissements':{},'pmids_candidats':[]}
        replies=[[dict(good,avertissements={'phrasesnotfound':['bad']})],[good]]
        def reader(task,data,instruction,validate):
            out={'requete':'fixed[tiab]'};validate(out);return out
        with tempfile.TemporaryDirectory() as tmp,patch.object(flow.source_import,'complement',side_effect=replies),patch.object(flow,'transaction') as save:
            tables={'questions':[{'question_id':'Q','pubmed_requete':'bad'}],'publications':[]}
            out=flow.search_questions({'dossiers':[{'question_id':'Q'}]},tables,None,dt.date(2025,1,1),dt.date(2026,1,1),reader,Path(tmp))
        self.assertEqual(out,[good]);self.assertEqual(tables['questions'][0]['pubmed_requete'],'fixed[tiab]')
        save.assert_called_once()

    def test_scientific_facts_cannot_be_filled_without_quotes(self):
        parts=[{'texte':'A randomized pilot trial in adults compares A with B on mortality.'}]
        facts={'etat':'documente','raison':'Trial','type':'essai','champs':{'randomise':'oui','pilote':'oui','population':'Adultes','intervention':'A','comparateur':'B','critere_principal':'Mortalité'}}
        with self.assertRaises(ValueError):flow.validate_facts(facts,parts)

        facts['preuves']={k:{'partie':0,'extrait':parts[0]['texte']} for k in ('type',)+tuple(facts['champs'])}
        flow.validate_facts(facts,parts)
        facts['champs']['risque_biais']='faible';facts['preuves']['risque_biais']={'partie':0,'extrait':parts[0]['texte']}
        with self.assertRaises(ValueError):flow.validate_facts(facts,parts)

    def test_prescreen_requires_convergent_rejection_with_exact_quotes(self):
        candidates=[{'pub_id':'P','question_id':'Q'}]
        docs={'P':{'parts':[{'texte':'The intervention was a diagnostic test.'}]}}
        qs={'Q':{'question_id':'Q','question':'Therapeutic drug ?'}}
        def reader(task,data,instruction,validate):
            value={'couples':[{'pub_id':'P','question_id':'Q','decision':'hors_sujet','axe':'intervention',
                              'partie':0,'extrait':'diagnostic test','raison':'Autre intervention.'}]}
            validate(value);return value
        with tempfile.TemporaryDirectory() as tmp:
            rejected=flow.prescreen(candidates,qs,docs,reader,Path(tmp))
        self.assertIn(('P','Q'),rejected)
        def disagree(task,data,instruction,validate):
            value=reader(task,data,instruction,validate)
            if task=='contre_preselection':value['couples'][0]['decision']='a_lire'
            validate(value);return value
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(flow.prescreen(candidates,qs,docs,disagree,Path(tmp)),{})

    def test_failure_is_persisted_as_retryable_not_completed(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(flow,'scoped_manifest',side_effect=RuntimeError('offline')):
            root=Path(tmp);(root/'text.txt').write_text('source')
            manifest=root/'manifest.json';manifest.write_text(json.dumps({'lot':'TEST','adaptateur':'ssc','source':{'texte':str(root/'text.txt')}}))
            with self.assertRaises(RuntimeError):flow.execute(manifest,root/'run',reader=Mock(),pubmed=Mock())
            state=json.loads((root/'run/etat.json').read_text())
            self.assertEqual(state['etat'],'a_reprendre')
            self.assertIn('offline',state['erreurs'][0]['erreur'])

    def test_free_text_extracts_decisions_and_localized_references(self):
        text='For adults with shock, we suggest treatment X rather than Y.[1]\n\nReferences\n1. Author. A trial title. JAMA, 2025.\n'
        def reader(task,data,instruction,validate):
            if task=='extraire_references':
                value={'references':[{'reference_id':'1','titre':'A trial title','revue':'JAMA','annee':'2025'}]}
            else:
                value={'decisions':[{'titre':'Treatment X','extrait':'For adults with shock, we suggest treatment X rather than Y.',
                                     'citations':[{'reference_id':'1','extrait':'treatment X rather than Y.[1]'}]}]}
            validate(value);return value
        out=flow.generic_extraction({'lot':'FREE','source':{}},text,reader)
        self.assertEqual(len(out['sections']),1)
        proof=out['sections'][0]['citations'][0]['preuve']
        self.assertEqual(text[proof['debut']:proof['fin']],proof['passage'])
        self.assertEqual(out['references']['1']['titre'],'A trial title')

    def test_title_only_has_terminal_documentary_outcome_without_model(self):
        candidate={'pub_id':'P','question_id':'Q','etat':'propose'};links=[]
        reader=Mock(side_effect=AssertionError('Aucune lecture possible à partir du seul titre'))
        result=flow.review_candidate(candidate,{}, {'parts':[{'champ':'titre','texte':'A title'}]},links,{},reader)
        self.assertEqual(result['decision'],'ambigu')
        self.assertEqual(candidate['etat'],'en_conflit')
        self.assertEqual(links[0]['sens'],'indetermine')
        reader.assert_not_called()

    def test_joint_analysis_characterizes_once_and_reuses_document_for_each_question(self):
        pub={'pub_id':'P'};doc={'parts':[{'champ':'titre','texte':'Trial'}]}
        candidates=[{'pub_id':'P','question_id':q,'etat':'propose'} for q in ('Q1','Q2')]
        questions={q:{} for q in ('Q1','Q2')}
        def characterize(pub,document,reader):
            flow.add_document_parts(document,[{'source':'PMC','champ':'methodes','texte':'Adults randomized to A or B.'}])
            return {'etat':'indetermine','raison':'Effectif inconnu.'}
        def compare(c,q,document,links,config,**kwargs):
            self.assertIs(document,doc)
            self.assertIn('Adults randomized',document['texte'])
            return {'decision':'ambigu'}
        with patch.object(flow,'tri_publication',side_effect=characterize) as tri,patch.object(flow,'review_candidate',side_effect=compare) as review:
            result,changes=flow.analyse_publication(pub,doc,candidates,questions,[],{},Mock())
        tri.assert_called_once();self.assertEqual(review.call_count,2)
        self.assertEqual(result['etat'],'indetermine');self.assertEqual(len(changes),2)
        self.assertEqual(candidates[0]['etat'],'propose')
        self.assertEqual(flow.add_document_parts(doc,[doc['parts'][-1]]),[])

    def test_methods_acquired_by_tri_are_kept_in_shared_document(self):
        pub={'pub_id':'P','titre':'Trial','statut_tri':'a_trier'}
        doc={'parts':[{'champ':'titre','texte':'Trial'}]}
        def reader(task,data,instruction,validate):
            value={'etat':'indetermine','raison':'Effectif non documenté.'}
            validate(value);return value
        extra=[{'source':'PMC','champ':'methodes','texte':'Adults with shock received A versus B.'}]
        with patch.object(flow,'methods',return_value=(extra,'Méthodes ouvertes')):
            result=flow.tri_publication(pub,doc,reader)
        self.assertEqual(result['etat'],'indetermine')
        self.assertIn(extra[0],doc['parts'])
        self.assertIn('Adults with shock',doc['texte'])
        self.assertTrue(doc['empreinte'])

    def test_joint_analysis_exclusion_does_not_call_question_reader(self):
        c={'pub_id':'P','question_id':'Q','etat':'propose'}
        with patch.object(flow,'tri_publication',return_value={'etat':'hors_champ','raison':'Animal seul.'}),patch.object(flow,'review_candidate') as compare:
            tri,changes=flow.analyse_publication({'pub_id':'P'},{},[c],{'Q':{}},[],{},Mock())
        compare.assert_not_called();self.assertEqual(changes[0][0]['etat'],'rejete')
        self.assertEqual(c['etat'],'propose')

    def test_transport_failure_has_bounded_automatic_retry(self):
        caller=Mock(side_effect=[RuntimeError('APIConnectionError'),{'resultat':{'ok':True}}])
        with tempfile.TemporaryDirectory() as tmp,patch.object(flow.time,'sleep') as sleep:
            reader=flow.Reader(caller,tmp)
            self.assertEqual(reader.raw({},'test')['resultat'],{'ok':True})
            self.assertEqual(caller.call_count,2);sleep.assert_called_once_with(10)

    def test_command_restarts_failed_lot_without_human_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'manifest.json';path.write_text(json.dumps({'lot':'TEST'}))
            with patch.object(flow,'database_lock',contextlib.nullcontext),patch.object(flow,'execute',side_effect=[1,0]) as execute,patch.object(flow.time,'sleep') as sleep:
                self.assertEqual(flow.main([str(path),'--rapport',tmp]),0)
                self.assertEqual(execute.call_count,2);sleep.assert_called_once_with(30)

    def test_full_chain_in_isolated_database_without_manual_selection(self):
        repository=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);shutil.copytree(repository/'data',root/'data');shutil.copytree(repository/'config',root/'config')
            text=root/'source.txt';text.write_text(TEXT)
            manifest={'lot':'AUTO_TEST','adaptateur':'ssc','source':{'pub_id':'SSC-2026','texte':str(text)},
                      'attendus':{'expected_statements':3,'expected_references':2},
                      'rattachements':{'1':['SSC26-01'],'2':['SSC26-01'],'3':['SSC26-01']}}
            path=root/'manifest.json';path.write_text(json.dumps(manifest))
            pm=Mock();pm.search.return_value={'ids':['900000001'],'count':1,'translation':'term','warnings':{}};pm.match.return_value=set()
            pm.records.return_value={'900000001':{'pmid':'900000001','title':'Synthetic pilot randomized trial','pubdate':'2025','source':'JAMA','sortfirstauthor':'Author A','abstract':'Adults were studied.','pubtype':['Randomized Controlled Trial'],'articleids':[]}}
            def reader(task,data,instruction,validate):
                if 'preselection' in task:
                    value={'couples':[{'pub_id':c['pub_id'],'question_id':c['question']['question_id'],'decision':'a_lire','raison':'Lecture complète.'} for c in data['couples']]}
                elif task=='synthese_question':
                    value={'etat':'insuffisante','constats':[], 'limites':['Résultats non documentés.'], 'prochaines_actions':['Acquérir les résultats.']}
                elif task=='contre_synthese_question':
                    value={'conforme':True,'raison':'Aucun résultat inventé.'}
                else:
                    value={'questions':[{'question_id':'SSC26-01','thematique':'ORGA-SYST','requete':'sepsis[tiab]','raison':'Organisation.'}]}
                validate(value);return value
            def relation(c,q,doc,links,config,**kwargs):
                c.update(etat='rejete',decision_motif='Population différente',date_decision='2026-12-18')
                return {'decision':'hors_sujet','etape':'automatique'}
            with patch.object(flow,'ROOT',root),patch.object(importer_source,'ROOT',root),patch.object(lib_notes,'DATA_DIR',str(root/'data')), \
                 patch.object(schema_base,'ROOT',str(root)),patch.object(schema_base,'DATA',str(root/'data')), \
                 patch.object(flow,'tri_publication',return_value={'etat':'indetermine','raison':'Données insuffisantes.'}), \
                 patch.object(flow,'review_candidate',side_effect=relation),patch('pico_textes.full_sections',return_value=([],'Texte absent')), \
                 patch('traiter_lot.process',return_value={'etat':'termine','couples_restants':0,'decisions':{}}) as common,patch.object(flow,'run_locked') as build,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(flow.execute(path,root/'run',dt.date(2025,1,1),dt.date(2026,1,1),{'SSC26-01'},2,reader,pm),0)
                state=json.loads((root/'run/etat.json').read_text());self.assertEqual(state['etat'],'termine')
                flow.complete_source_searches(root,reader,pm)
                pubs=lib_notes.read_table('publications')[1];new=next(p for p in pubs if p.get('pmid')=='900000001')
                self.assertEqual(new['statut_tri'],'a_trier')
                self.assertTrue((root/'run/pubmed.json').exists())
                build.assert_not_called()
                common.assert_called_once()
                self.assertEqual(schema_base.check(),0)
                # Restart: same candidates have been decided, no reader or tri gate is reopened.
                self.assertEqual(flow.execute(path,root/'run2',dt.date(2025,1,1),dt.date(2026,1,1),{'SSC26-01'},2,reader,pm),0)
                self.assertEqual(sum(p.get('pmid')=='900000001' for p in lib_notes.read_table('publications')[1]),1)


if __name__=='__main__':unittest.main()
