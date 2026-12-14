#!/usr/bin/env python3
"""Vérifie chaque essai clé sur PubMed (E-utilities) et renseigne PMID / DOI.

Critère d'acceptation : l'année PubMed est égale à l'année déclarée ±1 ET le nom de la
revue correspond. Sinon, l'essai reste `verifie: false` et apparaît dans le rapport.
"""
import json
import time
import urllib.parse
import urllib.request

from lib_notes import iter_notes, read_note, write_note

EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
JABBR = {"N Engl J Med": "N Engl J Med", "JAMA": "JAMA", "Lancet": "Lancet",
         "Lancet Infect Dis": "Lancet Infect Dis", "Clin Infect Dis": "Clin Infect Dis",
         "Intensive Care Med": "Intensive Care Med"}


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception:
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError("échec " + url)


def search(trial):
    if trial.get("type") in ("rct", "rct_pilote", None):
        term = "%s AND (randomized controlled trial[pt] OR clinical trial[pt] OR randomized[ti] OR randomised[ti] OR trial[ti])" % trial["pubmed_query"]
    else:
        term = trial["pubmed_query"]
    best = None
    for yr_pad in (1, 2):
        y0, y1 = trial["annee"] - yr_pad, trial["annee"] + yr_pad
        for t in (term, trial["pubmed_query"]):
            q = "%s AND %d:%d[dp]" % (t, y0, y1)
            ids = get(EU + "esearch.fcgi?db=pubmed&retmode=json&retmax=8&term=" + urllib.parse.quote(q))["esearchresult"]["idlist"]
            time.sleep(0.4)
            if not ids:
                continue
            summ = get(EU + "esummary.fcgi?db=pubmed&retmode=json&id=" + ",".join(ids))["result"]
            time.sleep(0.4)
            for pid in ids:
                s = summ[pid]
                src = s.get("source", "")
                ptypes = " ".join(s.get("pubtype", []))
                excl = ("Comment", "Editorial", "Letter") if trial.get("type") == "ma" else ("Comment", "Editorial", "Letter", "Review")
                if any(k in ptypes for k in excl) and "Randomized" not in ptypes and "Meta-Analysis" not in ptypes:
                    continue
                norm = lambda x: x.replace(".", "").strip().lower()
                if norm(src) != norm(JABBR.get(trial["journal"], trial["journal"])):
                    continue
                year = int((s.get("pubdate") or "0")[:4] or 0)
                if abs(year - trial["annee"]) > 1:
                    continue
                doi = next((a["value"] for a in s.get("articleids", []) if a["idtype"] == "doi"), None)
                return {"pmid": pid, "doi": doi, "titre_pubmed": s.get("title"), "annee_pubmed": year}
        if best:
            break
    return best


def main():
    ok, ko = [], []
    for path in iter_notes():
        fm, body = read_note(path)
        changed = False
        for t in fm.get("essais_cles", []):
            if t.get("verifie"):
                ok.append((fm["id"], t["acronyme"], t["pmid"]))
                continue
            if not t.get("pubmed_query"):
                ko.append((fm["id"], t["acronyme"], "pas de requête"))
                continue
            r = search(t)
            if r:
                t.update(r)
                t["verifie"] = True
                changed = True
                ok.append((fm["id"], t["acronyme"], r["pmid"]))
            else:
                ko.append((fm["id"], t["acronyme"], "introuvable avec revue/année"))
        if changed:
            write_note(path, fm, body)
    print("VÉRIFIÉS (%d)" % len(ok))
    for x in ok:
        print("  ✓", *x)
    print("NON VÉRIFIÉS (%d)" % len(ko))
    for x in ko:
        print("  ✗", *x)


if __name__ == "__main__":
    main()
