#!/usr/bin/env python3
"""Paysage de la littérature et contrôle d'exhaustivité, par question.

Pour chaque question de data/questions.csv ayant `pubmed_requete` :
  * comptes PubMed par type d'étude (physio/observationnel/RCT/revue-MA/reco) ;
  * publications par année (15 dernières années), qui mesure la dynamique du sujet ;
  * RAPPEL de la requête : part des publications liées à la question dans
    publication_question.csv (pmid connu dans publications.csv) que la requête
    retrouve. Un rappel < 100 % signifie que la stratégie de recherche rate des
    études connues et doit être corrigée. C'est notre test d'exhaustivité.
Écrit `rappel` (texte x/y) et `date_recherche` dans data/questions.csv (seuls
champs prévus par le schéma pour ça) ; le détail comptes/par_annee, qui n'a pas
de colonne dédiée, va dans content/paysage/<question_id>.json pour relecture
manuelle (pas encore consommé par le dashboard).
Usage : python3 paysage_pubmed.py [question_id ...]
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from lib_notes import read_table, write_table, PAYSAGE_DIR

EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
KEY = os.environ.get("NCBI_API_KEY")
PAUSE = 0.12 if KEY else 0.36

RCT = 'randomized controlled trial[pt]'
MA = '(meta-analysis[pt] OR systematic review[pt])'
TYPES = {
    "physio": '((animals[mh] NOT humans[mh]) OR "models, animal"[mh] OR physiolog*[ti] OR physiopathology[sh] OR mechanis*[ti]) NOT %s NOT %s' % (RCT, MA),
    "obs": '(observational study[pt] OR cohort studies[mh] OR registries[mh] OR case-control studies[mh] OR cohort[ti] OR retrospective[ti] OR observational[ti]) NOT %s NOT %s' % (RCT, MA),
    "rct": RCT,
    "ma": MA,
    "reco": '(guideline[pt] OR practice guideline[pt] OR consensus development conference[pt] OR guideline*[ti] OR recommendation*[ti] OR consensus[ti])',
}


def count(term):
    url = EU + "?" + urllib.parse.urlencode({"db": "pubmed", "retmode": "json", "rettype": "count", "term": term, **({"api_key": KEY} if KEY else {})})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                n = int(json.loads(r.read().decode())["esearchresult"]["count"])
            time.sleep(PAUSE)
            return n
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None


def paysage(q):
    out = {"total": count(q)}
    for k, f in TYPES.items():
        out[k] = count("(%s) AND (%s)" % (q, f))
    return out


def main():
    only = set(sys.argv[1:])
    year = dt.date.today().year
    today = dt.date.today().isoformat()
    qfields, qrows = read_table("questions")
    _, pq_rows = read_table("publication_question")
    pubfields, pub_rows = read_table("publications")
    pub_by_id = {p["pub_id"]: p for p in pub_rows}
    liens_par_question = {}
    for l in pq_rows:
        liens_par_question.setdefault(l["question_id"], []).append(l["pub_id"])

    os.makedirs(PAYSAGE_DIR, exist_ok=True)
    changed = False
    for row in qrows:
        req = row.get("pubmed_requete")
        qid = row["question_id"]
        if not req or (only and qid not in only):
            continue
        comptes = paysage(req)
        par_annee = {str(y): count("(%s) AND %d[dp]" % (req, y)) for y in range(year - 14, year + 1)}
        pmids = [pub_by_id[pid]["pmid"] for pid in liens_par_question.get(qid, []) if pub_by_id.get(pid, {}).get("pmid")]
        manq = []
        for p in pmids:
            if count("(%s) AND %s[uid]" % (req, p)) == 0:
                manq.append(p)
        trouves, total = len(pmids) - len(manq), len(pmids)
        row["rappel"] = "%d/%d" % (trouves, total) if total else ""
        row["date_recherche"] = today
        changed = True
        with open(os.path.join(PAYSAGE_DIR, qid + ".json"), "w", encoding="utf-8") as f:
            json.dump({"question_id": qid, "date": today, "requete": req, "comptes": comptes,
                       "par_annee": par_annee, "rappel": {"trouves": trouves, "total": total, "manquants": manq}},
                      f, ensure_ascii=False, indent=1)
        print("%-16s total %6s | physio %5s obs %5s rct %4s ma %4s reco %4s | rappel %d/%d %s" % (
            qid, comptes["total"], comptes["physio"], comptes["obs"], comptes["rct"], comptes["ma"], comptes["reco"],
            trouves, total, ("MANQUE " + ",".join(manq)) if manq else ""), flush=True)
    if changed:
        write_table("questions", qfields, qrows)


if __name__ == "__main__":
    main()
