#!/usr/bin/env python3
"""Veille ClinicalTrials.gov : grands essais interventionnels adultes en cours
(≥ 300 patients) en réanimation, déposés dans data/publications.csv.

LIMITE CONNUE (refonte) : l'ancien schéma ciblait chaque question via des champs
`veille.ct_cond` / `veille.ct_intr` propres à la fiche. Ces colonnes n'existent
pas dans data/questions.csv (voir data/colonnes.md) : le ciblage par question a
disparu avec les fiches Markdown. En attendant que la méthode de collecte soit
redéfinie, ce script fait une recherche GLOBALE (conditions de réanimation adulte
larges) et dépose les essais nouveaux (NCT inconnu) comme publications a_trier,
type essai_en_cours, source_entree=registre. Aucune ligne essais.csv ni lien
publication_question n'est créée : le tri (pertinence, PICO, lien à une question)
reste fait à la main par papers/cartographe, qui remplissent alors essais.csv.
"""
import datetime as dt
import time
import urllib.parse
import urllib.request
import json

from lib_notes import read_table, append_rows, slug_id

API = "https://clinicaltrials.gov/api/v2/studies"
MIN_N = 300
FIELDS = "NCTId,BriefTitle,OfficialTitle,InterventionName,Acronym,EnrollmentCount,PrimaryCompletionDate,OverallStatus,Phase,LeadSponsorName,LocationCountry"
# Conditions larges de réanimation adulte (remplace l'ancien ct_cond par question ;
# à affiner/redéfinir avec l'utilisateur — cf. docstring).
COND = ("sepsis OR septic shock OR acute respiratory distress syndrome OR ARDS OR "
        "cardiac arrest OR acute kidney injury OR critical illness OR mechanical ventilation OR "
        "cardiogenic shock OR status epilepticus")


def query(cond):
    params = {
        "query.cond": cond,
        "filter.overallStatus": "RECRUITING,ACTIVE_NOT_RECRUITING,NOT_YET_RECRUITING,ENROLLING_BY_INVITATION",
        "filter.advanced": "AREA[StudyType]INTERVENTIONAL AND AREA[EnrollmentCount]RANGE[%d,MAX] AND AREA[StdAge]ADULT" % MIN_N,
        "pageSize": "100",
        "fields": FIELDS,
    }
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=40) as r:
                return json.loads(r.read().decode()).get("studies", [])
        except Exception:
            time.sleep(2 * (attempt + 1))
    return None


def simplify(s):
    p = s["protocolSection"]
    i, st = p["identificationModule"], p["statusModule"]
    return {"nct": i["nctId"], "acronyme": i.get("acronym") or "", "titre": i["briefTitle"],
            "statut_ct": st.get("overallStatus")}


def main():
    today = dt.date.today().isoformat()
    res = query(COND)
    if res is None:
        print("! échec réseau ClinicalTrials.gov")
        return
    pubfields, pubrows = read_table("publications")
    known_nct = {r["nct"] for r in pubrows if r.get("nct")}
    existing_ids = {r["pub_id"] for r in pubrows}
    new_rows = []
    for s in res:
        d = simplify(s)
        if d["nct"] in known_nct:
            continue
        hint = d["acronyme"] or d["nct"]
        pub_id = slug_id(hint, dt.date.today().year, existing_ids)
        existing_ids.add(pub_id)
        row = {"pub_id": pub_id, "type": "essai_en_cours", "nct": d["nct"], "acronyme": d["acronyme"],
               "annee": str(dt.date.today().year), "titre": d["titre"],
               "statut_tri": "a_trier", "source_entree": "registre", "date_entree": today, "verifie": "non"}
        new_rows.append(row)
        known_nct.add(d["nct"])
    if new_rows:
        append_rows("publications", new_rows)
    print("%d essai(s) en cours trouvés, %d nouveau(x) déposé(s) dans publications.csv (a_trier)." % (len(res), len(new_rows)))
    for r in new_rows:
        print("  +", r["pub_id"], r["nct"], r["titre"][:70])


if __name__ == "__main__":
    main()
