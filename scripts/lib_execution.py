"""Verrou commun aux commandes et transmission explicite aux sous-processus."""
from contextlib import contextmanager
import fcntl
import os
import subprocess

from lib_notes import ROOT

_LOCK_FD = None
LOCK_PATH = os.path.join(ROOT, '.atlas.lock')


@contextmanager
def database_lock():
    """Évite deux lectures/modifications concurrentes ; libération même après erreur."""
    global _LOCK_FD
    if _LOCK_FD is not None:
        yield
        return
    inherited = os.environ.get('ICU_ATLAS_LOCK_FD')
    if inherited:
        valid = False
        try:
            fd = int(inherited)
            held, target = os.fstat(fd), os.stat(LOCK_PATH)
            valid = (held.st_dev, held.st_ino) == (target.st_dev, target.st_ino)
        except (ValueError, OSError):
            pass
        if valid:
            _LOCK_FD = fd
            try:
                yield
            finally:
                _LOCK_FD = None
            return
    with open(LOCK_PATH, 'a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit('Une autre commande ICU Atlas utilise la base. Réessayer après sa fin.')
        _LOCK_FD = lock.fileno()
        try:
            yield
        finally:
            _LOCK_FD = None
            fcntl.flock(lock, fcntl.LOCK_UN)


def run_locked(args, **kwargs):
    """Les enfants coopérants réutilisent le verrou du lanceur, sans blocage mutuel."""
    env = dict(kwargs.pop('env', os.environ))
    if _LOCK_FD is not None:
        env['ICU_ATLAS_LOCK_FD'] = str(_LOCK_FD)
        kwargs['pass_fds'] = (_LOCK_FD,)
    else:
        env.pop('ICU_ATLAS_LOCK_FD', None)
    return subprocess.run(args, env=env, **kwargs)
