"""Lecture / écriture des fiches question (frontmatter YAML + corps Markdown)."""
import glob
import os
import yaml

# Arborescence du dépôt (toutes les autres scripts importent ces chemins)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QDIR = os.path.join(ROOT, "content", "questions")      # fiches question (source de vérité)
VEILLE_DIR = os.path.join(ROOT, "content", "veille")    # rapports hebdomadaires + latest.json
PROP_DIR = os.path.join(ROOT, "content", "propositions")
CONFIG_DIR = os.path.join(ROOT, "config")               # taxonomie.yaml, site.yaml
SRC_DIR = os.path.join(ROOT, "src")                     # sources de la page (template)
SITE_DIR = os.path.join(ROOT, "docs")                   # site publié (GitHub Pages)


def iter_notes():
    for path in sorted(glob.glob(os.path.join(QDIR, "**", "*.md"), recursive=True)):
        yield path


def read_note(path):
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    if not txt.startswith("---\n"):
        raise ValueError("Pas de frontmatter : " + path)
    end = txt.index("\n---\n", 4)
    fm = yaml.safe_load(txt[4:end]) or {}
    body = txt[end + 5:]
    return fm, body


def write_note(path, fm, body):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write("---\n" + yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000) + "---\n" + body)
    os.replace(tmp, path)
