#!/usr/bin/env python3
"""Veille hebdomadaire PubMed (exhaustivité des sujets).

1. Récupère toutes les publications de réanimation adulte entrées dans PubMed sur la
   période (RCT, méta-analyses/revues systématiques, recommandations).
2. Les apparie aux questions via `pubmed_requete` de data/questions.csv.
3. Les publications appariées à aucune question sont NON APPARIÉES : soit un sujet
   absent de la carte (trou de taxonomie), soit une requête trop étroite. Elles sont
   transmises au cartographe. C'est le contrôle d'exhaustivité des sujets.
4. Dépose dans data/publications.csv (statut_tri=a_trier, source_entree=veille) les
   publications nouvelles (pmid pas déjà connu) dont le type est déterminable avec
   confiance (RCT -> essai, méta-analyse/RS -> revue, recommandation -> reco). Les
   « autre » (physio/observationnel probables, type réel incertain depuis PubMed
   seul) ne sont PAS déposées automatiquement : signalées dans le rapport pour tri
   manuel (cartographe/papers), pour ne rien inventer sur leur statut_tri réel.
   La veille ne crée jamais de ligne dans publication_question (elle signale, elle
   ne juge pas : cf. icu-atlas/SKILL.md règle 3).
Sorties : content/veille/AAAA-MM-JJ.md et content/veille/latest.json (lus par
app.js via build.py).
Usage : python3 veille_pubmed.py [jours=7] [--global] [--depuis AAAA-MM-JJ --jusqua AAAA-MM-JJ]
Le pilote configuré est collecté par défaut ; le checkpoint est écrit seulement après succès.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re

from lib_notes import ROOT, VEILLE_DIR, read_table, write_table, slug_id, write_json
from lib_pubmed import client, normalize_doi
from lib_recherches import strategies, discovery, groups

STATE = os.path.join(ROOT, '.cache', 'veille', 'state.json')

ICU = ('("critical care"[mh] OR "critical illness"[mh] OR "intensive care units"[mh] OR "intensive care"[tiab] '
       'OR "critically ill"[tiab] OR "septic shock"[tiab] OR "respiratory distress syndrome"[tiab] OR "cardiac arrest"[tiab] '
       'OR "mechanical ventilation"[tiab] OR "mechanically ventilated"[tiab])')
DESIGN = ('(randomized controlled trial[pt] OR meta-analysis[pt] OR systematic review[pt] OR guideline[pt] '
          'OR practice guideline[pt] OR consensus development conference[pt] '
          # les publications récentes ne sont pas encore indexées (pas de [pt]) : on rattrape par le titre/résumé
          'OR randomized[ti] OR randomised[ti] OR "randomized controlled"[tiab] OR "meta-analysis"[ti] OR "systematic review"[ti] '
          'OR guideline*[ti] OR recommendation*[ti] OR consensus[ti])')
EXCL = 'NOT (infant[mh] NOT adult[mh]) NOT (child[mh] NOT adult[mh]) NOT animals[mh:noexp]'

# Type PubMed (kind()) -> type publications.csv ; seuls ceux-ci sont déposés auto.
AUTO_TYPE = {"rct": "essai", "ma": "revue", "reco": "reco"}


def kind(pt, title=""):
    pt = " ".join(pt)
    t = (title or "").lower()
    if "Guideline" in pt or "Consensus" in pt or "guideline" in t or "recommendation" in t or "consensus" in t:
        return "reco"
    if "Meta-Analysis" in pt or "Systematic Review" in pt or "meta-analys" in t or "systematic review" in t:
        return "ma"
    if "Randomized Controlled Trial" in pt or "randomized" in t or "randomised" in t:
        return "rct"
    return "autre"


def window(today, days, overlap, checkpoint=None):
    if days < 1 or overlap < 0:
        raise ValueError('Période positive et recouvrement positif ou nul requis.')
    if checkpoint:
        last = dt.date.fromisoformat(checkpoint)
        if last > today:
            raise ValueError('Dernier succès dans le futur ; vérifier l’horloge ou le checkpoint.')
        return last - dt.timedelta(days=overlap), today
    return today - dt.timedelta(days=days-1), today


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('jours', nargs='?', type=int, default=7)
    parser.add_argument('--recouvrement', type=int, default=3)
    parser.add_argument('--depuis', type=dt.date.fromisoformat)
    parser.add_argument('--jusqua', type=dt.date.fromisoformat)
    parser.add_argument('--global', dest='global_scope', action='store_true', help='Ajouter la veille générale au pilote.')
    parser.add_argument('--force', action='store_true', help='Ignorer les caches de recherche et de notices.')
    args = parser.parse_args(argv)
    today = dt.date.today()
    _, questions = read_table('questions')
    specs = strategies(questions, strict=True)
    queries = discovery()
    if args.global_scope:
        queries['global'] = '%s AND %s %s' % (ICU, DESIGN, EXCL)
    signature = hashlib.sha256(json.dumps({'discovery': queries, 'questions': specs}, sort_keys=True).encode()).hexdigest()
    states = {}
    if os.path.exists(STATE):
        with open(STATE, encoding='utf-8') as f:
            states = json.load(f)
    checkpoint = states.get(signature)
    start, end = window(today, args.jours, args.recouvrement, checkpoint)
    explicit = args.depuis is not None or args.jusqua is not None
    start, end = args.depuis or start, args.jusqua or end
    if start > end or end > today:
        parser.error('Bornes de dates invalides ou futures.')
    pubmed = client()
    pubmed.force = args.force
    all_ids, theme_hits = set(), {}
    for theme, req in queries.items():
        hits = pubmed.search(req, start, end)['ids']
        all_ids.update(hits)
        for pid in hits:
            theme_hits.setdefault(pid, []).append(theme)
    # A targeted strategy may find records outside the broad discovery scope.
    grouped = groups(specs)
    targeted = {}
    for req, qids in grouped.items():
        hits = pubmed.search(req, start, end)['ids']
        all_ids.update(hits)
        targeted[req] = hits
    ids = sorted(all_ids, key=int)
    notices = pubmed.records(ids)
    summ = {pid: {'pmid': pid, 'doi': next((x['value'] for x in s['articleids'] if x['idtype']=='doi'), ''),
                  'titre': s['title'], 'revue': s['source'], 'date': s['pubdate'],
                  'premier_auteur': s['sortfirstauthor'], 'type': kind(s['pubtype'], s['title'])}
            for pid, s in notices.items()}
    couverture = {'questions_total': len(questions), 'questions_avec_requete': len(specs),
                  'strategies_distinctes': len(grouped), 'questions_strategie_validee': sum(x['validee'] for x in specs.values()),
                  'complet': len(specs) == len(questions) and bool(questions)}
    match = {pid: [] for pid in ids}
    for req, qids in grouped.items():
        hits = set(targeted[req]) | pubmed.match(req, sorted(all_ids-set(targeted[req]), key=int))
        for pid in hits:
            match[pid].extend(qids)
    days = (end-start).days+1
    qreq = list(specs)
    matched = {p: q for p, q in match.items() if q}
    orphans = [summ[p] for p in ids if not match.get(p) and p in summ]

    # Dépôt dans publications.csv des publications nouvelles (type déterminable)
    pubfields, pubrows = read_table('publications')
    from lib_identite_publications import identity_indexes, known_edition
    by_pmid, by_doi = identity_indexes(pubrows)
    existing_ids = {r['pub_id'] for r in pubrows}
    new_rows, skipped_autre, changed = [], 0, False
    for pid in ids:
        s = summ[pid]
        doi = normalize_doi(s['doi'])
        if by_pmid.get(pid) and by_doi.get(doi) and by_pmid[pid]['pub_id'] != by_doi[doi]['pub_id']:
            raise RuntimeError('PMID et DOI désignent deux lignes distinctes ; fusion à examiner.')
        existing = by_pmid.get(pid) or by_doi.get(doi)
        if existing:
            if known_edition(existing, pid, doi):
                continue
            if existing.get('pmid') and existing['pmid'] != pid:
                raise RuntimeError('Conflit PMID/DOI pour %s ; tri requis.' % pid)
            if doi and existing.get('doi') and normalize_doi(existing['doi']) != doi:
                raise RuntimeError('Conflit DOI pour le PMID %s ; tri requis.' % pid)
            if not existing.get('pmid'):
                existing['pmid'] = pid
                changed = True
            if doi and not existing.get('doi'):
                existing['doi'] = doi
                changed = True
            by_pmid[pid] = existing
            if doi:
                by_doi[doi] = existing
            continue
        typ = AUTO_TYPE.get(s['type'])
        if not typ:
            skipped_autre += 1
            continue
        if not re.fullmatch(r'\d{4}', s['date'] or ''):
            raise RuntimeError('Année absente pour %s ; aucune publication ajoutée.' % pid)
        hint = s['premier_auteur'].split(' ')[0] or s['titre'][:12]
        pub_id = slug_id(hint, s['date'], existing_ids)
        existing_ids.add(pub_id)
        row = dict(pub_id=pub_id, type=typ, pmid=pid, doi=doi, annee=s['date'], revue=s['revue'],
                   titre=s['titre'], premier_auteur=s['premier_auteur'], statut_tri='a_trier',
                   source_entree='veille', date_entree=today.isoformat(), verifie='non')
        new_rows.append(row)
        by_pmid[pid] = row
        if doi:
            by_doi[doi] = row
    if new_rows or changed:
        write_table('publications', pubfields, pubrows + new_rows)

    # rapport (même structure qu'avant la refonte : lue par app.js via build.py)
    os.makedirs(VEILLE_DIR, exist_ok=True)
    rep = os.path.join(VEILLE_DIR, "%s.md" % today.isoformat())
    lab = {"rct": "RCT", "ma": "Méta-analyse / RS", "reco": "Recommandation", "autre": "Autre"}
    with open(rep, "w", encoding="utf-8") as f:
        f.write("---\ntype: veille\ndate: %s\nperiode_jours: %d\nn_publications: %d\nn_appariees: %d\nn_orphelines: %d\nn_deposees_publications: %d\n---\n\n"
                % (today, days, len(ids), len(matched), len(orphans), len(new_rows)))
        f.write("# Veille PubMed : %d derniers jours (au %s)\n\n" % (days, today))
        f.write("**%d publications** de réanimation adulte (RCT, méta-analyses, recommandations), dont **%d rattachées** à une question et **%d non appariées**. "
                "**%d** nouvelles lignes déposées dans `data/publications.csv` (statut `a_trier`) ; **%d** « autre » non déposées (type incertain, à trier à la main).\n\n"
                % (len(ids), len(matched), len(orphans), len(new_rows), skipped_autre))
        f.write("Couverture : %d/%d questions avec une requête. Une publication non appariée ne prouve pas un trou de taxonomie.\n\n" % (len(qreq), len(questions)))
        f.write("## Rattachées à une question (à examiner par le cartographe / papers)\n\n")
        for p, qs in sorted(matched.items(), key=lambda x: x[1]):
            s = summ.get(p, {})
            f.write("- **%s** · [%s](https://pubmed.ncbi.nlm.nih.gov/%s/) · %s · %s → %s\n" % (lab.get(s.get("type"), "?"), s.get("titre"), p, s.get("revue"), s.get("date"), ", ".join(qs)))
        f.write("\n## Non appariées (requêtes absentes ou à élargir, pertinence à examiner)\n\n")
        for s in sorted(orphans, key=lambda s: s["type"]):
            f.write("- [ ] **%s** · [%s](https://pubmed.ncbi.nlm.nih.gov/%s/) · %s · %s\n" % (lab.get(s["type"]), s["titre"], s["pmid"], s["revue"], s["date"]))
    latest = {"appariement": couverture, "date": today.isoformat(), "jours": days, "n": len(ids), "n_appariees": len(matched), "n_orphelines": len(orphans),
              "par_type": {k: sum(1 for s in summ.values() if s["type"] == k) for k in ("rct", "ma", "reco", "autre")},
              "appariees": [{**summ.get(p, {"pmid": p}), "questions": q} for p, q in matched.items()],
              "orphelines": orphans[:300], "rapport": os.path.relpath(rep, ROOT)}
    latest.update(debut=str(start), fin=str(end), thematiques=theme_hits, strategies=specs,
                  statistiques=pubmed.stats, mode='global+pilote' if args.global_scope else 'pilote')
    # Preserve query provenance across watch passages; latest.json alone is overwritten.
    origins_path=os.path.join(VEILLE_DIR,'origines_questions.json')
    if os.path.exists(origins_path):
        with open(origins_path,encoding='utf-8') as origin_file:origins=json.load(origin_file)
    else:origins=[]
    memory={(o['pub_id'],o['question_id'],o['requete']):o for o in origins}
    for pmid,qids in matched.items():
        if pmid not in by_pmid: continue
        for qid in qids:
            key=by_pmid[pmid]['pub_id'],qid,specs[qid]['requete']
            previous=memory.get(key,{})
            memory[key]={'pub_id':key[0],'question_id':qid,'requete':key[2],
                         'pmid':pmid,'doi':by_pmid[pmid].get('doi',''),
                         'premiere_detection':previous.get('premiere_detection',str(end)),
                         'derniere_detection':str(end),'source':'veille_pubmed'}
    write_json(origins_path,[memory[k] for k in sorted(memory)])
    from lib_import_publications import notify_import
    notify_import({by_pmid[pmid]['pub_id'] for pmid in matched if pmid in by_pmid},
                  {qid for pmid,qids in matched.items() if pmid in by_pmid for qid in qids})
    write_json(os.path.join(VEILLE_DIR, 'latest.json'), latest)
    if not explicit:
        states[signature] = str(end)
        write_json(STATE, states)
    print('%d publications uniques, %d nouvelles, %d stratégies ; %s → %s.' % (len(ids),len(new_rows),len(grouped),start,end))



if __name__ == '__main__':
    from lib_import_publications import run_publication_import
    import sys
    sys.exit(run_publication_import(main))
