# ICU Atlas

**ICU Atlas vise à accélérer la pratique de la médecine fondée sur les preuves en réanimation adulte.** Il relie chaque question clinique (prise en charge, diagnostic, orientation, etc.) aux publications et aux recommandations qui l'éclairent. Le clinicien doit pouvoir, sur son téléphone au lit du malade, voir rapidement où en est la recherche, distinguer la maturité de la question du niveau de preuve d'une recommandation et accéder aux sources et aux données détaillées pour justifier une décision.

La démarche bibliographique combine une recherche de publications pertinentes et référencées, dans l'esprit de **Consensus**, et l'exploration du réseau de publications pour repérer les travaux fondateurs ou pivots, dans l'esprit de **Connected Papers**. Le réseau ne restitue pas à lui seul l'évolution dans le temps, la qualité méthodologique ni le sens des résultats : l'Atlas doit les documenter séparément, sans assimiler popularité et preuve. Ces outils sont des inspirations méthodologiques, pas des intégrations déjà opérationnelles.

**Premier terrain d'essai : choc septique et SDRA.** Les questions sont organisées par domaine (organe ou grande fonction), thématique (situation ou traitement), puis question clinique ; les publications peuvent aussi révéler des questions manquantes. La collecte, le rapprochement des sources, l'évaluation de la maturité et la restitution mobile seront éprouvés étape par étape avant une extension aux autres thèmes. La carte et l'accès mobile décrivent la cible du projet, non une validation clinique actuelle de ses classements.

> **En refonte (décembre 2026)** : les données de démonstration ont été supprimées (sauvegarde : tag git `avant-refonte`) pour repartir sur une base **en tableaux CSV**. Les scripts de collecte sont adaptés aux tables (`publications.csv` en entrée) ; la collecte automatique hebdomadaire reste **en pause** le temps que la méthode (ciblage par question, ClinicalTrials.gov) soit redéfinie. `data/publications.csv` contient déjà un premier lot réel (veille + ClinicalTrials.gov du 15/12), déposé en `statut_tri: a_trier` : à trier par le cartographe/papers.

## Base de données (cible)

Deux blocs reliés par une table de liaison, dans `data/` (CSV, séparateur `;`) :

| Table | 1 ligne = |
|---|---|
| `publications.csv` | un article ou un essai en cours (DOI, PMID, NCT, type, statut de tri) |
| `physio.csv` · `observationnel.csv` · `essais.csv` · `revues.csv` · `recos.csv` | le contenu propre à chaque type d'étude |
| `bibliometrie.csv` | les indices bibliométriques d'un article (OpenAlex, iCite, Crossref) |
| `questions.csv` | une question (thématique de rangement et thématiques liées, question parent, PICO, source, date et canal d'ajout, statut, sens, verdict) ; le domaine se déduit de la thématique. Une question sans publication (pilote : 70 SSC 2026 + 21 ESICM 2023 + 4 questions parent) est affichée en pointillés, hors indicateurs |
| `publication_question.csv` | un article placé sur une question (sens, rôle, pertinence, énoncé + force) |
| `decisions.csv` | une modification de l'organisation (rangement, lien, thématique, question parent), par l'utilisateur ou un automatisme, avec avant / après pour revenir en arrière |
| `colonnes.md` | définition et valeurs autorisées de chaque colonne (et des fichiers `config/`) |

Faits (bloc publications) et jugements (liaison) sont séparés : revoir un statut ne touche pas aux études.

**Carte** : chaque question est rangée dans une seule thématique (celle de la décision) et peut être liée à d'autres thématiques de tout type (colonne `thematiques_liees`, ex. `HEMO-CHOC|VENT-SDRA`) ; les liens entre thématiques sont calculés, jamais saisis. Dans le site (seule vue, plus de camembert), trois zones fixes : domaines à gauche, thématiques au milieu (rangées par type : situations cliniques, diagnostic et examens, traitements et surveillance, organisation et éthique), questions à droite. Ouvrir une thématique montre toutes les questions qui la concernent (rangées ou liées) ; leurs autres thématiques apparaissent (↔) et servent de filtre : un clic ne garde que les questions de cette thématique, les clics suivants en ajoutent, « ✕ retirer le filtre » remet tout, « ouvrir › » navigue. Avec un filtre ou une sélection (⌘-clic), seuls les liens des éléments retenus sont tracés ; au survol d'un élément, ses liens ressortent et le reste s'estompe. Les questions hors du champ strict de la réanimation (préhospitalier, programme hospitalier, suivi en ville) sont gardées et marquées « hors réa » (colonne `hors_reanimation`). **Questions parent** (`question_parent`) : les variantes d'une même décision (population ou recommandation différente, ex. SSC 16a-c) sont réunies sous une question parent, détectée automatiquement ; sur la carte elle se déplie (« ▸ n variantes »). Clic sur une question : seuls les chemins qui y mènent restent affichés (domaines et thématiques de la question) ; second clic pour revenir. Sur téléphone, listes. **Modifier les liens** : ⌘-clic (Ctrl-clic) ou bouton « ✎ liens » sur la carte, puis Relier / Dénouer / Ranger ici / Nouvelle thématique ; les modifications restent dans le navigateur jusqu'à l'export, puis `/usr/bin/python3 scripts/appliquer_modifications.py export.json` (aperçu) et `--appliquer`. Chaque décision appliquée est gardée dans `data/decisions.csv` ; une décision de l'utilisateur pèse 50 % des voix : le panel ne la défait que si ses trois agents sont d'accord (50 contre 50), et le conflit est alors tracé et signalé (⚠ dans l'historique de la fiche) ; sinon rien ne change. **Organisation automatique : panel de trois agents** (`scripts/panel_agents.py`, aperçu ; `--appliquer` pour écrire) : un *Rassembleur* (thématiques larges), un *Délimiteur* (thématiques nettes, types, règle D2) et un *Décomposeur* (questions parent, doublons), même modèle, consignes différentes, inspirés des « lumpers » et « splitters » (Cochrane Handbook, chap. 2). Tour 1 à l'aveugle : chacun propose ; tour 2 : vote sur chaque scrutin, avec toujours l'option « ne rien changer ». **Unanimité requise** : une modification n'est appliquée (sans revue humaine, tracée dans `data/decisions.csv`, bulletins compris) que si les trois agents choisissent la même option ; à 2 voix sur 3, le scrutin repasse en **conciliation** (chaque agent voit les options, les votes et les raisons des autres, et peut proposer un intermédiaire), puis en second vote ; toujours sans unanimité, l'avis de la majorité l'emporte (sauf pour défaire une décision de l'utilisateur, qui exige l'unanimité) ; sans majorité, rien ne change et le scrutin va dans la liste « à arbitrer » (rapport `data/propositions/panel_DATE_HHMM.md`). Chaque agent fait deux tours 1 (propositions réunies) pour mieux couvrir la base. Seule exception : une nouvelle question doit être rangée ; sans unanimité, elle l'est selon le choix majoritaire (à défaut celui du Délimiteur), marquée `conflit = vote_echoue` et « à arbitrer ». **Ajouter des questions** : `/usr/bin/python3 scripts/ajouter_questions.py nouvelles.csv` (un fichier = un lot, une ligne pour un ajout unitaire) ; la thématique peut rester vide (« à ranger »), le panel tourne une fois en fin de lot et **chaque agent doit ranger chaque nouvelle question** : thématique existante, nouvelle thématique *provisoire* (active dès 3 questions) ou variante d'une question existante (question parent). La méthode par mots-clés (`regrouper_questions.py`) est abandonnée depuis le 17/12.

## Arborescence

```
data/        base de données : 9 CSV (en-têtes) + colonnes.md ; schéma et contrôle : scripts/schema_base.py [--check]
docs/        site publié par GitHub Pages (généré par scripts/build.py, ne pas éditer)
src/         sources de la page : index.html, app.css, app.js
content/     vide (textes libres éventuels)
config/      site.yaml ; taxonomie.yaml (13 domaines, 87 thématiques classées situations / traitements : référencées par code dans questions.csv, jamais recopiées)
scripts/     pipeline Python (/usr/bin/python3, 3.9 + PyYAML) : à adapter aux tables
methode/     vide : les notes de méthode font foi dans Obsidian
```

`build.py` lit `data/` + `config/taxonomie.yaml` (sans question : squelette de la carte). Les scripts de collecte (`veille_pubmed.py`, `fetch_ct.py`, `verify_pubmed.py`, `paysage_pubmed.py`) sont adaptés aux tables CSV (plus de fiches Markdown) ; `collecte_hebdo.sh` les enchaîne sans changement d'interface. Limite connue : `fetch_ct.py` fait une recherche ClinicalTrials.gov **globale** (l'ancien ciblage par question via `veille.ct_cond`/`ct_intr` n'a pas d'équivalent dans le nouveau schéma `questions.csv`) — à redéfinir. La collecte automatique du lundi reste **en pause**.

## Règles

1. Aucune donnée sans source vérifiable (DOI, PMID, NCT).
2. Le statut d'une question est attribué par l'agent arbitre selon la grille de maturité, sans validation humaine ; chaque changement est historisé.
3. La veille signale, elle ne modifie jamais un statut.

Documentation du projet (vision, structure, TODO, journal des décisions) : Obsidian, `ICU/03_PROJETS/ICU-APP/`.
