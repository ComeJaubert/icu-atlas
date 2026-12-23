# ICU Atlas

Carte documentaire des questions de réanimation adulte, de leurs publications et de leurs preuves. Une citation dans une source, la pertinence clinique pour une question et l’interprétation des résultats sont conservées séparément.

Le site est statique : [ICU Atlas](https://comejaubert.github.io/icu-atlas/). Ouvrir une fiche ne lance aucune collecte ni lecture. Les sources de vérité sont `data/`, `config/` et les dossiers documentaires ; `docs/` est généré.

[Schémas du rangement des données : dossiers, tables et relations](methode/09_Rangement_donnees.md).

Les fiches présentent le PICO et son origine, les recommandations, la synthèse et les publications.
Frise par année/type, graphe de citations et liste partagent la même sélection de publication.
[Fonctionnement de la consultation et de ses filtres](methode/10_Consultation_question.md).

## Pipeline : quatre phases communes

Depuis le 23 décembre 2026, **tous les canaux d’import utilisent le même moteur**. La collecte générale importe les différents apports avant de lancer une acquisition commune, une analyse commune, les synthèses et un build final. Un import exécuté seul emprunte le même parcours après sa mise en file.

| Phase | Traitement | Résultat |
|---|---|---|
| **1. Importer** | Sources enregistrées, veille PubMed, registre, exploration des références ; questions, énoncés, identités et provenances. | Travail fusionné dans une file durable. |
| **2. Compléter les dossiers** | Métadonnées manquantes des questions, recherche PubMed complémentaire, notices, textes accessibles, vérification d’identité, bibliométrie systématique et références. | Dossiers documentaires et graphe de citations. |
| **3. Analyser** | Caractériser une publication une fois puis évaluer sa pertinence pour ses questions candidates. | Faits scientifiques et décisions sourcées par couple. |
| **4. Synthétiser et construire** | Synthétiser uniquement les questions concernées, contre-lire et construire le site. | Fiches actualisées ; file acquittée seulement après succès. |

Les [diagrammes détaillés](methode/08_Pipeline_complete.md) expliquent chaque nœud avec un identifiant stable et des liens vers le code. Les anciens identifiants restent accessibles dans leur concordance. [07 — Pipeline autonome](methode/07_Pipeline_autonome.md) décrit les commandes et les reprises. [06 — Import historique](methode/06_Import_questions_sources.md) conserve la méthode documentaire initiale.

## Lancer et reprendre

```bash
# Collecte complète : sources configurées + veille/registre/références, puis traitement commun
/usr/bin/python3 -B scripts/collecte.py

# Sources configurées seules, avec les mêmes phases de traitement
/usr/bin/python3 -B scripts/collecte.py --sources-seulement

# Veille générale sans réimporter les sources
/usr/bin/python3 -B scripts/collecte.py --sans-sources --global

# Une source seule ; --questions peut borner explicitement un test clinique
/usr/bin/python3 -B scripts/pipeline_source.py config/sources/ssc2026.json

# Reprendre le travail après un échec, jusqu’à la synthèse et au build
/usr/bin/python3 -B scripts/traiter_lot.py

# Reprendre et vérifier aussi les dossiers absents/périmés de toute la base
/usr/bin/python3 -B scripts/traiter_lot.py --actualiser-base
```

`--apercu-documentaire` ajoute explicitement un build avant les lectures longues. Sans cette option, un seul build final est réalisé. `--sources-seulement` limite les imports, puis exécute le traitement commun. `--sans-references` désactive la découverte récursive de nouveaux articles ; les références des articles déjà présents restent collectées.

Pendant une collecte groupée, le lanceur transmet `ICU_ATLAS_DEFER_PROCESSING=1` aux adaptateurs pour éviter analyses et builds répétés. Ce réglage est interne, pas une configuration à maintenir manuellement. Les options historiques `--bibliometrie`, `--rattacher-publications`, `--organiser` et `--lecture-pico` restent acceptées ; elles n’ajoutent aucun parcours concurrent et ne lancent plus de pilote codé en dur.

La planification externe reste indiquée en pause et n’est pas activée par le code. Aucun commit ni push automatique. Le site distant est publié séparément après examen des changements.

## Sources et couverture

- **Source configurée :** SSC 2026, déclarée dans [sources_automatiques.json](config/sources_automatiques.json). Les imports antérieurs ESICM 2023, ATS 2024 et RFE SRLF 2019 restent dans le corpus, sans devenir automatiquement des sources actives.
- **PubMed :** veille selon [recherches.yaml](config/recherches.yaml), stratégies par question et recherches complémentaires. La veille repart du dernier succès avec trois jours de recouvrement. La fenêtre source initiale va du 1er janvier de l’année précédente au jour du passage ; `--depuis` et `--jusqua` permettent un historique explicite. Une requête exécutable n’est pas une garantie d’exhaustivité clinique.
- **ClinicalTrials.gov :** découverte d’essais interventionnels adultes actifs avec effectif prévu ≥ 300, et actualisation des NCT connus. Un enregistrement n’est pas un résultat publié.
- **OpenAlex :** exploration bornée des références, jusqu’à trois niveaux selon le type et le budget ; les cibles non résolues restent visibles.
- **SRLF/SFAR, MIR et replays :** un texte disponible peut être importé ; découverte systématique, connexion MIR et acquisition/transcription vidéo ne sont pas implémentées. Aucune veille par liste de journaux prioritaires n’est configurée.

Le rangement est demandé seulement pour une question non rangée ; la stratégie seulement si elle manque. Une proposition initiale suffit pour un cas clair. Les vues supplémentaires ne sont demandées que si un nouveau rangement est signalé incertain. Les choix existants sont conservés.

## Acquisition et bibliométrie systématiques

[enrichir_publications.py](scripts/enrichir_publications.py) est appelé par le lanceur commun pour les publications nouvelles/modifiées ; les collectes complètes vérifient aussi les dossiers absents ou périmés de toute la base, quel que soit le canal ou le statut de tri.

Les dossiers conservent notices PubMed/XML, résumés, MeSH, corrections, notices OpenAlex et Crossref, méthodes et sections ouvertes disponibles. Les méthodes et le texte complet partagent un même XML PMC. La vérification confronte DOI/PMID, titre normalisé, revue et année ; les contradictions sont mises en quarantaine. Le lanceur n’exécute plus séparément `notices_pubmed.py` et `verify_pubmed.py` ; ces outils restent utilisables pour un diagnostic explicite.

La bibliométrie sollicite OpenAlex, iCite, Semantic Scholar et Crossref selon les identifiants disponibles : citations, percentile, FWCI, RCR, APT, citations influentes, signal de revue et rétractions. Les anciennes valeurs ne sont pas supprimées en cas de panne. Les métriques payantes ou non implémentées restent vides. Les états distinguent disponibilité, absence, non-applicabilité, erreur et quarantaine.

Les dossiers frais sont réutilisés : pas de nouveau téléchargement systématique. Une tentative partielle redevient éligible après un jour ; les autres après 30 jours. Les réponses de fournisseur ont leurs propres caches ; un fournisseur en échec est temporisé pendant 60 secondes pour éviter de répéter sa panne sur tout le lot. Les délais de cache ne sont pas des minuteurs : ils s’appliquent au prochain lancement.

```bash
# Acquisition seule : ne lance ni analyse clinique, ni synthèse, ni build
/usr/bin/python3 -B scripts/enrichir_publications.py --all

# Réacquisition explicite d’un lot, avec contournement des caches
/usr/bin/python3 -B scripts/enrichir_publications.py ARMA-2000 PROSEVA-2013 --force
```

Le graphe `content/citations/latest.json` conserve les liens orientés entre publications connues, les preuves et les références non résolues. La source d’import et les requêtes ciblées peuvent proposer des rattachements à une question ; une citation ou un score bibliométrique ne crée pas une acceptation clinique.

## Analyse, synthèse et limites

[analyse_lot](scripts/pipeline_source.py) est le moteur unique des sources et de la veille. Les faits sont caractérisés par publication, y compris sans question candidate initiale. Les propositions sont ensuite enrichies par les faits documentés. Les décisions restent propres à chaque question et les citations exactes sont conservées. Les rattachements acceptés, les refus non suivis par la mémoire automatique et les décisions explicites sont préservés. Une décision automatique peut être réexaminée sur entrée nouvelle ; une nouvelle date de passage seule ne suffit pas.

Une publication peut rester scientifiquement indéterminée tout en ayant un PICO suffisamment documenté pour une question. Les statuts inconnus ne sont pas remplis artificiellement. Les contre-lectures de faits et d’acceptation sont conservées ; les panels sont réservés aux ambiguïtés. Ces lectures du même modèle ne constituent pas une validation scientifique indépendante.

[dossiers_questions.py](scripts/dossiers_questions.py) consomme uniquement les documents acquis et les décisions finales. Il ne télécharge plus de texte, ne complète plus les sous-tables et ne réarbitre plus de liens. Une synthèse inchangée est réutilisée. Chaque constat exige des citations exactes ; un refus de contre-lecture masque les affirmations proposées. Les besoins documentaires restent dans les limites du dossier, à reprendre en acquisition.

Une [expérience de lecture initiale groupée](scripts/evaluer_lecture_groupee.py) permet de comparer extraction des faits et comparaisons PICO en une seule réponse, sans appliquer ses conclusions. Les contrats et citations sont testés localement. Le test réel sur JUNG-2025 / SSC26-96 a été bloqué par la revue automatique d’autorisation de transmission au lecteur externe : **ce protocole ne remplace donc pas les lectures de production**. Un accord avec des décisions historiques ne constituerait pas à lui seul une validation clinique.

Les scores de maturité, le sens de l’effet et le rôle historique ne sont pas automatiquement déduits de la bibliométrie ou de la seule pertinence. Les nouveaux sujets sans correspondance ne créent pas systématiquement de nouvelles questions actives.

## Reprise et stockage

| Emplacement | Fonction |
|---|---|
| `data/` | Identités, questions, faits scientifiques, décisions et bibliométrie. |
| `config/` | Taxonomie, stratégies et sources enregistrées. |
| `content/rattachements/lots_en_attente.json` | File commune persistante, compatible avec les anciens lots. |
| `content/automatique/<lot>/` | Import source, questions, recherches et passages. |
| `content/publications/` | Dossiers documentaires communs et états des fournisseurs. |
| `content/citations/` | Graphe orienté et références non résolues. |
| `content/analyses/` | Empreintes des évaluations et décisions automatiques. |
| `content/traitements/` | Progression et bilan du traitement commun. |
| `content/dossiers_questions/` | Synthèses JSON/Markdown et historique. |
| `.cache/` | Caches techniques et réponses des lecteurs. |
| `docs/` | Site généré. |

La file est acquittée **après** les synthèses et le build. Une erreur conserve le travail en attente et produit une sortie non nulle. Les faits et décisions déjà validés ne sont pas relus à l’identique. Une indétermination documentaire peut être une issue terminale ; une panne technique n’est pas transformée en résultat clinique.

Un verrou commun `.atlas.lock` protège les commandes coopérantes. Les sous-processus héritent du verrou et les écritures invalides sont restaurées. Les modifications manuelles de CSV ne sont pas des transactions ; lancer un contrôle avant le build.

## Consulter le site

Ouvrir `docs/index.html` après construction. La carte et les fiches distinguent origine de la question, bibliographie citée, autres candidats, décisions de pertinence, faits disponibles, résultats interprétés et synthèse sourcée. Une citation rejetée cliniquement reste visible comme citation. Les questions non rangées restent hors de la carte.

Le navigateur lit le dernier build ; recharger après une actualisation locale. Les métriques et liens de citation sont exportés dans les données du site, sans publication des réponses brutes ni des textes complets. La visualisation interactive du graphe reste à développer.

## Recherche et tableau de bord développeur

La recherche centrale, au-dessus de la carte, accepte plusieurs mots dans un ordre libre et ignore
les accents. Elle parcourt les questions, leur PICO, leurs recommandations et les métadonnées des
publications du corpus (titre, auteur, revue, acronyme, PMID, DOI).

Le lien « résumé de la reco », à côté des accès aux publications de type recommandation, affiche
les questions associées avec leurs énoncés disponibles. Les sources de questions et rattachements
cliniques acceptés sont retenus ; les candidatures et simples citations ne suffisent pas. Le filtre
est conservé dans l’URL `?reco=<pub_id>` et la liste reste visible pendant la lecture d’une question.

`docs/developpeur.html`, accessible depuis l’en-tête, présente un instantané du dernier build :
comptages des tables, travaux paginés, file de traitement, recherche des publications, relations
publication–question distinguées par nature et état, citations entrantes/sortantes et provenances.
Un graphe biparti présente les propositions de rattachement (publications à gauche, questions à droite),
avec filtres de recherche et d’état, pagination de 12 liens, sélection au clavier et accès aux
justifications, scores de présélection et motifs de décision. Ces scores ne sont pas des probabilités
de pertinence clinique. Les questions non rangées restent inspectables dans ce tableau de bord. Les données dédiées sont
exportables dans `docs/data/developpeur.json` ; aucun traitement n’est déclenché par la consultation.

Le panneau « Analyse interactive des CSV », en bas de « Tables et états de tri », découvre tous
les CSV de `data/` à chaque build. Il propose une vue d’ensemble de la complétude, une vue croisée
de couverture des publications, des distributions et histogrammes Plotly, des filtres par champ
(présent, manquant, valeur), les profils de colonnes et l’export CSV des lignes filtrées. Les champs
JSON documentaires sont résumés et les états explicites comme `indetermine` restent des valeurs
renseignées. Les cellules vides, `null`, `{}` et `[]` sont considérées manquantes ; zéro et `non`
sont conservés. La présence d’une ligne de fiche ne garantit pas sa complétude ; les documents
acquis hors CSV ne sont pas mesurés dans cette vue. Plotly et les instantanés par table sont
chargés à l’ouverture du panneau, depuis les fichiers locaux du site.

Vérifications complémentaires : `node tests/test_navigation.cjs` et, avec le même Chrome temporaire
que pour les autres tests navigateur, `node tests/test_navigation_browser.cjs`.

## Vérifier et construire

L’interpréteur utilisé dans cet environnement est `/usr/bin/python3`, avec PyYAML disponible. Le lecteur Hermes configuré (`cartographe`) nécessite sa propre installation et son authentification ; les tests locaux simulent ses réponses et les API.

```bash
/usr/bin/python3 -B -m unittest discover -s tests -p 'test_*.py'
/usr/bin/python3 -B scripts/schema_base.py --check
/usr/bin/python3 -B scripts/build.py
node tests/test_carte.cjs
git diff --check
```

Les tests couvrent identité, pagination et caches, import différé, file durable, restauration sur échec, décisions mémorisées, analyse commune, synthèse sans effets de bord, citations exactes et consultation du site. Ils ne remplacent pas une évaluation clinique du protocole ni une vérification visuelle dans le navigateur.

Les [anciennes explications du README](methode/archives/README_avant_simplification_2026-12-23.md) sont archivées pour conserver les détails historiques ; le parcours opérationnel actuel est celui décrit ici.
