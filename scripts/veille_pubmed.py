#!/usr/bin/env python3
"""Veille hebdomadaire PubMed (exhaustivité des sujets).

1. Récupère toutes les publications de réanimation adulte entrées dans PubMed sur la
   période (RCT, méta-analyses/revues systématiques, recommandations).
2. Les apparie aux questions via `pubmed_requete` de data/questions.csv.
3. Les publications appariées à aucune question sont des ORPHELINES : soit un sujet
   absent de la carte (trou de taxonomie), soit une requête trop étroite. Elles sont
   transmises au cartographe. C'est le contrôle d'exhaustivité des sujets.
4. Dépose dans data/publications.csv (statut_tri=a_trier, source_entree=veille) les
   publications nouvelles (pmid pas déjà connu) dont le type est déterminable avec
   confiance (RCT -> essai, méta-analyse/RS -> revue, recommandation -> reco). Les
   « autre » (physio/observationnel probables, type réel incertain depuis PubMed
   seul) ne sont PAS déposées automatiquement : signalées dans le rapport pour tri
   manuel (cartographe/papers), pour ne rien inventer sur leur statut_tri réel.
   La veille ne crée jamais de ligne dans publication_question (elle signale, elle
   ne juge pas : cf. icu-atlas/SKILL.md règle 3).
Sorties : content/veille/AAAA-MM-JJ.md et content/veille/latest.json (lus par
app.js via build.py).
Usage : python3 veille_pubmed.py [jours=7]
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from lib_notes import ROOT, VEILLE_DIR, read_table, append_rows, slug_id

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

# Type PubMed (kind()) -> type publications.csv ; seuls ceux-ci sont déposés auto.
AUTO_TYPE = {"rct": "essai", "ma": "revue", "reco": "reco"}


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


def search_ids(term, days):
    """Pagination jusqu'à la limite ESearch ; aucun résultat tronqué accepté."""
    params = {"term": term, "reldate": days, "datetype": "edat", "retmax": 2000, "retstart": 0}
    first = call("esearch.fcgi", params)["esearchresult"]
    total = int(first["count"])
    if total > 10000:
        raise RuntimeError("PubMed : plus de 10 000 résultats ; réduire la période de collecte.")
    ids = list(first["idlist"])
    while len(ids) < total:
        page = call("esearch.fcgi", dict(params, retstart=len(ids)))["esearchresult"]["idlist"]
        if not page or set(page) & set(ids):
            raise RuntimeError("PubMed : pagination incomplète ou instable ; collecte interrompue.")
        ids.extend(page)
    if len(set(ids)) != total:
        raise RuntimeError("PubMed : nombre d'identifiants incohérent.")
    return ids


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
    if days < 1:
        raise ValueError("La période doit être positive.")
    ids = search_ids(term, days)
    summ = {}
    for i in range(0, len(ids), 200):
        r = call("esummary.fcgi", {"id": ",".join(ids[i:i + 200])})["result"]
        for pid in r.get("uids", []):
            s = r[pid]
            summ[pid] = {"pmid": pid, "titre": s.get("title"), "revue": s.get("source"), "date": s.get("pubdate"),
                         "premier_auteur": s.get("sortfirstauthor") or "", "type": kind(s.get("pubtype", []), s.get("title"))}

    if set(ids) != set(summ):
        raise RuntimeError("PubMed : notices manquantes ; aucune publication ajoutée.")

    # Appariement : questions.csv (pubmed_requete non vide)
    _, questions = read_table("questions")
    qreq = [(q["question_id"], q["pubmed_requete"]) for q in questions if q.get("pubmed_requete")]

    couverture = {"questions_total": len(questions), "questions_avec_requete": len(qreq),
                  "complet": len(qreq) == len(questions) and bool(questions)}
    match = {p: [] for p in ids}
    for qid, req in qreq:
        if not ids:
            continue
        for i in range(0, len(ids), 300):
            chunk = ids[i:i + 300]
            hit = call("esearch.fcgi", {"term": "(%s) AND (%s)" % (req, " OR ".join(p + "[uid]" for p in chunk)), "retmax": 300})["esearchresult"]["idlist"]
            for h in hit:
                match.setdefault(h, []).append(qid)
    matched = {p: q for p, q in match.items() if q}
    orphans = [summ[p] for p in ids if not match.get(p) and p in summ]

    # Dépôt dans publications.csv des publications nouvelles (type déterminable)
    pubfields, pubrows = read_table("publications")
    known_pmids = {r["pmid"] for r in pubrows if r.get("pmid")}
    existing_ids = {r["pub_id"] for r in pubrows}
    new_rows, skipped_autre = [], 0
    for pid in ids:
        s = summ.get(pid)
        if not s or pid in known_pmids:
            continue
        typ = AUTO_TYPE.get(s["type"])
        if not typ:
            skipped_autre += 1
            continue
        annee = (s["date"] or "")[:4] or today.year
        hint = s["premier_auteur"].split(",")[0].split(" ")[0] if s["premier_auteur"] else s["titre"][:12]
        pub_id = slug_id(hint, annee, existing_ids)
        existing_ids.add(pub_id)
        row = {"pub_id": pub_id, "type": typ, "pmid": pid, "annee": annee, "revue": s["revue"] or "",
               "titre": s["titre"] or "", "premier_auteur": s["premier_auteur"],
               "statut_tri": "a_trier", "source_entree": "veille", "date_entree": today.isoformat(), "verifie": "non"}
        new_rows.append(row)
        known_pmids.add(pid)
    if new_rows:
        append_rows("publications", new_rows)

    # rapport (même structure qu'avant la refonte : lue par app.js via build.py)
    os.makedirs(VEILLE_DIR, exist_ok=True)
    rep = os.path.join(VEILLE_DIR, "%s.md" % today.isoformat())
    lab = {"rct": "RCT", "ma": "Méta-analyse / RS", "reco": "Recommandation", "autre": "Autre"}
    with open(rep, "w", encoding="utf-8") as f:
        f.write("---\ntype: veille\ndate: %s\nperiode_jours: %d\nn_publications: %d\nn_appariees: %d\nn_orphelines: %d\nn_deposees_publications: %d\n---\n\n"
                % (today, days, len(ids), len(matched), len(orphans), len(new_rows)))
        f.write("# Veille PubMed : %d derniers jours (au %s)\n\n" % (days, today))
        f.write("**%d publications** de réanimation adulte (RCT, méta-analyses, recommandations), dont **%d rattachées** à une question et **%d non appariées**. "
                "**%d** nouvelles lignes déposées dans `data/publications.csv` (statut `a_trier`) ; **%d** « autre » non déposées (type incertain, à trier à la main).\n\n"
                % (len(ids), len(matched), len(orphans), len(new_rows), skipped_autre))
        f.write("Couverture : %d/%d questions avec une requête. Une publication non appariée ne prouve pas un trou de taxonomie.\n\n" % (len(qreq), len(questions)))
        f.write("## Rattachées à une question (à examiner par le cartographe / papers)\n\n")
        for p, qs in sorted(matched.items(), key=lambda x: x[1]):
            s = summ.get(p, {})
            f.write("- **%s** · [%s](https://pubmed.ncbi.nlm.nih.gov/%s/) · %s · %s → %s\n" % (lab.get(s.get("type"), "?"), s.get("titre"), p, s.get("revue"), s.get("date"), ", ".join(qs)))
        f.write("\n## Non appariées (requêtes absentes ou à élargir, pertinence à examiner)\n\n")
        for s in sorted(orphans, key=lambda s: s["type"]):
            f.write("- [ ] **%s** · [%s](https://pubmed.ncbi.nlm.nih.gov/%s/) · %s · %s\n" % (lab.get(s["type"]), s["titre"], s["pmid"], s["revue"], s["date"]))
    latest = {"appariement": couverture, "date": today.isoformat(), "jours": days, "n": len(ids), "n_appariees": len(matched), "n_orphelines": len(orphans),
              "par_type": {k: sum(1 for s in summ.values() if s["type"] == k) for k in ("rct", "ma", "reco", "autre")},
              "appariees": [{**summ.get(p, {"pmid": p}), "questions": q} for p, q in matched.items()],
              "orphelines": orphans[:300], "rapport": os.path.relpath(rep, ROOT)}
    with open(os.path.join(VEILLE_DIR, "latest.json"), "w", encoding="utf-8") as f:
        json.dump(latest, f, ensure_ascii=False, indent=1)
    print("%d publications, %d appariées, %d orphelines, %d déposées dans publications.csv (%d \"autre\" non déposées) -> %s"
          % (len(ids), len(matched), len(orphans), len(new_rows), skipped_autre, rep))


if __name__ == "__main__":
    from lib_execution import database_lock
    with database_lock():
        main()
