"""Mémoire des décisions sur les liens question × thématique (data/liens_decisions.csv) et garde-fou.

Règles du garde-fou (appliquées par tout traitement automatique, jamais par l'utilisateur lui-même) :
1. La dernière décision de l'UTILISATEUR sur un couple (question, thématique) est verrouillée :
   - « denouer » : aucun traitement automatique ne relie à nouveau la question à cette thématique ;
   - « relier » ou « ranger » : aucun traitement automatique ne dénoue la question de cette thématique.
2. Une question dont l'utilisateur a choisi le rangement (« ranger ») ne change plus de rangement
   automatiquement ; elle peut seulement recevoir de nouveaux liens.
3. Toute modification (utilisateur ou automatique) est ajoutée au journal, qui est versionné par git.
"""
import csv
import datetime
import os

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOURNAL = os.path.join(RACINE, "data", "liens_decisions.csv")
COLS = ["date", "question_id", "action", "thematique", "ancienne_thematique", "par", "source", "commentaire"]


def lire_journal():
    if not os.path.exists(JOURNAL):
        return []
    with open(JOURNAL, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


def ajouter_journal(lignes):
    """lignes : dicts avec au moins question_id, action, thematique, par."""
    if not lignes:
        return
    neuf = not os.path.exists(JOURNAL) or os.path.getsize(JOURNAL) == 0
    jour = datetime.date.today().isoformat()
    with open(JOURNAL, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, delimiter=";", lineterminator="\n")
        if neuf:
            w.writeheader()
        for l in lignes:
            w.writerow({c: (l.get(c) or (jour if c == "date" else "")) for c in COLS})


class Verrous:
    """Décisions de l'utilisateur, la plus récente faisant foi pour chaque couple."""

    def __init__(self, journal=None):
        self.couple = {}        # (question, thématique) -> dernière action utilisateur
        self.rangee = set()     # questions dont l'utilisateur a choisi le rangement
        for l in journal if journal is not None else lire_journal():
            if l.get("par") != "utilisateur" or not l.get("question_id"):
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
