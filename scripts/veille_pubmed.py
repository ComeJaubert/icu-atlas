#!/usr/bin/env python3
"""Veille hebdomadaire PubMed (exhaustivité des sujets).

1. Récupère toutes les publications de réanimation adulte entrées dans PubMed sur la
   période (RCT, méta-analyses/revues systématiques, recommandations).
2. Les apparie aux questions via la requête PubMed de chaque fiche.
3. Les publications appariées à aucune question sont des ORPHELINES : soit un sujet
   absent de la carte (trou de taxonomie), soit une requête trop étroite. Elles sont
   transmises au cartographe. C'est le contrôle d'exhaustivité des sujets.
Sorties : content/veille/AAAA-MM-JJ.md et content/veille/latest.json (lu par build.py).
Usage : python3 veille_pubmed.py [jours=7]
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from lib_notes import ROOT, VEILLE_DIR, iter_notes, read_note

EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
KEY = os.environ.get("NCBI_API_KEY")
PAUSE = 0.12 if KEY else 0.36
ICU = ('("critical care"[mh] OR "critical illness"[mh] OR "intensive care units"[mh] OR "intensive care"[tiab] '
       'OR "critically ill"[tiab] OR "septic shock"[tiab] OR "respiratory distress syndrome"[tiab] OR "cardiac arrest"[tiab] '
       'OR "mechanical ventilation"[tiab] OR "mechanically ventilated"[tiab])')
DESIGN = ('(randomized controlled trial[pt] OR meta-analysis[pt] OR systematic review[pt] OR guideline[pt] '
          'OR practice guideline[pt] OR consensus development conference[pt] '
          # les publications récentes ne sont pas encore indexées (pas de [pt]) : on rattrape par le titre/résumé
          'OR randomized[ti] OR randomised[ti] OR "randomized controlled"[tiab] OR "meta-analysis"[ti] OR "systematic review"[ti] '
          'OR guideline*[ti] OR recommendation*[ti] OR consensus[ti])')
EXCL = 'NOT (infant[mh] NOT adult[mh]) NOT (child[mh] NOT adult[mh]) NOT animals[mh:noexp]'


def call(fn, params):
    params = {**params, "db": "pubmed", "retmode": "json", **({"api_key": KEY} if KEY else {})}
    data = urllib.parse.urlencode(params).encode()
    for attempt in range(4):
        try:
            with urllib.request.urlopen(EU + fn, data=data, timeout=60) as r:
                out = json.loads(r.read().decode())
            time.sleep(PAUSE)
            return out
        except Exception:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(fn)


def kind(pt, title=""):
    pt = " ".join(pt)
    t = (title or "").lower()
    if "Guideline" in pt or "Consensus" in pt or "guideline" in t or "recommendation" in t or "consensus" in t:
        return "reco"
    if "Meta-Analysis" in pt or "Systematic Review" in pt or "meta-analys" in t or "systematic review" in t:
        return "ma"
    if "Randomized Controlled Trial" in pt or "randomized" in t or "randomised" in t:
        return "rct"
    return "autre"


def main():
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    today = dt.date.today()
    term = "%s AND %s %s" % (ICU, DESIGN, EXCL)
    ids = call("esearch.fcgi", {"term": term, "reldate": days, "datetype": "edat", "retmax": 2000})["esearchresult"]["idlist"]
    summ = {}
    for i in range(0, len(ids), 200):
        r = call("esummary.fcgi", {"id": ",".join(ids[i:i + 200])})["result"]
        for pid in r.get("uids", []):
            s = r[pid]
            summ[pid] = {"pmid": pid, "titre": s.get("title"), "revue": s.get("source"), "date": s.get("pubdate"),
                         "type": kind(s.get("pubtype", []), s.get("title"))}
    match = {p: [] for p in ids}
    questions = []
    for path in iter_notes():
        fm, _ = read_note(path)
        req = (fm.get("pubmed") or {}).get("requete")
        if not req or not ids:
            continue
        questions.append(fm["id"])
        for i in range(0, len(ids), 300):
            chunk = ids[i:i + 300]
            hit = call("esearch.fcgi", {"term": "(%s) AND (%s)" % (req, " OR ".join(p + "[uid]" for p in chunk)), "retmax": 300})["esearchresult"]["idlist"]
            for h in hit:
                match.setdefault(h, []).append(fm["id"])
    matched = {p: q for p, q in match.items() if q}
    orphans = [summ[p] for p in ids if not match.get(p) and p in summ]
    big = [summ[p] for p in ids if p in summ and summ[p]["type"] in ("rct", "ma", "reco")]
    # rapport
    os.makedirs(VEILLE_DIR, exist_ok=True)
    rep = os.path.join(VEILLE_DIR, "%s.md" % today.isoformat())
    lab = {"rct": "RCT", "ma": "Méta-analyse / RS", "reco": "Recommandation", "autre": "Autre"}
    with open(rep, "w", encoding="utf-8") as f:
        f.write("---\ntype: veille\ndate: %s\nperiode_jours: %d\nn_publications: %d\nn_appariees: %d\nn_orphelines: %d\n---\n\n"
                % (today, days, len(ids), len(matched), len(orphans)))
        f.write("# Veille PubMed : %d derniers jours (au %s)\n\n" % (days, today))
        f.write("**%d publications** de réanimation adulte (RCT, méta-analyses, recommandations), dont **%d rattachées** à une question et **%d orphelines**.\n\n"
                % (len(ids), len(matched), len(orphans)))
        f.write("## Rattachées à une question (à examiner par l'arbitre)\n\n")
        for p, qs in sorted(matched.items(), key=lambda x: x[1]):
            s = summ.get(p, {})
            f.write("- **%s** · [%s](https://pubmed.ncbi.nlm.nih.gov/%s/) · %s · %s → %s\n" % (lab.get(s.get("type"), "?"), s.get("titre"), p, s.get("revue"), s.get("date"), ", ".join("[[%s]]" % q for q in qs)))
        f.write("\n## Orphelines (à trier par le cartographe : nouvelle question ? requête à élargir ?)\n\n")
        for s in sorted(orphans, key=lambda s: s["type"]):
            f.write("- [ ] **%s** · [%s](https://pubmed.ncbi.nlm.nih.gov/%s/) · %s · %s\n" % (lab.get(s["type"]), s["titre"], s["pmid"], s["revue"], s["date"]))
    latest = {"date": today.isoformat(), "jours": days, "n": len(ids), "n_appariees": len(matched), "n_orphelines": len(orphans),
              "par_type": {k: sum(1 for s in summ.values() if s["type"] == k) for k in ("rct", "ma", "reco", "autre")},
              "appariees": [{**summ.get(p, {"pmid": p}), "questions": q} for p, q in matched.items()],
              "orphelines": orphans[:300], "rapport": os.path.relpath(rep, ROOT)}
    with open(os.path.join(VEILLE_DIR, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(latest, f, ensure_ascii=False, indent=1)
    print("%d publications, %d appariées, %d orphelines -> %s" % (len(ids), len(matched), len(orphans), rep))


if __name__ == "__main__":
    main()
