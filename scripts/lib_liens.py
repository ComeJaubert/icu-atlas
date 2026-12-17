"""Journal des décisions (data/decisions.csv) et garde-fou.

Toute modification de l'organisation (rangement, liens, thématiques, questions parent), qu'elle vienne de
l'utilisateur, du regroupement automatique, du réviseur ou d'un agent, est une ligne du journal :
id, date, objet (question | thematique | decision), objet_id, action, avant, apres, par, vote, conflit,
statut, source, commentaire. « avant » / « apres » permettent de revenir en arrière sans deviner.

API :
- lire_decisions() / ajouter_decisions(lignes) : format du journal.
- lire_journal() / ajouter_journal(lignes) : format « ancien » (question_id, action, thematique,
  ancienne_thematique, par = utilisateur | automatique) encore utilisé par appliquer_modifications.py,
  build.py et la carte ; converti à la lecture et à l'écriture. À retirer quand le
  pipeline R2-R5 (note DEV/05) écrira directement le nouveau format.

Garde-fou actuel (Verrous) : la dernière décision de l'UTILISATEUR sur un couple (question, thématique)
bloque les traitements automatiques. Décision du 17/12 (R0d, R5) : l'automatisme pourra la défaire en
traçant le conflit ; ce sera fait avec le réviseur et son vote (R5), pas encore ici.
"""
import csv
import datetime
import os

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOURNAL = os.path.join(RACINE, "data", "decisions.csv")
COLS = ["id", "date", "objet", "objet_id", "action", "avant", "apres", "par", "vote", "conflit", "statut", "source", "commentaire"]
# actions qui portent sur une question et dont avant / apres sont des codes de thématique
SUR_THEMATIQUE = {"relier", "denouer", "ranger"}


def lire_decisions():
    if not os.path.exists(JOURNAL):
        return []
    with open(JOURNAL, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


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


# --- conversion depuis / vers le format « ancien » -------------------------------------------------

def vers_decision(l):
    """Ligne « ancienne » (question_id, action, thematique, ancienne_thematique, par…) -> ligne du journal."""
    a, q, t = l.get("action", ""), l.get("question_id", ""), l.get("thematique", "")
    par = l.get("par", "")
    d = {"date": l.get("date", ""), "par": "utilisateur" if par == "utilisateur" else (par if par in ("regroupement", "reviseur", "agent") else "regroupement"),
         "source": l.get("source", ""), "commentaire": l.get("commentaire", ""), "action": a}
    if a == "relier":
        d.update(objet="question", objet_id=q, apres=t)
    elif a == "denouer":
        d.update(objet="question", objet_id=q, avant=t)
    elif a == "ranger":
        d.update(objet="question", objet_id=q, avant=l.get("ancienne_thematique", ""), apres=t)
    elif a == "creer_thematique":
        d.update(objet="thematique", objet_id=t)
    elif a in ("renommer_thematique", "renommer"):
        av, _, ap = d["commentaire"].partition(" → ")
        d.update(objet="thematique", objet_id=t, action="renommer", avant=av, apres=ap, commentaire="")
    elif a == "creer_parent":
        d.update(objet="question", objet_id=q, apres=d["commentaire"].replace("variantes : ", "").replace(", ", "|"), commentaire="")
    elif a == "rattacher_parent":
        d.update(objet="question", objet_id=q, apres=d["commentaire"], commentaire="")
    elif a == "detacher_parent":
        d.update(objet="question", objet_id=q, avant=d["commentaire"], commentaire="")
    else:
        d.update(objet="question" if q else "thematique", objet_id=q or t)
    return d


def vers_ancien(d):
    """Ligne du journal -> vue « ancienne » (pour les scripts et la carte actuels)."""
    a, o = d.get("action", ""), d.get("objet_id", "")
    v = {"id": d.get("id", ""), "date": d.get("date", ""), "par": "utilisateur" if d.get("par") == "utilisateur" else "automatique",
         "par_detail": d.get("par", ""), "source": d.get("source", ""), "commentaire": d.get("commentaire", ""),
         "action": a, "question_id": "", "thematique": "", "ancienne_thematique": "",
         "conflit": d.get("conflit", ""), "statut": d.get("statut", ""), "vote": d.get("vote", "")}
    if a in SUR_THEMATIQUE:
        v.update(question_id=o, thematique=d.get("apres") or d.get("avant", ""), ancienne_thematique=d.get("avant", "") if a == "ranger" else "")
    elif a == "renommer":
        v.update(action="renommer_thematique", thematique=o, commentaire="%s → %s" % (d.get("avant", ""), d.get("apres", "")))
    elif d.get("objet") == "thematique":
        v.update(thematique=o)
    elif a == "creer_parent":
        v.update(question_id=o, commentaire="variantes : " + d.get("apres", "").replace("|", ", "))
    elif a in ("rattacher_parent", "detacher_parent"):
        v.update(question_id=o, commentaire=d.get("apres") or d.get("avant", ""))
    else:
        v.update(question_id=o if d.get("objet") == "question" else "")
    return v


def lire_journal():
    return [vers_ancien(d) for d in lire_decisions() if d.get("statut") != "annulee"]


def ajouter_journal(lignes):
    """lignes au format « ancien » : converties puis ajoutées au journal."""
    return ajouter_decisions([vers_decision(l) for l in lignes])


class Verrous:
    """Décisions de l'utilisateur, la plus récente faisant foi pour chaque couple (question, thématique)."""

    def __init__(self, journal=None):
        self.couple = {}        # (question, thématique) -> dernière action utilisateur
        self.rangee = set()     # questions dont l'utilisateur a choisi le rangement
        for l in journal if journal is not None else lire_journal():
            if l.get("par") != "utilisateur" or not l.get("question_id") or l.get("action") not in SUR_THEMATIQUE:
                continue
            q, t, a = l["question_id"], l["thematique"], l["action"]
            self.couple[(q, t)] = a
            if a == "ranger":
                self.rangee.add(q)
                if l.get("ancienne_thematique"):
                    self.couple[(q, l["ancienne_thematique"])] = "relier"

    def peut_relier(self, q, t):
        return self.couple.get((q, t)) != "denouer"

    def peut_ranger(self, q, t):
        return q not in self.rangee and self.peut_relier(q, t)

    def peut_denouer(self, q, t):
        return self.couple.get((q, t)) not in ("relier", "ranger")
