"""Journal des décisions (data/decisions.csv).

Toute modification de l'organisation (rangement, liens, thématiques, questions parent), qu'elle vienne de
l'utilisateur (export de la carte, appliquer_modifications.py) ou du panel d'agents (panel_agents.py), est une
ligne du journal : id, date, objet (question | thematique | decision), objet_id, action, avant, apres, par,
vote, conflit, statut, source, commentaire. « avant » / « apres » permettent de revenir en arrière sans deviner.

Les décisions de l'utilisateur ne sont plus verrouillées : face au panel, elles pèsent 50 % des voix et ne sont
défaites que si les trois agents sont d'accord, avec le conflit tracé (règle R6, appliquée par panel_agents.py).

API : lire_decisions() (toutes les lignes), decisions_en_vigueur() (sans les décisions annulées, publiées sur le
site par build.py), ajouter_decisions(lignes).
"""
import csv
import datetime
import os

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOURNAL = os.path.join(RACINE, "data", "decisions.csv")
COLS = ["id", "date", "objet", "objet_id", "action", "avant", "apres", "par", "vote", "conflit", "statut", "source", "commentaire"]


def lire_decisions():
    if not os.path.exists(JOURNAL):
        return []
    with open(JOURNAL, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def decisions_en_vigueur():
    return [d for d in lire_decisions() if d.get("statut") != "annulee"]


def ajouter_decisions(lignes):
    """lignes : dicts au format du journal ; id, date et statut sont complétés. Renvoie les lignes écrites."""
    if not lignes:
        return []
    existantes = lire_decisions()
    n = max([int(x["id"]) for x in existantes if x.get("id", "").isdigit()] or [0])
    neuf = not existantes and (not os.path.exists(JOURNAL) or os.path.getsize(JOURNAL) == 0)
    jour = datetime.date.today().isoformat()
    ecrites = []
    with open(JOURNAL, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, delimiter=";", lineterminator="\n")
        if neuf:
            w.writeheader()
        for l in lignes:
            n += 1
            d = {c: (l.get(c) or "") for c in COLS}
            d["id"], d["date"] = str(n), d["date"] or jour
            d["statut"] = d["statut"] or "appliquee"
            w.writerow(d)
            ecrites.append(d)
    return ecrites
