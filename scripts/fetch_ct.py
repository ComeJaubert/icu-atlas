#!/usr/bin/env python3
"""Veille ClinicalTrials.gov : pour chaque question, récupère les grands essais
interventionnels adultes actifs (≥ 300 patients) correspondant à `veille.ct_cond` /
`veille.ct_intr`. Les résultats sont marqués `auto: true` (à valider) ; les essais
validés à la main (`auto: false`) ne sont jamais écrasés.
"""
import datetime as dt
import json
import time
import urllib.parse
import urllib.request

from lib_notes import iter_notes, read_note, write_note

API = "https://clinicaltrials.gov/api/v2/studies"
MIN_N = 300
FIELDS = "NCTId,BriefTitle,OfficialTitle,InterventionName,Acronym,EnrollmentCount,PrimaryCompletionDate,OverallStatus,Phase,LeadSponsorName,LocationCountry"


def query(cond, intr):
    params = {
        "query.cond": cond,
        "query.intr": intr,
        "filter.overallStatus": "RECRUITING,ACTIVE_NOT_RECRUITING,NOT_YET_RECRUITING,ENROLLING_BY_INVITATION",
        "filter.advanced": "AREA[StudyType]INTERVENTIONAL AND AREA[EnrollmentCount]RANGE[%d,MAX] AND AREA[StdAge]ADULT" % MIN_N,
        "pageSize": "50",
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


def relevant(s, intr):
    """Filtre de pertinence : un des termes de ct_intr doit apparaître dans le titre ou les interventions."""
    if not intr:
        return True
    p = s["protocolSection"]
    hay = " ".join([p["identificationModule"].get("briefTitle", ""), p["identificationModule"].get("officialTitle", "")]
                   + [i.get("name", "") for i in p.get("armsInterventionsModule", {}).get("interventions", [])]).lower()
    terms = [t.strip().lower() for t in intr.split(" OR ") if t.strip()]
    return any(t in hay for t in terms)


def simplify(s):
    p = s["protocolSection"]
    i, st, de = p["identificationModule"], p["statusModule"], p["designModule"]
    countries = sorted({l.get("country") for l in p.get("contactsLocationsModule", {}).get("locations", []) if l.get("country")})
    return {"nct": i["nctId"], "acronyme": i.get("acronym") or "", "titre": i["briefTitle"],
            "n_prevu": de.get("enrollmentInfo", {}).get("count"),
            "fin_prevue": st.get("primaryCompletionDateStruct", {}).get("date"),
            "statut_ct": st.get("overallStatus"), "phase": ",".join(de.get("phases", []) or []),
            "promoteur": p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name"),
            "pays": countries[:6], "auto": True}


def main():
    today = dt.date.today().isoformat()
    total = 0
    for path in iter_notes():
        fm, body = read_note(path)
        v = fm.get("veille") or {}
        if not v.get("ct_cond"):
            continue
        res = query(v["ct_cond"], v.get("ct_intr", ""))
        time.sleep(0.3)
        if res is None:
            print("  ! échec réseau", fm["id"])
            continue
        manual = [e for e in fm.get("essais_en_cours", []) if not e.get("auto")]
        known = {e["nct"] for e in manual}
        auto = [simplify(s) for s in res if relevant(s, v.get("ct_intr", ""))]
        auto = [a for a in auto if a["nct"] not in known]
        auto.sort(key=lambda a: -(a["n_prevu"] or 0))
        fm["essais_en_cours"] = manual + auto[:8]
        fm.setdefault("veille", {})["derniere_maj_ct"] = today
        write_note(path, fm, body)
        total += len(auto[:8])
        print("  %-14s %2d essai(s)  %s" % (fm["id"], len(auto[:8]), ", ".join((a["acronyme"] or a["nct"]) for a in auto[:8])))
    print("Total :", total)


if __name__ == "__main__":
    main()
