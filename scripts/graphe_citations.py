#!/usr/bin/env python3
"""Prototype : graphe de publications façon Connected Papers, via OpenAlex.

EXPLORATOIRE — ne fait PAS partie du pipeline icu-atlas (n'écrit jamais dans
data/*.csv). Sert à chiffrer deux métriques de similarité entre publications,
sur l'esprit de Connected Papers (cf. note Obsidian DEV/07_Graphe_connected_papers) :

- couplage bibliographique (Kessler 1963) : nombre de références (OpenAlex
  `referenced_works`) que deux publications ont en commun. Coût : gratuit,
  déjà inclus dans la fiche OpenAlex de chaque publication (1 appel/pub).
- co-citation (Small 1973) : nombre de publications qui citent les DEUX
  publications à la fois. Coût : il faut récupérer la liste complète des
  publications qui citent chacune (`works?filter=cites:<id>`), paginée ;
  nombre d'appels = ceil(cited_by_count / per_page).

Usage : /usr/bin/python3 graphe_citations.py [pmid1 pmid2 pmid3 ...]
  (par défaut : 3 PMID déjà cités dans le projet — ATS 2024, RFE SRLF 2019,
  ESICM 2023 — PAS besoin qu'ils soient déjà dans publications.csv)

Sortie : content/graphe_citations/prototype_<AAAA-MM-JJ>.json (jamais dans
data/). Compte et affiche le nombre réel d'appels API OpenAlex effectués.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request

from lib_notes import ROOT

API = "https://api.openalex.org/works"
PAUSE = 0.15  # courtoisie (pas de clé API dans ce prototype)
PER_PAGE = 200  # fonctionnait au moment du test ; la doc OpenAlex (fin 2026) indique un maximum de 100
OUT_DIR = os.path.join(ROOT, "content", "graphe_citations")

DEFAULT_PMIDS = [
    ("38032683", "ATS-2024 (guideline SDRA adulte)"),
    ("31197492", "RFE-SRLF-2019 (guideline SDRA adulte, France)"),
    ("37326646", "ESICM-2023 (guideline SDRA : définition, phénotypage, ventilation)"),
]


def _get(url, calls_counter):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "icu-atlas-prototype/0.1 (exploratoire)"})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.loads(r.read().decode())
            calls_counter["n"] += 1
            time.sleep(PAUSE)
            return data
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            raise
        except Exception:
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("echec API OpenAlex: " + url)


def fetch_work(pmid, calls_counter):
    """1 appel : fiche OpenAlex d'une publication (PMID -> id, referenced_works, cited_by_count)."""
    d = _get(f"{API}/pmid:{pmid}", calls_counter)
    return {
        "pmid": pmid,
        "openalex_id": d.get("id"),
        "titre": d.get("title"),
        "annee": d.get("publication_year"),
        "cited_by_count": d.get("cited_by_count"),
        "referenced_works": d.get("referenced_works", []),
    }


def fetch_citing_ids(openalex_id, calls_counter):
    """N appels paginés : tous les id OpenAlex des publications qui citent openalex_id."""
    ids = []
    page = 1
    while True:
        url = f"{API}?filter=cites:{openalex_id}&select=id&per-page={PER_PAGE}&page={page}"
        d = _get(url, calls_counter)
        results = d.get("results", [])
        ids.extend(r["id"] for r in results)
        if len(results) < PER_PAGE:
            break
        page += 1
    return ids


def couplage_biblio(work_a, work_b):
    ra, rb = set(work_a["referenced_works"]), set(work_b["referenced_works"])
    return len(ra & rb), len(ra), len(rb)


def cocitation(citing_a, citing_b):
    ca, cb = set(citing_a), set(citing_b)
    return len(ca & cb), len(ca), len(cb)


def main():
    pmids = sys.argv[1:] or [p for p, _ in DEFAULT_PMIDS]
    labels = dict(DEFAULT_PMIDS)
    calls = {"n": 0}

    t0 = time.time()
    works = {}
    for pmid in pmids:
        works[pmid] = fetch_work(pmid, calls)
        print(f"[fiche] {pmid} -> {works[pmid]['openalex_id']}  "
              f"refs={len(works[pmid]['referenced_works'])}  cited_by={works[pmid]['cited_by_count']}")

    citing = {}
    for pmid in pmids:
        citing[pmid] = fetch_citing_ids(works[pmid]["openalex_id"], calls)
        print(f"[citants] {pmid} -> {len(citing[pmid])} publications citantes récupérées")

    paires = []
    for i in range(len(pmids)):
        for j in range(i + 1, len(pmids)):
            a, b = pmids[i], pmids[j]
            nb_couplage, nref_a, nref_b = couplage_biblio(works[a], works[b])
            nb_cocit, ncit_a, ncit_b = cocitation(citing[a], citing[b])
            paires.append({
                "pmid_a": a, "pmid_b": b,
                "label_a": labels.get(a, a), "label_b": labels.get(b, b),
                "couplage_bibliographique": nb_couplage,
                "nb_refs_a": nref_a, "nb_refs_b": nref_b,
                "cocitation": nb_cocit,
                "nb_citants_a": ncit_a, "nb_citants_b": ncit_b,
            })
            print(f"[paire] {a} <-> {b} : couplage={nb_couplage} (sur {nref_a}/{nref_b} refs), "
                  f"co-citation={nb_cocit} (sur {ncit_a}/{ncit_b} citants)")

    duree = time.time() - t0
    out = {
        "genere_le": dt.date.today().isoformat(),
        "methode": "couplage bibliographique (Kessler 1963) + co-citation (Small 1973), via OpenAlex",
        "avertissement": "PROTOTYPE EXPLORATOIRE — ne reflete aucun schema de donnees applique ; "
                          "ne pas utiliser comme entree d'un pipeline sans validation du profil atlasdev.",
        "pmids_testes": [{"pmid": p, "label": labels.get(p, p),
                           "openalex_id": works[p]["openalex_id"],
                           "nb_refs": len(works[p]["referenced_works"]),
                           "cited_by_count": works[p]["cited_by_count"]} for p in pmids],
        "paires": paires,
        "cout_reel_mesure": {
            "nb_appels_api_total": calls["n"],
            "nb_appels_fiches": len(pmids),
            "nb_appels_pagination_citants": calls["n"] - len(pmids),
            "duree_secondes": round(duree, 1),
            "per_page_utilise": PER_PAGE,
        },
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, f"prototype_{out['genere_le']}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n{calls['n']} appels API OpenAlex au total, {duree:.1f}s -> {out_path}")


if __name__ == "__main__":
    main()
