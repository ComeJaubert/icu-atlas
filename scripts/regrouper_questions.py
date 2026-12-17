#!/usr/bin/env python3
"""Repère les sujets communs à plusieurs questions et propose (ou crée) une thématique qui les regroupe.

    /usr/bin/python3 scripts/regrouper_questions.py               # rapport seulement, rien n'est écrit
    /usr/bin/python3 scripts/regrouper_questions.py --appliquer   # crée les thématiques et les liens (journalisés)

Mode normal : --appliquer, lancé par collecte_hebdo.sh. Les modifications automatiques (nouvelles thématiques,
rangements et liens des questions, noms raccourcis) ne demandent PAS de revue humaine : elles sont tracées
(data/liens_decisions.csv : date, action, par = automatique, source = fichier ou règle ; commit git) et
visibles sur le site (étiquette « auto », historique dans les fiches). Seule borne : le garde-fou utilisateur.

À lancer juste après l'ajout de nouvelles publications ou de nouvelles questions (collecte_hebdo.sh).
Sujets détectables : config/concepts.yaml (termes, type, domaine, code). Un sujet est « clairement établi »
si au moins `seuil` questions le mentionnent et qu'aucune thématique existante du même type ne le couvre ;
une thématique déjà créée pour un sujet reçoit les nouvelles questions qui le mentionnent.
Rangement (règle D2) : si le sujet est l'intervention ou le comparateur et que la question est rangée dans
une situation, elle passe dans la nouvelle thématique (l'ancienne devient liée) ; sinon, simple lien.
Garde-fou : jamais contre une décision de l'utilisateur (data/liens_decisions.csv, voir lib_liens.py).
Règle des noms : quand un sujet a sa propre thématique, le nom des autres thématiques du domaine (et des anciens
rangements) ne doit plus l'annoncer. Les éléments de la liste après « : » qui citent le sujet (termes ou sigles)
sont retirés ; si le nom ne contient pas de liste propre, il est signalé « à revoir » sans être modifié.
Une thématique n'est renommée qu'une fois par sujet (journal) : un nom corrigé à la main n'est pas retouché.
La proposition est écrite au format d'export de la carte (data/propositions/regroupements_AAAA-MM-JJ.json) ;
--appliquer la passe à appliquer_modifications.py avec par = automatique.
"""
import csv
import datetime
import json
import os
import re
import sys
import unicodedata

import yaml

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from lib_liens import Verrous, ajouter_journal, lire_journal  # noqa: E402
import appliquer_modifications  # noqa: E402

RACINE = os.path.dirname(ICI)
FICHIERS = [os.path.join(RACINE, "data", "questions.csv"), os.path.join(RACINE, "data", "propositions", "questions_pilote.csv")]


def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def trouve(termes, texte):
    t = " " + norm(texte) + " "
    return [x for x in termes if re.search(r"(?<![a-z0-9])" + re.escape(norm(x)), t)]


def trouve_c(c, texte):
    """Termes (début de mot) + sigles (mot entier) du sujet."""
    t = " " + norm(texte) + " "
    sig = [x for x in c.get("sigles", []) if re.search(r"(?<![a-z0-9])" + re.escape(norm(x)) + r"(?![a-z0-9])", t)]
    return trouve(c["termes"], texte) + sig


def decouper(liste):
    """Découpe « a, b (c, d), e » aux virgules hors parenthèses."""
    out, prof, cur = [], 0, ""
    for ch in liste:
        prof += (ch == "(") - (ch == ")")
        if ch == "," and prof == 0:
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    return [x for x in out + [cur.strip()] if x]


def nom_sans_sujet(nom, c):
    """Nouveau nom sans les éléments qui citent le sujet ; None si rien à faire ; « ? » si à revoir à la main."""
    if not trouve_c(c, nom):
        return None
    if " : " not in nom:
        return "?"
    tete, liste = nom.split(" : ", 1)
    if trouve_c(c, tete):
        return "?"
    garde = [x for x in decouper(liste) if not trouve_c(c, x)]
    return tete + (" : " + ", ".join(garde) if garde else "")


def lire_questions():
    qs = []
    for p in FICHIERS:
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f, delimiter=";"):
                if r.get("question_id"):
                    qs.append(dict({k: (v or "").strip() for k, v in r.items()}, _proposition="propositions" in p))
    return qs


def main(argv):
    appliquer = "--appliquer" in argv
    tax = yaml.safe_load(open(os.path.join(RACINE, "config", "taxonomie.yaml"), encoding="utf-8"))
    conf = yaml.safe_load(open(os.path.join(RACINE, "config", "concepts.yaml"), encoding="utf-8"))
    seuil_def = conf.get("regles", {}).get("seuil", 4)
    themes = {p["code"]: dict(p, domaine=d["code"]) for d in tax["domaines"] for p in d["problematiques"]}
    verrous = Verrous()
    qs = lire_questions()
    export = {"format": "icu-atlas-modifications", "version": 1, "exporte_le": datetime.datetime.now().isoformat(timespec="seconds"),
              "origine": "regrouper_questions.py", "nouvelles_thematiques": [], "questions": [], "operations": []}
    etat = {q["question_id"]: {"domaine": q["domaine"], "thematique": q["thematique"],
                               "liees": [x for x in q.get("thematiques_liees", "").split("|") if x]} for q in qs}
    avant = json.loads(json.dumps(etat))
    rapport = []

    def mentions(c):
        out = []
        for q in qs:
            dans_pico = trouve_c(c, q.get("intervention", "") + " | " + q.get("comparateur", ""))
            dans_titre = trouve_c(c, q.get("question", ""))
            if dans_pico or dans_titre:
                out.append((q, bool(dans_pico), sorted(set(dans_pico + dans_titre))))
        return out

    sources = {}   # sujet -> anciennes thématiques de rangement des questions déplacées
    # les sujets les plus fournis d'abord
    for c, touchees in sorted(((c, mentions(c)) for c in conf["concepts"]), key=lambda x: -len(x[1])):
        existe = c["code"] in themes
        seuil = c.get("seuil", seuil_def)
        # déjà couvert par une thématique existante du même type (autre que celle du sujet) ?
        couvrant = [t for t, p in themes.items() if t != c["code"] and p.get("type") == c["type"]
                    and trouve(c.get("couvert_si", []), p.get("nom", "") + " " + p.get("court", ""))]
        if couvrant:
            rapport.append("  · %-20s %2d question(s) : déjà couvert par %s" % (c["court"], len(touchees), ", ".join(couvrant)))
            continue
        if not existe and len(touchees) < seuil:
            rapport.append("  · %-20s %2d question(s) : sous le seuil (%d), pas de thématique" % (c["court"], len(touchees), seuil))
            continue
        actions = []
        for q, pico, mots in touchees:
            qid, e = q["question_id"], etat[q["question_id"]]
            if c["code"] == e["thematique"] or c["code"] in e["liees"]:
                continue
            situ = themes.get(e["thematique"], {}).get("type") == "situation"
            if pico and situ and verrous.peut_ranger(qid, c["code"]):
                e["liees"] = [x for x in e["liees"] if x != c["code"]] + [e["thematique"]]
                sources.setdefault(c["code"], set()).add(e["thematique"])
                e["thematique"], e["domaine"] = c["code"], c["domaine"]
                actions.append("ranger   %s (%s → %s ; mots : %s)" % (qid, avant[qid]["thematique"], c["code"], ", ".join(mots)))
            elif verrous.peut_relier(qid, c["code"]):
                e["liees"].append(c["code"])
                actions.append("relier   %s (rangée dans %s ; mots : %s)" % (qid, e["thematique"], ", ".join(mots)))
            else:
                actions.append("bloqué   %s : dénouée de %s par l'utilisateur" % (qid, c["code"]))
        reelles = [a for a in actions if not a.startswith("bloqué")]
        if not reelles:
            rapport.append("  · %-20s %2d question(s) : rien de nouveau" % (c["court"], len(touchees)))
            continue
        if not existe:
            export["nouvelles_thematiques"].append({"code_provisoire": c["code"], "domaine": c["domaine"], "type": c["type"], "nom": c["nom"], "court": c["court"]})
        rapport.append("  %s %-20s %2d question(s) → %s %s (%s, %s)" % ("+" if not existe else "~", c["court"], len(touchees),
                       "nouvelle thématique" if not existe else "thématique existante", c["code"], c["type"], c["domaine"]))
        rapport += ["      " + a for a in actions]

    for q in qs:
        qid = q["question_id"]
        if etat[qid] != avant[qid]:
            export["questions"].append({"id": qid, "proposition": q["_proposition"], "question": q["question"],
                                        "avant": {"domaine": avant[qid]["domaine"], "thematique": avant[qid]["thematique"], "thematiques_liees": avant[qid]["liees"]},
                                        "apres": {"domaine": etat[qid]["domaine"], "thematique": etat[qid]["thematique"], "thematiques_liees": etat[qid]["liees"]}})

    # Règle des noms : les autres thématiques ne doivent plus annoncer un sujet qui a sa propre thématique
    deja = {(l["thematique"], l.get("source", "")) for l in lire_journal() if l.get("action") == "renommer_thematique"}
    crees = {t["code_provisoire"] for t in export["nouvelles_thematiques"]}
    renoms, a_revoir = {}, []
    for c in conf["concepts"]:
        if c["code"] not in themes and c["code"] not in crees:
            continue
        cibles = {t for t, p in themes.items() if p["domaine"] == c["domaine"]} | sources.get(c["code"], set())
        for t in sorted(cibles - {c["code"]}):
            if (t, "regrouper_questions.py:" + c["code"]) in deja:
                continue
            ancien = renoms.get(t, (themes[t]["nom"], None))[0]
            nouveau = nom_sans_sujet(ancien, c)
            if nouveau == "?":
                a_revoir.append("  ? %s « %s » cite « %s » : nom à revoir à la main" % (t, ancien, c["court"]))
            elif nouveau and nouveau != ancien:
                renoms[t] = (nouveau, c["code"]) if t not in renoms else (nouveau, renoms[t][1] + "|" + c["code"])
    if renoms or a_revoir:
        rapport.append("\n== Noms des thématiques existantes")
        rapport += ["  ✎ %s : « %s » → « %s » (sujet %s)" % (t, themes[t]["nom"], n, cs) for t, (n, cs) in renoms.items()] + a_revoir

    print("== Regroupement automatique des questions (%d questions, %d sujets suivis)" % (len(qs), len(conf["concepts"])))
    print("\n".join(rapport))
    if not export["questions"]:
        print("\nAucun regroupement à faire.")
        if renoms and appliquer:
            renommer(renoms, themes)
        elif renoms:
            print("Aperçu seulement (--appliquer pour renommer).")
        return 0
    os.makedirs(os.path.join(RACINE, "data", "propositions"), exist_ok=True)
    chemin = os.path.join(RACINE, "data", "propositions", "regroupements_%s.json" % datetime.date.today().isoformat())
    json.dump(export, open(chemin, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("\nProposition : %s (%d thématique(s), %d question(s))" % (os.path.relpath(chemin, RACINE), len(export["nouvelles_thematiques"]), len(export["questions"])))
    if not appliquer:
        print("Aperçu seulement (--appliquer pour créer ; tracé dans liens_decisions.csv, annulable par git ou en dénouant dans la carte).")
        return 0
    codes = sum((["--code", "%s=%s" % (t["code_provisoire"], t["code_provisoire"])] for t in export["nouvelles_thematiques"]), [])
    r = appliquer_modifications.main([chemin, "--appliquer"] + codes, par="automatique", commentaire="regroupement automatique")
    if r == 0 and renoms:
        renommer(renoms, themes)
    return r


def renommer(renoms, themes):
    """Remplace le nom dans config/taxonomie.yaml (ligne de la thématique, mise en forme conservée) et journalise."""
    p = os.path.join(RACINE, "config", "taxonomie.yaml")
    L = open(p, encoding="utf-8").read().split("\n")
    journal = []
    for t, (nouveau, cs) in renoms.items():
        i = next(i for i, l in enumerate(L) if "{code: %s," % t in l)
        avant = 'nom: "%s"' % themes[t]["nom"].replace('"', "'")
        if avant not in L[i]:
            print("  ! %s : nom modifié entre-temps, non renommé" % t)
            continue
        L[i] = L[i].replace(avant, 'nom: "%s"' % nouveau.replace('"', "'"))
        for cc in cs.split("|"):
            journal.append({"action": "renommer_thematique", "thematique": t, "par": "automatique",
                            "source": "regrouper_questions.py:" + cc, "commentaire": "%s → %s" % (themes[t]["nom"], nouveau)})
    open(p, "w", encoding="utf-8").write("\n".join(L))
    ajouter_journal(journal)
    print("✓ config/taxonomie.yaml : %d nom(s) de thématique raccourci(s), journalisé(s)" % len({j["thematique"] for j in journal}))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
