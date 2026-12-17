#!/usr/bin/env python3
"""Construit le site : data/*.csv + config/ -> docs/ (GitHub Pages).

docs/index.html, docs/assets/app.{css,js}  copiés depuis src/
docs/data/atlas.json                       données (pour une future app / API)
docs/data/atlas.js                         mêmes données en <script> (la page s'ouvre aussi en file://)

Les questions sont lues dans data/questions.csv et reliées aux publications par
data/publication_question.csv ; elles sont converties au format attendu par src/app.js.
Sans aucune question, le site affiche le squelette de la carte (domaines et thématiques).

data/propositions/questions_pilote.csv : questions candidates extraites des recommandations,
rangement non validé, aucune maturité. Publiées à part (« propositions ») pour la carte mentale ;
elles ne comptent ni dans les indicateurs ni dans le camembert de maturité.
"""
import csv
import datetime as dt
import json
import os
import shutil

import yaml

from lib_notes import CONFIG_DIR, ROOT, SITE_DIR, SRC_DIR, VEILLE_DIR

DATA = os.path.join(ROOT, "data")
SOUS_TABLE = {"physio": "physio", "obs": "observationnel", "essai": "essais",
              "essai_en_cours": "essais", "revue": "revues", "reco": "recos"}


def lire(table):
    p = os.path.join(DATA, table + ".csv")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f, delimiter=";")]


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return float(v.replace(",", "."))
        except (AttributeError, ValueError):
            return None


def multi(v):
    return [x.strip() for x in v.split("|") if x.strip()] if v else []


def statut_calcule(q):
    """Applique la grille de maturité (methode/02_Grille_maturite.md)."""
    if q.get("statut") == "renverse":
        return "renverse"
    s, fl = q["scores"], q["drapeaux"]
    p, c, coh, act = s.get("preuve"), s.get("consensus"), s.get("coherence"), s.get("activite")
    if p is None:
        return None
    c0 = c or 0
    if coh == "discordants" or fl.get("divergence_FR_INT"):
        return "3-debat"
    if p == 3 and c0 == 3:
        return "5-etabli"
    if p >= 2 and (c0 >= 2 or p == 3):
        return "4-consensus"
    if p <= 1:
        if c0 >= 2:
            return "3-debat"
        return "2-ouvert" if act in ("active", "brûlante") else "1-signal"
    return "3-debat"  # preuve intermédiaire sans consensus


def type_frise(pub, det):
    """Couloir de l'histoire de la preuve (physio → obs → RCT → MA → reco)."""
    if pub["type"] == "essai":
        return "rct_pilote" if det.get("pilote") == "oui" else "rct"
    return {"revue": "ma"}.get(pub["type"], pub["type"])


def questions_depuis_csv():
    pubs = {p["pub_id"]: p for p in lire("publications")}
    details = {}
    for t in set(SOUS_TABLE.values()):
        for r in lire(t):
            details[r["pub_id"]] = r
    liens = {}
    for l in lire("publication_question"):
        liens.setdefault(l["question_id"], []).append(l)
    qs = []
    for r in lire("questions"):
        q = {
            "id": r["question_id"], "titre": r["question"], "domaine": r["domaine"],
            "problematique": r["thematique"], "domaines_secondaires": multi(r["domaines_secondaires"]),
            "liees": multi(r.get("thematiques_liees", "")),
            "hors_rea": r.get("hors_reanimation") == "oui",
            "themes": multi(r["themes"]),
            "pico": {k: r[k] for k in ("population", "intervention", "comparateur", "critere_principal")},
            "facettes": {k: multi(r[k]) for k in ("type_intervention", "phase", "contexte")},
            "scores": {"preuve": num(r["score_preuve"]), "coherence": r["coherence"] or None,
                       "consensus": num(r["score_consensus"]),
                       "activite": {"brulante": "brûlante"}.get(r["activite"], r["activite"] or None)},
            "drapeaux": {"divergence_FR_INT": r["divergence_fr_int"] == "oui", "reco_obsolete": r["reco_obsolete"] == "oui"},
            "statut": r["statut"] or None, "sens": r["sens"] or None, "verdict": r["verdict"],
            "historique": ([{"date": r["date_statut"], "ancien": r["statut_precedent"] or None,
                             "nouveau": r["statut"], "raison": r["raison_statut"]}] if r["date_statut"] else []),
            "derniere_revue": r["derniere_revue"] or None, "prochaine_revue": r["prochaine_revue"] or None,
            "fichier": "data/questions.csv",
            "essais_cles": [], "recommandations": [], "essais_en_cours": [],
        }
        if r["pubmed_requete"]:
            rap = r["rappel"].split("/") if "/" in r["rappel"] else None
            q["pubmed"] = {"requete": r["pubmed_requete"], "comptes": {}, "par_annee": {},
                           "rappel": {"trouves": num(rap[0]), "total": num(rap[1])} if rap else None}
        for l in liens.get(r["question_id"], []):
            p = pubs.get(l["pub_id"])
            if not p:
                continue
            d = details.get(p["pub_id"], {})
            if p["type"] == "reco":
                q["recommandations"].append({
                    "societe": d.get("societe", "").replace("|", "/"), "annee": num(p["annee"]),
                    "texte_court": l["enonce"], "force": l["force"], "origine": d.get("origine"),
                    "verifie": p["verifie"] == "oui", "pub_id": p["pub_id"]})
            elif p["type"] == "essai_en_cours":
                q["essais_en_cours"].append({
                    "nct": p["nct"], "acronyme": p["acronyme"], "n_prevu": num(d.get("n_prevu")),
                    "fin_prevue": d.get("fin_prevue"), "statut_ct": d.get("statut_registre"), "auto": False})
            else:
                q["essais_cles"].append({
                    "acronyme": p["acronyme"] or "%s %s" % (p["premier_auteur"], p["annee"]),
                    "annee": num(p["annee"]), "n": num(d.get("n") or d.get("nb_patients")),
                    "resultat": d.get("resultat") or None, "journal": p["revue"], "type": type_frise(p, d),
                    "pmid": p["pmid"], "doi": p["doi"], "verifie": p["verifie"] == "oui",
                    "note": l["commentaire"], "role": l["role"], "sens": l["sens"], "pub_id": p["pub_id"]})
        q["statut_calcule"] = statut_calcule(q)
        qs.append(q)
    return qs


def propositions(tax):
    """Questions candidates (data/propositions/) ; codes contrôlés contre la taxonomie."""
    p = os.path.join(DATA, "propositions", "questions_pilote.csv")
    if not os.path.exists(p):
        return []
    them = {t["code"]: d["code"] for d in tax["domaines"] for t in d["problematiques"]}
    with open(p, encoding="utf-8-sig", newline="") as f:
        rows = [{k: (v.strip() if isinstance(v, str) else v) for k, v in r.items()} for r in csv.DictReader(f, delimiter=";")]
    out, err, ids = [], [], set()
    for i, r in enumerate(rows, start=2):
        if None in r:
            err.append("l.%d : trop de champs (« ; » dans un texte ?)" % i)
            continue
        if r["question_id"] in ids:
            err.append("l.%d : %s en double" % (i, r["question_id"]))
        ids.add(r["question_id"])
        if them.get(r["thematique"]) != r["domaine"]:
            err.append("l.%d : %s / %s incohérent avec taxonomie.yaml" % (i, r["domaine"], r["thematique"]))
        bad = [s for s in multi(r["thematiques_liees"]) if s not in them or s == r["thematique"]]
        if bad:
            err.append("l.%d : thématiques liées %s inconnues ou égales au rangement" % (i, bad))
        out.append({
            "id": r["question_id"], "titre": r["question"], "domaine": r["domaine"],
            "problematique": r["thematique"], "liees": multi(r["thematiques_liees"]),
            "pico": {"population": r["population"], "intervention": r["intervention"], "comparateur": r["comparateur"]},
            "origine": r["origine_question"], "source": r["source"], "note": r["note"],
            "hors_rea": r.get("hors_reanimation") == "oui"})
    for e in err:
        print("  ✗ propositions", e)
    return out


def main():
    tax = yaml.safe_load(open(os.path.join(CONFIG_DIR, "taxonomie.yaml"), encoding="utf-8"))
    qs = questions_depuis_csv()
    props = propositions(tax)
    veille = None
    vp = os.path.join(VEILLE_DIR, "latest.json")
    if os.path.exists(vp):
        veille = json.load(open(vp, encoding="utf-8"))
    site = {}
    sp = os.path.join(CONFIG_DIR, "site.yaml")
    if os.path.exists(sp):
        site = yaml.safe_load(open(sp, encoding="utf-8")) or {}
    data = {"genere_le": dt.date.today().isoformat(), "site": site, "taxonomie": tax, "questions": qs,
            "propositions": props, "veille": veille, "decisions": lire("liens_decisions") if os.path.exists(os.path.join(DATA, "liens_decisions.csv")) else []}
    js = json.dumps(data, ensure_ascii=False, default=str)
    os.makedirs(os.path.join(SITE_DIR, "assets"), exist_ok=True)
    os.makedirs(os.path.join(SITE_DIR, "data"), exist_ok=True)
    shutil.copyfile(os.path.join(SRC_DIR, "index.html"), os.path.join(SITE_DIR, "index.html"))
    for f in ("app.css", "app.js"):
        shutil.copyfile(os.path.join(SRC_DIR, f), os.path.join(SITE_DIR, "assets", f))
    with open(os.path.join(SITE_DIR, "data", "atlas.json"), "w", encoding="utf-8") as f:
        f.write(js)
    with open(os.path.join(SITE_DIR, "data", "atlas.js"), "w", encoding="utf-8") as f:
        f.write("window.ATLAS_DATA = " + js.replace("</", "<\\/") + ";\n")
    open(os.path.join(SITE_DIR, ".nojekyll"), "w").close()
    n_them = sum(len(d["problematiques"]) for d in tax["domaines"])
    mism = [q["id"] for q in qs if q.get("statut_calcule") and q["statut_calcule"] != q.get("statut")]
    print("%d domaines, %d thématiques, %d questions, %d propositions -> %s" % (
        len(tax["domaines"]), n_them, len(qs), len(props), os.path.join(SITE_DIR, "index.html")))
    if mism:
        print("Écarts statut proposé / grille :", ", ".join(mism))


if __name__ == "__main__":
    main()
