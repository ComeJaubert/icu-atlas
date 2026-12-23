#!/usr/bin/env python3
"""Construit le site : data/*.csv + config/ -> docs/ (GitHub Pages).

docs/index.html, docs/assets/app.{css,js}  copiés depuis src/
docs/data/atlas.json                       données (pour une future app / API)
docs/data/atlas.js                         mêmes données en <script> (la page s'ouvre aussi en file://)

Les questions sont lues dans data/questions.csv (seule table des questions depuis R1, 17/12) et reliées aux
publications par data/publication_question.csv ; elles sont converties au format attendu par src/app.js.
Le domaine d'une question se déduit de sa thématique (taxonomie.yaml).
Une question sans publication est publiée dans la collection historique « propositions » pour la fiche
sans études. Son état éditorial est explicite et indépendant de cette absence ; aucun statut de maturité
n’est inventé. Les candidats et les rattachements non interprétés restent séparés de l’histoire des preuves. Thématiques supprimées ou fusionnées (etat) : retirées de la carte.
Journal (data/decisions.csv) publié tel quel, sans les décisions annulées (historique des fiches).
"""
import csv
import datetime as dt
import json
import os
import shutil
from pathlib import Path

import yaml

from lib_recherches import strategies
from lib_questions import canonical_id
from lib_liens import decisions_en_vigueur
from lib_bibliographie import for_site as bibliography_for_site
from dossiers_questions import for_site as dossier_for_site, tables_current as dossier_tables
from lib_vue_question import catalogue as publication_catalogue, corpus as question_corpus, recommandations as question_recommandations
from lib_notes import read_table, CONFIG_DIR, ROOT, SITE_DIR, SRC_DIR, VEILLE_DIR, PAYSAGE_DIR

DATA = os.path.join(ROOT, "data")
SOUS_TABLE = {"physio": "physio", "obs": "observationnel", "essai": "essais",
              "essai_en_cours": "essais", "revue": "revues", "reco": "recos"}


def lire(table):
    p = os.path.join(DATA, table + ".csv")
    if not os.path.exists(p):
        return []
    return [{k: (v or "").strip() for k, v in r.items()} for r in read_table(table)[1]]


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return float(v.replace(",", "."))
        except (AttributeError, ValueError):
            return None


def multi(v):
    return [x.strip() for x in v.split("|") if x.strip()] if v else []


def statut_calcule(q):
    """Applique la grille de maturité (methode/02_Grille_maturite.md)."""
    if q.get("statut") == "renverse":
        return "renverse"
    s, fl = q["scores"], q["drapeaux"]
    p, c, coh, act = s.get("preuve"), s.get("consensus"), s.get("coherence"), s.get("activite")
    if p is None:
        return None
    c0 = c or 0
    if coh == "discordants" or fl.get("divergence_FR_INT"):
        return "3-debat"
    if p == 3 and c0 == 3:
        return "5-etabli"
    if p >= 2 and (c0 >= 2 or p == 3):
        return "4-consensus"
    if p <= 1:
        if c0 >= 2:
            return "3-debat"
        return "2-ouvert" if act in ("active", "brûlante") else "1-signal"
    return "3-debat"  # preuve intermédiaire sans consensus


def type_frise(pub, det):
    """Couloir de l'histoire de la preuve (physio → obs → RCT → MA → reco)."""
    if pub["type"] == "essai":
        return "rct_pilote" if det.get("pilote") == "oui" else "rct"
    return {"revue": "ma"}.get(pub["type"], pub["type"])


def questions_depuis_csv(dom_de, lignes, registre=None):
    registre = registre or {}
    pubs = {p["pub_id"]: p for p in lire("publications")}
    details = {}
    for t in set(SOUS_TABLE.values()):
        for r in lire(t):
            details[r["pub_id"]] = r
    specs = strategies(lire("questions"))
    qmap={r['question_id']:r for r in lire('questions')}
    liens = {}
    for l in lire("publication_question"):
        qid=canonical_id(l['question_id'],qmap)
        liens.setdefault(qid, []).append(l)
    qs = []
    for r in lignes:
        liees = multi(r.get("thematiques_liees", ""))
        q = {
            "etat_question": r.get("etat_question", "active"), "id": r["question_id"], "titre": r["question"], "domaine": dom_de.get(r["thematique"], ""),
            "problematique": r["thematique"],
            "domaines_secondaires": sorted({dom_de[t] for t in liees if t in dom_de} - {dom_de.get(r["thematique"])}),
            "liees": liees,
            "parent": r.get("question_parent", ""),
            "hors_rea": r.get("hors_reanimation") == "oui",
            "pico": {k: r[k] for k in ("population", "intervention", "comparateur", "critere_principal")},
            "source": r.get("source_question", ""),
            "scores": {"preuve": num(r["score_preuve"]), "coherence": r["coherence"] or None,
                       "consensus": num(r["score_consensus"]),
                       "activite": {"brulante": "brûlante"}.get(r["activite"], r["activite"] or None)},
            "drapeaux": {"divergence_FR_INT": r["divergence_fr_int"] == "oui", "reco_obsolete": r["reco_obsolete"] == "oui"},
            "statut": r["statut"] or None, "sens": r["sens"] or None, "verdict": r["verdict"],
            "historique": ([{"date": r["date_statut"], "ancien": r["statut_precedent"] or None,
                             "nouveau": r["statut"], "raison": r["raison_statut"]}] if r["date_statut"] else []),
            "derniere_revue": r["derniere_revue"] or None, "prochaine_revue": r["prochaine_revue"] or None,
            "fichier": "data/questions.csv",
            "essais_cles": [], "recommandations": [], "essais_en_cours": [], "publications_a_evaluer": [], "publications_en_conflit": [],
        }
        req = r["pubmed_requete"] or specs.get(r["question_id"], {}).get("requete", "")
        if req:
            rap = r["rappel"].split("/") if "/" in r["rappel"] else None
            q["pubmed"] = {"requete": req, "comptes": {}, "par_annee": {},
                           "rappel": {"trouves": num(rap[0]), "total": num(rap[1])} if rap else None}
        # Reuse the collected landscape only while it matches the current query.
        paysage_path = os.path.join(PAYSAGE_DIR, r["question_id"] + ".json")
        if req and os.path.exists(paysage_path):
            with open(paysage_path, encoding="utf-8") as f:
                paysage = json.load(f)
            if paysage.get("requete") == req:
                q["pubmed"].update({k: paysage[k] for k in ("comptes", "par_annee", "rappel", "date") if k in paysage})
        for l in liens.get(r["question_id"], []):
            p = pubs.get(l["pub_id"])
            if not p:
                continue
            if l.get('etat_lien') in ('a_evaluer','en_conflit'):
                destination = 'publications_en_conflit' if l['etat_lien']=='en_conflit' else 'publications_a_evaluer'
                q[destination].append({'pub_id':p['pub_id'],'titre':p['titre'],'pmid':p['pmid'],'doi':p['doi'],
                                                   'pertinence':l['pertinence'],'justification':l.get('justification','')})
                continue
            d = details.get(p["pub_id"], {})
            if p["type"] == "essai_en_cours":
                d = dict(d)
                facts = registre.get(p.get("nct", "").strip().upper(), {})
                for key in ("n_prevu", "fin_prevue", "statut_registre"):
                    if facts.get(key) is not None and facts.get(key) != "":
                        d[key] = facts[key]
            if p["type"] == "reco":
                q["recommandations"].append({
                    "societe": d.get("societe", "").replace("|", "/"), "annee": num(p["annee"]),
                    "texte_court": l["enonce"], "force": l["force"], "certitude_grade":l.get('certitude_grade',''), "origine": d.get("origine"),
                    "verifie": p["verifie"] == "oui", "pub_id": p["pub_id"]})
            elif p["type"] == "essai_en_cours":
                q["essais_en_cours"].append({
                    "nct": p["nct"], "acronyme": p["acronyme"], "n_prevu": num(d.get("n_prevu")),
                    "fin_prevue": d.get("fin_prevue"), "statut_ct": d.get("statut_registre"), "auto": False})
            else:
                q["essais_cles"].append({
                    "acronyme": p["acronyme"] or "%s %s" % (p["premier_auteur"], p["annee"]),
                    "annee": num(p["annee"]), "n": num(d.get("n") or d.get("nb_patients")),
                    "resultat": d.get("resultat") or None, "journal": p["revue"], "type": type_frise(p, d),
                    "pmid": p["pmid"], "doi": p["doi"], "verifie": p["verifie"] == "oui",
                    "note": l["commentaire"], "role": l["role"], "sens": l["sens"], "pub_id": p["pub_id"]})
        q["statut_calcule"] = statut_calcule(q)
        qs.append(q)
    return qs


def propositions(dom_de, lignes):
    """Questions sans publication rattachée : format « proposition » de la carte (pointillés, sans maturité)."""
    out = []
    for r in lignes:
        out.append({
            "etat_question": r.get("etat_question", "active"), "id": r["question_id"], "titre": r["question"], "domaine": dom_de.get(r["thematique"], ""),
            "problematique": r["thematique"], "liees": multi(r["thematiques_liees"]),
            "pico": {"population": r["population"], "intervention": r["intervention"], "comparateur": r["comparateur"]},
            "origine": r["origine_question"], "source": r["source_question"], "parent": r.get("question_parent", ""),
            "hors_rea": r.get("hors_reanimation") == "oui", "ajoutee_le": r.get("ajoutee_le", ""), "ajoutee_par": r.get("ajoutee_par", "")})
    return out


def taxonomie_publiee(tax):
    """Retire les thématiques supprimées ou fusionnées (elles restent dans le fichier pour le journal)."""
    for d in tax["domaines"]:
        d["problematiques"] = [p for p in d["problematiques"] if str(p.get("etat", "active")) in ("active", "provisoire")]
    return tax


def main():
    from schema_base import check
    if check():
        raise SystemExit("Construction arrêtée : corriger la base avant de générer le site.")
    tax = yaml.safe_load(open(os.path.join(CONFIG_DIR, "taxonomie.yaml"), encoding="utf-8"))
    dom_de = {p["code"]: d["code"] for d in tax["domaines"] for p in d["problematiques"]}
    lignes = lire("questions")
    qmap={r['question_id']:r for r in lignes}
    aliases={q['question_id']:canonical_id(q['question_id'],qmap) for q in lignes if q.get('etat_question')=='fusionnee'}
    avec_pub = {aliases.get(l['question_id'],l['question_id']) for l in lire("publication_question")}
    lignes=[q for q in lignes if q.get('etat_question') not in ('fusionnee','abandonnee')]
    a_ranger = [{"etat_question": r.get("etat_question", "active"), "id": r["question_id"], "titre": r["question"], "ajoutee_le": r.get("ajoutee_le", ""),
                 "ajoutee_par": r.get("ajoutee_par", "")} for r in lignes if not r["thematique"]]
    lignes = [r for r in lignes if r["thematique"]]   # « à ranger » : hors carte jusqu'au passage du panel
    registry_path = os.path.join(ROOT, "content", "registre", "latest.json")
    registre = {}
    if os.path.exists(registry_path):
        with open(registry_path, encoding="utf-8") as f:
            registre = json.load(f).get("essais", {})
    qs = questions_depuis_csv(dom_de, [r for r in lignes if r["question_id"] in avec_pub], registre)
    props = propositions(dom_de, [r for r in lignes if r["question_id"] not in avec_pub])
    enonces={x['enonce_id']:x for x in lire('enonces')}
    pubs={x['pub_id']:x for x in lire('publications')}
    candidates={}
    all_candidates=lire('liens_candidats')
    bibliography=bibliography_for_site(lire('bibliographie_question'),pubs,all_candidates,lire('publication_question'),aliases)
    for c in all_candidates:
        if c['etat'] not in ('propose','a_reexaminer'): continue
        p=pubs[c['pub_id']]
        if p['statut_tri']=='exclu': continue
        candidates.setdefault(aliases.get(c['question_id'],c['question_id']),[]).append({
            **c,'titre':p['titre'],'pmid':p['pmid'],'doi':p['doi'],
            'evaluation_pico':json.loads(c['evaluation_pico']),'preuves':json.loads(c['preuves'])})
    source_map={}
    pico_map={}
    pico_path=os.path.join(ROOT,'content','pico','latest.json')
    if os.path.exists(pico_path):
        for analysis in json.load(open(pico_path,encoding='utf-8')).get('analyses',[]):
            p=pubs.get(analysis['pub_id'])
            if p:
                pico_map.setdefault(analysis['question_id'],[]).append({
                    'pub_id':p['pub_id'],'titre':p['titre'],'pmid':p['pmid'],'doi':p['doi'],
                    'decision':analysis['decision'],'date':analysis['date'],
                    'lecture':analysis['premiere_lecture'],
                    'contre_lecture':analysis.get('contre_lecture'),
                    'texte_integral':analysis.get('texte_integral','')})
    for src in lire('question_sources'):
        source_map.setdefault(aliases.get(src['question_id'],src['question_id']),[]).append({**src,'enonce':enonces.get(src['enonce_id'])})
    dossier_data=dossier_tables()
    for q in qs+props:
        q['lectures_pico']=pico_map.get(q['id'],[])
        q['bibliographie_source']=bibliography.get(q['id'],[])
        documented={p['pub_id'] for p in q['bibliographie_source']}
        q['candidats_publications']=sorted([c for c in candidates.get(q['id'],[]) if c['pub_id'] not in documented],key=lambda c:-float(c['score']))
        q['sources_question']=source_map.get(q['id'],[])
        q['dossier']=dossier_for_site(q['id'],dossier_data)
        q['corpus']=question_corpus(q['id'],dossier_data)
        q['recommandations_documentaires']=question_recommandations(q)
    tax = taxonomie_publiee(tax)
    veille = None
    vp = os.path.join(VEILLE_DIR, "latest.json")
    if os.path.exists(vp):
        veille = json.load(open(vp, encoding="utf-8"))
    site = {}
    sp = os.path.join(CONFIG_DIR, "site.yaml")
    if os.path.exists(sp):
        site = yaml.safe_load(open(sp, encoding="utf-8")) or {}
    data = {"genere_le": dt.date.today().isoformat(), "site": site, "taxonomie": tax, "questions": qs,
            "alias_questions": aliases, "propositions": props, "a_ranger": a_ranger, "veille": veille, "decisions": decisions_en_vigueur()}
    data['publications']=publication_catalogue(dossier_data)
    citations_path=Path(ROOT)/'content/citations/latest.json'
    if citations_path.exists():
        from lib_identite_publications import canonical_graph
        citations=canonical_graph(json.loads(citations_path.read_text()))
        data['citations_publications']={'date':citations['date'], 'couverture':citations['couverture'],
            'liens':[{'citant':e['citant'],'cite':e['cite'],
                      'sources':sorted({p.get('source','source non précisée') for p in e.get('preuves',[])}),
                      'preuves':[{'source':p.get('source',''), 'texte':p.get('texte',''),
                                  'question_id':p.get('question_id',''),
                                  'passages':[{k:v for k,v in quote.items() if k in ('document','passage','section','enonce','ligne')}
                                              for quote in p.get('preuves',[]) if isinstance(quote,dict) and quote.get('passage')]}
                                 for p in e.get('preuves',[])]}
                     for e in citations['liens']],
            'references_non_resolues':len(citations['non_resolues'])}
    data['bibliometrie_publications']={row['pub_id']:row for row in lire('bibliometrie')}
    js = json.dumps(data, ensure_ascii=False, default=str)
    os.makedirs(os.path.join(SITE_DIR, "assets"), exist_ok=True)
    os.makedirs(os.path.join(SITE_DIR, "data"), exist_ok=True)
    shutil.copyfile(os.path.join(SRC_DIR, "index.html"), os.path.join(SITE_DIR, "index.html"))
    shutil.copyfile(os.path.join(SRC_DIR, "developpeur.html"), os.path.join(SITE_DIR, "developpeur.html"))
    from lib_dashboard import dashboard
    developer_json = json.dumps(dashboard(), ensure_ascii=False, default=str)
    Path(SITE_DIR, "data", "developpeur.json").write_text(developer_json, encoding="utf-8")
    Path(SITE_DIR, "data", "developpeur.js").write_text("window.ATLAS_DEV = " + developer_json.replace("</", "<\\/") + ";\n", encoding="utf-8")
    from lib_analytics import export as export_analytics
    export_analytics(Path(SITE_DIR) / "data" / "analyses")
    shutil.copytree(Path(SRC_DIR) / "vendor", Path(SITE_DIR) / "assets" / "vendor", dirs_exist_ok=True)
    for f in ("app.css", "question.js", "app.js", "developpeur.js", "analyse.js"):
        shutil.copyfile(os.path.join(SRC_DIR, f), os.path.join(SITE_DIR, "assets", f))
    with open(os.path.join(SITE_DIR, "data", "atlas.json"), "w", encoding="utf-8") as f:
        f.write(js)
    with open(os.path.join(SITE_DIR, "data", "atlas.js"), "w", encoding="utf-8") as f:
        f.write("window.ATLAS_DATA = " + js.replace("</", "<\\/") + ";\n")
    open(os.path.join(SITE_DIR, ".nojekyll"), "w").close()
    n_them = sum(len(d["problematiques"]) for d in tax["domaines"])
    mism = [q["id"] for q in qs if q.get("statut_calcule") and q["statut_calcule"] != q.get("statut")]
    print("%d domaines, %d thématiques, %d questions avec publications, %d sans publication%s -> %s" % (
        len(tax["domaines"]), n_them, len(qs), len(props), ", %d à ranger" % len(a_ranger) if a_ranger else "",
        os.path.join(SITE_DIR, "index.html")))
    if mism:
        print("Écarts statut proposé / grille :", ", ".join(mism))


if __name__ == "__main__":
    from lib_execution import database_lock
    with database_lock():
        main()
