#!/usr/bin/env python3
"""Paysage de la littérature et contrôle d'exhaustivité, par question.

Pour chaque fiche ayant `pubmed.requete` :
  * comptes PubMed par type d'étude (physiologie/expérimental, observationnel, RCT,
    revue systématique/méta-analyse, recommandation/consensus) ;
  * publications par année (15 dernières années), qui mesure la dynamique du sujet ;
  * RAPPEL de la requête : part des études clés (PMID vérifiés) que la requête retrouve.
    Un rappel < 100 % signifie que la stratégie de recherche rate des études connues
    et doit être corrigée. C'est notre test d'exhaustivité.
Usage : python3 paysage_pubmed.py [ID ...]
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from lib_notes import iter_notes, read_note, write_note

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
    for path in iter_notes():
        fm, body = read_note(path)
        req = (fm.get("pubmed") or {}).get("requete")
        if not req or (only and fm["id"] not in only):
            continue
        pm = fm["pubmed"]
        pm["comptes"] = paysage(req)
        pm["par_annee"] = {str(y): count("(%s) AND %d[dp]" % (req, y)) for y in range(year - 14, year + 1)}
        pmids = [t["pmid"] for t in fm.get("essais_cles", []) if t.get("pmid")]
        manq = []
        for p in pmids:
            if count("(%s) AND %s[uid]" % (req, p)) == 0:
                manq.append(p)
        pm["rappel"] = {"trouves": len(pmids) - len(manq), "total": len(pmids), "manquants": manq}
        pm["date"] = dt.date.today().isoformat()
        write_note(path, fm, body)
        c = pm["comptes"]
        print("%-16s total %6s | physio %5s obs %5s rct %4s ma %4s reco %4s | rappel %d/%d %s" % (
            fm["id"], c["total"], c["physio"], c["obs"], c["rct"], c["ma"], c["reco"],
            pm["rappel"]["trouves"], pm["rappel"]["total"], ("MANQUE " + ",".join(manq)) if manq else ""), flush=True)


if __name__ == "__main__":
    main()
