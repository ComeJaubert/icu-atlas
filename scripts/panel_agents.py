#!/usr/bin/env python3
"""Panel de trois agents qui organisent les questions (note DEV/05 § 9, décidé le 17/12/2026).

    /usr/bin/python3 scripts/panel_agents.py              # aperçu : propositions + votes, rapport, rien n'est écrit
    /usr/bin/python3 scripts/panel_agents.py --appliquer  # applique les décisions adoptées (questions.csv,
                                                          # taxonomie.yaml, decisions.csv)
    Options : --questions ID,ID  (questions à examiner en priorité, ex. après un ajout) ; --passes N (nombre de
    tours 1 par agent, défaut 2, propositions réunies avant le vote) ; --reprendre (réutilise les réponses du
    dernier passage du jour, data/propositions/panel_AAAA-MM-JJ_HHMM.json).

Nouvelles questions : une question sans thématique (« à ranger », ajoutée par scripts/ajouter_questions.py)
est toujours examinée. Chaque agent DOIT la ranger : thématique existante, nouvelle thématique (créée
« provisoire », active dès 3 questions rangées) ou variante d'une question existante (question parent).
Son scrutin n'a pas d'option statu quo.

Vote (règle unique, 17/12) : une modification n'est appliquée que si les 3 agents choisissent la même option.
À 2 voix sur 3 (ou nouvelle question sans unanimité) : tour 3 de conciliation (chaque agent voit les options, les
votes et les raisons, et peut proposer un intermédiaire), puis tour 4, second vote ; toujours sans unanimité, l'avis
de la majorité (2 sur 3) l'emporte, sauf s'il déferait une décision de l'utilisateur (unanimité requise) ; sans
majorité (3 avis différents), rien ne change (listé « à arbitrer »). Seule exception : une nouvelle question doit
être rangée ; sans unanimité, choix majoritaire (à défaut celui du Délimiteur) appliqué, conflit = vote_echoue,
« à arbitrer ».

Stabilité (17/12, après deux passages qui défaisaient ce qui venait d'être décidé) :
  1. Mémoire : la consigne liste les décisions en vigueur (utilisateur, panel) avec leurs raisons, et les propositions
     rejetées depuis moins de 90 jours (data/propositions/memoire_panel.csv, écrite à chaque passage appliqué).
  2. Inertie : défaire une décision du panel encore en vigueur, ou reprendre une proposition rejetée récemment, exige
     l'unanimité dès le tour 2, sans conciliation.
  3. Renommage seulement si des questions sont entrées dans la thématique ou en sont sorties depuis son dernier nom
     (historique, ou changement adopté dans le même passage).
  4. Une option proposée par un seul agent au tour 1 n'est pas soumise au vote (sauf rangement d'une nouvelle question).

Les agents (même modèle, profil Hermes ICU_PANEL, défaut « cartographe » ; consignes différentes), inspirés des
« lumpers » et « splitters » des taxonomistes et de Cochrane (Handbook, chap. 2, § 2.3.2) :
  A. Rassembleur : thématiques larges (« un réanimateur chercherait-il ces questions au même endroit ? »).
  B. Délimiteur  : thématiques nettes et homogènes ; seul responsable des TYPES (diagnostic, traitement,
                   organisation, situation) ; garant de la règle D2.
  C. Décomposeur : une seule décision déclinée (population, source, dose, délai) → question parent ; doublons.
Tour 1, à l'aveugle : chaque agent propose ses modifications (JSON) sans voir les autres.
Tour 2, vote : toutes les propositions, anonymisées et regroupées en scrutins, sont soumises aux trois agents ;
chaque scrutin offre « statu quo » (sauf le rangement d'une nouvelle question). Défaire une décision de
l'utilisateur encore en vigueur (R6) : il vote pour 50 % (statu quo), chaque agent pour 1/6 ; appliqué seulement
si les 3 agents sont d'accord (50 contre 50), avec conflit = id de sa décision (signalé sur la carte) ; sinon rien.
"""
import csv
import datetime
import glob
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
STAMP = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
# Mémoire du panel (stabilité, 17/12) : un scrutin par ligne à chaque passage appliqué, adopté ou rejeté, avec les
# raisons des agents ; sert à la consigne (mémoire) et à l'inertie des propositions rejetées.
MEMO = os.path.join(PROP, "memoire_panel.csv")
MEMO_COLS = ["date", "passage", "scrutin", "cle", "option", "libelle", "resultat", "votes", "raisons", "quoi"]
REJET_JOURS = 90   # une proposition rejetée reste sous inertie pendant ce délai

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
- MÉMOIRE : la section « Mémoire » liste les décisions déjà prises (avec leurs raisons) et les propositions rejetées
  récemment. Ne propose ni de défaire une décision, ni de reproposer une proposition rejetée, sauf FAIT NOUVEAU (question
  ajoutée, déplacée ou détachée depuis) que tu cites dans ta raison. Défaire une décision du panel, ou reproposer un
  rejet, exige l'unanimité dès le premier vote, sans conciliation (« INERTIE »).
- Ne renomme une thématique que si son contenu a changé (questions entrées ou sorties) depuis son dernier nom.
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
Parcours méthodiquement chaque domaine et chaque thématique avant de répondre.
"""

FORMAT_NOUVELLES = """OBLIGATOIRE : les questions marquées « À RANGER » (rangée dans) viennent d'être ajoutées et n'ont pas de thématique.
Pour CHACUNE, ajoute exactement une opération « ranger », sous l'une de ces trois formes :
{"op":"ranger","question":"ID","thematique":"CODE","raison":"…"}                      (thématique existante, règle D2)
{"op":"ranger","question":"ID","nouvelle":{"domaine":"DOM","type":"…","court":"…","nom":"…"},"raison":"…"}
      (aucune thématique ne convient : nouvelle thématique, créée provisoire, active dès 3 questions)
{"op":"ranger","question":"ID","variante_de":"ID existant","titre":"énoncé sans la population","raison":"…"}
      (même décision qu'une question existante : elles seront réunies sous une question parent)
"""

FORMAT_T2 = """Tour 2 : VOTE. Voici les scrutins issus des propositions des trois agents (anonymisées ; tu peux y retrouver les
tiennes). Pour chaque scrutin, choisis UNE option parmi celles proposées (« statu_quo » = ne rien changer), selon ton rôle
et les règles communes. Les scrutins « NOUVELLE question » n'ont pas de statu_quo : choisis obligatoirement une option.
Réponds UNIQUEMENT par un objet JSON : {"<id du scrutin>": {"choix": "<clé de l'option>", "raison": "<10 mots max>"}, …}
pour TOUS les scrutins.
"""

FORMAT_T3 = """Tour 3 : CONCILIATION. Les scrutins ci-dessous n'ont pas obtenu l'unanimité, requise pour toute modification
(sans elle, rien ne change). Tu vois les options, le choix de chaque agent et sa raison. Cherche un INTERMÉDIAIRE que les
trois rôles pourraient accepter : autre thématique, nom plus neutre, question parent plus étroite, lien plutôt que
rangement, fusion partielle… Pour chaque scrutin, propose AU PLUS UNE opération intermédiaire (mêmes formats qu'au tour 1,
rappelés ci-dessous), ou rien si une option existante est déjà le bon compromis.
Réponds UNIQUEMENT par un objet JSON : {"<id du scrutin>": {"op": {…}, "raison": "<15 mots max>"}, …} (ou {}).
Formats des opérations :
"""

FORMAT_T4 = """Tour 4 : SECOND VOTE, après conciliation. Cherchez l'unanimité ; à défaut, l'avis de la majorité (2 sur 3)
l'emportera (sauf pour défaire une décision de l'utilisateur, qui exige l'unanimité). Les options marquées « intermédiaire » ont été
proposées au tour 3. Tiens compte des raisons des deux autres rôles et choisis l'option que les trois rôles peuvent
accepter (« statu_quo » reste possible). Réponds UNIQUEMENT par un objet JSON :
{"<id du scrutin>": {"choix": "<clé de l'option>", "raison": "<10 mots max>"}, …} pour TOUS les scrutins.
"""


def lire_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, delimiter=";")
        return list(rd.fieldnames or []), [{k: (v or "") for k, v in r.items()} for r in rd]


def etat():
    tax = yaml.safe_load(open(TAXO, encoding="utf-8"))
    themes = {p["code"]: dict(p, domaine=d["code"]) for d in tax["domaines"] for p in d["problematiques"]
              if str(p.get("etat", "active")) in ("active", "provisoire")}
    _, qs = lire_csv(QCSV)
    return tax, themes, qs


def contexte(tax, themes, qs, cibles, memoire=""):
    """Texte commun soumis aux agents : taxonomie (avec effectifs), questions, mémoire des décisions."""
    n = {c: sum(1 for q in qs if q["thematique"] == c) for c in themes}
    t = ["## Domaines et thématiques (code | nom court | type | questions rangées | nom complet)"]
    for d in tax["domaines"]:
        t.append("### %s : %s" % (d["code"], d["nom"]))
        for p in d["problematiques"]:
            if p["code"] in themes:
                t.append("%s | %s | %s%s | %d | %s" % (p["code"], p["court"], p["type"],
                         " (provisoire)" if p.get("etat") == "provisoire" else "", n[p["code"]], p.get("nom", "")))
    t.append("\n## Questions (ID | énoncé | rangée dans | liées | question parent | P | I | C)%s" % (
        "" if not cibles else " — seules les questions marquées * sont à examiner ; les autres donnent le contexte"))
    for q in qs:
        t.append("%s%s | %s | %s | %s | %s | P : %s | I : %s | C : %s" % (
            "*" if cibles and q["question_id"] in cibles else "", q["question_id"], q["question"], q["thematique"] or "À RANGER",
            q["thematiques_liees"] or "-", q["question_parent"] or "-", q["population"], q["intervention"], q["comparateur"]))
    if memoire:
        t.append("\n" + memoire)
    return "\n".join(t)


# ---------------------------------------------------------------- mémoire (stabilité)

def lire_memoire():
    return lire_csv(MEMO)[1] if os.path.exists(MEMO) else []


def ecrire_memoire(lignes):
    neuf = not os.path.exists(MEMO)
    with open(MEMO, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MEMO_COLS, delimiter=";", lineterminator="\n")
        if neuf:
            w.writeheader()
        w.writerows([{c: (l.get(c) or "").replace("\n", " ") for c in MEMO_COLS} for l in lignes])


def rejets_recents():
    """(clé du scrutin, option) → ligne de mémoire, pour les propositions rejetées depuis moins de REJET_JOURS."""
    lim = (datetime.date.today() - datetime.timedelta(days=REJET_JOURS)).isoformat()
    R = {}
    for m in lire_memoire():
        if m["resultat"] == "rejete" and m["date"] >= lim:
            R[(m["cle"], m["option"])] = m
    return R


def source_scrutin(d):
    """Décision du journal → (passage, scrutin) tels qu'écrits dans la mémoire (source « panel_agents.py [STAMP] Sx »)."""
    p = d.get("source", "").split()
    if not p or p[0] != "panel_agents.py":
        return None
    return (p[1] if len(p) == 3 else "", p[-1])


def texte_memoire(themes, idx):
    """Section « Mémoire » de la consigne : décisions en vigueur (utilisateur, panel) et rejets récents, avec raisons."""
    M = lire_memoire()
    raisons = {(m["passage"], m["scrutin"]): m["raisons"] for m in M if m["resultat"] == "adopte"}
    L = ["## Mémoire : décisions déjà prises (✋ utilisateur, ⚙ panel), encore en vigueur"]
    verif = {"ranger", "relier", "denouer", "rattacher_parent", "detacher_parent", "renommer", "changer_type"}
    for d in lire_decisions():
        if d.get("statut") == "annulee" or d.get("par") not in ("utilisateur", "agent"):
            continue
        if d["action"] in verif and not en_vigueur(d, themes, idx):
            continue
        r = raisons.get(source_scrutin(d) or ("", ""), "")
        L.append("%s %s · %s %s : %s → %s%s" % ("✋" if d["par"] == "utilisateur" else "⚙", d["date"], d["action"], d["objet_id"],
                                              d["avant"] or "-", d["apres"] or "-", (" — raisons : " + r) if r else ""))
    rej = sorted(rejets_recents().values(), key=lambda m: m["date"])
    if rej:
        L.append("\n## Mémoire : propositions rejetées depuis moins de %d jours (ne pas les reproposer sans fait nouveau)" % REJET_JOURS)
        for m in rej:
            L.append("%s · %s · proposé : %s · votes %s — raisons : %s" % (m["date"], m["quoi"], m["libelle"], m["votes"], m["raisons"]))
    return "\n".join(L) if len(L) > 1 else ""


def touche(op, code, idx):
    """L'opération change-t-elle le contenu (questions rangées ou liées) de la thématique code ?"""
    k = op.get("op")
    try:
        if k == "ranger":
            return op.get("thematique") == code or idx[op["question"]]["thematique"] == code
        if k in ("relier", "denouer"):
            return op["thematique"] == code
        if k == "fusionner":
            return code in (op["dans"], op["absorbee"])
        if k == "creer_thematique":
            return any(idx[x]["thematique"] == code for x in op.get("ranger", []) if x in idx)
    except (KeyError, TypeError):
        return False
    return False


def contenu_change(code, D):
    """Des questions sont-elles entrées dans la thématique ou en sont-elles sorties depuis son dernier nom ?"""
    ids = [int(d["id"]) for d in D if d["objet"] == "thematique" and d["objet_id"] == code
           and d["action"] in ("renommer", "creer_thematique") and d.get("statut") != "annulee"]
    dernier = max(ids or [0])
    for d in D:
        if int(d["id"]) <= dernier or d.get("statut") == "annulee":
            continue
        if d["objet"] == "question" and d["action"] in ("ranger", "relier", "denouer") and code in (d["avant"], d["apres"]):
            return True
        if d["objet"] == "thematique" and d["action"] == "fusionner" and d["apres"] == code:
            return True
    return False


def filtrer_isoles(S):
    """Piste 4 : une option proposée par un seul agent au tour 1 n'est pas soumise au vote (sauf nouvelle question)."""
    garde, n = [], 0
    for s in S.values():
        if not s.get("nouvelle"):
            opts = {k: v for k, v in s["options"].items()
                    if k == "statu_quo" or len({a[0] for a in s["auteurs"].get(k, [])}) >= 2}
            n += len(s["options"]) - len(opts)
            if len(opts) < 2:
                continue
            s["options"] = opts
        garde.append(s)
    garde.sort(key=lambda s: s["cle"])
    for i, s in enumerate(garde, start=1):
        s["id"] = "S%d" % i
    return {s["id"]: s for s in garde}, n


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
    """Regroupe les propositions des 3 agents en scrutins à options (statu_quo, sauf nouvelle question à ranger)."""
    S = {}
    arang = {q for q, r in idx.items() if not r["thematique"]}

    def ajoute(cle, quoi, option_cle, option, auteur, statu=True):
        s = S.setdefault(cle, {"quoi": quoi, "options": {"statu_quo": {"libelle": "ne rien changer"}} if statu else {},
                               "auteurs": {}, "nouvelle": not statu})
        if option_cle not in s["options"]:
            s["options"][option_cle] = option
        s["auteurs"].setdefault(option_cle, []).append(auteur)

    for a, ops in props.items():
        for o in ops:
            k = o.get("op")
            try:
                if k == "ranger" and o.get("question") in arang:
                    q = o["question"]
                    nv, vd = o.get("nouvelle"), o.get("variante_de")
                    if o.get("thematique") in themes:
                        ck, lib = o["thematique"], "ranger dans %s (%s)" % (o["thematique"], themes[o["thematique"]]["court"])
                    elif isinstance(nv, dict) and nv.get("court"):
                        ck = "nouvelle:" + norm(nv["court"])
                        lib = "nouvelle thématique provisoire « %s » (%s, %s) : %s" % (nv["court"], nv.get("domaine"), nv.get("type"), nv.get("nom", ""))
                    elif vd in idx and vd != q and vd not in arang:
                        ck, lib = "variante:" + vd, "variante de %s « %s »" % (vd, idx[vd]["question"])
                    else:
                        continue
                    ajoute("ranger:" + q, "NOUVELLE question à ranger : %s « %s »" % (q, idx[q]["question"]), ck,
                           {"op": o, "libelle": lib}, a, statu=False)
                elif k == "ranger" and o["question"] in idx and o["thematique"] in themes and o["thematique"] != idx[o["question"]]["thematique"]:
                    ajoute("ranger:" + o["question"], "Thématique de rangement de %s « %s » (actuelle : %s)" % (
                        o["question"], idx[o["question"]]["question"], idx[o["question"]]["thematique"]),
                        o["thematique"], {"op": o, "libelle": "ranger dans %s (%s)" % (o["thematique"], themes[o["thematique"]]["court"])}, a)
                elif k in ("relier", "denouer") and o["question"] in idx and o["thematique"] in themes:
                    liees = idx[o["question"]]["thematiques_liees"].split("|")
                    if k == "relier" and o["thematique"] in liees:
                        continue   # lien déjà en place : rien à voter (un lien vers la thématique actuelle reste votable :
                                   # il accompagne souvent un déplacement proposé ailleurs ; ignoré à l'application sinon)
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


def bloc_votes(conc):
    """Scrutins sans unanimité, avec options, choix et raisons de chaque agent (contexte des tours 3 et 4)."""
    L = []
    for sid, s in conc.items():
        L.append("%s | %s" % (sid, s["quoi"]))
        L.append("   options : " + " ; ".join("%s = %s" % (k, v["libelle"]) for k, v in s["options"].items()))
        L.append("   vote précédent : " + " · ".join("%s (%s) : %s — %s" % (
            ROLES[a][0], a, s["choix"][a] or "pas de réponse", s["raisons"][a] or "") for a in "ABC"))
    return "\n".join(L)


def intermediaires(conc, reponses, themes, idx):
    """Ajoute aux scrutins les opérations intermédiaires proposées au tour 3 (une option par proposition valide)."""
    for a, r in sorted((reponses or {}).items()):
        for sid, x in (r or {}).items():
            s, o = conc.get(sid), (x or {}).get("op") if isinstance(x, dict) else None
            if not s or not isinstance(o, dict):
                continue
            if s.get("nouvelle"):
                o = dict(o, op="ranger", question=s["cle"].split(":", 1)[1])
            for t in scrutins({a: [o]}, themes, idx).values():
                if s.get("nouvelle") and t["cle"] != s["cle"]:
                    continue
                for k, v in t["options"].items():
                    if k == "statu_quo":
                        continue
                    k2 = k if t["cle"] == s["cle"] else "inter_%s_%s" % (a, k)
                    if k2 not in s["options"]:
                        s["options"][k2] = dict(v, libelle=v["libelle"] + " (intermédiaire)")
                    s["auteurs"].setdefault(k2, []).append(a + "3")


def decisions_utilisateur(par="utilisateur"):
    """Décisions non annulées d'un auteur (utilisateur, ou agent pour l'inertie du panel), par objet (ordre chronologique)."""
    U = {}
    for d in lire_decisions():
        if d.get("par") == par and d.get("statut", "appliquee") != "annulee":
            U.setdefault(d["objet_id"], []).append(d)
    return U


def en_vigueur(d, themes, idx):
    """La décision de l'utilisateur décrit-elle encore l'état actuel ? (sinon elle a déjà été défaite)"""
    a, q, t = d["action"], idx.get(d["objet_id"]), themes.get(d["objet_id"])
    liees = q["thematiques_liees"].split("|") if q else []
    if q and a == "ranger":
        return q["thematique"] == d["apres"]
    if q and a == "relier":
        return d["apres"] in liees
    if q and a == "denouer":
        return d["avant"] not in liees and q["thematique"] != d["avant"]
    if q and a == "rattacher_parent":
        return q["question_parent"] == d["apres"]
    if q and a == "detacher_parent":
        return not q["question_parent"]
    if t and a == "renommer":
        return d["apres"] in (t.get("nom"), t.get("court"))
    if t and a == "changer_type":
        return t.get("type") == d["apres"]
    return bool(t) and a == "creer_thematique"


def conflit_utilisateur(s, U, themes, idx):
    """Id de la dernière décision de l'utilisateur, encore en vigueur, que ce scrutin déferait ("" sinon)."""
    typ, _, r = s["cle"].partition(":")

    def chercher(oid, actions, cond=lambda d: True):
        return next((d["id"] for d in reversed(U.get(oid, [])) if d["action"] in actions and cond(d) and en_vigueur(d, themes, idx)), "")

    def premier(ids, actions):
        return next((c for c in (chercher(x, actions) for x in ids) if c), "")

    if typ in ("relier", "denouer"):
        q, t = r.split(":")
        return chercher(q, ("denouer",), lambda d: d["avant"] == t) if typ == "relier" else chercher(q, ("relier",), lambda d: d["apres"] == t)
    if typ == "ranger":
        return chercher(r, ("ranger",))
    if typ == "detacher":
        return chercher(r, ("rattacher_parent",))
    if typ == "parent":
        return premier(r.split(","), ("detacher_parent",))
    if typ == "creer":
        return premier(r.split(","), ("ranger",))
    if typ == "type":
        return chercher(r, ("changer_type",))
    if typ == "renommer":
        return chercher(r, ("renommer",))
    if typ in ("fusion", "supprimer"):
        codes = r.split(",")
        return premier(codes, ("creer_thematique", "renommer", "changer_type")) or \
            premier([q for q, x in idx.items() if x["thematique"] in codes], ("ranger",))
    return ""


def depouiller(S, votes, final=False):
    """Tour 2 : une modification n'est appliquée que si les 3 agents choisissent la même option ; sinon statu quo,
    et le scrutin part en conciliation si au moins 2 agents voulaient modifier (a_arbitrer).
    final=True (tour 4, après conciliation) : sans unanimité, l'option qui a 2 voix l'emporte (sauf décision de
    l'utilisateur en jeu) ; sans majorité, statu quo et « à arbitrer ».
    Décision de l'utilisateur encore en vigueur (R6) : il vote statu quo pour 50 %, chaque agent pour 1/6 ; les 3
    agents d'accord → 50 contre 50 : appliquée, conflit = id de sa décision (signalé) ; sinon rien.
    Nouvelle question à ranger (pas de statu quo possible) : unanimité → rangée ; sinon rangée quand même selon le
    choix majoritaire, à défaut celui du Délimiteur (puis Décomposeur, Rassembleur), conflit = vote_echoue,
    « à arbitrer »."""
    for sid, s in S.items():
        bul = {a: (votes.get(a, {}).get(sid) or {}) for a in "ABC"}
        choix = {a: (b.get("choix") if b.get("choix") in s["options"] else None) for a, b in bul.items()}
        cpt = {}
        for c in choix.values():
            if c:
                cpt[c] = cpt.get(c, 0) + 1
        s["choix"], s["raisons"] = choix, {a: b.get("raison", "") for a, b in bul.items()}
        s["vote"] = " ".join("%s:%s" % (a, choix[a] or "—") for a in "ABC") + (" U:statu_quo(50%)" if s.get("utilisateur") else "")
        unanime = bool(choix["A"]) and choix["A"] == choix["B"] == choix["C"]
        s["departage"], s["conflit"], s["unanime"] = "", "", unanime
        if unanime:
            s["resultat"], s["a_arbitrer"] = choix["A"], False
            s["conflit"] = s.get("utilisateur", "") if choix["A"] != "statu_quo" else ""
            continue
        top = max(cpt.values()) if cpt else 0
        if final and top >= 2 and not s.get("utilisateur"):
            # second vote, après conciliation, toujours sans unanimité : l'avis de la majorité l'emporte
            s["resultat"] = next(c for c in cpt if cpt[c] == top)
            s["a_arbitrer"], s["departage"] = False, "majorité après conciliation"
            continue
        if not s.get("nouvelle"):
            s["resultat"] = "statu_quo"
            s["a_arbitrer"] = sum(n for c, n in cpt.items() if c != "statu_quo") >= 2
            continue
        if top >= 2:
            dep = next(c for c in cpt if cpt[c] == top)
            s["departage"] = "majorité (2 sur 3)"
        else:
            dep = next((choix[a] for a in "BCA" if choix[a]), None)
            s["departage"] = next(("%s" % ROLES[a][0] for a in "BCA" if choix[a]), "")
            if dep is None:   # aucun bulletin valable
                dep = max(s["options"], key=lambda c: len(s["auteurs"].get(c, [])))
                s["departage"] = "aucun bulletin : option la plus proposée"
        s["resultat"], s["a_arbitrer"], s["conflit"] = dep, True, "vote_echoue"


# ---------------------------------------------------------------- application

MOTS_VIDES = {"et", "ou", "de", "des", "du", "la", "le", "les", "en", "a", "au", "aux", "dans", "par", "pour", "sur", "un", "une", "d", "l"}


def slug(s, n=8):
    """Code lisible : premier mot significatif du nom court (« Sortie et relais » → SORTIE), tronqué à n lettres."""
    mots = [m for m in norm(s).split("-") if m and m not in MOTS_VIDES]
    return (mots[0] if mots else "").upper()[:n] or "NOUV"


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
        c = "|".join(dict.fromkeys(x for x in (s.get("conflit", ""), conflit) if x))
        dec.append({"objet": objet, "objet_id": oid, "action": action, "avant": avant, "apres": apres, "par": "agent",
                    "vote": s["vote"], "conflit": c, "source": "panel_agents.py %s %s" % (STAMP, s["id"]), "commentaire": commentaire})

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

    def creer_theme(dom, typ, court, nom, s, provisoire=False):
        """Ajoute une thématique dans taxonomie.yaml (édition de ligne) ; renvoie son code, ou None."""
        if dom not in {d["code"] for d in tax["domaines"]} or typ not in [x["code"] for x in tax["types"]] or not court:
            return None
        meme = next((c for c, t in themes.items() if t["domaine"] == dom and norm(t.get("court")) == norm(court)), None)
        if meme:   # même nom dans le même domaine (déjà là, ou créée plus tôt dans ce passage) : réutilisée
            return meme
        code, n = "%s-%s" % (dom, slug(court)), 2
        base = code
        while code in themes:
            code, n = "%s%d" % (base, n), n + 1
        debut = next(i for i, l in enumerate(L) if l.strip() == "- code: %s" % dom)
        fin = debut + 1
        while fin < len(L) and not L[fin].startswith("  - code:"):
            fin += 1
        dernier = max(i for i in range(debut, fin) if L[i].startswith("      - {code:"))
        L.insert(dernier + 1, '      - {code: %s, type: %s, nom: "%s", court: "%s", origine: automatique, creee_le: %s%s}' % (
            code, typ, (nom or court).replace('"', "'"), court.replace('"', "'"), JOUR, ", etat: provisoire" if provisoire else ""))
        themes[code] = {"code": code, "type": typ, "court": court, "nom": nom or court, "domaine": dom,
                        "etat": "provisoire" if provisoire else "active"}
        log("thematique", code, "creer_thematique", "", "provisoire" if provisoire else "", s, commentaire=court)
        return code

    def creer_parent(v, titre, s):
        """Question parent réunissant les variantes v (toutes déjà rangées) ; renvoie son id."""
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
        nr.update({"question_id": pid, "question": titre or idx[v[0]]["question"], "thematique": home,
                   "thematiques_liees": "|".join(liees), "population": " / ".join(pops),
                   "intervention": idx[v[0]]["intervention"], "comparateur": idx[v[0]]["comparateur"],
                   "source_question": "Question parent créée par le panel d'agents : " + ", ".join(v),
                   "etat_question": "active", "origine_question": "regroupement", "ajoutee_le": JOUR, "ajoutee_par": "automatique",
                   "hors_reanimation": "oui" if all(idx[x]["hors_reanimation"] == "oui" for x in v) else ""})
        rows.insert(rows.index(idx[v[0]]), nr)
        idx[pid] = nr
        log("question", pid, "creer_parent", "", "|".join(v), s, commentaire=nr["question"])
        for x in v:
            av = idx[x]["question_parent"]
            idx[x]["question_parent"] = pid
            log("question", x, "rattacher_parent", av, pid, s)
        return pid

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
            code = creer_theme(o.get("domaine"), o.get("type"), o.get("court", ""), o.get("nom", ""), s)
            if not code:
                s["note"] = "domaine ou type inconnu : non créée"
                continue
            nouveaux[s["id"]] = code
            for q in o.get("ranger", []):
                if q in idx and q not in vus:
                    ranger(q, code, s)
                    vus.add(q)
            for q in o.get("relier", []):
                if q in idx and code not in idx[q]["thematiques_liees"].split("|") and idx[q]["thematique"] != code:
                    idx[q]["thematiques_liees"] = "|".join(x for x in idx[q]["thematiques_liees"].split("|") + [code] if x)
                    log("question", q, "relier", "", code, s)
        elif k == "question_parent":
            v = [x for x in o["variantes"] if x in idx and idx[x]["thematique"]]
            if len(v) >= 2:
                creer_parent(v, o.get("titre"), s)
        elif k == "detacher_parent":
            x = o["question"]
            log("question", x, "detacher_parent", idx[x]["question_parent"], "", s)
            idx[x]["question_parent"] = ""
        elif k == "ranger" and o["question"] not in vus and s.get("nouvelle"):
            # nouvelle question : thématique existante, nouvelle thématique provisoire, ou variante
            q, nv, vd = o["question"], o.get("nouvelle"), o.get("variante_de")
            if o.get("thematique") in themes:
                ranger(q, o["thematique"], s)
            elif nv:
                code = creer_theme(nv.get("domaine"), nv.get("type"), nv.get("court", ""), nv.get("nom", ""), s, provisoire=True)
                if not code:
                    s["note"] = "nouvelle thématique invalide (domaine ou type inconnu) : question laissée à ranger"
                    continue
                ranger(q, code, s)
            elif vd in idx and idx[vd]["thematique"]:
                cible = idx[vd]
                pid = cible["question_parent"] or (vd if cible["origine_question"] == "regroupement" else "")
                ranger(q, idx[pid]["thematique"] if pid else cible["thematique"], s)
                if pid:
                    idx[q]["question_parent"] = pid
                    log("question", q, "rattacher_parent", "", pid, s)
                else:
                    creer_parent([vd, q], o.get("titre"), s)
            vus.add(q)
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
    # question parent restée avec moins de 2 variantes (après détachement) : dissoute, tracé au journal
    dissol = {"vote": "", "id": "dissolution", "conflit": ""}
    for p in [r for r in rows if r["origine_question"] == "regroupement"]:
        kids = [r for r in rows if r["question_parent"] == p["question_id"]]
        if len(kids) < 2:
            for k in kids:
                k["question_parent"] = ""
                log("question", k["question_id"], "detacher_parent", p["question_id"], "", dissol,
                    commentaire="question parent dissoute (une seule variante)")
            rows.remove(p)
            idx.pop(p["question_id"], None)
            log("question", p["question_id"], "supprimer", p["question"], "", dissol,
                commentaire="question parent dissoute : moins de 2 variantes")
    # questions parent dont les variantes ont changé de thématique : rangement recalculé (majorité des variantes)
    for p in [r for r in rows if r["origine_question"] == "regroupement"]:
        kids = [r for r in rows if r["question_parent"] == p["question_id"]]
        if kids:
            homes = [k["thematique"] for k in kids]
            p["thematique"] = max(homes, key=lambda h: (homes.count(h), -homes.index(h)))
    # thématiques provisoires : actives dès 3 questions rangées
    auto = {"vote": "", "id": "activation", "conflit": ""}
    for code, t in themes.items():
        n = sum(1 for r in rows if r["thematique"] == code)
        if t.get("etat") == "provisoire" and n >= 3:
            champ_yaml(code, "etat", "active")
            log("thematique", code, "activer", "provisoire", "active", auto, commentaire="%d questions rangées" % n)
    open(TAXO, "w", encoding="utf-8").write("\n".join(L))
    with open(QCSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=entetes, delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    ajouter_decisions(dec)
    return dec


# ---------------------------------------------------------------- programme

def argument(nom, defaut=""):
    i = sys.argv.index(nom) if nom in sys.argv else -1
    return sys.argv[i + 1] if 0 <= i < len(sys.argv) - 1 else defaut


def main():
    tax, themes, qs = etat()
    idx = {q["question_id"]: q for q in qs}
    arang = [q["question_id"] for q in qs if not q["thematique"]]
    cibles = set(x for x in argument("--questions").split(",") if x) | set(arang)
    passes = max(1, int(argument("--passes", "2")))
    os.makedirs(PROP, exist_ok=True)
    fj, memo = os.path.join(PROP, "panel_%s.json" % STAMP), {}
    if "--reprendre" in sys.argv:
        anciens = sorted(glob.glob(os.path.join(PROP, "panel_%s*.json" % JOUR)), key=os.path.getmtime)
        if anciens:
            fj = anciens[-1]
            memo = json.load(open(fj, encoding="utf-8"))
    out = fj[:-5] + ".md"
    ctx = contexte(tax, themes, qs, cibles, texte_memoire(themes, idx))
    consigne_t1 = FORMAT_T1 + ("\n" + FORMAT_NOUVELLES if arang else "")
    if arang:
        print("Nouvelles questions à ranger : %s" % ", ".join(arang))

    if "props" not in memo:
        travaux = [(a, p) for p in range(1, passes + 1) for a in "ABC"]
        print("Tour 1 (à l'aveugle) : 3 agents × %d passage(s) en parallèle…" % passes)
        with ThreadPoolExecutor(len(travaux)) as ex:
            res = list(ex.map(lambda t: appel("T1_%s%d" % t, COMMUN + "\n" + ROLES[t[0]][1] + "\n\n" + ctx + "\n\n" + consigne_t1), travaux))
        memo["props_passes"] = {"%s%d" % t: r.get("operations", []) for t, r in zip(travaux, res)}
        memo["props"] = {a: [o for t, r in zip(travaux, res) if t[0] == a for o in r.get("operations", [])] for a in "ABC"}
        json.dump(memo, open(fj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    detail = memo.get("props_passes") or {a: v for a, v in memo["props"].items()}
    resume = ", ".join("%s %s" % (a, "+".join(str(len(v)) for k, v in sorted(detail.items()) if k[0] == a)) for a in "ABC")
    S = scrutins(memo["props"], themes, idx)
    # Stabilité (17/12) : piste 4, options proposées par un seul agent écartées ; piste 3, renommage seulement si le
    # contenu a changé depuis le dernier nom (ou change dans ce passage).
    S, n_isoles = filtrer_isoles(S)
    D = lire_decisions()
    ops_passe = [v["op"] for s in S.values() if not s["cle"].startswith("renommer:")
                 for k, v in s["options"].items() if k != "statu_quo"]
    n_renom = 0
    for sid in list(S):
        if S[sid]["cle"].startswith("renommer:"):
            code = S[sid]["cle"].split(":", 1)[1]
            if not contenu_change(code, D) and not any(touche(o, code, idx) for o in ops_passe):
                del S[sid]
                n_renom += 1
    S = {"S%d" % i: dict(s, id="S%d" % i) for i, s in enumerate(sorted(S.values(), key=lambda s: s["cle"]), start=1)}
    U = decisions_utilisateur()
    for s in S.values():
        s["utilisateur"] = conflit_utilisateur(s, U, themes, idx)
        if s["utilisateur"]:
            s["quoi"] += (" ⚠ DÉFERAIT la décision n° %s de l'utilisateur, qui compte pour 50 %% des voix (statu quo) : "
                          "il faut l'accord des trois agents" % s["utilisateur"])
    # Piste 2, inertie : défaire une décision du panel encore en vigueur, ou reprendre une proposition rejetée
    # récemment, exige l'unanimité dès le premier vote, sans conciliation.
    AG, rejr = decisions_utilisateur("agent"), rejets_recents()
    for s in S.values():
        if s.get("nouvelle") or s["utilisateur"]:
            continue
        did = conflit_utilisateur(s, AG, themes, idx)
        rr = next((rejr[(s["cle"], k)] for k in s["options"] if (s["cle"], k) in rejr), None)
        if did or rr:
            s["inertie"] = ("défait la décision n° %s du panel" % did) if did else ("reprend une proposition rejetée le %s" % rr["date"])
            s["quoi"] += " ⚙ INERTIE (%s) : unanimité exigée dès ce vote, sans conciliation" % s["inertie"]
    print("  propositions : %s → %d scrutins (%d option(s) isolée(s) écartée(s), %d renommage(s) sans changement de contenu écarté(s), %d sous inertie)" % (
        resume, len(S), n_isoles, n_renom, sum(1 for s in S.values() if s.get("inertie"))))

    if S and "votes" not in memo:
        bulletin = "\n".join("%s | %s | options : %s" % (sid, s["quoi"], " ; ".join(
            "%s = %s" % (k, v["libelle"]) for k, v in s["options"].items())) for sid, s in S.items())
        print("Tour 2 (vote) : 3 agents en parallèle…")
        with ThreadPoolExecutor(3) as ex:
            res = dict(zip("ABC", ex.map(lambda a: appel("T2_" + a, COMMUN + "\n" + ROLES[a][1] + "\n\n" + ctx + "\n\n" + FORMAT_T2 + "\n## Scrutins\n" + bulletin), "ABC")))
        memo["votes"] = res
        json.dump(memo, open(fj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    depouiller(S, memo.get("votes", {}))
    for s in S.values():
        if s.get("inertie") and not s["unanime"]:
            s["a_arbitrer"], s["note"] = False, "inertie (%s) : pas d'unanimité, rien ne change" % s["inertie"]

    # Tours 3 et 4 : un scrutin sans unanimité où au moins 2 agents voulaient modifier (ou une nouvelle question)
    # repasse avec le contexte du vote : propositions d'intermédiaires (tour 3), puis second vote (tour 4).
    conc = {sid: s for sid, s in S.items() if not s["unanime"] and not s.get("inertie") and (s["a_arbitrer"] or s.get("nouvelle"))}
    if conc:
        avant = bloc_votes(conc)
        if "conciliation" not in memo:
            print("Tour 3 (conciliation) : %d scrutin(s) sans unanimité…" % len(conc))
            ops = FORMAT_T1[FORMAT_T1.index('{"op":"ranger"'):FORMAT_T1.index("Si rien ne mérite")]
            with ThreadPoolExecutor(3) as ex:
                res = dict(zip("ABC", ex.map(lambda a: appel("T3_" + a, COMMUN + "\n" + ROLES[a][1] + "\n\n" + ctx + "\n\n" + FORMAT_T3 + ops +
                                                                "\n## Scrutins sans unanimité\n" + avant), "ABC")))
            memo["conciliation"] = res
            json.dump(memo, open(fj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        intermediaires(conc, memo["conciliation"], themes, idx)
        if "votes_t4" not in memo:
            print("Tour 4 (second vote)…")
            apres = bloc_votes(conc)
            with ThreadPoolExecutor(3) as ex:
                res = dict(zip("ABC", ex.map(lambda a: appel("T4_" + a, COMMUN + "\n" + ROLES[a][1] + "\n\n" + ctx + "\n\n" + FORMAT_T4 +
                                                                "\n## Scrutins\n" + apres), "ABC")))
            memo["votes_t4"] = res
            json.dump(memo, open(fj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        for s in conc.values():
            s["vote_t2"] = s["vote"]
        depouiller(conc, memo["votes_t4"], final=True)
        for s in conc.values():
            s["vote"], s["tour"] = "T2[%s] T4[%s]" % (s["vote_t2"], s["vote"]), 4
        print("  après conciliation : %d accord(s) unanime(s) sur %d" % (sum(1 for s in conc.values() if s["unanime"]), len(conc)))

    # Piste 3, après le vote : un renommage adopté n'est appliqué que si le contenu a changé (historique ou ce passage).
    adoptes_ops = [s["options"][s["resultat"]]["op"] for s in S.values()
                   if s["resultat"] != "statu_quo" and not s["cle"].startswith("renommer:")]
    for s in S.values():
        if s["cle"].startswith("renommer:") and s["resultat"] != "statu_quo":
            code = s["cle"].split(":", 1)[1]
            if not contenu_change(code, D) and not any(touche(o, code, idx) for o in adoptes_ops):
                s["resultat"], s["a_arbitrer"], s["note"] = "statu_quo", False, "renommage écarté : contenu inchangé"

    majo = [s for s in S.values() if not s["a_arbitrer"] and s["resultat"] != "statu_quo" and not s["utilisateur"]]
    arb = [s for s in S.values() if s["a_arbitrer"] and not s["utilisateur"]]
    rej = [s for s in S.values() if not s["a_arbitrer"] and s["resultat"] == "statu_quo" and not s["utilisateur"]]
    util = [s for s in S.values() if s["utilisateur"]]
    sans = [q for q in arang if "ranger:" + q not in {s["cle"] for s in S.values()}]
    dec = appliquer(S, tax, themes, qs) if "--appliquer" in sys.argv else None
    if dec is not None:   # mémoire du passage appliqué (adoptés et rejetés, avec votes et raisons)
        lignes = []
        for s in S.values():
            if s.get("nouvelle"):
                continue
            base = dict(date=JOUR, passage=STAMP, scrutin=s["id"], cle=s["cle"],
                        votes=" / ".join(s["choix"][a] or "—" for a in "ABC"),
                        raisons=" · ".join("%s : %s" % (a, s["raisons"][a]) for a in "ABC" if s["raisons"].get(a)),
                        quoi=re.split(r" ⚠| ⚙ INERTIE", s["quoi"])[0])
            if s["resultat"] != "statu_quo":
                lignes.append(dict(base, option=s["resultat"], libelle=s["options"][s["resultat"]]["libelle"], resultat="adopte"))
            else:
                lignes += [dict(base, option=k, libelle=v["libelle"], resultat="rejete") for k, v in s["options"].items() if k != "statu_quo"]
        ecrire_memoire(lignes)
    R = ["# Panel de trois agents : %s" % STAMP.replace("_", " "), "",
         "Rassembleur (A), Délimiteur (B), Décomposeur (C) ; tour 1 à l'aveugle (%d passage(s) par agent, propositions "
         "réunies), tour 2 vote, unanimité requise ; à 2 voix sur 3, conciliation (tour 3 : intermédiaires) puis second vote (tour 4), où la majorité l'emporte à défaut d'unanimité. "
         "Stabilité : mémoire des décisions dans la consigne ; %d option(s) proposée(s) par un seul agent écartée(s) ; %d renommage(s) sans changement de contenu écarté(s) ; "
         "%d scrutin(s) sous inertie (défaire une décision du panel ou reprendre un rejet : unanimité dès le 1er vote, sans conciliation). Propositions : %s. %d scrutins : **%d adoptés**, %d rejetés, "
         "**%d à arbitrer** (2 agents sur 3 : non appliqué ; nouvelle question : rangée en conflit vote_echoue), "
         "**%d touchant une décision de l'utilisateur** (dont %d appliqués en conflit)." % (
             passes, n_isoles, n_renom, sum(1 for s in S.values() if s.get("inertie")), resume, len(S), len(majo), len(rej), len(arb), len(util),
             sum(1 for s in util if s["resultat"] != "statu_quo")), ""]
    if arang:
        R += ["Nouvelles questions à ranger : %s%s." % (", ".join(arang), " — **toujours à ranger** (aucune proposition) : %s" % ", ".join(sans) if sans else ""), ""]
    for titre, liste in (("Adoptés (unanimité, ou majorité après conciliation)", majo),
                         ("Conflits avec l'utilisateur (sa décision compte pour 50 % : modifiée seulement si les 3 agents sont d'accord, conflit signalé)", util),
                         ("À arbitrer : pas d'unanimité (modification non appliquée ; nouvelle question rangée en conflit)", arb),
                         ("Rejetés (une seule voix ou aucune pour modifier)", rej)):
        R += ["## %s (%d)" % (titre, len(liste)), "", "| Scrutin | Objet | Résultat | Votes A / B / C | Raisons |", "|---|---|---|---|---|"]
        for s in liste:
            res_txt = s["options"][s["resultat"]]["libelle"] + (" — départage : %s" % s["departage"] if s["departage"] else "") + \
                (" — %s" % s["note"] if s.get("note") else "") + \
                ((" — accord unanime au 2e vote, après conciliation" if s["unanime"] else " — sans unanimité après conciliation") if s.get("tour") == 4 else "") + \
                ((" — **appliqué, en conflit avec la décision n° %s**" if s["resultat"] != "statu_quo" else " — décision n° %s de l'utilisateur maintenue")
                 % s["utilisateur"] if s["utilisateur"] else "")
            R.append("| %s | %s | %s | %s | %s |" % (s["id"], s["quoi"].replace("|", "/"), res_txt.replace("|", "/"),
                     " / ".join(s["choix"][a] or "—" for a in "ABC"), " · ".join("%s : %s" % (a, s["raisons"][a]) for a in "ABC" if s["raisons"][a]).replace("|", "/")))
        R.append("")
    if dec is not None:
        R.insert(3, "**Appliqué** : %d décision(s) ajoutée(s) à `data/decisions.csv` (par = agent).\n" % len(dec))
        print("✓ appliqué : %d décision(s) dans data/decisions.csv" % len(dec))
    open(out, "w", encoding="utf-8").write("\n".join(R) + "\n")
    print("%d scrutins : %d adoptés, %d à arbitrer, %d rejetés%s. Rapport : %s" % (
        len(S), len(majo), len(arb), len(rej), " ; toujours à ranger : " + ", ".join(sans) if sans else "", os.path.relpath(out, RACINE)))
    return 0


if __name__ == "__main__":
    from lib_execution import database_lock
    with database_lock():
        sys.exit(main())
