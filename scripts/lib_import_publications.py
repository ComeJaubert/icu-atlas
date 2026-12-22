"""Finalisation commune des imports : cascade automatique sur le lot ajouté.

La file persistante conserve les lots après un échec technique ; le prochain
import reprend les couples non décidés, même s'il n'ajoute aucune publication.
"""
import json
from pathlib import Path
import sys

from lib_notes import ROOT, read_table, write_json
from lib_execution import database_lock, run_locked

QUEUE = Path(ROOT)/'content/rattachements/lots_en_attente.json'


def publication_ids():
    return {p['pub_id'] for p in read_table('publications')[1]}


def pending_ids():
    return set(json.loads(QUEUE.read_text())['publications']) if QUEUE.exists() else set()


def save_pending(ids):
    write_json(str(QUEUE), {'publications': sorted(ids)})


def finish_pending():
    pending = pending_ids()
    if not pending:
        return
    scripts = Path(ROOT)/'scripts'
    def run(script, *args):
        run_locked([sys.executable, str(scripts/script), *args], cwd=ROOT, check=True)
    run('gerer_questions.py', '--publications', ','.join(sorted(pending)), '--top', '0', '--appliquer')
    # No arbitrary limit: every proposed pair for these publications is processed.
    run('arbitrer_liens.py', '--publications', ','.join(sorted(pending)), '--appliquer')
    run('build.py')
    save_pending(set())


def run_publication_import(importer):
    with database_lock():
        before = publication_ids()
        try:
            status = importer()
        finally:
            added = publication_ids() - before
            if added:
                save_pending(pending_ids() | added)
        if status not in (None, 0):
            return status
        finish_pending()
        return status
