#!/usr/bin/env python3
"""Construit le site : content/questions/*.md + config/ -> docs/ (GitHub Pages).

docs/index.html, docs/assets/app.{css,js}  copiés depuis src/
docs/data/atlas.json                       données (pour une future app / API)
docs/data/atlas.js                         mêmes données en <script> (la page s'ouvre aussi en file://)
"""
import datetime as dt
import json
import os
import shutil

import yaml

from lib_notes import CONFIG_DIR, ROOT, SITE_DIR, SRC_DIR, VEILLE_DIR, iter_notes, read_note


def statut_calcule(fm):
    """Applique la grille de maturité (02_Grille_maturite.md, v0.1)."""
    if fm.get("statut") == "renverse":
        return "renverse"
    s = fm.get("scores") or {}
    p, c, coh, act = s.get("preuve"), s.get("consensus"), s.get("coherence"), s.get("activite")
    fl = fm.get("drapeaux") or {}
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


def main():
    tax = yaml.safe_load(open(os.path.join(CONFIG_DIR, "taxonomie.yaml"), encoding="utf-8"))
    qs = []
    for path in iter_notes():
        fm, _ = read_note(path)
        if fm.get("type") != "question":
            continue
        fm["statut_calcule"] = statut_calcule(fm)
        fm["fichier"] = os.path.relpath(path, ROOT)
        for k in ("derniere_revue", "prochaine_revue"):
            if isinstance(fm.get(k), (dt.date, dt.datetime)):
                fm[k] = fm[k].isoformat()
        for h in fm.get("historique", []):
            if isinstance(h.get("date"), (dt.date, dt.datetime)):
                h["date"] = h["date"].isoformat()
        qs.append(fm)
    veille = None
    vp = os.path.join(VEILLE_DIR, "latest.json")
    if os.path.exists(vp):
        veille = json.load(open(vp, encoding="utf-8"))
    site = {}
    sp = os.path.join(CONFIG_DIR, "site.yaml")
    if os.path.exists(sp):
        site = yaml.safe_load(open(sp, encoding="utf-8")) or {}
    data = {"genere_le": dt.date.today().isoformat(), "site": site, "taxonomie": tax, "questions": qs, "veille": veille}
    js = json.dumps(data, ensure_ascii=False, default=str)
    os.makedirs(os.path.join(SITE_DIR, "assets"), exist_ok=True)
    os.makedirs(os.path.join(SITE_DIR, "data"), exist_ok=True)
    shutil.copyfile(os.path.join(SRC_DIR, "index.html"), os.path.join(SITE_DIR, "index.html"))
    for f in ("app.css", "app.js"):
        shutil.copyfile(os.path.join(SRC_DIR, f), os.path.join(SITE_DIR, "assets", f))
    with open(os.path.join(SITE_DIR, "data", "atlas.json"), "w", encoding="utf-8") as f:
        f.write(js)
    with open(os.path.join(SITE_DIR, "data", "atlas.js"), "w", encoding="utf-8") as f:
        f.write("window.ATLAS_DATA = " + js.replace("</", "<\\/") + ";\n")
    open(os.path.join(SITE_DIR, ".nojekyll"), "w").close()
    OUT_HTML = os.path.join(SITE_DIR, "index.html")
    mism = [q["id"] for q in qs if q.get("statut_calcule") and q["statut_calcule"] != q.get("statut")]
    print("%d questions -> %s" % (len(qs), OUT_HTML))
    if mism:
        print("Écarts statut proposé / grille :", ", ".join(mism))


if __name__ == "__main__":
    main()
