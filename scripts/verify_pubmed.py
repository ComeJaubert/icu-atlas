#!/usr/bin/env python3
"""Vérifie chaque publication de data/publications.csv dont verifie != oui, et
renseigne pmid/doi quand trouvés.

Critère d'acceptation : titre identique après normalisation de forme, et l'année PubMed est égale à l'année déclarée ±1 ET le nom
de la revue correspond. Sinon, la ligne reste `verifie: non` et apparaît dans le
rapport (NON VÉRIFIÉS).
- Si `pmid` est déjà renseigné (déposé par veille_pubmed.py ou saisi à la main) :
  vérification par EFetch en lot (ou cache partagé), pas de recherche.
- Sinon, recherche par titre (phrase exacte, sans tag [ti] : un titre avec un
  trait d'union y échoue, cf. icu-atlas/SKILL.md § Pièges) + revue + année ±1.
"""
import html
import re
import unicodedata
import json
import time
import urllib.parse
import urllib.request

from lib_notes import read_table, write_table
from lib_pubmed import client, normalize_doi

EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
JABBR = {"N Engl J Med": "N Engl J Med", "JAMA": "JAMA", "Lancet": "Lancet",
         "Lancet Infect Dis": "Lancet Infect Dis", "Clin Infect Dis": "Clin Infect Dis",
         "Intensive Care Med": "Intensive Care Med"}


def norm(x):
    return (x or "").replace(".", "").strip().lower()


def journal_matches(src, revue_attendue):
    if not revue_attendue:
        return True  # pas de revue déclarée : ne pas bloquer sur ce seul critère
    return norm(src) == norm(JABBR.get(revue_attendue, revue_attendue))


def title_matches(expected, actual):
    def clean(value):
        value = re.sub(r"<[^>]*>", "", html.unescape(value or ""))
        value = unicodedata.normalize("NFKD", value).casefold()
        return "".join(c for c in value if c.isalnum())
    return bool(clean(expected)) and clean(expected) == clean(actual)


def check_summary(s, row):
    try:
        year = int((s.get("pubdate") or "0")[:4] or 0)
        annee = int(row["annee"])
    except (TypeError, ValueError):
        return None
    if not title_matches(row.get("titre"), s.get("title")) or abs(year - annee) > 1 or not journal_matches(s.get("source", ""), row.get("revue")):
        return None
    doi = next((a["value"] for a in s.get("articleids", []) if a["idtype"] == "doi"), None)
    if row.get("doi") and doi and normalize_doi(row["doi"]) != normalize_doi(doi):
        return None
    return {"doi": doi, "titre_pubmed": s.get("title"), "annee_pubmed": year}


def verify_by_title(row, pubmed=None):
    if not row.get('titre'):
        return None
    try:
        year = int(row['annee'])
    except (ValueError, TypeError):
        return None
    pubmed=pubmed or client()
    req = '"%s" AND %d:%d[dp]' % (row['titre'].replace('"', ' '), year-1, year+1)
    ids = pubmed.search(req)['ids']
    for pid, notice in pubmed.records(ids).items():
        types = ' '.join(notice.get('pubtype', []))
        excluded = ('Comment', 'Editorial', 'Letter') if row.get('type')=='revue' else ('Comment','Editorial','Letter','Review')
        if any(x in types for x in excluded) and 'Randomized' not in types and 'Meta-Analysis' not in types:
            continue
        result = check_summary(notice, row)
        if result:
            return dict(result, pmid=pid)
    return None


def main():
    fieldnames, rows = read_table("publications")
    ok, ko, changed = [], [], False
    eligible = [r for r in rows if r.get('verifie') != 'oui' and r.get('type') != 'essai_en_cours' and r.get('statut_tri') != 'exclu']
    notices = client().records([r['pmid'] for r in eligible if r.get('pmid')])
    for row in rows:
        if row.get("verifie") == "oui" or row.get("type") == "essai_en_cours" or row.get("statut_tri") == "exclu":
            continue
        r = check_summary(notices[row["pmid"]], row) if row.get("pmid") else verify_by_title(row)
        if r:
            if "pmid" in r:
                row["pmid"] = r["pmid"]
            if r.get("doi") and not row.get("doi"):
                row["doi"] = r["doi"]
            row["verifie"] = "oui"
            changed = True
            ok.append((row["pub_id"], row.get("titre", "")[:60], row["pmid"]))
        else:
            motif = "pmid déclaré mais titre/revue/année ne correspond pas" if row.get("pmid") else "introuvable avec titre/revue/année"
            ko.append((row["pub_id"], row.get("titre", "")[:60], motif))
    if changed:
        write_table("publications", fieldnames, rows)
    print("VÉRIFIÉS (%d)" % len(ok))
    for x in ok:
        print("  ✓", *x)
    print("NON VÉRIFIÉS (%d)" % len(ko))
    for x in ko:
        print("  ✗", *x)


if __name__ == "__main__":
    from lib_execution import database_lock
    with database_lock():
        main()
