"""Chemins communs + lecture/écriture de la base tabulaire (data/*.csv).

Depuis la refonte (déc. 2026) il n'y a plus de fiches Markdown : la base est
relationnelle (CSV ; voir data/colonnes.md et scripts/schema_base.py). Les
fonctions read_table/write_table/append_rows ci-dessous remplacent
iter_notes/read_note/write_note pour les scripts de collecte.
"""
import csv
import json
import tempfile
import os
import re
import unicodedata

# Arborescence du dépôt (toutes les autres scripts importent ces chemins)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "data")                   # base : 13 CSV + colonnes.md
VEILLE_DIR = os.path.join(ROOT, "content", "veille")    # rapports hebdomadaires + latest.json
PAYSAGE_DIR = os.path.join(ROOT, "content", "paysage")  # détail comptes/par_annee (paysage_pubmed.py)
CONFIG_DIR = os.path.join(ROOT, "config")               # taxonomie.yaml, site.yaml
SRC_DIR = os.path.join(ROOT, "src")                     # sources de la page (template)
SITE_DIR = os.path.join(ROOT, "docs")                   # site publié (GitHub Pages)

SEP = ";"     # séparateur de colonnes (doit matcher scripts/schema_base.py)
MULTI = "|"   # séparateur de valeurs multiples dans une cellule


def read_table(name):
    """Lit data/<name>.csv -> (fieldnames, [dict, ...]) en préservant l'ordre des colonnes."""
    path = os.path.join(DATA_DIR, name + ".csv")
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f, delimiter=SEP)
        fieldnames = r.fieldnames or []
        rows = [dict(row) for row in r]
    return fieldnames, rows


def write_table(name, fieldnames, rows):
    """Réécrit data/<name>.csv en entier (écriture atomique, ordre des colonnes conservé)."""
    path = os.path.join(DATA_DIR, name + ".csv")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter=SEP, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow({k: row.get(k, "") for k in fieldnames})
    os.replace(tmp, path)


def append_rows(name, new_rows):
    """Ajoute des lignes (dict) à data/<name>.csv sans toucher aux lignes existantes."""
    fieldnames, rows = read_table(name)
    rows.extend(new_rows)
    write_table(name, fieldnames, rows)
    return len(rows)


def multi(v):
    return [x.strip() for x in (v or "").split(MULTI) if x.strip()]


def slug_id(hint, annee, existing_ids):
    """Construit un pub_id lisible AUTEUR-ANNEE (ou ACRONYME-ANNEE) à partir d'un texte
    libre, en évitant les collisions avec existing_ids (set) par suffixe -b, -c, ..."""
    txt = unicodedata.normalize("NFKD", hint or "ETUDE").encode("ascii", "ignore").decode()
    txt = re.sub(r"[^A-Za-z0-9]+", "", txt).upper() or "ETUDE"
    base = "%s-%s" % (txt, annee)
    from lib_identite_publications import registry
    existing_ids = set(existing_ids) | set(registry()['aliases'])
    cand = base
    i = 1
    while cand in existing_ids:
        cand = "%s-%s" % (base, i + 1)
        i += 1
    return cand


def write_json(path, data):
    """Remplacement atomique d'un cache ou rapport JSON."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.atlas-', suffix='.tmp', dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write('\n')
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
