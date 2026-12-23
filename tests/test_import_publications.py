"""Un seul lanceur après les imports ; file conservée sur erreur et import différé."""
import contextlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import lib_import_publications as imports


class ImportPublications(unittest.TestCase):
    def setUp(self):
        reconciliation=patch('lib_identite_publications.reconcile',return_value={})
        reconciliation.start();self.addCleanup(reconciliation.stop)

    def test_import_uses_only_common_orchestrator(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext), \
             patch.object(imports,'publication_state',side_effect=[{'OLD':'a'},{'OLD':'a','NEW':'b'}]),patch.object(imports,'run_locked') as run:
            imports.run_publication_import(lambda:0)
            command=run.call_args.args[0]
            self.assertEqual(Path(command[1]).name,'traiter_lot.py')
            self.assertEqual(run.call_count,1)
            # Only the orchestrator itself may acknowledge the file after its build.
            self.assertEqual(imports.pending_ids(),{'NEW'})

    def test_empty_batch_does_not_call_models(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext),patch.object(imports,'publication_state',return_value={'OLD':'a'}),patch.object(imports,'run_locked') as run:
            imports.run_publication_import(lambda:None);run.assert_not_called()

    def test_failed_orchestrator_keeps_batch_for_next_import(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext), \
             patch.object(imports,'publication_state',side_effect=[{}, {'NEW':'x'},{'NEW':'x'},{'NEW':'x'}]):
            with patch.object(imports,'run_locked',side_effect=subprocess.CalledProcessError(1,'reader')):
                with self.assertRaises(subprocess.CalledProcessError):imports.run_publication_import(lambda:0)
            self.assertEqual(imports.pending_ids(),{'NEW'})
            with patch.object(imports,'run_locked') as run:imports.run_publication_import(lambda:0);run.assert_called_once()

    def test_changed_existing_publication_also_enqueued(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext),patch.dict(os.environ,{'ICU_ATLAS_DEFER_PROCESSING':'1'}), \
             patch.object(imports,'publication_state',side_effect=[{'OLD':'a'},{'OLD':'b'}]),patch.object(imports,'run_locked') as run:
            imports.run_publication_import(lambda:0)
            self.assertEqual(imports.pending_ids(),{'OLD'});run.assert_not_called()

    def test_partial_import_failure_keeps_added_rows(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(imports,'QUEUE',Path(tmp)/'queue.json'), \
             patch.object(imports,'database_lock',contextlib.nullcontext),patch.object(imports,'publication_state',side_effect=[{},{'NEW':'x'}]),patch.object(imports,'run_locked') as run:
            def fail():raise RuntimeError('failure after CSV write')
            with self.assertRaises(RuntimeError):imports.run_publication_import(fail)
            self.assertEqual(imports.pending_ids(),{'NEW'});run.assert_not_called()

    def test_questions_and_old_format_are_preserved_when_merging(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(imports,'QUEUE',Path(tmp)/'queue.json'):
            imports.save_pending({'A'});imports.enqueue({'B'},{'Q'})
            self.assertEqual(imports.pending_work(),{'publications':['A','B'],'questions':['Q']})
            imports.save_pending({'B'})
            self.assertEqual(imports.pending_work()['questions'],['Q'])


if __name__=='__main__':unittest.main()
