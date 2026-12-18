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
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from lib_notes import read_table, write_table, write_json, PAYSAGE_DIR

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
    raise RuntimeError("Échec du comptage PubMed ; aucun rappel calculé sur une réponse manquante.")


def paysage(q):
    out = {"total": count(q)}
    for k, f in TYPES.items():
        out[k] = count("(%s) AND (%s)" % (q, f))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('questions', nargs='*')
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--max-age', type=int, default=30)
    args = parser.parse_args()
    if args.max_age < 0:
        parser.error('--max-age doit être positif ou nul')
    only = set(args.questions)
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
        pmids = sorted({pub_by_id[pid]["pmid"] for pid in liens_par_question.get(qid, []) if pub_by_id.get(pid, {}).get("pmid")})
        path = os.path.join(PAYSAGE_DIR, qid + ".json")
        cache = None
        if not args.force and os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    candidate = json.load(f)
                age = (dt.date.today() - dt.date.fromisoformat(candidate["date"])).days
                if (candidate.get("requete") == req and candidate.get("pmids_testes") == pmids
                        and candidate.get("types") == TYPES and candidate.get("annee") == year
                        and 0 <= age < args.max_age):
                    cache = candidate
            except (OSError, ValueError, KeyError, TypeError):
                pass
        if cache:
            r = cache["rappel"]
            row["rappel"] = "%d/%d" % (r["trouves"], r["total"]) if r["total"] else ""
            row["date_recherche"] = cache["date"]
            changed = True
            print("%s : cache du %s" % (qid, cache["date"]))
            continue
        comptes = paysage(req)
        par_annee = {str(y): count("(%s) AND %d[dp]" % (req, y)) for y in range(year - 14, year + 1)}
        manq = []
        for p in pmids:
            if count("(%s) AND %s[uid]" % (req, p)) == 0:
                manq.append(p)
        trouves, total = len(pmids) - len(manq), len(pmids)
        row["rappel"] = "%d/%d" % (trouves, total) if total else ""
        row["date_recherche"] = today
        changed = True
        write_json(path, {"question_id": qid, "date": today, "requete": req, "comptes": comptes,
                          "par_annee": par_annee, "pmids_testes": pmids, "types": TYPES, "annee": year,
                          "rappel": {"trouves": trouves, "total": total, "manquants": manq}})
        print("%-16s total %6s | physio %5s obs %5s rct %4s ma %4s reco %4s | rappel %d/%d %s" % (
            qid, comptes["total"], comptes["physio"], comptes["obs"], comptes["rct"], comptes["ma"], comptes["reco"],
            trouves, total, ("MANQUE " + ",".join(manq)) if manq else ""), flush=True)
    if changed:
        write_table("questions", qfields, qrows)


if __name__ == "__main__":
    from lib_execution import database_lock
    with database_lock():
        main()
