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
  - editorial : aucune source gratuite fiable identifiée dans la note de
    méthode ; quartile_revue (SJR) idem — remplacé par revue_citedness_2ans
    (proxy OpenAlex gratuit), seul repli exploitable pour un article trop
    jeune (< 2-3 ans) pour avoir ses propres citations.
  - scite_pour, scite_contre : scite.ai, payant.
  - cd_index : calcul lourd sur le réseau de citations OpenAlex, étape
    ultérieure (note § 3).
Ces colonnes sont donc toujours laissées vides par ce script.

Usage : python3 scripts/bibliometrie.py [pub_id ...] [--all] [--max-age 90] [--force]
Sans cible : publications retenues, avec DOI/PMID, absentes ou périmées.
Cibles explicites : retraitement demandé, en conservant le cache de source sauf --force.
OpenAlex est interrogé par lots de 50 DOI et iCite par lots de 200 PMID.
Les réponses sources sont conservées 30 jours ; les absences 404 un jour seulement.

"""
import argparse
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

from lib_notes import ROOT, read_table, write_table, write_json
from lib_pubmed import normalize_doi, fresh, stamp

# Adresse de contact polie pour la « pool » OpenAlex (pas de clé requise) ;
# à remplacer par une adresse réelle du projet si besoin.
MAILTO = os.environ.get("NCBI_EMAIL", "")
USER_AGENT = "icu-atlas-bibliometrie/1.0 (mailto:%s)" % MAILTO


class SourceRequestError(RuntimeError):
    def __init__(self, status, host):
        self.status = status
        super().__init__('%s : HTTP %d' % (host,status))


def _download_json(url, attempts=4, pause=1.5):
    """GET -> JSON, avec retry/backoff (même pattern que verify_pubmed.py).

    Retourne None sur 404 (ressource inconnue de la source, pas une panne).
    Lève RuntimeError si toutes les tentatives échouent pour une autre raison.
    """
    last_err = None
    for attempt in range(attempts):
        try:
            request_url = url
            if urllib.parse.urlparse(url).hostname == 'api.openalex.org' and os.environ.get('OPENALEX_API_KEY'):
                request_url += ('&' if '?' in url else '?') + urllib.parse.urlencode({'api_key': os.environ['OPENALEX_API_KEY']})
            req = urllib.request.Request(request_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code not in (429,500,502,503,504):
                raise SourceRequestError(e.code,urllib.parse.urlparse(url).hostname) from None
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
    raise RuntimeError("%s : source indisponible après plusieurs tentatives" % urllib.parse.urlparse(url).hostname) from None


CACHE = Path(ROOT) / '.cache' / 'bibliometrie'
_BATCH = {'openalex': {}, 'icite': {}}
_FORCE = False
_SOURCE_BACKOFF = 0
_SOURCE_RETRY = {}


@contextmanager
def source_backoff(seconds=60):
    """Sur un grand lot, ne pas répéter immédiatement une panne de fournisseur."""
    global _SOURCE_BACKOFF, _SOURCE_RETRY
    previous = _SOURCE_BACKOFF, _SOURCE_RETRY
    _SOURCE_BACKOFF, _SOURCE_RETRY = seconds, {}
    try:
        yield
    finally:
        _SOURCE_BACKOFF, _SOURCE_RETRY = previous


def _get_json(url, attempts=4, pause=1.5):
    path = CACHE / 'responses' / (hashlib.sha256(url.encode()).hexdigest() + '.json')
    cached = None if _FORCE else fresh(path, 30)
    if cached and (cached['data'] is not None or fresh(path, 1)):
        return cached['data']
    # Errors are never stored as an authoritative absence.
    host = urllib.parse.urlparse(url).hostname
    if _SOURCE_RETRY.get(host, 0) > time.monotonic():
        raise RuntimeError(str(host)+' : fournisseur en temporisation après un échec ; données à reprendre')
    try:
        data = _download_json(url, attempts=attempts, pause=pause)
    except (RuntimeError, OSError):
        if _SOURCE_BACKOFF:
            _SOURCE_RETRY[host] = time.monotonic() + _SOURCE_BACKOFF
        raise
    write_json(str(path), {'fetched_at': stamp(), 'source': urllib.parse.urlparse(url).hostname, 'data': data})
    return data


def prefetch(publications):
    """DOI OpenAlex par 50 ; PMID iCite par 200. Échec isolé par source."""
    _BATCH['openalex'].clear()
    _BATCH['icite'].clear()
    dois = sorted({normalize_doi(p.get('doi')) for p in publications if p.get('doi')})
    for i in range(0, len(dois), 50):
        batch = dois[i:i+50]
        params = {'filter': 'doi:' + '|'.join('https://doi.org/'+d for d in batch), 'per-page': 100}
        if MAILTO:
            params['mailto'] = MAILTO
        try:
            data = _get_json('https://api.openalex.org/works?' + urllib.parse.urlencode(params))
            if not isinstance(data, dict) or 'results' not in data:
                raise RuntimeError('Réponse OpenAlex incomplète.')
            found = {normalize_doi(w.get('doi')): w for w in data['results']}
            _BATCH['openalex'].update({d: found.get(d) for d in batch})
        except Exception as error:
            _BATCH['openalex'].update({d: error for d in batch})
    pmids = {p['pmid'] for p in publications if p.get('pmid')}
    for work in _BATCH['openalex'].values():
        if isinstance(work, dict):
            pid = extraire_pmid((work.get('ids') or {}).get('pmid'))
            if pid:
                pmids.add(pid)
    pmids = sorted(pmids)
    for i in range(0, len(pmids), 200):
        batch = pmids[i:i+200]
        try:
            data = _get_json('https://icite.od.nih.gov/api/pubs?' + urllib.parse.urlencode({'pmids': ','.join(batch)}))
            if not isinstance(data, dict) or 'data' not in data:
                raise RuntimeError('Réponse iCite incomplète.')
            found = {str(w['pmid']): w for w in data['data']}
            _BATCH['icite'].update({pid: found.get(pid) for pid in batch})
        except Exception as error:
            _BATCH['icite'].update({pid: error for pid in batch})


def due(pub_id, existing, max_age):
    path = CACHE / 'attempts' / (hashlib.sha256(pub_id.encode()).hexdigest()+'.json')
    status = fresh(path, 1)
    if status and status.get('status') == 'partial':
        return False
    try:
        if path.exists() and json.loads(path.read_text())['status'] == 'partial':
            return True
        age = (date.today()-date.fromisoformat(existing.get('date_maj',''))).days
        return age < 0 or age >= max_age
    except (ValueError, KeyError, OSError):
        return True


def fetch_openalex(doi, pmid):
    """https://api.openalex.org/works/doi:<doi> (repli sur pmid:<pmid>)."""
    doi = normalize_doi(doi)
    if doi in _BATCH['openalex']:
        cached = _BATCH['openalex'][doi]
        if isinstance(cached, Exception):
            raise cached
        if cached is not None:
            return cached
        doi = ''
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
    if pmid in _BATCH['icite']:
        cached = _BATCH['icite'][pmid]
        if isinstance(cached, Exception):
            raise cached
        return cached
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


def fetch_source_citedness(source_id):
    """https://api.openalex.org/sources/<id> -> summary_stats.2yr_mean_citedness.

    Signal de niveau REVUE (proxy d'impact factor), gratuit et disponible
    immédiatement quelle que soit l'ancienneté de l'article -> seul repli
    utile pour un article trop jeune (< 2-3 ans) pour avoir ses propres
    citations (cf. note de méthode, § 5 et Limites).
    """
    if not source_id:
        return None
    # OpenAlex rend les id sous forme d'URL « vitrine » (https://openalex.org/S...),
    # pas l'URL d'API (https://api.openalex.org/sources/S...) : à réécrire.
    sid = source_id.rsplit("/", 1)[-1]
    data = _get_json("https://api.openalex.org/sources/%s?mailto=%s" % (sid, MAILTO))
    if not data:
        return None
    return (data.get("summary_stats") or {}).get("2yr_mean_citedness")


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


def traiter(pub, current_year, journal=None):
    """Interroge les 4 sources pour une publication -> (row dict, erreurs list)."""
    journal = journal if journal is not None else {}
    def source(name, function, *args):
        try:
            value = function(*args)
        except Exception as error:
            journal[name] = {'etat': 'erreur', 'date': stamp(), 'erreur': str(error)}
            raise
        journal[name] = {'etat': 'disponible' if value is not None else 'absent',
                         'date': stamp(), 'donnees': value}
        return value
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
        oa = source('openalex', fetch_openalex, doi, pmid)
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
        source_id = ((oa.get("primary_location") or {}).get("source") or {}).get("id")
        try:
            citedness = source('revue_openalex', fetch_source_citedness, source_id)
            if citedness is not None:
                row["revue_citedness_2ans"] = str(citedness)
        except Exception as e:
            erreurs.append("OpenAlex (revue) : %s" % e)
    else:
        erreurs.append("OpenAlex : aucune entrée trouvée pour doi=%s pmid=%s" % (doi or "-", pmid or "-"))

    # 2. iCite (NIH) -----------------------------------------------------
    if pmid:
        ic, echec_icite = None, False
        try:
            ic = source('icite', fetch_icite, pmid)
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
            ss = source('semantic_scholar', fetch_semantic_scholar, doi)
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
            cr = source('crossref', fetch_crossref, doi)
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
    global _FORCE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('publications', nargs='*')
    parser.add_argument('--all', action='store_true', help='Inclure aussi les publications à trier.')
    parser.add_argument('--max-age', type=int, default=90)
    parser.add_argument('--force', action='store_true', help='Ignorer les dates et les caches de source.')
    args = parser.parse_args()
    if args.max_age < 0:
        parser.error('--max-age doit être positif ou nul')
    _FORCE = args.force
    cibles_demandees = list(dict.fromkeys(args.publications))
    _, pub_rows = read_table("publications")
    bib_fieldnames, bib_rows = read_table("bibliometrie")
    pubs_par_id = {r["pub_id"]: r for r in pub_rows}
    bib_par_id = {r["pub_id"]: r for r in bib_rows}

    if cibles_demandees:
        cibles = []
        for pid in cibles_demandees:
            if pid not in pubs_par_id:
                parser.error("%s absent de data/publications.csv" % pid)
            cibles.append(pubs_par_id[pid])
    else:
        cibles = [r for r in pub_rows
                  if (r.get("doi") or r.get("pmid")) and r.get('type') != 'essai_en_cours'
                  and (args.all or r.get('statut_tri') == 'retenu')
                  and r.get('statut_tri') != 'exclu'
                  and (args.force or due(r['pub_id'], bib_par_id.get(r['pub_id'], {}), args.max_age))]

    if not cibles:
        print("Rien à traiter (aucune publication éligible et absente de bibliometrie.csv).")
        return

    prefetch(cibles)
    current_year = date.today().year
    for i, pub in enumerate(cibles):
        if i > 0:
            time.sleep(1.5)  # ménage les API gratuites (Semantic Scholar surtout) sur un lot
        print("== %s (doi=%s pmid=%s) ==" % (pub["pub_id"], pub.get("doi") or "-", pub.get("pmid") or "-"))
        row, erreurs = traiter(pub, current_year)
        previous = bib_par_id.get(pub['pub_id'], {})
        meaningful = any(v != '' for k, v in row.items() if k not in ('pub_id','date_maj','age_ans'))
        if not meaningful:
            row.pop('date_maj', None)
        ligne = {k: row.get(k, '') if row.get(k, '') != '' else previous.get(k, '') for k in bib_fieldnames}
        write_json(str(CACHE / 'attempts' / (hashlib.sha256(pub['pub_id'].encode()).hexdigest()+'.json')),
                   {'fetched_at': stamp(), 'status': 'partial' if erreurs else 'ok'})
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
