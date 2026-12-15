# ICU Atlas

Carte de la maturité de la connaissance en réanimation adulte : pour chaque **question clinique** (format PICO), où en est la preuve, de la physiologie à la recommandation (établi · consensus · débat · ouvert · signal · renversé).

> **En refonte (décembre 2026)** : les données de démonstration ont été supprimées (sauvegarde : tag git `avant-refonte`) pour repartir sur une base **en tableaux CSV**. Les scripts de collecte sont adaptés aux tables (`publications.csv` en entrée) ; la collecte automatique hebdomadaire reste **en pause** le temps que la méthode (ciblage par question, ClinicalTrials.gov) soit redéfinie. `data/publications.csv` contient déjà un premier lot réel (veille + ClinicalTrials.gov du 15/12), déposé en `statut_tri: a_trier` : à trier par le cartographe/papers.

## Base de données (cible)

Deux blocs reliés par une table de liaison, dans `data/` (CSV, séparateur `;`) :

| Table | 1 ligne = |
|---|---|
| `publications.csv` | un article ou un essai en cours (DOI, PMID, NCT, type, statut de tri) |
| `physio.csv` · `observationnel.csv` · `essais.csv` · `revues.csv` · `recos.csv` | le contenu propre à chaque type d'étude |
| `bibliometrie.csv` | les indices bibliométriques d'un article (OpenAlex, iCite, Crossref) |
| `questions.csv` | une question (domaine, thématique, PICO, statut, sens, verdict) |
| `publication_question.csv` | un article placé sur une question (sens, rôle, pertinence, énoncé + force) |
| `colonnes.md` | définition et valeurs autorisées de chaque colonne |

Faits (bloc publications) et jugements (liaison) sont séparés : revoir un statut ne touche pas aux études.

## Arborescence

```
data/        base de données : 9 CSV (en-têtes) + colonnes.md ; schéma et contrôle : scripts/schema_base.py [--check]
docs/        site publié par GitHub Pages (généré par scripts/build.py, ne pas éditer)
src/         sources de la page : index.html, app.css, app.js
content/     vide (textes libres éventuels)
config/      site.yaml ; taxonomie.yaml (13 domaines, 87 thématiques classées situations / traitements : référencées par code dans questions.csv, jamais recopiées)
scripts/     pipeline Python (/usr/bin/python3, 3.9 + PyYAML) : à adapter aux tables
methode/     copie des notes de méthode (font foi dans Obsidian)
```

`build.py` lit `data/` + `config/taxonomie.yaml` (sans question : squelette de la carte). Les scripts de collecte (`veille_pubmed.py`, `fetch_ct.py`, `verify_pubmed.py`, `paysage_pubmed.py`) sont adaptés aux tables CSV (plus de fiches Markdown) ; `collecte_hebdo.sh` les enchaîne sans changement d'interface. Limite connue : `fetch_ct.py` fait une recherche ClinicalTrials.gov **globale** (l'ancien ciblage par question via `veille.ct_cond`/`ct_intr` n'a pas d'équivalent dans le nouveau schéma `questions.csv`) — à redéfinir. La collecte automatique du lundi reste **en pause**.

## Règles

1. Aucune donnée sans source vérifiable (DOI, PMID, NCT).
2. Le statut d'une question est attribué par l'agent arbitre selon la grille de maturité, sans validation humaine ; chaque changement est historisé.
3. La veille signale, elle ne modifie jamais un statut.

Documentation du projet (vision, structure, TODO, journal des décisions) : Obsidian, `ICU/03_PROJETS/ICU-APP/`.
