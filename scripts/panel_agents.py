#!/usr/bin/env python3
"""Panel de trois agents qui organisent les questions (note DEV/05 § 9, décidé le 17/12/2026).

    /usr/bin/python3 scripts/panel_agents.py              # aperçu : propositions + votes, rapport, rien n'est écrit
    /usr/bin/python3 scripts/panel_agents.py --appliquer  # applique les décisions adoptées (questions.csv,
                                                          # taxonomie.yaml, decisions.csv)
    Options : --questions ID,ID  (ne soumettre que ces questions, ex. après un ajout) ; --reprendre (réutilise
    les réponses du jour déjà obtenues dans data/propositions/panel_AAAA-MM-JJ.json).

Les agents (même modèle, profil Hermes ICU_PANEL, défaut « cartographe » ; consignes différentes), inspirés des
« lumpers » et « splitters » des taxonomistes et de Cochrane (Handbook, chap. 2, § 2.3.2) :
  A. Rassembleur : thématiques larges (« un réanimateur chercherait-il ces questions au même endroit ? »).
  B. Délimiteur  : thématiques nettes et homogènes ; seul responsable des TYPES (diagnostic, traitement,
                   organisation, situation) ; garant de la règle D2.
  C. Décomposeur : une seule décision déclinée (population, source, dose, délai) → question parent ; doublons.
Tour 1, à l'aveugle : chaque agent propose ses modifications (JSON) sans voir les autres.
Tour 2, vote : toutes les propositions, anonymisées et regroupées en scrutins, sont soumises aux trois agents ;
chaque scrutin offre toujours « statu quo ». Majorité (2 voix sur 3) → appliqué ; sinon rien ne change et le
scrutin va dans la liste « à arbitrer » du développeur. Défaire une décision de l'utilisateur : appliqué mais
marqué en conflit (colonne conflit = id de sa décision).
"""
import csv
import datetime
import json
import os
import re
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib_liens import ajouter_decisions, lire_decisions  # noqa: E402

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QCSV = os.path.join(RACINE, "data", "questions.csv")
TAXO = os.path.join(RACINE, "config", "taxonomie.yaml")
PROP = os.path.join(RACINE, "data", "propositions")
PROFIL = os.environ.get("ICU_PANEL", "cartographe")
JOUR = datetime.date.today().isoformat()

COMMUN = """Tu fais partie du panel de trois agents qui organise ICU Atlas, carte des preuves en réanimation adulte :
DOMAINE → THÉMATIQUE → QUESTION (une question = une décision clinique au format PICO).
Règles communes :
- Règle D2 : une question est RANGÉE dans UNE thématique, celle de la DÉCISION (traitement, examen, organisation dont elle
  parle), pas celle de la population ; elle peut être LIÉE à d'autres thématiques (souvent la situation : sepsis, SDRA…).
- Types de thématiques : situation (syndrome : ce que le patient a), diagnostic (examens, biomarqueurs, scores, pronostic),
  traitement (médicaments, techniques, ventilation, stratégies, surveillance), organisation (soins, parcours, fin de vie, suivi).
  Une situation ne garde que les décisions propres à ce syndrome sans thématique de décision adaptée.
- Question parent : réunit les VARIANTES d'une seule et même décision (même intervention et même comparateur, population,
  source ou délai différents). Une thématique réunit des décisions DIFFÉRENTES.
- Le statu quo est le choix par défaut : ne propose une modification que si elle améliore nettement la carte pour un
  réanimateur. Une nouvelle thématique demande au moins 3 questions. N'invente aucun code : utilise ceux de la liste.
"""

ROLES = {
    "A": ("Rassembleur", """Ton rôle : RASSEMBLEUR (« lumper »). Tu cherches des thématiques LARGES et peu nombreuses : un réanimateur
chercherait-il ces questions au même endroit ? Tu acceptes des PICO un peu différents dans une même famille de décision ou
un même objectif clinique. Tu vises la lisibilité (environ 6 à 8 thématiques par domaine) : tu proposes de fusionner les
thématiques trop proches et tu refuses les micro-thématiques (moins de 3 questions)."""),
    "B": ("Délimiteur", """Ton rôle : DÉLIMITEUR (« splitter »). Tu veux des thématiques NETTES : chacune doit pouvoir se décrire en une
phrase (quelles questions y entrent, lesquelles n'y entrent pas). Tu proposes de scinder (créer une thématique) quand des
interventions sont trop différentes pour que leurs preuves se lisent ensemble (« des pommes et des oranges »), de ranger
ailleurs une question mal placée, de renommer un nom flou. Tu es le SEUL responsable des TYPES : vérifie que le type de
chaque thématique correspond aux décisions qui y sont rangées, et que chaque question est rangée dans une thématique du type
de sa décision (règle D2)."""),
    "C": ("Décomposeur", """Ton rôle : DÉCOMPOSEUR. Pour chaque groupe de questions proches, tu te demandes : est-ce plusieurs décisions,
ou UNE seule déclinée selon la population, la recommandation source, la dose ou le délai ? Une seule → question parent
(plutôt qu'une thématique). Tu repères les doublons entre recommandations (même question chez SSC et ESICM) et les
variantes rattachées à tort à une question parent (à détacher)."""),
}

FORMAT_T1 = """Réponds UNIQUEMENT par un objet JSON, sans texte autour : {"operations": [ ... ]}, chaque opération ayant un champ
"raison" (15 mots max). Opérations possibles (ne liste que des CHANGEMENTS par rapport à l'état actuel) :
{"op":"ranger","question":"ID","thematique":"CODE"}
{"op":"relier","question":"ID","thematique":"CODE"}            {"op":"denouer","question":"ID","thematique":"CODE"}
{"op":"creer_thematique","domaine":"DOM","type":"…","court":"nom court","nom":"nom complet","ranger":["ID",…],"relier":["ID",…]}
{"op":"question_parent","titre":"énoncé sans la population","variantes":["ID",…]}
{"op":"detacher_parent","question":"ID"}
{"op":"fusionner","absorbee":"CODE","dans":"CODE"}
{"op":"renommer","thematique":"CODE","court":"…","nom":"…"}
{"op":"changer_type","thematique":"CODE","type":"…"}
{"op":"supprimer","thematique":"CODE"}   (seulement une thématique sans aucune question)
Si rien ne mérite d'être changé : {"operations": []}.
"""

FORMAT_T2 = """Tour 2 : VOTE. Voici les scrutins issus des propositions des trois agents (anonymisées ; tu peux y retrouver les
tiennes). Pour chaque scrutin, choisis UNE option parmi celles proposées (« statu_quo » = ne rien changer), selon ton rôle
et les règles communes. Réponds UNIQUEMENT par un objet JSON : {"<id du scrutin>": {"choix": "<clé de l'option>", "raison": "<10 mots max>"}, …}
pour TOUS les scrutins.
"""


def lire_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, delimiter=";")
        return rd.fieldnames, [{k: (v or "") for k, v in r.items()} for r in rd]


def etat():
    tax = yaml.safe_load(open(TAXO, encoding="utf-8"))
    themes = {p["code"]: dict(p, domaine=d["code"]) for d in tax["domaines"] for p in d["problematiques"]
              if str(p.get("etat", "active")) in ("active", "provisoire")}
    _, qs = lire_csv(QCSV)
    return tax, themes, qs


def contexte(tax, themes, qs, cibles):
    """Texte commun soumis aux agents : taxonomie (avec effectifs) et questions."""
    n = {c: sum(1 for q in qs if q["thematique"] == c) for c in themes}
    t = ["## Domaines et thématiques (code | nom court | type | questions rangées | nom complet)"]
    for d in tax["domaines"]:
        t.append("### %s : %s" % (d["code"], d["nom"]))
        for p in d["problematiques"]:
            if p["code"] in themes:
                t.append("%s | %s | %s | %d | %s" % (p["code"], p["court"], p["type"], n[p["code"]], p.get("nom", "")))
    t.append("\n## Questions (ID | énoncé | rangée dans | liées | question parent | P | I | C)%s" % (
        "" if not cibles else " — seules les questions marquées * sont à examiner ; les autres donnent le contexte"))
    for q in qs:
        t.append("%s%s | %s | %s | %s | %s | P : %s | I : %s | C : %s" % (
            "*" if cibles and q["question_id"] in cibles else "", q["question_id"], q["question"], q["thematique"],
            q["thematiques_liees"] or "-", q["question_parent"] or "-", q["population"], q["intervention"], q["comparateur"]))
    return "\n".join(t)


def appel(nom, consigne):
    """Un appel Hermes en une fois ; renvoie l'objet JSON de la réponse (ou {} après deux échecs)."""
    d = os.path.join(PROP, ".agent")
    os.makedirs(d, exist_ok=True)
    pf = os.path.join(d, "consigne_%s.txt" % nom)
    open(pf, "w", encoding="utf-8").write(consigne)
    for essai in range(2):
        r = subprocess.run(["hermes", "-p", PROFIL, "chat", "-Q", "--query-file", pf, "--in", d, "--max-turns", "3"],
                           capture_output=True, text=True, timeout=1500)
        txt = r.stdout.split("\nsession_id:")[0]
        a, b = txt.find("{"), txt.rfind("}")
        try:
            return json.loads(txt[a:b + 1])
        except ValueError:
            print("  ! %s : réponse illisible (essai %d)" % (nom, essai + 1))
    return {}


def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in s if unicodedata.category(c) != "Mn")).strip("-")


def scrutins(props, themes, idx):
    """Regroupe les propositions des 3 agents en scrutins à options (toujours statu_quo)."""
    S = {}

    def ajoute(cle, quoi, option_cle, option, auteur):
        s = S.setdefault(cle, {"quoi": quoi, "options": {"statu_quo": {"libelle": "ne rien changer"}}, "auteurs": {}})
        if option_cle not in s["options"]:
            s["options"][option_cle] = option
        s["auteurs"].setdefault(option_cle, []).append(auteur)

    for a, ops in props.items():
        for o in ops:
            k = o.get("op")
            try:
                if k == "ranger" and o["question"] in idx and o["thematique"] in themes and o["thematique"] != idx[o["question"]]["thematique"]:
                    ajoute("ranger:" + o["question"], "Thématique de rangement de %s « %s » (actuelle : %s)" % (
                        o["question"], idx[o["question"]]["question"], idx[o["question"]]["thematique"]),
                        o["thematique"], {"op": o, "libelle": "ranger dans %s (%s)" % (o["thematique"], themes[o["thematique"]]["court"])}, a)
                elif k in ("relier", "denouer") and o["question"] in idx and o["thematique"] in themes:
                    ajoute("%s:%s:%s" % (k, o["question"], o["thematique"]), "%s %s à %s" % (k, o["question"], o["thematique"]),
                           "oui", {"op": o, "libelle": "%s %s ↔ %s" % (k, o["question"], themes[o["thematique"]]["court"])}, a)
                elif k == "creer_thematique" and o.get("ranger"):
                    membres = sorted(set(x for x in o.get("ranger", []) if x in idx))
                    if len(membres) < 3:
                        continue
                    ajoute("creer:" + ",".join(membres), "Nouvelle thématique pour %s" % ", ".join(membres),
                           norm(o.get("court")), {"op": o, "libelle": "créer « %s » (%s, %s) : %s" % (
                               o.get("court"), o.get("domaine"), o.get("type"), o.get("nom"))}, a)
                elif k == "question_parent":
                    v = sorted(set(x for x in o.get("variantes", []) if x in idx))
                    if len(v) < 2:
                        continue
                    ajoute("parent:" + ",".join(v), "Question parent pour %s" % ", ".join(v), "oui",
                           {"op": o, "libelle": "question parent « %s »" % o.get("titre")}, a)
                elif k == "detacher_parent" and idx.get(o["question"], {}).get("question_parent"):
                    ajoute("detacher:" + o["question"], "Détacher %s de %s" % (o["question"], idx[o["question"]]["question_parent"]),
                           "oui", {"op": o, "libelle": "détacher"}, a)
                elif k == "fusionner" and o["absorbee"] in themes and o["dans"] in themes and o["absorbee"] != o["dans"]:
                    ajoute("fusion:" + ",".join(sorted([o["absorbee"], o["dans"]])), "Fusionner %s et %s" % (o["absorbee"], o["dans"]),
                           o["absorbee"] + ">" + o["dans"], {"op": o, "libelle": "fusionner %s dans %s" % (o["absorbee"], o["dans"])}, a)
                elif k == "renommer" and o["thematique"] in themes:
                    ajoute("renommer:" + o["thematique"], "Nom de %s (actuel : « %s »)" % (o["thematique"], themes[o["thematique"]].get("nom")),
                           norm(o.get("court")) + "|" + norm(o.get("nom")), {"op": o, "libelle": "« %s » / « %s »" % (o.get("court"), o.get("nom"))}, a)
                elif k == "changer_type" and o["thematique"] in themes and o.get("type") != themes[o["thematique"]]["type"]:
                    ajoute("type:" + o["thematique"], "Type de %s (actuel : %s)" % (o["thematique"], themes[o["thematique"]]["type"]),
                           o["type"], {"op": o, "libelle": "type %s" % o["type"]}, a)
                elif k == "supprimer" and o["thematique"] in themes:
                    ajoute("supprimer:" + o["thematique"], "Supprimer %s" % o["thematique"], "oui", {"op": o, "libelle": "supprimer"}, a)
            except (KeyError, TypeError):
                continue
    for i, (cle, s) in enumerate(sorted(S.items()), start=1):
        s["id"], s["cle"] = "S%d" % i, cle
    return {s["id"]: s for s in S.values()}


def depouiller(S, votes):
    for sid, s in S.items():
        bul = {a: (votes.get(a, {}).get(sid) or {}) for a in "ABC"}
        choix = {a: (b.get("choix") if b.get("choix") in s["options"] else None) for a, b in bul.items()}
        cpt = {}
        for c in choix.values():
            if c:
                cpt[c] = cpt.get(c, 0) + 1
        gagnant = max(cpt, key=lambda c: (cpt[c], c == "statu_quo")) if cpt else "statu_quo"
        s["choix"], s["raisons"] = choix, {a: b.get("raison", "") for a, b in bul.items()}
        s["resultat"] = gagnant if cpt.get(gagnant, 0) >= 2 else "statu_quo"
        s["a_arbitrer"] = cpt.get(gagnant, 0) < 2
        s["vote"] = " ".join("%s:%s" % (a, choix[a] or "—") for a in "ABC")


# ---------------------------------------------------------------- application

def slug(s, n=8):
    return norm(s).replace("-", "").upper()[:n] or "NOUV"


def appliquer(S, tax, themes, qs):
    entetes, rows = lire_csv(QCSV)
    idx = {r["question_id"]: r for r in rows}
    L = open(TAXO, encoding="utf-8").read().split("\n")
    dec, vus = [], set()
    user = {}
    for d in lire_decisions():
        if d.get("par") == "utilisateur" and d.get("objet") == "question" and d.get("statut") != "annulee":
            user[(d["objet_id"], d.get("apres") or d.get("avant"))] = d
            user.setdefault((d["objet_id"], "*rangement"), d) if d["action"] == "ranger" else None

    def log(objet, oid, action, avant, apres, s, conflit="", commentaire=""):
        dec.append({"objet": objet, "objet_id": oid, "action": action, "avant": avant, "apres": apres, "par": "agent",
                    "vote": s["vote"], "conflit": conflit, "source": "panel_agents.py %s" % s["id"], "commentaire": commentaire})

    def ligne_theme(code):
        return next(i for i, l in enumerate(L) if re.search(r"\{code: %s," % re.escape(code), l))

    def champ_yaml(code, champ, valeur):
        i = ligne_theme(code)
        v = '"%s"' % valeur.replace('"', "'") if champ in ("nom", "court") else valeur
        if re.search(r"\b%s: " % champ, L[i]):
            L[i] = re.sub(r'\b%s: ("[^"]*"|[^,}]*)' % champ, "%s: %s" % (champ, v.replace("\\", "\\\\")), L[i], count=1)
        else:
            L[i] = L[i].rstrip().rstrip("}") + ", %s: %s}" % (champ, v)

    def ranger(qid, th, s, liees_ajout=()):
        r = idx[qid]
        av = r["thematique"]
        conflit = ""
        u = user.get((qid, "*rangement"))
        if u and u.get("apres") == av:
            conflit = u["id"]
        liees = [x for x in r["thematiques_liees"].split("|") if x and x != th]
        if av and av != th and av not in liees:
            liees.append(av)
        for x in liees_ajout:
            if x != th and x not in liees:
                liees.append(x)
        r["thematique"], r["thematiques_liees"] = th, "|".join(liees)
        log("question", qid, "ranger", av, th, s, conflit)

    ordre = ["type:", "renommer:", "fusion:", "supprimer:", "creer:", "parent:", "detacher:", "ranger:", "relier:", "denouer:"]
    adoptes = sorted([s for s in S.values() if s["resultat"] != "statu_quo"],
                     key=lambda s: next(i for i, p in enumerate(ordre) if s["cle"].startswith(p)))
    nouveaux = {}
    for s in adoptes:
        o = s["options"][s["resultat"]]["op"]
        k = o["op"]
        if k == "changer_type":
            log("thematique", o["thematique"], "changer_type", themes[o["thematique"]]["type"], o["type"], s)
            champ_yaml(o["thematique"], "type", o["type"])
        elif k == "renommer":
            t = o["thematique"]
            if o.get("nom"):
                log("thematique", t, "renommer", themes[t].get("nom", ""), o["nom"], s,
                    commentaire="nom court : %s → %s" % (themes[t].get("court", ""), o.get("court") or themes[t].get("court", "")))
                champ_yaml(t, "nom", o["nom"])
            elif o.get("court"):
                log("thematique", t, "renommer", themes[t].get("court", ""), o["court"], s, commentaire="nom court")
            if o.get("court"):
                champ_yaml(t, "court", o["court"])
        elif k == "fusionner":
            a, b = o["absorbee"], o["dans"]
            for r in rows:
                if r["thematique"] == a:
                    ranger(r["question_id"], b, s)
                ls = [b if x == a else x for x in r["thematiques_liees"].split("|") if x]
                r["thematiques_liees"] = "|".join(x for i, x in enumerate(ls) if x != r["thematique"] and x not in ls[:i])
            champ_yaml(a, "etat", "fusionnee:" + b)
            log("thematique", a, "fusionner", "", b, s)
        elif k == "supprimer":
            t = o["thematique"]
            if any(r["thematique"] == t or t in r["thematiques_liees"].split("|") for r in rows):
                s["note"] = "non supprimée : contient encore des questions"
                continue
            champ_yaml(t, "etat", "supprimee")
            log("thematique", t, "supprimer", "", "", s)
        elif k == "creer_thematique":
            dom = o.get("domaine")
            doms = {d["code"] for d in tax["domaines"]}
            if dom not in doms or o.get("type") not in [x["code"] for x in tax["types"]]:
                s["note"] = "domaine ou type inconnu : non créée"
                continue
            code, n = "%s-%s" % (dom, slug(o.get("court", ""))), 2
            base = code
            while code in themes or code in nouveaux.values():
                code, n = "%s%d" % (base, n), n + 1
            nouveaux[s["id"]] = code
            debut = next(i for i, l in enumerate(L) if l.strip() == "- code: %s" % dom)
            fin = debut + 1
            while fin < len(L) and not L[fin].startswith("  - code:"):
                fin += 1
            dernier = max(i for i in range(debut, fin) if L[i].startswith("      - {code:"))
            L.insert(dernier + 1, '      - {code: %s, type: %s, nom: "%s", court: "%s", origine: automatique, creee_le: %s}' % (
                code, o["type"], o.get("nom", o["court"]).replace('"', "'"), o["court"].replace('"', "'"), JOUR))
            themes[code] = {"code": code, "type": o["type"], "court": o["court"], "nom": o.get("nom", ""), "domaine": dom}
            log("thematique", code, "creer_thematique", "", "", s, commentaire=o["court"])
            for q in o.get("ranger", []):
                if q in idx and q not in vus:
                    ranger(q, code, s)
                    vus.add(q)
            for q in o.get("relier", []):
                if q in idx and code not in idx[q]["thematiques_liees"].split("|") and idx[q]["thematique"] != code:
                    idx[q]["thematiques_liees"] = "|".join(x for x in idx[q]["thematiques_liees"].split("|") + [code] if x)
                    log("question", q, "relier", "", code, s)
        elif k == "question_parent":
            v = [x for x in o["variantes"] if x in idx]
            pid = "PQ-" + re.sub(r"[a-z]$", "", v[0])
            while pid in idx:
                pid += "b"
            homes = [idx[x]["thematique"] for x in v]
            home = max(homes, key=lambda h: (homes.count(h), -homes.index(h)))
            liees = []
            for x in v:
                for t in [idx[x]["thematique"]] + [y for y in idx[x]["thematiques_liees"].split("|") if y]:
                    if t != home and t not in liees:
                        liees.append(t)
            pops = []
            for x in v:
                if idx[x]["population"] not in pops:
                    pops.append(idx[x]["population"])
            nr = {k2: "" for k2 in entetes}
            nr.update({"question_id": pid, "question": o.get("titre") or idx[v[0]]["question"], "thematique": home,
                       "thematiques_liees": "|".join(liees), "population": " / ".join(pops),
                       "intervention": idx[v[0]]["intervention"], "comparateur": idx[v[0]]["comparateur"],
                       "source_question": "Question parent créée par le panel d'agents : " + ", ".join(v),
                       "origine_question": "regroupement", "ajoutee_le": JOUR, "ajoutee_par": "automatique",
                       "hors_reanimation": "oui" if all(idx[x]["hors_reanimation"] == "oui" for x in v) else ""})
            rows.insert(rows.index(idx[v[0]]), nr)
            idx[pid] = nr
            log("question", pid, "creer_parent", "", "|".join(v), s, commentaire=nr["question"])
            for x in v:
                av = idx[x]["question_parent"]
                idx[x]["question_parent"] = pid
                log("question", x, "rattacher_parent", av, pid, s)
        elif k == "detacher_parent":
            x = o["question"]
            log("question", x, "detacher_parent", idx[x]["question_parent"], "", s)
            idx[x]["question_parent"] = ""
        elif k == "ranger" and o["question"] not in vus:
            ranger(o["question"], o["thematique"], s)
            vus.add(o["question"])
        elif k == "relier":
            r = idx[o["question"]]
            if o["thematique"] != r["thematique"] and o["thematique"] not in r["thematiques_liees"].split("|"):
                r["thematiques_liees"] = "|".join(x for x in r["thematiques_liees"].split("|") + [o["thematique"]] if x)
                log("question", o["question"], "relier", "", o["thematique"], s)
        elif k == "denouer":
            r = idx[o["question"]]
            if o["thematique"] in r["thematiques_liees"].split("|"):
                u = user.get((o["question"], o["thematique"]))
                r["thematiques_liees"] = "|".join(x for x in r["thematiques_liees"].split("|") if x and x != o["thematique"])
                log("question", o["question"], "denouer", o["thematique"], "", s, u["id"] if u and u["action"] == "relier" else "")
    # questions parent dont les variantes ont changé de thématique : rangement recalculé (majorité des variantes)
    for p in [r for r in rows if r["origine_question"] == "regroupement"]:
        kids = [r for r in rows if r["question_parent"] == p["question_id"]]
        if kids:
            homes = [k["thematique"] for k in kids]
            p["thematique"] = max(homes, key=lambda h: (homes.count(h), -homes.index(h)))
    open(TAXO, "w", encoding="utf-8").write("\n".join(L))
    with open(QCSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=entetes, delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    ajouter_decisions(dec)
    return dec


# ---------------------------------------------------------------- programme

def main():
    tax, themes, qs = etat()
    idx = {q["question_id"]: q for q in qs}
    cibles = set()
    for i, a in enumerate(sys.argv):
        if a == "--questions" and i + 1 < len(sys.argv):
            cibles = set(sys.argv[i + 1].split(","))
    os.makedirs(PROP, exist_ok=True)
    fj = os.path.join(PROP, "panel_%s.json" % JOUR)
    memo = json.load(open(fj, encoding="utf-8")) if os.path.exists(fj) and "--reprendre" in sys.argv else {}
    ctx = contexte(tax, themes, qs, cibles)

    if "props" not in memo:
        print("Tour 1 (à l'aveugle) : 3 agents en parallèle…")
        with ThreadPoolExecutor(3) as ex:
            res = dict(zip("ABC", ex.map(lambda a: appel("T1_" + a, COMMUN + "\n" + ROLES[a][1] + "\n\n" + ctx + "\n\n" + FORMAT_T1), "ABC")))
        memo["props"] = {a: r.get("operations", []) for a, r in res.items()}
        json.dump(memo, open(fj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    S = scrutins(memo["props"], themes, idx)
    print("  propositions : %s → %d scrutins" % (", ".join("%s %d" % (a, len(v)) for a, v in memo["props"].items()), len(S)))

    if S and "votes" not in memo:
        bulletin = "\n".join("%s | %s | options : %s" % (sid, s["quoi"], " ; ".join(
            "%s = %s" % (k, v["libelle"]) for k, v in s["options"].items())) for sid, s in S.items())
        print("Tour 2 (vote) : 3 agents en parallèle…")
        with ThreadPoolExecutor(3) as ex:
            res = dict(zip("ABC", ex.map(lambda a: appel("T2_" + a, COMMUN + "\n" + ROLES[a][1] + "\n\n" + ctx + "\n\n" + FORMAT_T2 + "\n## Scrutins\n" + bulletin), "ABC")))
        memo["votes"] = res
        json.dump(memo, open(fj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    depouiller(S, memo.get("votes", {}))

    adoptes = [s for s in S.values() if s["resultat"] != "statu_quo"]
    arb = [s for s in S.values() if s["a_arbitrer"]]
    R = ["# Panel de trois agents : %s" % JOUR, "",
         "Rassembleur (A), Délimiteur (B), Décomposeur (C) ; tour 1 à l'aveugle, tour 2 vote. Propositions : %s. "
         "%d scrutins : **%d adoptés**, %d statu quo, dont **%d à arbitrer** (pas de majorité)." % (
             ", ".join("%s %d" % (a, len(v)) for a, v in memo["props"].items()), len(S), len(adoptes), len(S) - len(adoptes), len(arb)), ""]
    for titre, liste in (("Adoptés", adoptes), ("À arbitrer (aucune majorité : rien n'est changé)", arb),
                         ("Rejetés (statu quo majoritaire)", [s for s in S.values() if s["resultat"] == "statu_quo" and not s["a_arbitrer"]])):
        R += ["## %s (%d)" % (titre, len(liste)), "", "| Scrutin | Objet | Résultat | Votes A / B / C | Raisons |", "|---|---|---|---|---|"]
        for s in liste:
            R.append("| %s | %s | %s | %s | %s |" % (s["id"], s["quoi"].replace("|", "/"), s["options"][s["resultat"]]["libelle"].replace("|", "/"),
                     " / ".join(s["choix"][a] or "—" for a in "ABC"), " · ".join("%s : %s" % (a, s["raisons"][a]) for a in "ABC" if s["raisons"][a]).replace("|", "/")))
        R.append("")
    out = os.path.join(PROP, "panel_%s.md" % JOUR)
    if "--appliquer" in sys.argv:
        dec = appliquer(S, tax, themes, qs)
        R.insert(3, "**Appliqué** : %d décision(s) ajoutée(s) à `data/decisions.csv` (par = agent).\n" % len(dec))
        print("✓ appliqué : %d décision(s) dans data/decisions.csv" % len(dec))
    open(out, "w", encoding="utf-8").write("\n".join(R) + "\n")
    print("%d scrutins : %d adoptés, %d à arbitrer. Rapport : %s" % (len(S), len(adoptes), len(arb), os.path.relpath(out, RACINE)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
