#!/usr/bin/env python3
"""Applique aux données un export « Modifier les liens » de la carte (bouton Exporter du site).

    /usr/bin/python3 scripts/appliquer_modifications.py modifications_carte_AAAA-MM-JJ.json            # aperçu
    /usr/bin/python3 scripts/appliquer_modifications.py modifications_carte_AAAA-MM-JJ.json --appliquer
    options : --code NOUV-1=HEMO-CORTICO (code définitif d'une nouvelle thématique ; sinon proposé)

Sans --appliquer, rien n'est écrit : le script montre ce qui changerait.
- Nouvelles thématiques : ajoutées à config/taxonomie.yaml, à la fin de leur domaine, avec un code définitif
  (codes immuables ensuite : consigner l'ajout dans 11_Journal_decisions.md).
- Questions : colonnes domaine, thematique, thematiques_liees de data/questions.csv ou de
  data/propositions/questions_pilote.csv. Une question dont l'état « avant » ne correspond plus au CSV
  (modifiée entre-temps) est ignorée et signalée : réexporter depuis la carte à jour.
Ensuite : schema_base.py --check, puis build.py.
"""
import csv
import json
import os
import re
import sys
import unicodedata

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_liens import Verrous, ajouter_journal  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAXO = os.path.join(RACINE, "config", "taxonomie.yaml")
FICHIERS = [os.path.join(RACINE, "data", "questions.csv"),
            os.path.join(RACINE, "data", "propositions", "questions_pilote.csv")]
MULTI = "|"


def slug(s, n=8):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().upper()
    mots = [m for m in re.split(r"[^A-Z0-9]+", s) if m and m not in {"DE", "DU", "DES", "LA", "LE", "LES", "ET", "EN", "A", "AU", "AUX", "D", "L"}]
    return (mots[0] if mots else "THEME")[:n]


def lire_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, delimiter=";")
        return r.fieldnames, list(r)


def ecrire_csv(p, entetes, lignes):
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=entetes, delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(lignes)


def main(argv, par="utilisateur", commentaire=""):
    """par = utilisateur (export de la carte) ou automatique (regrouper_questions.py : garde-fou appliqué)."""
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    appliquer = "--appliquer" in argv
    forces = dict(a.split("=", 1) for a in argv[1:] if "=" in a and not a.startswith("-"))
    for i, a in enumerate(argv):
        if a == "--code" and i + 1 < len(argv):
            k, v = argv[i + 1].split("=", 1)
            forces[k] = v
    exp = json.load(open(argv[0], encoding="utf-8"))
    if exp.get("format") != "icu-atlas-modifications":
        print("✗ Ce fichier n'est pas un export de la carte ICU Atlas.")
        return 1

    taxo_txt = open(TAXO, encoding="utf-8").read()
    tax = yaml.safe_load(taxo_txt)
    doms = {d["code"]: d for d in tax["domaines"]}
    types = [t["code"] for t in tax.get("types", [])] or ["situation", "traitement"]
    codes = {t["code"] for d in tax["domaines"] for t in d["problematiques"]}
    erreurs, alertes = [], []
    verrous = Verrous()
    source = os.path.basename(argv[0])
    journal = []

    # 1. Nouvelles thématiques -> codes définitifs
    corresp = {}
    for t in exp.get("nouvelles_thematiques", []):
        if t["domaine"] not in doms:
            erreurs.append("domaine inconnu %s pour « %s »" % (t["domaine"], t["court"]))
            continue
        if t["type"] not in types:
            erreurs.append("type inconnu %s pour « %s »" % (t["type"], t["court"]))
        deja = next((x["code"] for x in doms[t["domaine"]]["problematiques"] if x.get("court", "").lower() == t["court"].lower()), None)
        if deja:   # export déjà appliqué, ou thématique créée entre-temps : on la réutilise
            corresp[t["code_provisoire"]] = deja
            alertes.append("« %s » existe déjà dans %s (%s) : réutilisée, pas recréée" % (t["court"], t["domaine"], deja))
            continue
        code = forces.get(t["code_provisoire"]) or "%s-%s" % (t["domaine"], slug(t["court"]))
        base, k = code, 2
        while code in codes or code in corresp.values():
            if t["code_provisoire"] in forces:
                erreurs.append("code %s déjà pris" % code)
                break
            code, k = "%s%d" % (base, k), k + 1
        corresp[t["code_provisoire"]] = code
    tr = lambda c: corresp.get(c, c)
    connus = codes | set(corresp.values())

    print("== Nouvelles thématiques (%d)" % len(corresp))
    lignes_yaml = {}
    for t in exp.get("nouvelles_thematiques", []):
        if t["code_provisoire"] not in corresp or corresp[t["code_provisoire"]] in codes:
            continue
        nom, court = t["nom"].replace('"', "'"), t["court"].replace('"', "'")
        ligne = '      - {code: %s, type: %s, nom: "%s", court: "%s"}' % (corresp[t["code_provisoire"]], t["type"], nom, court)
        lignes_yaml.setdefault(t["domaine"], []).append(ligne)
        journal.append({"action": "creer_thematique", "thematique": corresp[t["code_provisoire"]], "par": par, "source": source, "commentaire": commentaire or t["court"]})
        print("  + %s  (provisoire %s) dans %s\n    %s" % (corresp[t["code_provisoire"]], t["code_provisoire"], doms[t["domaine"]]["nom"], ligne.strip()))

    # 2. Questions
    print("\n== Questions (%d)" % len(exp.get("questions", [])))
    tables = {p: lire_csv(p) for p in FICHIERS if os.path.exists(p)}
    index = {}
    for p, (_, lignes) in tables.items():
        for r in lignes:
            index[(r.get("question_id") or "").strip()] = (p, r)
    modifies = set()
    for q in exp.get("questions", []):
        if q["id"] not in index:
            alertes.append("%s : introuvable dans les CSV (ignorée)" % q["id"])
            continue
        p, r = index[q["id"]]
        av, ap = q["avant"], q["apres"]
        actuel = (r["domaine"].strip(), r["thematique"].strip(), sorted(x for x in r["thematiques_liees"].split(MULTI) if x.strip()))
        if actuel[1:] == (tr(ap["thematique"]), sorted(tr(x) for x in ap["thematiques_liees"])):
            alertes.append("%s : déjà appliquée" % q["id"])
            continue
        if actuel != (av["domaine"], av["thematique"], sorted(av["thematiques_liees"])):
            alertes.append("%s : le CSV a changé depuis l'export (ignorée, réexporter)" % q["id"])
            continue
        th = tr(ap["thematique"])
        liees = [tr(x) for x in ap["thematiques_liees"] if tr(x) != th]
        if par == "automatique":   # garde-fou : jamais contre une décision de l'utilisateur
            qid = q["id"]
            if th != av["thematique"] and not verrous.peut_ranger(qid, th):
                alertes.append("%s : rangement choisi par l'utilisateur, simple lien vers %s" % (qid, th))
                liees, th = [x for x in liees if x != av["thematique"]] + [th], av["thematique"]
            refus = [x for x in liees if x not in av["thematiques_liees"] and not verrous.peut_relier(qid, x)]
            garde = [x for x in av["thematiques_liees"] if x not in liees and x != th and not verrous.peut_denouer(qid, x)]
            for x in refus:
                alertes.append("%s : l'utilisateur l'a dénouée de %s, lien non recréé" % (qid, x))
            liees = [x for x in liees if x not in refus] + garde
            if (th, sorted(liees)) == (av["thematique"], sorted(av["thematiques_liees"])):
                continue
        inconnus = [c for c in [th] + liees if c not in connus]
        if inconnus:
            erreurs.append("%s : thématiques inconnues %s" % (q["id"], inconnus))
            continue
        dom = next((d for d, x in doms.items() if any(t["code"] == th for t in x["problematiques"])), None) \
            or next((t["domaine"] for t in exp.get("nouvelles_thematiques", []) if corresp.get(t["code_provisoire"]) == th), ap["domaine"])
        print("  ~ %s (%s) « %s »" % (q["id"], os.path.relpath(p, RACINE), q["question"][:70]))
        if th != av["thematique"]:
            print("      rangement : %s → %s (domaine %s)" % (av["thematique"], th, dom))
        ajout = [x for x in liees if x not in av["thematiques_liees"]]
        retrait = [x for x in av["thematiques_liees"] if x not in liees]
        if ajout:
            print("      relie     : %s" % ", ".join(ajout))
        if retrait:
            print("      dénoue    : %s" % ", ".join(retrait))
        base = {"question_id": q["id"], "par": par, "source": source, "commentaire": commentaire}
        if th != av["thematique"]:
            journal.append(dict(base, action="ranger", thematique=th, ancienne_thematique=av["thematique"]))
        journal += [dict(base, action="relier", thematique=x) for x in ajout if x != av["thematique"]]
        journal += [dict(base, action="denouer", thematique=x) for x in retrait if x != th]
        r["domaine"], r["thematique"], r["thematiques_liees"] = dom, th, MULTI.join(liees)
        modifies.add(p)

    for a in alertes:
        print("  ! " + a)
    for e in erreurs:
        print("  ✗ " + e)
    if erreurs:
        print("\nErreurs : rien n'est écrit.")
        return 1
    if not appliquer:
        print("\nAperçu seulement. Relancer avec --appliquer pour écrire.")
        return 0

    # 3. Écriture : taxonomie (insertion en fin de domaine, mise en forme conservée), puis CSV
    if lignes_yaml:
        L = taxo_txt.split("\n")
        for dom, ajouts in lignes_yaml.items():
            debut = next(i for i, l in enumerate(L) if l.strip() == "- code: %s" % dom)
            fin = debut + 1
            while fin < len(L) and not L[fin].startswith("  - code:"):
                fin += 1
            dernier = max(i for i in range(debut, fin) if L[i].startswith("      - {code:"))
            L[dernier + 1:dernier + 1] = ajouts
        open(TAXO, "w", encoding="utf-8").write("\n".join(L))
        print("✓ config/taxonomie.yaml : %d thématique(s) ajoutée(s)%s" % (len(corresp), " (tracé dans liens_decisions.csv)" if par == "automatique" else " ; consigner dans 11_Journal_decisions.md"))
    for p in modifies:
        ecrire_csv(p, tables[p][0], tables[p][1])
        print("✓ %s" % os.path.relpath(p, RACINE))
    ajouter_journal(journal)
    if journal:
        print("✓ data/liens_decisions.csv : %d décision(s) ajoutée(s) (par %s)" % (len(journal), par))
    print("Ensuite : /usr/bin/python3 scripts/schema_base.py --check && /usr/bin/python3 scripts/build.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
