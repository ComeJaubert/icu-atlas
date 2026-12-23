"""Collectes simulées : pagination, actualisation, cache et arrêt sur échec."""
import contextlib
import copy
import datetime as dt
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import build
import collecte
import fetch_ct as ct
import lib_execution as execution
import lib_notes
import paysage_pubmed as paysage
import veille_pubmed as veille
import verify_pubmed as verification
from lib_pubmed import PubMedClient


def study(nct='NCT00000001', status='RECRUITING', start='2024-01-01'):
    return {'protocolSection': {'identificationModule': {'nctId': nct, 'briefTitle': 'A trial'},
                               'statusModule': {'overallStatus': status, 'startDateStruct': {'date': start},
                                                'primaryCompletionDateStruct': {'date': '2027-06-30'}},
                               'designModule': {'enrollmentInfo': {'count': 350}}}}


class Collecte(unittest.TestCase):
    def test_verification_refuse_autre_titre_meme_revue_annee(self):
        row = {'titre': 'A trial of ventilation', 'annee': '2024', 'revue': 'JAMA'}
        summary = {'title': 'A trial of sedation', 'pubdate': '2024 Jan', 'source': 'JAMA'}
        self.assertIsNone(verification.check_summary(summary, row))
        summary['title'] = 'A Trial of Ventilation.'
        self.assertIsNotNone(verification.check_summary(summary, row))

    def test_ct_pagination(self):
        replies = [{'studies': [study()], 'nextPageToken': 'suite'}, {'studies': [study('NCT00000002')]}]
        with patch.object(ct, 'request', side_effect=replies) as request:
            self.assertEqual(len(ct.query('sepsis')), 2)
            self.assertEqual(request.call_args_list[1].args[0]['pageToken'], 'suite')

    def test_ct_jeton_repete(self):
        with patch.object(ct, 'request', return_value={'studies': [], 'nextPageToken': 'meme'}):
            with self.assertRaises(RuntimeError):
                ct.query('sepsis')

    def test_ct_fin_actualisee_pas_de_doublon(self):
        pubs = [{'pub_id': 'KNOWN', 'nct': 'NCT00000001', 'type': 'essai_en_cours'},
                {'pub_id': 'ARTICLE', 'nct': 'NCT00000002', 'type': 'essai'}]
        trials = [{'pub_id': 'KNOWN', 'n_prevu': '300', 'fin_prevue': '2026-01', 'statut_registre': 'recrutement'}]
        tables = {'publications': ([], pubs), 'essais': ([], trials)}
        with patch.object(ct, 'read_table', side_effect=lambda t: copy.deepcopy(tables[t])), \
             patch.object(ct, 'query', return_value=[]), \
             patch.object(ct, 'pages', return_value=[study(status='COMPLETED'), study('NCT00000002', 'COMPLETED')]) as pages, \
             patch.object(ct, 'write_table') as write, patch.object(ct, 'write_json') as snapshot, contextlib.redirect_stdout(io.StringIO()):
            ct.main()
            self.assertEqual(pages.call_args.args[0]['filter.ids'], 'NCT00000001,NCT00000002')
            self.assertEqual(write.call_count, 1)
            self.assertEqual(write.call_args.args[0], 'essais')
            self.assertEqual(write.call_args.args[2][0]['statut_registre'], 'termine')
            self.assertEqual(snapshot.call_args.args[1]['essais']['NCT00000001']['annee'], '2024')

    def test_ct_erreur_aucune_ecriture(self):
        with patch.object(ct, 'read_table', return_value=([], [])), patch.object(ct, 'query', side_effect=RuntimeError('réseau')), \
             patch.object(ct, 'write_table') as write, patch.object(ct, 'write_json') as snapshot:
            with self.assertRaises(RuntimeError):
                ct.main()
            write.assert_not_called()
            snapshot.assert_not_called()

    def test_pubmed_pagination(self):
        first = {'esearchresult': {'count': '3', 'idlist': ['1', '2']}}
        second = {'esearchresult': {'count': '3', 'idlist': ['3']}}
        with tempfile.TemporaryDirectory() as tmp:
            client = PubMedClient(tmp)
            with patch.object(client, 'request', side_effect=[first, second]) as call:
                self.assertEqual(client.search('icu')['ids'], ['1', '2', '3'])
                self.assertEqual(call.call_args.args[1]['retstart'], 2)

    def test_pubmed_limite_et_page_incomplete(self):
        for responses in ([{'esearchresult': {'count': '10001', 'idlist': []}}],
                          [{'esearchresult': {'count': '2', 'idlist': ['1']}}, {'esearchresult': {'idlist': []}}]):
            with self.subTest(responses=responses), tempfile.TemporaryDirectory() as tmp:
                client = PubMedClient(tmp)
                with patch.object(client, 'request', side_effect=responses):
                    with self.assertRaises(RuntimeError):
                        client.search('icu')

    def test_lanceur_arrete_au_premier_echec(self):
        with patch.object(collecte, 'database_lock', contextlib.nullcontext), \
             patch.object(collecte, 'run_locked', side_effect=[None, None, subprocess.CalledProcessError(1, 'veille')]) as run, \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(subprocess.CalledProcessError):
                collecte.main([])
            self.assertEqual(run.call_count, 3)
            self.assertTrue(run.call_args.args[0][1].endswith('recherches.py'))
            self.assertTrue(run.call_args_list[1].args[0][1].endswith('pipeline_source.py'))

    def test_lanceur_sans_agent_ni_publication(self):
        with patch.object(collecte, 'database_lock', contextlib.nullcontext), patch.object(collecte, 'run_locked') as run, \
             contextlib.redirect_stdout(io.StringIO()):
            collecte.main([])
            commands = [c.args[0] for c in run.call_args_list]
            self.assertFalse(any('panel_agents.py' in ' '.join(cmd) or 'git' in cmd for cmd in commands))

    def test_references_par_defaut_desactivables(self):
        for options, expected in (([], True), (['--sans-references'], False)):
            with self.subTest(options=options), patch.object(collecte, 'database_lock', contextlib.nullcontext), patch.object(collecte, 'run_locked') as run, contextlib.redirect_stdout(io.StringIO()):
                collecte.main(options)
                commands = [c.args[0] for c in run.call_args_list]
                self.assertEqual(any(cmd[1].endswith('collecter_references.py') and '--appliquer' in cmd for cmd in commands), expected)
                steps=[cmd[1].split('/')[-1] for cmd in commands]
                self.assertEqual(steps.count('traiter_lot.py'),1)
                self.assertNotIn('build.py',steps)
                self.assertTrue(all(c.kwargs['env']['ICU_ATLAS_DEFER_PROCESSING']=='1' for c in run.call_args_list if Path(c.args[0][1]).name in ('pipeline_source.py','veille_pubmed.py','fetch_ct.py','collecter_references.py')))
                self.assertNotIn('pico_semantique.py',steps)

    def test_common_enrichment_is_systematic_without_bibliometry_flag(self):
        with patch.object(collecte,'database_lock',contextlib.nullcontext),patch.object(collecte,'run_locked') as run,contextlib.redirect_stdout(io.StringIO()):
            collecte.main(['--sans-sources','--sans-references'])
        commands=[c.args[0] for c in run.call_args_list]
        steps=[Path(c[1]).name for c in commands]
        index=steps.index('traiter_lot.py')
        self.assertIn('--actualiser-base',commands[index])
        self.assertLess(steps.index('fetch_ct.py'),index)
        self.assertNotIn('gerer_questions.py',steps)
        self.assertNotIn('bibliometrie.py',steps)

    def test_old_pico_option_no_longer_launches_hardcoded_pilot(self):
        with patch.object(collecte,'database_lock',contextlib.nullcontext),patch.object(collecte,'run_locked') as run,contextlib.redirect_stdout(io.StringIO()):
            collecte.main(['--lecture-pico'])
        commands=[c.args[0] for c in run.call_args_list]
        self.assertFalse(any('pico_semantique.py' in c[1] for c in commands))
        self.assertEqual(sum(Path(c[1]).name=='traiter_lot.py' for c in commands),1)

    def test_cache_paysage_et_invalidation(self):
        q = build.lire('questions')[0]
        q['pubmed_requete'] = 'critical care'
        tables = {'questions': (list(q), [q]), 'publication_question': ([], []), 'publications': ([], [])}
        with tempfile.TemporaryDirectory() as tmp, patch.object(paysage, 'PAYSAGE_DIR', tmp), \
             patch.object(paysage, 'read_table', side_effect=lambda t: copy.deepcopy(tables[t])), \
             patch.object(paysage, 'write_table'), patch.object(paysage, 'count', return_value=7) as count, \
             patch.object(sys, 'argv', ['paysage_pubmed.py']), contextlib.redirect_stdout(io.StringIO()):
            paysage.main()
            self.assertEqual(count.call_count, 21)
            count.reset_mock()
            paysage.main()
            count.assert_not_called()
            tables['questions'][1][0]['pubmed_requete'] = 'changed'
            paysage.main()
            self.assertEqual(count.call_count, 21)

    def test_verrou_exclusion_heritage_et_liberation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(execution, 'LOCK_PATH', str(Path(tmp) / 'lock')):
            env = dict(__import__('os').environ)
            env.pop('ICU_ATLAS_LOCK_FD', None)
            code = ('import sys; sys.path.insert(0, sys.argv[1]); import lib_execution as x; '
                    'x.LOCK_PATH=sys.argv[2]; exec("with x.database_lock():\\n print(\'ok\')")')
            args = [sys.executable, '-c', code, str(Path('scripts').resolve()), execution.LOCK_PATH]
            with execution.database_lock():
                blocked = subprocess.run(args, env=env, capture_output=True, text=True)
                self.assertNotEqual(blocked.returncode, 0)
                child = execution.run_locked(args, env=env, capture_output=True, text=True)
                self.assertEqual(child.returncode, 0, child.stderr)
            released = subprocess.run(args, env=env, capture_output=True, text=True)
            self.assertEqual(released.returncode, 0, released.stderr)

    def test_identifiants_nombreuses_collisions(self):
        ids = set()
        for _ in range(50):
            ident = lib_notes.slug_id('Author', 2026, ids)
            self.assertNotIn(ident, ids)
            ids.add(ident)


if __name__ == '__main__':
    unittest.main()
