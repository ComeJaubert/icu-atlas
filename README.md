# ICU Atlas

Carte de la maturité de la connaissance en réanimation adulte : pour chaque **question clinique** (format PICO), où en est la preuve, de la physiologie à la recommandation (établi · consensus · débat · ouvert · signal · renversé).

> Prototype : les études clés sont vérifiées sur PubMed (PMID) ; les statuts sont attribués par l'agent arbitre selon la grille de maturité.

## Voir le dashboard

- **En local** : ouvrir `docs/index.html` dans un navigateur (double-clic, aucun serveur nécessaire).
- **En ligne** : GitHub Pages, dossier `/docs` de la branche `main`.

## Arborescence

```
docs/                     site publié (généré : ne pas éditer à la main)
  index.html
  assets/app.css, app.js
  data/atlas.json         données complètes (pour une future app)
  data/atlas.js           mêmes données chargées en <script>
src/                      sources de la page : index.html, app.css, app.js
content/
  questions/<DOMAINE>/<ID>.md   fiches question (frontmatter YAML = source de vérité)
  propositions/                 propositions du cartographe (nouvelles questions, taxonomie)
  veille/                       rapports hebdomadaires + latest.json
config/
  taxonomie.yaml          domaines → problématiques (couleurs, libellés)
  site.yaml               titre, URL du dépôt
scripts/                  pipeline Python (lancer avec /usr/bin/python3, 3.9 + PyYAML)
  lib_notes.py            chemins du dépôt + lecture/écriture des fiches
  build.py                content/ + config/ + src/ → docs/
  verify_pubmed.py        vérifie PMID, revue, année de chaque étude clé
  paysage_pubmed.py       comptes PubMed par type d'étude, publications/an, rappel des requêtes
  fetch_ct.py             grands essais en cours (ClinicalTrials.gov)
  veille_pubmed.py        veille hebdomadaire : publications rattachées / orphelines
  collecte_hebdo.sh       enchaînement lancé chaque lundi (cron Hermes)
  seed/                   scripts d'amorçage historiques (fiches de démonstration)
templates/fiche_question.md
methode/                  copie des notes de méthode (classement, grille, exhaustivité)
```

## Commandes

```bash
cd scripts
/usr/bin/python3 build.py            # régénère docs/
/usr/bin/python3 verify_pubmed.py    # après ajout d'études clés
/usr/bin/python3 paysage_pubmed.py   # mensuel (~1 000 requêtes PubMed)
/usr/bin/python3 fetch_ct.py         # hebdomadaire
/usr/bin/python3 veille_pubmed.py 7  # hebdomadaire
```

Ne jamais lancer en parallèle deux scripts qui écrivent les fiches.

## Règles

1. Aucune donnée sans source vérifiable (PMID, DOI, NCT).
2. Le statut d'une question est attribué par l'arbitre en appliquant la grille de maturité ; tout changement est consigné dans l'historique de la fiche.
3. La veille signale, elle ne modifie jamais un statut : elle crée une carte pour l'arbitre.

La documentation du projet (vision, TODO, journal des décisions) est tenue dans Obsidian : `ICU/03_PROJETS/ICU-APP/`.
