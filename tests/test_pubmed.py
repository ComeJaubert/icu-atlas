"""Tests sans réseau des notices, stratégies, reprise et lots bibliométriques."""
import contextlib
import copy
import datetime as dt
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.error
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import lib_pubmed as pm
import lib_recherches as rq
import veille_pubmed as veille
import verify_pubmed as verification
import bibliometrie as bib
from lib_notes import write_json

XML = (Path(__file__).parent / 'fixtures' / 'pubmed.xml').read_text()


class PubMed(unittest.TestCase):
    def test_xml_resume_mesh_doi_article_pas_reference(self):
        record = pm.parse_records(XML)['1']
        self.assertEqual(record['title'], 'Example trial of ventilation.')
        self.assertIn('RESULTS: Example findings.', record['abstract'])
        self.assertEqual(record['mesh'], ['Respiration, Artificial'])
        self.assertEqual([x['value'] for x in record['articleids'] if x['idtype']=='doi'], ['10.1000/example'])
        self.assertEqual(record['corrections'][0]['type'], 'ErratumIn')
        self.assertEqual(pm.parse_records(XML)['2']['pubdate'], '2023')

    def test_livre_pubmed_sans_article_title(self):
        xml='<PubmedArticleSet><PubmedBookArticle><BookDocument><PMID>123</PMID><Book><BookTitle>Example book</BookTitle><PubDate><Year>2011</Year></PubDate></Book></BookDocument></PubmedBookArticle></PubmedArticleSet>'
        record=pm.parse_records(xml)['123']
        self.assertEqual(record['title'],'Example book')
        self.assertEqual(record['pubdate'],'2011')

    def test_notices_un_telechargement_partage_entre_clients(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = pm.PubMedClient(tmp)
            with patch.object(first, 'request', return_value=XML) as call:
                self.assertEqual(len(first.records(['1','2','1'])), 2)
                call.assert_called_once()
            second = pm.PubMedClient(tmp)
            with patch.object(second, 'request', side_effect=AssertionError('réseau interdit')):
                self.assertEqual(len(second.records(['2','1'])), 2)
                self.assertEqual(second.stats['notice_hits'], 2)
                self.assertIn('xml', second.records(['1'])['1'])

    def test_echec_notices_non_cache_comme_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = pm.PubMedClient(tmp)
            with patch.object(client, 'request', return_value='<PubmedArticleSet/>'):
                with self.assertRaises(RuntimeError):
                    client.records(['1'])
            self.assertFalse((Path(tmp)/'records/1.json').exists())
            self.assertEqual(json.loads((Path(tmp)/'attempts/1.json').read_text())['status'],'error')
            with patch.object(client, 'request', return_value=XML):
                self.assertEqual(len(client.records(['1','2'])), 2)

    def test_cache_expire_et_force(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = pm.PubMedClient(tmp)
            with patch.object(client, 'request', return_value=XML) as call:
                client.records(['1','2'])
                client.records(['1','2'], force=True)
                client.records(['1','2'], max_age=0)
                self.assertEqual(call.call_count, 3)

    def test_match_200_pmids_par_lot(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = pm.PubMedClient(tmp)
            with patch.object(client, 'search', return_value={'ids':['1','201']}) as search:
                self.assertEqual(client.match('trial', [str(x) for x in range(1,402)]), {'1','201'})
                self.assertEqual(search.call_count, 3)

    def test_cache_recherche_et_parametres(self):
        with tempfile.TemporaryDirectory() as tmp:
            client = pm.PubMedClient(tmp)
            response = {'esearchresult':{'count':'1','idlist':['1'],'querytranslation':'translated'}}
            with patch.object(client, 'request', return_value=response) as call:
                client.search('a', '2024-01-01', '2024-01-02')
                client.search('a', '2024-01-01', '2024-01-02')
                client.search('a', '2024-01-02', '2024-01-03')
                self.assertEqual(call.call_count, 2)

    def test_retries_http_et_pas_de_cle_dans_erreur(self):
        client = pm.PubMedClient()
        error = urllib.error.HTTPError('secret_url', 429, 'rate limit', {'Retry-After':'2'}, None)
        response = MagicMock()
        response.__enter__.return_value.read.return_value=b'{"esearchresult":{"count":"0"}}'
        with patch.object(pm.urllib.request, 'urlopen', side_effect=[error,response]) as fetch, patch.object(pm.time,'sleep') as sleep:
            self.assertEqual(client.request('esearch.fcgi', {'term':'x'})['esearchresult']['count'],'0')
            self.assertEqual(fetch.call_count,2)
            self.assertIn(unittest.mock.call(2.0),sleep.call_args_list)
        error = urllib.error.HTTPError('secret_url',403,'forbidden',{},None)
        with patch.object(pm.urllib.request,'urlopen',side_effect=error), patch.object(pm.time,'sleep'):
            with self.assertRaisesRegex(RuntimeError,'HTTP 403') as failure:
                client.request('esearch.fcgi', {'term':'x'})
            self.assertNotIn('secret',str(failure.exception))

    def test_partition_automatique_plage_trop_large(self):
        with tempfile.TemporaryDirectory() as tmp:
            client=pm.PubMedClient(tmp)
            replies=[{'esearchresult':{'count':'10001','idlist':[]}},
                     {'esearchresult':{'count':'1','idlist':['1']}},
                     {'esearchresult':{'count':'1','idlist':['2']}}]
            with patch.object(client,'request',side_effect=replies) as call:
                self.assertEqual(client.search('trial','2024-01-01','2024-01-02')['ids'],['1','2'])
                self.assertEqual(call.call_count,3)

    def test_verification_pmids_en_un_lot(self):
        notices=pm.parse_records(XML)
        rows=[{'pub_id':str(i),'pmid':str(i),'titre':notices[str(i)]['title'],'annee':notices[str(i)]['pubdate'], 'revue':notices[str(i)]['source'], 'verifie':'non','type':'essai','statut_tri':'retenu'} for i in [1,2]]
        fake=MagicMock(); fake.records.return_value=notices
        with patch.object(verification,'client',return_value=fake), patch.object(verification,'read_table',return_value=([],rows)), patch.object(verification,'write_table') as write, contextlib.redirect_stdout(io.StringIO()):
            verification.main()
            fake.records.assert_called_once_with(['1','2'])
            self.assertTrue(all(r['verifie']=='oui' for r in write.call_args.args[2]))


class Strategies(unittest.TestCase):
    def config(self):
        return {'blocs':{'population':'p[tiab]','intervention':'i[tiab]'},'thematiques':{'T':{'blocs':['population'],'validee':False}},'questions':{'P':{'blocs':['population','intervention'],'validee':False}}}

    def test_parent_partage_et_priorite_csv(self):
        qs=[{'question_id':'P'},{'question_id':'C','question_parent':'P'},{'question_id':'D','question_parent':'P','pubmed_requete':'custom'}]
        specs=rq.strategies(qs,self.config())
        self.assertEqual(specs['P']['requete'],specs['C']['requete'])
        self.assertEqual(specs['D']['requete'],'custom')
        self.assertEqual(len(rq.groups(specs)),2)

    def test_fenetre_recouvrement_et_echec_long(self):
        today=dt.date(2026,12,18)
        self.assertEqual(veille.window(today,7,3,'2026-11-30'),(dt.date(2026,11,27),today))
        self.assertEqual(veille.window(today,7,3),(dt.date(2026,12,12),today))
        with self.assertRaises(ValueError):
            veille.window(today,7,3,'2099-01-01')

    def test_rapport_precision_ne_valide_pas_la_strategie(self):
        import recherches
        with tempfile.TemporaryDirectory() as tmp:
            path=str(Path(tmp)/'report.json')
            write_json(path,{'strategies':[{'validee':False,'echantillon_a_relire':[{'pertinent':True},{'pertinent':False},{'pertinent':None}]}]})
            with contextlib.redirect_stdout(io.StringIO()):
                recherches.main(['--evaluer',path])
            result=json.loads(Path(path).read_text())['strategies'][0]
            self.assertEqual(result['precision']['fraction'],.5)
            self.assertEqual(result['precision']['examines'],2)
            self.assertFalse(result['validee'])

    def test_veille_dedup_et_checkpoint_seulement_apres_succes(self):
        with tempfile.TemporaryDirectory() as tmp:
            state=str(Path(tmp)/'state.json'); reports=str(Path(tmp)/'veille')
            fake=MagicMock(); fake.stats={}
            fake.search.return_value={'ids':['1','2']}
            fake.records.return_value=pm.parse_records(XML)
            fake.match.return_value=set()
            specs={q:{'requete':'same','validee':False} for q in ['Q1','Q2']}
            tables={'questions':([],[]),'publications':([],[])}
            with patch.object(veille,'STATE',state), patch.object(veille,'VEILLE_DIR',reports), patch.object(veille,'client',return_value=fake), patch.object(veille,'read_table',side_effect=lambda t:copy.deepcopy(tables[t])), patch.object(veille,'strategies',return_value=specs), patch.object(veille,'discovery',return_value={'T':'theme'}), patch.object(veille,'write_table') as write, contextlib.redirect_stdout(io.StringIO()):
                veille.main([])
                self.assertEqual(fake.search.call_count,2) # 1 theme + 1 shared targeted query
                self.assertEqual(len(write.call_args.args[2]),2)
                before=Path(state).read_text()
                fake.records.side_effect=RuntimeError('réseau')
                with self.assertRaises(RuntimeError):
                    veille.main([])
                self.assertEqual(Path(state).read_text(),before)
                fake.records.side_effect=None
                veille.main(['--depuis','2024-01-01','--jusqua','2024-01-02'])
                self.assertEqual(Path(state).read_text(),before)


class Bibliometrie(unittest.TestCase):
    def test_cache_source_absence_et_erreur_temporaire(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(bib,'CACHE',Path(tmp)), patch.object(bib,'_FORCE',False):
            with patch.object(bib,'_download_json',return_value={'value':1}) as download:
                self.assertEqual(bib._get_json('https://example.org/a'),{'value':1})
                bib._get_json('https://example.org/a')
                download.assert_called_once()
            with patch.object(bib,'_download_json',side_effect=RuntimeError('réseau')) as download:
                for _ in range(2):
                    with self.assertRaises(RuntimeError):
                        bib._get_json('https://example.org/error')
                self.assertEqual(download.call_count,2)


    def test_batch_source_cooldown_keeps_cache_and_distinguishes_outage(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(bib,'CACHE',Path(tmp)),patch.object(bib,'_FORCE',False):
            with patch.object(bib,'_download_json',return_value={'ok':True}):
                bib._get_json('https://example.org/cached')
            with bib.source_backoff(),patch.object(bib,'_download_json',side_effect=RuntimeError('HTTP 429')) as download:
                with self.assertRaises(RuntimeError):bib._get_json('https://example.org/failure')
                with self.assertRaisesRegex(RuntimeError,'temporisation'):bib._get_json('https://example.org/another')
                self.assertEqual(bib._get_json('https://example.org/cached'),{'ok':True})
                self.assertEqual(download.call_count,1)
            # A different passage can retry: outages were not cached as an absence.
            with patch.object(bib,'_download_json',return_value={'ok':True}) as retry:
                bib._get_json('https://example.org/failure')
                retry.assert_called_once()

    def test_lots_et_normalisation(self):
        pubs=[{'doi':'HTTPS://DOI.ORG/10.1000/A','pmid':'1'},{'doi':'10.1000/b','pmid':'2'}]
        replies=[{'results':[{'doi':'https://doi.org/10.1000/a','cited_by_count':2}]},{'data':[{'pmid':1,'relative_citation_ratio':3}]}]
        with patch.object(bib,'_get_json',side_effect=replies) as call:
            bib.prefetch(pubs)
            self.assertEqual(call.call_count,2)
            self.assertEqual(bib.fetch_openalex(pubs[0]['doi'],'1')['cited_by_count'],2)
            self.assertEqual(bib.fetch_icite('1')['relative_citation_ratio'],3)
            self.assertIsNone(bib.fetch_icite('2'))
            self.assertEqual(call.call_count,2)
        bib._BATCH['openalex'].clear(); bib._BATCH['icite'].clear()

    def test_defaut_retenues_perimees_et_preserve_valeurs(self):
        pubs=[{'pub_id':'KEEP','doi':'x','statut_tri':'retenu','type':'essai'}, {'pub_id':'INBOX','doi':'y','statut_tri':'a_trier','type':'essai'}]
        fields=['pub_id','date_maj','citations','rcr']
        old=[{'pub_id':'KEEP','date_maj':'2020-01-01','citations':'12','rcr':'4'}]
        with tempfile.TemporaryDirectory() as tmp, patch.object(bib,'CACHE',Path(tmp)), patch.object(bib,'read_table',side_effect=lambda t: ([],pubs) if t=='publications' else (fields,old)), patch.object(bib,'prefetch') as prefetch, patch.object(bib,'traiter',return_value=({'pub_id':'KEEP','date_maj':'2026-12-18','rcr':'5'},['OpenAlex indisponible'])), patch.object(bib,'write_table') as write, patch.object(sys,'argv',['bibliometrie.py']), contextlib.redirect_stdout(io.StringIO()):
            bib.main()
            self.assertEqual([p['pub_id'] for p in prefetch.call_args.args[0]],['KEEP'])
            self.assertEqual(write.call_args.args[2][0]['citations'],'12')
            self.assertEqual(write.call_args.args[2][0]['rcr'],'5')


if __name__=='__main__':
    unittest.main()
