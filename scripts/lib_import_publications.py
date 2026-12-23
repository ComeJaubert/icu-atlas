"""File commune des imports ; traitement différé pendant une collecte groupée.

La file est acquittée uniquement après analyse, synthèses et build réussis.
Un import autonome emprunte exactement le même moteur que la collecte générale.
"""
import hashlib
import json
import os
from pathlib import Path
import sys

from lib_notes import ROOT, read_table, write_json
from lib_execution import database_lock, run_locked

_IMPORT_ACTIVE=False
QUEUE=Path(ROOT)/'content/rattachements/lots_en_attente.json'


def queue_path(root=None):
    return Path(root)/'content/rattachements/lots_en_attente.json' if root is not None else QUEUE


def pending_work(root=None):
    path=queue_path(root)
    value=json.loads(path.read_text()) if path.exists() else {}
    result={'publications':sorted(set(value.get('publications',[]))),
            'questions':sorted(set(value.get('questions',[])))}
    if value.get('sources'):result['sources']=sorted(set(value['sources']))
    return result


def publication_ids():
    return {p['pub_id'] for p in read_table('publications')[1]}


def publication_state():
    return {p['pub_id']:hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()
            for p in read_table('publications')[1]}


def pending_ids():
    return set(pending_work()['publications'])


def save_pending(ids):
    value=pending_work();value['publications']=sorted(ids)
    write_json(str(QUEUE),value)


def enqueue(publications=(),questions=(),root=None,sources=()):
    from lib_identite_publications import canonical
    value=pending_work(root)
    value['publications']=sorted({canonical(p,root) for p in set(value['publications'])|set(publications)})
    value['questions']=sorted(set(value['questions'])|set(questions))
    if sources or value.get('sources'):value['sources']=sorted(set(value.get('sources',[]))|set(sources))
    write_json(str(queue_path(root)),value)


def finish_pending():
    from lib_identite_publications import reconcile
    reconcile()
    value=pending_work()
    if not value['publications'] and not value['questions']:return
    run_locked([sys.executable,str(Path(ROOT)/'scripts/traiter_lot.py')],cwd=ROOT,check=True)
    # The child acknowledges its own file only on success, after the final build.


def notify_import(publications=(),questions=()):
    """Provenances nouvelles sans modification de notice (requête, référence, etc.)."""
    if _IMPORT_ACTIVE:enqueue(publications,questions)


def run_publication_import(importer):
    global _IMPORT_ACTIVE
    with database_lock():
        before=publication_state()
        previous_active=_IMPORT_ACTIVE;_IMPORT_ACTIVE=True
        try:
            status=importer()
        finally:
            _IMPORT_ACTIVE=previous_active
            from lib_identite_publications import reconcile
            reconcile()
            after=publication_state()
            changed={pid for pid,fingerprint in after.items() if before.get(pid)!=fingerprint}
            if changed:enqueue(changed)
        if status not in (None,0):return status
        if os.environ.get('ICU_ATLAS_DEFER_PROCESSING')!='1':finish_pending()
        return status
