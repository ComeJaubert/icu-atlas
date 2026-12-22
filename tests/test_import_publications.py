"""Déclenchement automatique de la cascade et reprise des lots interrompus."""
import contextlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import lib_import_publications as imports


class ImportPublications(unittest.TestCase):
    def test_new_batch_is_automatically_processed_without_limit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext), \
             patch.object(imports,'publication_ids',side_effect=[{'OLD'},{'OLD','NEW','NEW2'}]), \
             patch.object(imports,'run_locked') as run:
            imports.run_publication_import(lambda:0)
            commands=[c.args[0] for c in run.call_args_list]
            self.assertEqual([Path(c[1]).name for c in commands],['gerer_questions.py','arbitrer_liens.py','build.py'])
            for command in commands[:2]:
                self.assertEqual(command[command.index('--publications')+1],'NEW,NEW2')
            self.assertNotIn('--limite',commands[1])
            self.assertEqual(imports.pending_ids(),set())

    def test_empty_batch_does_not_call_models(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext), \
             patch.object(imports,'publication_ids',return_value={'OLD'}), patch.object(imports,'run_locked') as run:
            imports.run_publication_import(lambda:None)
            run.assert_not_called()

    def test_failed_cascade_is_retried_on_next_import_without_new_rows(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext), \
             patch.object(imports,'publication_ids',side_effect=[set(),{'NEW'},{'NEW'},{'NEW'}]):
            with patch.object(imports,'run_locked',side_effect=subprocess.CalledProcessError(1,'reader')):
                with self.assertRaises(subprocess.CalledProcessError):
                    imports.run_publication_import(lambda:0)
            self.assertEqual(imports.pending_ids(),{'NEW'})
            with patch.object(imports,'run_locked') as run:
                imports.run_publication_import(lambda:0)
                self.assertEqual(run.call_count,3)
            self.assertEqual(imports.pending_ids(),set())

    def test_partial_import_failure_keeps_added_rows_in_queue(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext), \
             patch.object(imports,'publication_ids',side_effect=[set(),{'NEW'}]), patch.object(imports,'run_locked') as run:
            def failed(): raise RuntimeError('report failed after writing CSV')
            with self.assertRaises(RuntimeError): imports.run_publication_import(failed)
            self.assertEqual(imports.pending_ids(),{'NEW'})
            run.assert_not_called()

if __name__=='__main__': unittest.main()
