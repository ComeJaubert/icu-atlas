#!/usr/bin/env python3
"""Ajoute des questions à data/questions.csv puis lance le panel de trois agents pour les ranger (R4).

    /usr/bin/python3 scripts/ajouter_questions.py nouvelles.csv            # ajout + panel + build
    /usr/bin/python3 scripts/ajouter_questions.py nouvelles.csv --sans-panel   # ajout seul (rangées au passage suivant)

`nouvelles.csv` (séparateur ;) reprend tout ou partie des colonnes de data/questions.csv. Obligatoires :
question_id, question, population, intervention, comparateur, source_question, ajoutee_par (reco | veille |
agent | utilisateur | automatique).
`thematique` peut rester vide (« à ranger ») : c'est le cas normal, le panel la range (thématique existante,
nouvelle thématique provisoire, ou variante d'une question existante). `ajoutee_le` est rempli s'il est vide.

Un fichier = un lot : une seule ligne pour un ajout unitaire, toutes les questions d'une recommandation pour un
import massif ; dans les deux cas, le panel ne tourne qu'une fois, à la fin (R4). Si le contrôle du schéma
échoue, data/questions.csv est remis dans son état d'avant et rien n'est ajouté.
"""
import csv
import datetime
import os
from lib_execution import run_locked
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(RACINE, "scripts")
QCSV = os.path.join(RACINE, "data", "questions.csv")
PY = sys.executable or "/usr/bin/python3"


def lire(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, delimiter=";")
        return list(rd.fieldnames or []), [{k: (v or "").strip() for k, v in r.items() if k} for r in rd]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    entetes, rows = lire(QCSV)
    cols, nouvelles = lire(args[0])
    inconnues = [c for c in cols if c not in entetes]
    if inconnues:
        print("✗ colonnes inconnues : %s" % ", ".join(inconnues))
        return 1
    existants = {r["question_id"] for r in rows}
    ids, err = [], []
    for i, n in enumerate(nouvelles, start=2):
        q = n.get("question_id", "")
        if not q:
            err.append("l.%d : question_id vide" % i)
        elif q in existants or q in ids:
            err.append("l.%d : %s existe déjà" % (i, q))
        ids.append(q)
    if err:
        print("\n".join("✗ " + e for e in err))
        return 1
    avant = open(QCSV, encoding="utf-8").read()
    jour = datetime.date.today().isoformat()
    for n in nouvelles:
        r = {c: "" for c in entetes}
        r.update(n)
        r['etat_question'] = r.get('etat_question') or 'proposee'
        r["ajoutee_le"] = r["ajoutee_le"] or jour
        rows.append(r)
    with open(QCSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=entetes, delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    chk = run_locked([PY, os.path.join(SCRIPTS, "schema_base.py"), "--check"], capture_output=True, text=True)
    if chk.returncode:
        open(QCSV, "w", encoding="utf-8").write(avant)
        print(chk.stdout.strip())
        print("✗ contrôle du schéma en échec : rien n'a été ajouté")
        return 1
    a_ranger = [n["question_id"] for n in nouvelles if not n.get("thematique")]
    print("✓ %d question(s) ajoutée(s) : %s (dont %d à ranger)" % (len(ids), ", ".join(ids), len(a_ranger)))
    if "--sans-panel" not in sys.argv:
        print("Panel de trois agents (fin de lot)…")
        r = run_locked([PY, os.path.join(SCRIPTS, "panel_agents.py"), "--questions", ",".join(ids), "--appliquer"], cwd=SCRIPTS)
        if r.returncode:
            print("✗ le panel a échoué : les questions ajoutées restent dans la base ; construction interrompue")
            return r.returncode
        chk = run_locked([PY, os.path.join(SCRIPTS, "schema_base.py"), "--check"], capture_output=True, text=True)
        print(chk.stdout.strip())
        if chk.returncode:
            return chk.returncode
    return run_locked([PY, os.path.join(SCRIPTS, "build.py")], cwd=SCRIPTS).returncode


if __name__ == "__main__":
    from lib_execution import database_lock
    with database_lock():
        sys.exit(main())
