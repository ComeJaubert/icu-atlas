#!/usr/bin/env python3
"""Remplit data/bibliometrie.csv depuis le DOI/PMID d'une publication.

Méthode complète : note Obsidian « 05_Bibliométrie - caractériser une étude
sans la lire ». Pipeline (dans l'ordre) :

  1. OpenAlex   (DOI ou PMID) -> citations totales, citations de la dernière
                 année complète, percentile normalisé par domaine/année,
                 FWCI, rétraction, et le PMID si absent.
  2. iCite (NIH) (PMID, fourni par OpenAlex à défaut) -> RCR, APT, nombre de
                 citations par des articles cliniques.
  3. Semantic Scholar (DOI) -> citations influentes.
  4. Crossref   (DOI) -> vérifie `update-to` pour une rétraction/correction
                 qu'OpenAlex n'aurait pas signalée.

Chaque étape est indépendante : si une source échoue (pas de clé, rate limit,
champ introuvable, DOI/PMID non trouvé), les colonnes correspondantes restent
VIDES et l'erreur est journalée sur stdout — le script ne s'arrête jamais sur
une seule source en échec.

Hors scope de ce script (le dire plutôt que deviner) :
  - cite_dans_recos, inclus_dans_ma : calculés à partir de la base ICU Atlas
    elle-même (recos.csv / revues.csv) une fois suffisamment remplie.
  - editorial, quartile_revue : aucune source gratuite fiable identifiée dans
    la note de méthode (quartile_revue viendrait du SJR, à chercher ailleurs).
  - scite_pour, scite_contre : scite.ai, payant.
  - cd_index : calcul lourd sur le réseau de citations OpenAlex, étape
    ultérieure (note § 3).
Ces colonnes sont donc toujours laissées vides par ce script.

Usage (depuis scripts/, interpréteur /usr/bin/python3) :
    /usr/bin/python3 bibliometrie.py                 # toutes les publications
                                                       # éligibles et absentes
                                                       # de bibliometrie.csv
    /usr/bin/python3 bibliometrie.py POWELL-2026 ...  # pub_id précis (même si
                                                       # déjà présent : la ligne
                                                       # est alors mise à jour,
                                                       # sans doublon).

Une publication est éligible si elle a un doi ou un pmid dans publications.csv.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

from lib_notes import read_table, write_table

# Adresse de contact polie pour la « pool » OpenAlex (pas de clé requise) ;
# à remplacer par une adresse réelle du projet si besoin.
MAILTO = "icu-atlas-biblio@example.org"
USER_AGENT = "icu-atlas-bibliometrie/1.0 (mailto:%s)" % MAILTO


def _get_json(url, attempts=4, pause=1.5):
    """GET -> JSON, avec retry/backoff (même pattern que verify_pubmed.py).

    Retourne None sur 404 (ressource inconnue de la source, pas une panne).
    Lève RuntimeError si toutes les tentatives échouent pour une autre raison.
    """
    last_err = None
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last_err = e
            wait = pause * (attempt + 1)
            if e.code == 429:
                retry_after = e.headers.get("Retry-After") if e.headers else None
                try:
                    wait = max(wait, float(retry_after))
                except (TypeError, ValueError):
                    wait = max(wait, 5.0)
            time.sleep(wait)
        except Exception as e:
            last_err = e
            time.sleep(pause * (attempt + 1))
    raise RuntimeError("%s : %s" % (url, last_err))


def fetch_openalex(doi, pmid):
    """https://api.openalex.org/works/doi:<doi> (repli sur pmid:<pmid>)."""
    for cle, val in (("doi", doi), ("pmid", pmid)):
        if not val:
            continue
        url = "https://api.openalex.org/works/%s:%s?mailto=%s" % (
            cle, urllib.parse.quote(val, safe=""), MAILTO)
        data = _get_json(url)
        if data:
            return data
    return None


def fetch_icite(pmid):
    """https://icite.od.nih.gov/api/pubs?pmids=<pmid> (NIH, gratuit)."""
    if not pmid:
        return None
    data = _get_json("https://icite.od.nih.gov/api/pubs?pmids=%s" % pmid)
    if not data:
        return None
    resultats = data.get("data") or []
    return resultats[0] if resultats else None


def fetch_semantic_scholar(doi):
    """https://api.semanticscholar.org/graph/v1/paper/DOI:<doi> (gratuit, limité)."""
    if not doi:
        return None
    url = ("https://api.semanticscholar.org/graph/v1/paper/DOI:%s"
           "?fields=citationCount,influentialCitationCount" % urllib.parse.quote(doi, safe=""))
    return _get_json(url, attempts=5, pause=2.0)


def fetch_crossref(doi):
    """https://api.crossref.org/works/<doi>."""
    if not doi:
        return None
    data = _get_json("https://api.crossref.org/works/%s" % urllib.parse.quote(doi, safe=""))
    return data.get("message") if data else None


def classer_top(top1, top10):
    """Classe depuis les booléens OpenAlex is_in_top_1/10_percent -> '1' / '10' / 'non'."""
    if top1:
        return "1"
    if top10:
        return "10"
    return "non"


def extraire_pmid(url_ou_pmid):
    """OpenAlex rend ids.pmid sous forme d'URL ('https://pubmed.../43191224')."""
    if not url_ou_pmid:
        return ""
    m = re.search(r"(\d+)\s*$", url_ou_pmid)
    return m.group(1) if m else ""


def traiter(pub, current_year):
    """Interroge les 4 sources pour une publication -> (row dict, erreurs list)."""
    pub_id = pub["pub_id"]
    doi = (pub.get("doi") or "").strip()
    pmid = (pub.get("pmid") or "").strip()
    row = {"pub_id": pub_id, "date_maj": date.today().isoformat()}
    erreurs = []

    try:
        annee = int(pub.get("annee") or 0)
        row["age_ans"] = str(current_year - annee) if annee else ""
    except ValueError:
        row["age_ans"] = ""

    # 1. OpenAlex ------------------------------------------------------
    oa = None
    try:
        oa = fetch_openalex(doi, pmid)
    except Exception as e:
        erreurs.append("OpenAlex : %s" % e)
    if oa:
        if oa.get("cited_by_count") is not None:
            row["citations"] = str(oa["cited_by_count"])
        cnp = oa.get("citation_normalized_percentile") or {}
        pct = cnp.get("value")
        if pct is not None:
            row["percentile"] = str(round(pct * 100, 2))
            row["top"] = classer_top(cnp.get("is_in_top_1_percent"), cnp.get("is_in_top_10_percent"))
        if oa.get("fwci") is not None:
            row["fwci"] = str(oa["fwci"])
        if oa.get("is_retracted") is not None:
            row["retracte"] = "oui" if oa["is_retracted"] else "non"
        derniere_annee_complete = current_year - 1
        for c in (oa.get("counts_by_year") or []):
            if c.get("year") == derniere_annee_complete:
                row["citations_an"] = str(c.get("cited_by_count", ""))
                break
        if not pmid:
            pmid_trouve = extraire_pmid((oa.get("ids") or {}).get("pmid", ""))
            if pmid_trouve:
                pmid = pmid_trouve
                print("  PMID récupéré depuis OpenAlex : %s" % pmid)
    else:
        erreurs.append("OpenAlex : aucune entrée trouvée pour doi=%s pmid=%s" % (doi or "-", pmid or "-"))

    # 2. iCite (NIH) -----------------------------------------------------
    if pmid:
        ic, echec_icite = None, False
        try:
            ic = fetch_icite(pmid)
        except Exception as e:
            erreurs.append("iCite : %s" % e)
            echec_icite = True
        if ic:
            if ic.get("relative_citation_ratio") is not None:
                row["rcr"] = str(ic["relative_citation_ratio"])
            if ic.get("apt") is not None:
                row["apt"] = str(ic["apt"])
            if "cited_by_clin" in ic:
                row["cite_par_cliniques"] = str(len(ic.get("cited_by_clin") or []))
        elif not echec_icite:
            erreurs.append("iCite : PMID %s absent de la base iCite (pas encore indexé, ou hors PubMed)" % pmid)
    else:
        erreurs.append("iCite : pas de PMID disponible (ni publications.csv, ni OpenAlex), étape sautée")

    # 3. Semantic Scholar --------------------------------------------------
    if doi:
        ss, echec_ss = None, False
        try:
            ss = fetch_semantic_scholar(doi)
        except Exception as e:
            erreurs.append("Semantic Scholar : %s" % e)
            echec_ss = True
        if ss and ss.get("influentialCitationCount") is not None:
            row["citations_influentes"] = str(ss["influentialCitationCount"])
        elif not echec_ss:
            erreurs.append("Semantic Scholar : DOI %s introuvable" % doi)
    else:
        erreurs.append("Semantic Scholar : pas de DOI disponible, étape sautée")

    # 4. Crossref (rétraction/correction si OpenAlex ne l'a pas vue) -------
    if doi:
        cr, echec_cr = None, False
        try:
            cr = fetch_crossref(doi)
        except Exception as e:
            erreurs.append("Crossref : %s" % e)
            echec_cr = True
        if cr:
            updates = cr.get("update-to") or []
            if row.get("retracte") != "oui":
                signale = any(
                    "retract" in (u.get("type") or "").lower() or "withdraw" in (u.get("type") or "").lower()
                    for u in updates
                )
                if signale:
                    row["retracte"] = "oui"
        elif not echec_cr:
            erreurs.append("Crossref : DOI %s introuvable" % doi)
    else:
        erreurs.append("Crossref : pas de DOI disponible, étape sautée")

    # Champs explicitement hors scope de ce script (cf. docstring) : on ne
    # les touche pas, ils restent vides (dict.get plus bas les comblera).
    return row, erreurs


def main():
    cibles_demandees = sys.argv[1:]
    _, pub_rows = read_table("publications")
    bib_fieldnames, bib_rows = read_table("bibliometrie")
    pubs_par_id = {r["pub_id"]: r for r in pub_rows}
    bib_par_id = {r["pub_id"]: r for r in bib_rows}

    if cibles_demandees:
        cibles = []
        for pid in cibles_demandees:
            if pid not in pubs_par_id:
                print("  ✗ %s absent de data/publications.csv" % pid)
                continue
            cibles.append(pubs_par_id[pid])
    else:
        cibles = [r for r in pub_rows
                  if (r.get("doi") or r.get("pmid")) and r["pub_id"] not in bib_par_id]

    if not cibles:
        print("Rien à traiter (aucune publication éligible et absente de bibliometrie.csv).")
        return

    current_year = date.today().year
    for i, pub in enumerate(cibles):
        if i > 0:
            time.sleep(1.5)  # ménage les API gratuites (Semantic Scholar surtout) sur un lot
        print("== %s (doi=%s pmid=%s) ==" % (pub["pub_id"], pub.get("doi") or "-", pub.get("pmid") or "-"))
        row, erreurs = traiter(pub, current_year)
        ligne = {k: row.get(k, "") for k in bib_fieldnames}
        bib_par_id[pub["pub_id"]] = ligne
        if erreurs:
            print("  Erreurs/limites :")
            for e in erreurs:
                print("   -", e)
        print("  Ligne :", {k: v for k, v in ligne.items() if v})

    # Réécrit bibliometrie.csv : lignes existantes dans leur ordre d'origine
    # (mises à jour en place si retraitées), nouvelles lignes ajoutées à la
    # fin. Pas de doublon pub_id.
    deja_vus = set()
    lignes_finales = []
    for r in bib_rows:
        pid = r["pub_id"]
        lignes_finales.append(bib_par_id.get(pid, r))
        deja_vus.add(pid)
    for pid, r in bib_par_id.items():
        if pid not in deja_vus:
            lignes_finales.append(r)

    write_table("bibliometrie", bib_fieldnames, lignes_finales)
    print("Terminé : %d publication(s) traitée(s), %d ligne(s) dans bibliometrie.csv." %
          (len(cibles), len(lignes_finales)))


if __name__ == "__main__":
    from lib_execution import database_lock
    with database_lock():
        main()
