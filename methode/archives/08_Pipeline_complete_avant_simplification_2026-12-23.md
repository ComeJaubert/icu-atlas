> Archive du parcours antérieur. La [pipeline actuelle](../08_Pipeline_complete.md) comporte quatre phases.

# Pipeline complète — lecture par étapes

État du code décrit au **23 décembre 2026**. La source configurée est la SSC 2026 ; le test autonome clinique complet porte sur `SSC26-96`. Le cron externe reste indiqué en pause.

Commencer par la vue d’ensemble, puis ouvrir uniquement l’étape à examiner. Chaque diagramme est indépendant : les fichiers, les incidents et les détails de lecture ne traversent plus tout le parcours.

Chaque nœud possède un identifiant unique et stable, par exemple **P03-B** (étape 3, nœud B), **P00-G** (vue d’ensemble) ou **P06B-C** (cascade d’import). Cet identifiant figure dans le diagramme et dans son paragraphe explicatif. Il reste inchangé lors d’un déplacement ou d’une reformulation ; les nouveaux nœuds recevront un nouvel identifiant.

Sous chaque diagramme, les liens « Repères » conduisent aux paragraphes correspondants, y compris pour les décisions en losange. Le clic direct sur un nœud est également défini pour les lecteurs Mermaid qui l’autorisent. Chaque paragraphe précise les données utilisées, le mécanisme et le résultat. Les liens permettent d’ouvrir les scripts, configurations et tables concernés. Les diagrammes seuls restent compacts.

**Couleurs :** bleu = bibliographie documentaire ; vert = issue traitée ; rose = indétermination ou incident ; orange = opération distincte ou non branchée.

<a id="vue-ensemble"></a>

## Vue d’ensemble

```mermaid
flowchart TD
  P00-A["P00-A · Lancer la collecte"] --> P00-B["P00-B · 1 · Lire une source configurée"]
  P00-B --> P00-C["P00-C · 2 · Retrouver les questions<br/>et leur bibliographie"]
  P00-C --> P00-D["P00-D · 3 · Recherche et enrichissement<br/>Notices, bibliométrie et citations"]
  P00-D --> P00-E["P00-E · 4 · Analyse clinique commune<br/>Publication et rattachements"]
  P00-E --> P00-L["P00-L · Documents et synthèse sourcée<br/>Résultats, limites et contre-lecture"]
  P00-L --> P00-G{"P00-G · Collecte générale demandée ?"}
  P00-G -->|Oui| P00-H["P00-H · 6 · Veille, registre et citations"]
  P00-G -->|Non| P00-I["P00-I · 7 · Construire le site local"]
  P00-H --> P00-I
  P00-I --> P00-J["P00-J · Passage terminé"]
  P00-C -. "Dès l’import" .-> P00-K["P00-K · Bibliographie visible<br/>avant l’évaluation"]
  class P00-C,P00-K doc;
  class P00-J ok;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P00-A "#p00-a" "Lire l’explication"
  click P00-B "#p00-b" "Lire l’explication"
  click P00-C "#p00-c" "Lire l’explication"
  click P00-D "#p00-d" "Lire l’explication"
  click P00-E "#p00-e" "Lire l’explication"
  click P00-G "#p00-g" "Lire l’explication"
  click P00-H "#p00-h" "Lire l’explication"
  click P00-I "#p00-i" "Lire l’explication"
  click P00-J "#p00-j" "Lire l’explication"
  click P00-K "#p00-k" "Lire l’explication"
```


Repères : [P00-A](#p00-a) · [P00-B](#p00-b) · [P00-C](#p00-c) · [P00-D](#p00-d) · [P00-E](#p00-e) · [P00-G](#p00-g) · [P00-H](#p00-h) · [P00-I](#p00-i) · [P00-J](#p00-j) · [P00-K](#p00-k).

**Comment chaque nœud fonctionne**

<a id="p00-a"></a>

**P00-A · Lancer la collecte.** Entrée : commande locale et options. Mécanisme : exécuter [collecte.py](../../scripts/collecte.py) ; aucun lancement par ouverture du site.

<a id="p00-b"></a>

**P00-B · 1 · Lire une source configurée.** Entrée : [sources_automatiques.json](../../config/sources_automatiques.json) ou --source. Mécanisme : charger le manifeste et acquérir le texte disponible.

<a id="p00-c"></a>

**P00-C · 2 · Retrouver les questions — et leur bibliographie.** Entrée : texte et références de la source. Sortie : questions, passages cités et bibliographie_question.csv.

<a id="p00-d"></a>

**P00-D · 3 · Recherche et enrichissement.** Entrée : questions, publications et taxonomie. Mécanisme : ranger, compléter par PubMed, puis acquérir notices, textes accessibles, bibliométrie et références. Sortie : dossiers enrichis et graphe de citations, prêts pour l’analyse clinique.

<a id="p00-e"></a>

**P00-E · 4 · Analyse clinique commune.** Entrée : dossiers enrichis et questions candidates. Mécanisme : présélection, caractérisation de chaque publication, puis pertinence pour chaque question dans un même traitement. Les faits et les rattachements gardent leurs propres états et preuves.

<a id="p00-f"></a>

**Ancien repère P00-F.** L’évaluation des rattachements est intégrée à [l’étape 4](#tri), dans sa [sous-partie 4.2](#rattachement). Cet identifiant est conservé comme repère historique et ne sera pas réattribué.

<a id="p00-l"></a>

**P00-L · Documents et synthèse sourcée.** Après l'analyse clinique, la chaîne cherche les sections
ouvertes des publications acceptées et des recommandations antérieures citées dans l'argumentaire.
Elle complète les faits manquants et réexamine les conflits lorsque les documents changent.
La synthèse distingue propos attribués aux sources, protocoles, résultats et applicabilité.
Chaque constat renvoie à un passage exact ; les résultats exigent un couple accepté. Une
contre-lecture défavorable empêche la publication des constats. Les deux lectures utilisent le même
modèle ; la maturité et l'évaluation méthodologique restent des opérations distinctes.

Cette étape s'applique aussi aux nouveaux lots de la collecte générale, puis aux questions actives
en fin de collecte. Les erreurs techniques restent à reprendre. Un état partiel ou insuffisant
peut être une issue documentaire normale, avec limites et prochaines actions explicites.

Le build expose l'état et le périmètre du dossier, la recommandation source, la synthèse datée,
les faits des rattachements et les rejets consultables. Un changement des documents ou décisions
signale la synthèse comme à actualiser. Une rubrique vide ne prouve aucune absence dans la littérature.

Fichiers : [dossiers_questions.py](../../scripts/dossiers_questions.py), `content/dossiers_questions/`.

<a id="p00-h"></a>

**P00-H · 6 · Veille, registre et citations.** Entrée : stratégies de veille et publications connues. Mécanisme : PubMed, ClinicalTrials.gov et références OpenAlex.

<a id="p00-i"></a>

**P00-I · 7 · Construire le site local.** Entrée : CSV et contenus validés. Mécanisme : [build.py](../../scripts/build.py) produit les données et fichiers statiques dans docs/.

<a id="p00-j"></a>

**P00-J · Passage terminé.** Sortie : rapports et site local actualisés. Le push de publication et la planification restent séparés.

<a id="p00-k"></a>

**P00-K · Bibliographie visible — avant l’évaluation.** Entrée : citations identifiées à l’import. Mécanisme : premier build, sans attendre le jugement de pertinence.

<a id="p00-g"></a>

**P00-G · Collecte générale demandée ?** Avec collecte.py, la suite générale est exécutée sauf avec --sources-seulement. Un appel direct à pipeline_source.py se termine après la chaîne source.


<a id="p00-l"></a>

**Ancien repère P00-L.** L’enrichissement commun est intégré à [l’étape 3](#recherche), dans sa [sous-partie 3.2](#enrichissement). Cet identifiant est conservé comme repère historique et ne sera pas réattribué.

Fichiers concernés : [collecte.py](../../scripts/collecte.py), [pipeline_source.py](../../scripts/pipeline_source.py), [build.py](../../scripts/build.py).


[Ouvrir cette vue seule](../diagrammes_pipeline/00_vue_historique.mmd).

## Accès aux détails

- [1 · Déclenchement et sources](#sources)
- [2 · Questions et bibliographie documentaire](#questions)
- [3 · Recherche et enrichissement des données](#recherche)
- [3.1 · Rangement et recherche PubMed](#recherche-pubmed)
- [3.2 · Acquisition commune : notices, bibliométrie et citations](#enrichissement)
- [4 · Analyse clinique commune](#tri)
- [4.1 · Présélection et caractérisation de la publication](#caracterisation)
- [4.2 · Pertinence pour chaque question](#rattachement)
- [6 · Collecte générale et cascade des nouveaux lots](#collecte)
- [7 · Ce qui apparaît sur le site](#site)
- [8 · Contrôles et reprises](#fiabilite)
- [Données conservées](#donnees)

---

<a id="sources"></a>

## 1 · Déclenchement et sources

`collecte.py` traite les sources enregistrées avant la collecte générale. `pipeline_source.py` traite directement une source et s’arrête après son build. La notice bibliographique du document doit déjà exister dans la base.

La seule source configurée actuellement est **SSC 2026**. Les questions ESICM 2023, ATS 2024 et RFE SRLF 2019 proviennent d’imports antérieurs. Leur présence dans la base ne les inscrit pas automatiquement dans la liste des sources à traiter.

```mermaid
flowchart TD
  P01-A["P01-A · collecte.py"] --> P01-B["P01-B · Verrou commun<br/>Contrôle de la base"]
  P01-B --> P01-C{"P01-C · Traiter les sources ?"}
  P01-C -->|Oui| P01-D["P01-D · Liste configurée<br/>ou option --source"]
  P01-C -->|Non| P01-G["P01-G · Vers la collecte générale · étape 6"]
  P01-D --> P01-E["P01-E · Texte local ou URL publique<br/>Texte, HTML ou PDF disponible"]
  P01-H["P01-H · pipeline_source.py + manifeste"] --> P01-E
  P01-E --> P01-F["P01-F · Contrôler la version<br/>et la structure du document"]
  P01-F --> P01-I["P01-I · Vers les questions et références · étape 2"]
  class P01-I ok;
  class P01-G doc;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P01-A "#p01-a" "Lire l’explication"
  click P01-B "#p01-b" "Lire l’explication"
  click P01-C "#p01-c" "Lire l’explication"
  click P01-D "#p01-d" "Lire l’explication"
  click P01-G "#p01-g" "Lire l’explication"
  click P01-E "#p01-e" "Lire l’explication"
  click P01-H "#p01-h" "Lire l’explication"
  click P01-F "#p01-f" "Lire l’explication"
  click P01-I "#p01-i" "Lire l’explication"
```


Repères : [P01-A](#p01-a) · [P01-B](#p01-b) · [P01-C](#p01-c) · [P01-D](#p01-d) · [P01-G](#p01-g) · [P01-E](#p01-e) · [P01-H](#p01-h) · [P01-F](#p01-f) · [P01-I](#p01-i).

**Comment chaque nœud fonctionne**

<a id="p01-a"></a>

**P01-A · collecte.py.** Entrée : options de ligne de commande. Mécanisme : orchestrer sources configurées puis collecte générale.

<a id="p01-b"></a>

**P01-B · Verrou commun — Contrôle de la base.** Entrée : fichiers de la base. Mécanisme : verrou entre commandes coopérantes et validation du schéma.

<a id="p01-d"></a>

**P01-D · Liste configurée — ou option --source.** Entrée : config/sources_automatiques.json ; --source remplace la liste. Sortie : manifestes à traiter successivement.

<a id="p01-g"></a>

**P01-G · Vers la collecte générale · étape 6.** Entrée : --sans-sources ou suite de la collecte. Sortie : exécution du parcours décrit à l’étape 6.

<a id="p01-e"></a>

**P01-E · Texte local ou URL publique — Texte, HTML ou PDF disponible.** Entrée : chemin local ou URL du manifeste. Mécanisme : lire le texte ; sinon télécharger et extraire HTML ou PDF.

<a id="p01-h"></a>

**P01-H · pipeline_source.py + manifeste.** Entrée : un manifeste choisi explicitement. Mécanisme : lancer une seule chaîne source jusqu’au build final.

<a id="p01-f"></a>

**P01-F · Contrôler la version — et la structure du document.** Entrée : texte, empreinte et attentes du manifeste. Mécanisme : vérifier les contraintes disponibles ; une correction signalée reste à vérifier.

<a id="p01-i"></a>

**P01-I · Vers les questions et références · étape 2.** Sortie : texte exploitable et identité de la source. Prérequis : sa notice bibliographique existe dans publications.csv.

<a id="p01-c"></a>

**P01-C · Traiter les sources ?** Les sources sont traitées par défaut. --sans-sources les saute ; --source choisit explicitement les manifestes à traiter.

Fichiers concernés : [collecte.py](../../scripts/collecte.py), [pipeline_source.py](../../scripts/pipeline_source.py), [sources_automatiques.json](../../config/sources_automatiques.json), [ssc2026.json](../../config/sources/ssc2026.json).


| Entrée | Comportement |
|---|---|
| `collecte.py --sources-seulement` | Sources configurées, jusqu’au site local. |
| `collecte.py --source MANIFESTE` | Source explicitement choisie, puis collecte générale. |
| `collecte.py --sans-sources` | Collecte générale seule. |
| `pipeline_source.py MANIFESTE` | Une source seule, avec évaluation. |
| `importer_source.py --appliquer` | Import documentaire bas niveau et build, sans évaluation clinique. |

**Non branchés :** découverte automatique SRLF/SFAR, authentification MIR, acquisition des replays et veille par liste de journaux prioritaires. La planification externe reste indiquée en pause.

[Ouvrir le diagramme seul](../diagrammes_pipeline/01_sources.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="questions"></a>

## 2 · Questions et bibliographie documentaire

Deux informations sont produites : la formulation de la question et les publications que la source cite dans son argumentaire. La relation documentaire devient visible avant l’évaluation clinique.

```mermaid
flowchart TD
  P02-A["P02-A · Extraire décisions, énoncés<br/>et références"] --> P02-B{"P02-B · Question déjà connue ?"}
  P02-B -->|Oui| P02-C["P02-C · Réutiliser l’identifiant<br/>Ajouter la provenance"]
  P02-B -->|Non| P02-D["P02-D · Formuler un PICO<br/>et le contre-lire"]
  P02-D --> P02-E{"P02-E · Formulation fondée ?"}
  P02-E -->|Oui| P02-F["P02-F · Créer une question proposée"]
  P02-E -->|Non après révisions| P02-G["P02-G · Signaler l’indétermination<br/>Sans inventer de question"]
  P02-A --> P02-H["P02-H · Identifier les références<br/>dans la base puis PubMed"]
  P02-C --> P02-I["P02-I · Relier les références identifiées<br/>à la question et à la source"]
  P02-F --> P02-I
  P02-H --> P02-I
  P02-I --> P02-J["P02-J · Enregistrer les passages<br/>et les couples à évaluer"]
  P02-J --> P02-K["P02-K · Premier build<br/>Bibliographie visible"]
  P02-K --> P02-L["P02-L · Vers le rangement et PubMed · étape 3"]
  class P02-I,P02-J,P02-K doc;
  class P02-G uncertain;
  class P02-L ok;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P02-A "#p02-a" "Lire l’explication"
  click P02-B "#p02-b" "Lire l’explication"
  click P02-C "#p02-c" "Lire l’explication"
  click P02-D "#p02-d" "Lire l’explication"
  click P02-E "#p02-e" "Lire l’explication"
  click P02-F "#p02-f" "Lire l’explication"
  click P02-G "#p02-g" "Lire l’explication"
  click P02-H "#p02-h" "Lire l’explication"
  click P02-I "#p02-i" "Lire l’explication"
  click P02-J "#p02-j" "Lire l’explication"
  click P02-K "#p02-k" "Lire l’explication"
  click P02-L "#p02-l" "Lire l’explication"
```


Repères : [P02-A](#p02-a) · [P02-B](#p02-b) · [P02-C](#p02-c) · [P02-D](#p02-d) · [P02-E](#p02-e) · [P02-F](#p02-f) · [P02-G](#p02-g) · [P02-H](#p02-h) · [P02-I](#p02-i) · [P02-J](#p02-j) · [P02-K](#p02-k) · [P02-L](#p02-l).

**Comment chaque nœud fonctionne**

<a id="p02-a"></a>

**P02-A · Extraire décisions, énoncés — et références.** Entrée : texte et manifeste. Mécanisme : adaptateur SSC numéroté, ou extraction structurée par fenêtres chevauchantes.

<a id="p02-c"></a>

**P02-C · Réutiliser l’identifiant — Ajouter la provenance.** Entrée : correspondances connues du manifeste. Sortie : même question_id ; ajout de l’énoncé et de son origine.

<a id="p02-d"></a>

**P02-D · Formuler un PICO — et le contre-lire.** Entrée : énoncé et passages exacts. Mécanisme : formulation structurée puis contre-lecture par le modèle ; citations contrôlées.

<a id="p02-f"></a>

**P02-F · Créer une question proposée.** Entrée : PICO fondé sur la source. Sortie : ligne proposée dans [questions.csv](../../data/questions.csv) ; inconnues laissées explicites.

<a id="p02-g"></a>

**P02-G · Signaler l’indétermination — Sans inventer de question.** Entrée : formulation non étayée après révisions. Sortie : incident documenté dans le rapport, sans question inventée.

<a id="p02-h"></a>

**P02-H · Identifier les références — dans la base puis PubMed.** Entrée : titre, revue, année et identifiants cités. Mécanisme : chercher en base puis PubMed ; titre normalisé, année à ±1.

<a id="p02-i"></a>

**P02-I · Relier les références identifiées — à la question et à la source.** Entrée : question, référence identifiée et source citante. Sortie : relation documentaire dans bibliographie_question.csv.

<a id="p02-j"></a>

**P02-J · Enregistrer les passages — et les couples à évaluer.** Entrée : citation et portée de la section. Sortie : preuves avec passage et positions ; couples proposés dans liens_candidats.csv.

<a id="p02-k"></a>

**P02-K · Premier build — Bibliographie visible.** Entrée : base enrichie de citations. Mécanisme : [build.py](../../scripts/build.py) ; bibliographie visible pour les questions déjà rangées.

<a id="p02-l"></a>

**P02-L · Vers le rangement et PubMed · étape 3.** Entrée : questions importées et bibliographie conservée. Suite : compléter le classement et les recherches manquantes.

<a id="p02-b"></a>

**P02-B · Question déjà connue ?** Les correspondances du manifeste permettent de réutiliser un question_id connu. À défaut, la chaîne passe à la formulation d’une question.

<a id="p02-e"></a>

**P02-E · Formulation fondée ?** La formulation et sa contre-lecture doivent être étayées par les passages du document. Après les révisions bornées, une formulation non fondée reste signalée comme indéterminée.

Fichiers concernés : [pipeline_source.py](../../scripts/pipeline_source.py), [importer_source.py](../../scripts/importer_source.py), [lib_bibliographie.py](../../scripts/lib_bibliographie.py), [question_sources.csv](../../data/question_sources.csv), [enonces.csv](../../data/enonces.csv).


- Le PICO précise population, intervention, comparateur et critère lorsqu’il est disponible. Un comparateur reconstruit est signalé comme implicite.
- Les énoncés et leur provenance restent localisés. Une référence citée dans une section commune à plusieurs énoncés conserve cette portée partagée.
- L’identification d’une référence utilise le titre normalisé, la revue et l’année à ±1. Les références non résolues restent dans les rapports.
- La citation est stockée dans `bibliographie_question.csv`. Un rejet clinique ultérieur ne la supprime pas.
- Le premier build affiche les questions déjà rangées. Les nouvelles questions non rangées restent dans le compteur « à ranger ».

[Ouvrir le diagramme seul](../diagrammes_pipeline/02_questions_bibliographie.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="recherche"></a>

## 3 · Recherche et enrichissement des données

Cette étape regroupe les anciennes étapes 3 et 9 : les questions sont rangées, la littérature est complétée, puis les publications sont enrichies systématiquement. Le même module d’acquisition sert aux imports de source et à la veille générale. L’analyse clinique commence ensuite à l’étape 4.

Les identifiants P03-* et P09-* sont conservés. Les numéros historiques 6 à 8 des autres étapes restent inchangés pour préserver les références existantes.

<a id="recherche-pubmed"></a>

### 3.1 · Rangement et recherche PubMed

Les questions sans rangement ou sans recherche sont examinées sous trois consignes : Rassembleur, Délimiteur et Décomposeur. Le rangement utilise les thématiques existantes et les votes sont journalisés.

```mermaid
flowchart TD
  P03-A["P03-A · Questions et bibliographie importées"] --> P03-B["P03-B · Compléter le rangement<br/>et les requêtes manquantes"]
  P03-B --> P03-C["P03-C · Deuxième build<br/>Nouvelles questions rangées visibles"]
  P03-C --> P03-D["P03-D · Définir les bornes de recherche"]
  P03-D --> P03-E["P03-E · Interroger PubMed<br/>pour chaque question"]
  P03-E --> P03-F{"P03-F · Requête exploitable ?"}
  P03-F -->|À corriger| P03-G["P03-G · Corriger automatiquement<br/>puis réessayer"]
  P03-G --> P03-E
  P03-F -->|Oui| P03-H["P03-H · Récupérer les notices<br/>Dédoublonner PMID et DOI"]
  P03-H --> P03-I{"P03-I · Identité cohérente ?"}
  P03-I -->|Non| P03-J["P03-J · Isoler le cas<br/>dans le rapport"]
  P03-I -->|Oui| P03-K["P03-K · Importer les notices<br/>et proposer leurs liens"]
  P03-K --> P03-M["P03-M · Enrichissement commun<br/>des publications importées"]
  P03-M --> P03-L["P03-L · Vers l’analyse clinique · étape 4"]
  class P03-C doc;
  class P03-J uncertain;
  class P03-L ok;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P03-A "#p03-a" "Lire l’explication"
  click P03-B "#p03-b" "Lire l’explication"
  click P03-C "#p03-c" "Lire l’explication"
  click P03-D "#p03-d" "Lire l’explication"
  click P03-E "#p03-e" "Lire l’explication"
  click P03-F "#p03-f" "Lire l’explication"
  click P03-G "#p03-g" "Lire l’explication"
  click P03-H "#p03-h" "Lire l’explication"
  click P03-I "#p03-i" "Lire l’explication"
  click P03-J "#p03-j" "Lire l’explication"
  click P03-K "#p03-k" "Lire l’explication"
  click P03-L "#p03-l" "Lire l’explication"
  click P03-M "#p03-m" "Lire l’explication"
```


Repères : [P03-A](#p03-a) · [P03-B](#p03-b) · [P03-C](#p03-c) · [P03-D](#p03-d) · [P03-E](#p03-e) · [P03-F](#p03-f) · [P03-G](#p03-g) · [P03-H](#p03-h) · [P03-I](#p03-i) · [P03-J](#p03-j) · [P03-K](#p03-k) · [P03-L](#p03-l) · [P03-M](#p03-m).

**Comment chaque nœud fonctionne**

<a id="p03-a"></a>

**P03-A · Questions et bibliographie importées.** Entrée : [questions.csv](../../data/questions.csv), origines et bibliographie_question.csv. Mécanisme : sélectionner les questions du périmètre de la source.

<a id="p03-b"></a>

**P03-B · Compléter le rangement — et les requêtes manquantes.** Entrée : PICO, taxonomie et requêtes connues. Mécanisme : trois consignes du modèle, vote majoritaire, Délimiteur en secours ; requête MeSH et texte libre si absente.

<a id="p03-c"></a>

**P03-C · Deuxième build — Nouvelles questions rangées visibles.** Entrée : classement enregistré dans la base. Mécanisme : [build.py](../../scripts/build.py) rend les nouvelles questions rangées accessibles sur la carte.

<a id="p03-d"></a>

**P03-D · Définir les bornes de recherche.** Entrée : options de dates. Défaut : 1er janvier de l’année précédente jusqu’au jour du passage ; pas toute la littérature historique.

<a id="p03-e"></a>

**P03-E · Interroger PubMed — pour chaque question.** Entrée : requête CSV, sinon configuration, sinon parent. Mécanisme : recherche PubMed datée et récupération des résultats par question.

<a id="p03-g"></a>

**P03-G · Corriger automatiquement — puis réessayer.** Entrée : avertissements et traduction PubMed. Mécanisme : réviser la requête et relancer avec un nombre borné de corrections.

<a id="p03-h"></a>

**P03-H · Récupérer les notices — Dédoublonner PMID et DOI.** Entrée : résultats PubMed et publications existantes. Mécanisme : récupérer les notices et comparer PMID et DOI pour éviter les doublons.

<a id="p03-j"></a>

**P03-J · Isoler le cas — dans le rapport.** Entrée : identifiants contradictoires. Sortie : quarantaine et motif dans le rapport ; pas de fusion silencieuse.

<a id="p03-k"></a>

**P03-K · Importer les notices — et proposer leurs liens.** Entrée : notices d’identité cohérente. Sortie : [publications.csv](../../data/publications.csv) et couples proposés dans [liens_candidats.csv](../../data/liens_candidats.csv) ; pertinence non encore décidée.

<a id="p03-l"></a>

**P03-L · Vers l’analyse clinique · étape 4.** Entrée : références de la source et résultats complémentaires. Suite : présélection puis documentation des publications.

<a id="p03-f"></a>

**P03-F · Requête exploitable ?** Les avertissements et la traduction de la requête renvoyés par PubMed déterminent si une correction est nécessaire. Les essais de correction sont bornés et journalisés.

<a id="p03-i"></a>

**P03-I · Identité cohérente ?** Les PMID et DOI des notices sont confrontés aux identités déjà connues. Une contradiction entraîne une quarantaine plutôt qu’une fusion.


<a id="p03-m"></a>

**P03-M · Enrichissement commun des publications importées.** Entrée : source, bibliographie et publications candidates. Mécanisme : [enrichir_publications.py](../../scripts/enrichir_publications.py) collecte notices, bibliométrie, références et méthodes ouvertes ; ses textes sont ensuite utilisés pour les lectures. Voir [P09-A](#p09-a).

Fichiers concernés : [pipeline_source.py](../../scripts/pipeline_source.py), [taxonomie.yaml](../../config/taxonomie.yaml), [recherches.yaml](../../config/recherches.yaml), [decisions.csv](../../data/decisions.csv).


| Paramètre | Règle actuelle |
|---|---|
| Rangement | Majorité ; Délimiteur en secours. Une question proposée rangée devient active, sans maturité implicite. |
| Requête existante | Priorité : requête CSV → configuration → héritage du parent. |
| Requête manquante | Génération de synonymes MeSH et texte libre. |
| Fenêtre par défaut | 1er janvier de l’année précédente jusqu’au jour du passage. |
| Recherche historique | Bornes modifiables explicitement. |
| Résultats | Notices et couples proposés, sans liste de PMID à sélectionner manuellement. |

Les requêtes, traductions PubMed, avertissements, bornes et quarantaines sont conservés. Une requête exécutable ne garantit pas l’exhaustivité clinique.

[Ouvrir le diagramme seul](../diagrammes_pipeline/03_rangement_pubmed.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="enrichissement"></a>

### 3.2 · Acquisition commune : notices, bibliométrie et citations

Cette seconde partie de l’étape 3 est partagée par les parcours source et veille. Elle prépare les dossiers avant l’étape 4, sans attendre qu’une publication soit retenue. Le préfixe historique P09-* reste stable ; il ne désigne plus une étape séparée.

```mermaid
flowchart TD
  P09-A["P09-A · Sélectionner le lot<br/>ou toute la base"] --> P09-B["P09-B · Acquérir notices et textes<br/>accessibles"]
  P09-A --> P09-C["P09-C · Collecter la bibliométrie<br/>systématiquement"]
  P09-B --> P09-D["P09-D · Conserver les références<br/>et leurs identifiants"]
  P09-C --> P09-E["P09-E · Sauvegarder les dossiers<br/>et les limites par source"]
  P09-D --> P09-E
  P09-E --> P09-F["P09-F · Construire le graphe orienté<br/>entre publications connues"]
  P09-F --> P09-G["P09-G · Proposer les liens documentaires<br/>puis évaluer le PICO séparément"]
  click P09-A "#p09-a" "Lire l’explication"
  click P09-B "#p09-b" "Lire l’explication"
  click P09-C "#p09-c" "Lire l’explication"
  click P09-D "#p09-d" "Lire l’explication"
  click P09-E "#p09-e" "Lire l’explication"
  click P09-F "#p09-f" "Lire l’explication"
  click P09-G "#p09-g" "Lire l’explication"
```

Repères : [P09-A](#p09-a) · [P09-B](#p09-b) · [P09-C](#p09-c) · [P09-D](#p09-d) · [P09-E](#p09-e) · [P09-F](#p09-f) · [P09-G](#p09-g).

<a id="p09-a"></a>

**P09-A · Sélectionner le lot ou toute la base.** [enrichir_publications.py](../../scripts/enrichir_publications.py) reçoit les identifiants d’un import ou `--all`. Les publications exclues restent éligibles aux données documentaires. Les dossiers frais sont réutilisés ; les dossiers partiels redeviennent éligibles après un jour. Un NCT seul reste un enregistrement de registre, sans métriques d’article inventées.

<a id="p09-b"></a>

**P09-B · Acquérir notices et textes accessibles.** [lib_pubmed.py](../../scripts/lib_pubmed.py) conserve XML, résumé, MeSH, types, identifiants et corrections. OpenAlex apporte sa notice complète et son résumé reconstruit depuis l’index ; Crossref apporte ses métadonnées et son résumé quand présent. [pico_textes.py](../../scripts/pico_textes.py) récupère les méthodes ouvertes Europe PMC/PMC quand un PMCID est connu. Les textes fermés ne sont pas contournés. [lib_questions.py](../../scripts/lib_questions.py) ajoute les passages acquis au dossier de comparaison PICO.

<a id="p09-c"></a>

**P09-C · Collecter la bibliométrie systématiquement.** [bibliometrie.py](../../scripts/bibliometrie.py) interroge OpenAlex, iCite, Semantic Scholar et Crossref selon les identifiants disponibles. OpenAlex est groupé par 50 DOI, iCite par 200 PMID. Citations, percentiles, FWCI, RCR, APT, citations influentes, signal de revue et rétractions alimentent [bibliometrie.csv](../../data/bibliometrie.csv) lorsqu’ils sont disponibles. Les indicateurs non fournis, payants ou non implémentés restent vides.

<a id="p09-d"></a>

**P09-D · Conserver les références et leurs identifiants.** La liste détaillée OpenAlex, les références Crossref et les références du XML PubMed sont conservées avec leurs identifiants et leur texte. Un repli sur `referenced_works` reste possible. Une référence non identifiée n’est pas supprimée. Ce traitement collecte les références des publications présentes sans importer récursivement toutes les cibles ; la découverte de nouveaux articles reste le rôle de [collecter_references.py](../../scripts/collecter_references.py).

<a id="p09-e"></a>

**P09-E · Sauvegarder les dossiers et les limites par source.** Chaque dossier `content/publications/publication_<empreinte>.json` contient données brutes, passages, métriques, références, origines de questions et dates. Les états distinguent disponibilité, absence, non-applicabilité, erreur et quarantaine. Les conflits d’identité ne deviennent pas des preuves. Une panne ne supprime pas les passages, références et métriques déjà acquis. Le bilan est dans `content/publications/latest.json`.

<a id="p09-f"></a>

**P09-F · Construire le graphe orienté entre publications connues.** DOI, PMID et identifiant OpenAlex sont rapprochés par identité exacte ; les citations contextualisées de [bibliographie_question.csv](../../data/bibliographie_question.csv) sont également reprises. Chaque arête `citant → cité` conserve ses preuves. Les identifiants ambigus et cibles absentes restent dans `non_resolues` de `content/citations/latest.json`. Les prochains imports peuvent résoudre ces cibles sans réinterroger les sources. Aucune proximité de titre n’est transformée en citation.

<a id="p09-g"></a>

**P09-G · Proposer les liens documentaires puis évaluer le PICO séparément.** Une origine explicite de question, une citation contextualisée ou une requête ciblée de veille peut créer un candidat dans [liens_candidats.csv](../../data/liens_candidats.csv). La veille conserve ses appariements dans `content/veille/origines_questions.json`. Les références d’une étude source peuvent proposer des candidats ; la bibliographie globale d’une recommandation ou d’une revue ne se distribue pas à toutes ses questions. Les décisions existantes restent mémorisées. [gerer_questions.py](../../scripts/gerer_questions.py) et [arbitrer_liens.py](../../scripts/arbitrer_liens.py), ou la chaîne source, évaluent ensuite les textes PICO : les métriques et citations seules ne prouvent pas la pertinence clinique.

[Ouvrir le diagramme seul](../diagrammes_pipeline/09_enrichissement_commun.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="tri"></a>

## 4 · Analyse clinique commune : publication et rattachements

Les anciennes étapes 4 et 5 forment un seul traitement par publication : caractériser l’étude une fois, puis comparer son dossier à chacune des questions candidates. Les méthodes acquises pendant la caractérisation sont réutilisées lors des comparaisons ; il n’y a pas de commande intermédiaire à lancer dans le parcours source. Les deux diagrammes ci-dessous détaillent les sous-parties de cette même étape.

Deux sorties restent distinctes : le statut scientifique de la publication et la pertinence de chaque couple question–publication. Une étude peut ainsi être pertinente pour une question et hors sujet pour une autre. Les identifiants P04-* et P05-* restent stables.

Dans la chaîne source, [analyse_publication](../../scripts/pipeline_source.py) réalise ce traitement commun après la présélection, avec un enregistrement transactionnel des faits et décisions. La cascade générale conserve son arbitrage PICO : son enrichissement ne lance pas à lui seul un tri scientifique complet de toute la base.

<a id="caracterisation"></a>

### 4.1 · Présélection et caractérisation de la publication

```mermaid
flowchart TD
  P04-A["P04-A · Couples proposés ou à réexaminer"] --> P04-B["P04-B · Deux lectures de présélection<br/>avec citations exactes"]
  P04-B --> P04-C{"P04-C · Rejet concordant<br/>sur le même axe ?"}
  P04-C -->|Oui| P04-D["P04-D · Rejeter le couple<br/>Conserver la citation documentaire"]
  P04-C -->|Non ou doute| P04-E["P04-E · Lire la publication<br/>Extraire ses faits"]
  P04-E --> P04-F["P04-F · Contre-lire les faits<br/>Compléter par les méthodes si disponibles"]
  P04-F --> P04-G{"P04-G · Issue du tri"}
  P04-G -->|Documentée| P04-H["P04-H · Retenue<br/>Renseigner sa sous-table"]
  P04-G -->|Faits insuffisants| P04-I["P04-I · Indéterminée<br/>Ne pas remplir les inconnues"]
  P04-G -->|Hors champ| P04-J["P04-J · Exclue avec motif<br/>Rejeter ses couples du périmètre"]
  P04-H --> P04-K["P04-K · Comparer aux questions · étape 4.2"]
  P04-I --> P04-K
  class P04-D doc;
  class P04-I uncertain;
  class P04-K ok;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P04-A "#p04-a" "Lire l’explication"
  click P04-B "#p04-b" "Lire l’explication"
  click P04-C "#p04-c" "Lire l’explication"
  click P04-D "#p04-d" "Lire l’explication"
  click P04-E "#p04-e" "Lire l’explication"
  click P04-F "#p04-f" "Lire l’explication"
  click P04-G "#p04-g" "Lire l’explication"
  click P04-H "#p04-h" "Lire l’explication"
  click P04-I "#p04-i" "Lire l’explication"
  click P04-J "#p04-j" "Lire l’explication"
  click P04-K "#p04-k" "Lire l’explication"
```


Repères : [P04-A](#p04-a) · [P04-B](#p04-b) · [P04-C](#p04-c) · [P04-D](#p04-d) · [P04-E](#p04-e) · [P04-F](#p04-f) · [P04-G](#p04-g) · [P04-H](#p04-h) · [P04-I](#p04-i) · [P04-J](#p04-j) · [P04-K](#p04-k).

**Comment chaque nœud fonctionne**

<a id="p04-a"></a>

**P04-A · Couples proposés ou à réexaminer.** Entrée : [liens_candidats.csv](../../data/liens_candidats.csv) et décisions existantes. Mécanisme : choisir les couples du périmètre restant à traiter.

<a id="p04-b"></a>

**P04-B · Deux lectures de présélection — avec citations exactes.** Entrée : PICO question et texte disponible. Mécanisme : deux lectures du même modèle sous consignes distinctes ; preuves citées vérifiées.

<a id="p04-d"></a>

**P04-D · Rejeter le couple — Conserver la citation documentaire.** Entrée : deux contradictions concordantes sur le même axe. Sortie : rejet motivé du couple ; [bibliographie_question.csv](../../data/bibliographie_question.csv) est conservée.

<a id="p04-e"></a>

**P04-E · Lire la publication — Extraire ses faits.** Entrée : notice, résumé et texte accessible. Mécanisme : extraire type d’étude et faits exigés par ce type, avec passages sources.

<a id="p04-f"></a>

**P04-F · Contre-lire les faits — Compléter par les méthodes si disponibles.** Entrée : faits extraits et documents. Mécanisme : contre-lecture ; récupération des méthodes ouvertes si nécessaire et disponible.

<a id="p04-h"></a>

**P04-H · Retenue — Renseigner sa sous-table.** Entrée : faits obligatoires documentés. Sortie : statut_tri retenu et caractéristiques dans la sous-table du type d’étude.

<a id="p04-i"></a>

**P04-I · Indéterminée — Ne pas remplir les inconnues.** Entrée : informations insuffisantes. Sortie : statut_tri indetermine ; champs inconnus non inventés.

<a id="p04-j"></a>

**P04-J · Exclue avec motif — Rejeter ses couples du périmètre.** Entrée : motifs de hors-champ établis. Sortie : statut_tri exclu et rejet des couples du périmètre.

<a id="p04-k"></a>

**P04-K · Comparer aux questions · étape 4.2.** Entrée : même dossier documentaire, avec les méthodes ajoutées pendant la caractérisation. Suite : évaluer chaque couple dans le même traitement, en conservant des décisions distinctes par question.

<a id="p04-c"></a>

**P04-C · Rejet concordant — sur le même axe ?** Le rejet précoce exige deux conclusions concordantes, avec citations vérifiées, sur le même axe du PICO. Un doute ou un désaccord mène à la lecture complète.

<a id="p04-g"></a>

**P04-G · Issue du tri** Les faits obligatoires du type d’étude et le champ de la publication déterminent l’issue : retenue si documentée, indéterminée si insuffisante, exclue si hors champ.

Fichiers concernés : [pipeline_source.py](../../scripts/pipeline_source.py), [publications.csv](../../data/publications.csv), [essais.csv](../../data/essais.csv), [revues.csv](../../data/revues.csv).


- Les publications déjà exclues sont écartées ; les rattachements déjà acceptés et les décisions de tri retenues ou exclues sont préservés.
- Les deux présélections sont des lectures indépendantes sous consignes différentes du même modèle. Le rejet exige une contradiction citée et concordante.
- Si tous les couples d’une publication sont écartés à la présélection, une publication encore à trier devient globalement indéterminée ; aucune rétention scientifique n’est inventée.
- Le tri exige les faits obligatoires du type retenu : essai, observationnel, revue, recommandation ou physiologie. Les références citées par une étude ne sont pas prises pour son protocole.
- Une publication peut rester indéterminée globalement et avoir un PICO suffisamment documenté pour évaluer un rattachement.

[Ouvrir le diagramme seul](../diagrammes_pipeline/04_tri_publications.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="rattachement"></a>

### 4.2 · Pertinence pour chaque question

Cette étape évalue la pertinence pour une question. L’acceptation d’un lien n’attribue pas automatiquement un effet favorable, un rôle historique ou un statut de maturité.

```mermaid
flowchart TD
  P05-A["P05-A · Publication et question à comparer"] --> P05-B{"P05-B · Texte au-delà du titre ?"}
  P05-B -->|Non| P05-U["P05-U · Pertinence indéterminée"]
  P05-B -->|Oui| P05-C{"P05-C · PICO structuré égal<br/>et contrôles satisfaits ?"}
  P05-C -->|Oui| P05-V["P05-V · Rattachement accepté"]
  P05-C -->|Non| P05-D["P05-D · Lecture PICO sourcée"]
  P05-D --> P05-E{"P05-E · Première conclusion"}
  P05-E -->|Hors sujet| P05-R["P05-R · Couple rejeté avec motif"]
  P05-E -->|Rattachable| P05-F["P05-F · Contre-lecture"]
  P05-F --> P05-G{"P05-G · Conclusion concordante ?"}
  P05-G -->|Oui| P05-V
  P05-G -->|Non| P05-H{"P05-H · Méthodes ouvertes disponibles<br/>et pas encore ajoutées ?"}
  P05-E -->|Ambiguë| P05-H
  P05-H -->|Oui| P05-I["P05-I · Ajouter les méthodes<br/>Europe PMC puis PMC"]
  P05-I --> P05-D
  P05-H -->|Non| P05-J["P05-J · Panel de trois rôles<br/>Conciliation si nécessaire"]
  P05-J -->|Directe ou indirecte| P05-V
  P05-J -->|Hors sujet| P05-R
  P05-J -->|Toujours indéterminée| P05-U
  P05-V --> P05-K["P05-K · Sauvegarder les décisions<br/>puis build final de la source"]
  P05-R --> P05-K
  P05-U --> P05-K
  class P05-V,P05-K ok;
  class P05-U uncertain;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P05-A "#p05-a" "Lire l’explication"
  click P05-B "#p05-b" "Lire l’explication"
  click P05-U "#p05-u" "Lire l’explication"
  click P05-C "#p05-c" "Lire l’explication"
  click P05-V "#p05-v" "Lire l’explication"
  click P05-D "#p05-d" "Lire l’explication"
  click P05-E "#p05-e" "Lire l’explication"
  click P05-R "#p05-r" "Lire l’explication"
  click P05-F "#p05-f" "Lire l’explication"
  click P05-G "#p05-g" "Lire l’explication"
  click P05-H "#p05-h" "Lire l’explication"
  click P05-I "#p05-i" "Lire l’explication"
  click P05-J "#p05-j" "Lire l’explication"
  click P05-K "#p05-k" "Lire l’explication"
```


Repères : [P05-A](#p05-a) · [P05-B](#p05-b) · [P05-U](#p05-u) · [P05-C](#p05-c) · [P05-V](#p05-v) · [P05-D](#p05-d) · [P05-E](#p05-e) · [P05-R](#p05-r) · [P05-F](#p05-f) · [P05-G](#p05-g) · [P05-H](#p05-h) · [P05-I](#p05-i) · [P05-J](#p05-j) · [P05-K](#p05-k).

**Comment chaque nœud fonctionne**

<a id="p05-a"></a>

**P05-A · Publication et question à comparer.** Entrée : PICO de [questions.csv](../../data/questions.csv) et dossier partagé de la publication issu de 4.1. Mécanisme : réutiliser les textes et méthodes acquis, puis établir une décision propre à chaque question.

<a id="p05-u"></a>

**P05-U · Pertinence indéterminée.** Entrée : titre seul, sans documentation suffisante. Sortie : candidat en_conflit ; aucune pertinence déduite du seul titre.

<a id="p05-v"></a>

**P05-V · Rattachement accepté.** Entrée : PICO structuré égal et contrôles satisfaits. Sortie : rattachement accepté ; sinon cette issue vient des lectures ou du panel.

<a id="p05-d"></a>

**P05-D · Lecture PICO sourcée.** Entrée : question et extraits documentés de la publication. Mécanisme : comparer population, intervention, comparateur et critères ; dose et moment si requis.

<a id="p05-r"></a>

**P05-R · Couple rejeté avec motif.** Entrée : contradiction documentée avec le PICO demandé. Sortie : rejet motivé du couple, sans effacer sa citation dans la source.

<a id="p05-f"></a>

**P05-F · Contre-lecture.** Entrée : première conclusion favorable et ses citations. Mécanisme : seconde lecture critique avant acceptation.

<a id="p05-i"></a>

**P05-I · Ajouter les méthodes — Europe PMC puis PMC.** Entrée : identifiants de la publication. Mécanisme : rechercher le texte ouvert Europe PMC puis PMC et extraire les méthodes ; relancer la lecture.

<a id="p05-j"></a>

**P05-J · Panel de trois rôles — Conciliation si nécessaire.** Entrée : dossier restant ambigu. Mécanisme : trois rôles, unanimité recherchée ; conciliation puis second vote et majorité à défaut.

<a id="p05-k"></a>

**P05-K · Sauvegarder les décisions — puis build final de la source.** Entrée : conclusion, restrictions et preuves. Sortie : candidats et rattachements mis à jour ; [build.py](../../scripts/build.py) actualise le site local.

<a id="p05-b"></a>

**P05-B · Texte au-delà du titre ?** Le dossier doit contenir une documentation au-delà du titre. Un titre seul conduit à une pertinence indéterminée, sans inférence clinique.

<a id="p05-c"></a>

**P05-C · PICO structuré égal — et contrôles satisfaits ?** L’arbitre vérifie l’égalité du PICO structuré et ses contrôles associés. Si la règle ne suffit pas, il passe à une lecture sémantique sourcée.

<a id="p05-e"></a>

**P05-E · Première conclusion** La lecture compare le PICO demandé aux passages de la publication : contradiction documentée, rattachement possible ou ambiguïté. Ces issues orientent vers rejet, contre-lecture ou complément documentaire.

<a id="p05-g"></a>

**P05-G · Conclusion concordante ?** La conclusion favorable est confrontée à la contre-lecture. Un accord permet l’acceptation ; un désaccord exige un complément de méthodes ou le panel.

<a id="p05-h"></a>

**P05-H · Méthodes ouvertes disponibles — et pas encore ajoutées ?** Le dossier indique si les méthodes ouvertes ont déjà été ajoutées. Une récupération possible et encore non effectuée relance la lecture ; sinon le dossier passe au panel.

Fichiers concernés : [arbitrer_liens.py](../../scripts/arbitrer_liens.py), [pico_semantique.py](../../scripts/pico_semantique.py), [pico_lecteur.py](../../scripts/pico_lecteur.py), [pico_textes.py](../../scripts/pico_textes.py), [publication_question.csv](../../data/publication_question.csv).


| Issue | Conséquence |
|---|---|
| Directe ou indirecte acceptée | Rattachement enregistré ; restrictions conservées. Les résultats peuvent rester à interpréter. |
| Hors sujet | Couple rejeté avec motif. La citation dans la source reste affichée. |
| Indéterminée | État `en_conflit`, sans contribution aux preuves interprétées. Cette issue n’empêche pas de terminer le lot. |

La comparaison porte sur population, intervention, comparateur, critère, dose et moment selon ce qui est demandé. Les citations sont vérifiées. Le panel recherche l’unanimité au premier tour ; sinon il effectue une conciliation et un second vote, avec majorité à défaut.

[Ouvrir le diagramme seul](../diagrammes_pipeline/05_rattachements.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="collecte"></a>

## 6 · Collecte générale et cascade des nouveaux lots

Cette suite s’exécute après toutes les sources dans `collecte.py`, sauf avec `--sources-seulement`. Avec `--sans-sources`, la collecte commence directement ici. Un appel direct à `pipeline_source.py` n’exécute pas cette suite.

```mermaid
flowchart TD
  P06-A["P06-A · Contrôler les stratégies"] --> P06-B["P06-B · Veille PubMed<br/>Sepsis / SDRA et requêtes connues"]
  P06-B --> P06-C["P06-C · Actualiser les notices retenues<br/>Vérifier les identités"]
  P06-C --> P06-D["P06-D · ClinicalTrials.gov<br/>Découverte et actualisation des NCT"]
  P06-D --> P06-E{"P06-E · Explorer les bibliographies ?"}
  P06-E -->|Oui par défaut| P06-F["P06-F · OpenAlex<br/>Références jusqu’à trois niveaux"]
  P06-E -->|Non| P06-G["P06-G · Enrichissements optionnels"]
  P06-F --> P06-G
  P06-G --> P06-I["P06-I · Enrichissement commun<br/>sur toute la base"]
  P06-I --> P06-H["P06-H · Gestion finale des questions<br/>Build et diagnostic"]

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P06-A "#p06-a" "Lire l’explication"
  click P06-B "#p06-b" "Lire l’explication"
  click P06-C "#p06-c" "Lire l’explication"
  click P06-D "#p06-d" "Lire l’explication"
  click P06-E "#p06-e" "Lire l’explication"
  click P06-F "#p06-f" "Lire l’explication"
  click P06-G "#p06-g" "Lire l’explication"
  click P06-H "#p06-h" "Lire l’explication"
  click P06-I "#p06-i" "Lire l’explication"
```


Repères : [P06-A](#p06-a) · [P06-B](#p06-b) · [P06-C](#p06-c) · [P06-D](#p06-d) · [P06-E](#p06-e) · [P06-F](#p06-f) · [P06-G](#p06-g) · [P06-H](#p06-h) · [P06-I](#p06-i).

**Comment chaque nœud fonctionne**

<a id="p06-a"></a>

**P06-A · Contrôler les stratégies.** Entrée : configuration des requêtes. Mécanisme : vérifier les stratégies avant la veille générale.

<a id="p06-b"></a>

**P06-B · Veille PubMed — Sepsis / SDRA et requêtes connues.** Entrée : stratégies connues et dernier succès. Mécanisme : reprise avec trois jours de recouvrement ; --global élargit à la réanimation.

<a id="p06-c"></a>

**P06-C · Actualiser les notices retenues — Vérifier les identités.** Entrée : publications retenues et identifiants. Mécanisme : rafraîchir les notices et contrôler les incohérences d’identité.

<a id="p06-d"></a>

**P06-D · ClinicalTrials.gov — Découverte et actualisation des NCT.** Entrée : recherches du registre et NCT connus. Mécanisme : découvrir les essais actifs adultes interventionnels, effectif prévu ≥ 300, et actualiser les NCT connus.

<a id="p06-f"></a>

**P06-F · OpenAlex — Références jusqu’à trois niveaux.** Entrée : références des publications via OpenAlex. Mécanisme : parcours borné jusqu’à trois niveaux, budget selon le type ; dédoublonnage des entrées.

<a id="p06-g"></a>

**P06-G · Enrichissements optionnels.** Entrée : options et calendrier du passage. Mécanisme : paysage mensuel, panel d’organisation si demandé. La collecte des métriques disponibles est systématique dans P06-I.

<a id="p06-h"></a>

**P06-H · Gestion finale des questions — Build et diagnostic.** Entrée : base après les imports et décisions. Mécanisme : gestion des questions, [build.py](../../scripts/build.py) et diagnostics ; pas de nouvelle question systématique pour chaque article.

<a id="p06-e"></a>

**P06-E · Explorer les bibliographies ?** L’exploration OpenAlex est activée par défaut ; --sans-references la désactive. La collecte poursuit ensuite les enrichissements optionnels.


<a id="p06-i"></a>

**P06-I · Enrichissement commun sur toute la base.** Entrée : toutes les publications, quel que soit leur canal ou statut de tri. Mécanisme : [enrichir_publications.py --all](../../scripts/enrichir_publications.py) reprend les dossiers absents ou périmés, collecte systématiquement la bibliométrie et reconstruit le graphe. Les dossiers partiels restent signalés.

Fichiers concernés : [collecte.py](../../scripts/collecte.py), [veille_pubmed.py](../../scripts/veille_pubmed.py), [fetch_ct.py](../../scripts/fetch_ct.py), [collecter_references.py](../../scripts/collecter_references.py), [paysage_pubmed.py](../../scripts/paysage_pubmed.py).


**Chaque import de nouvelles entrées termine sa cascade avant que la collecte passe à l’étape suivante :**

```mermaid
flowchart LR
  P06B-A["P06B-A · Nouvelles entrées"] --> P06B-B["P06B-B · File persistante"]
  P06B-B --> P06B-F["P06B-F · Enrichir notices, métriques<br/>et listes de références"]
  P06B-F --> P06B-C["P06B-C · Proposer les rattachements<br/>aux questions existantes"]
  P06B-C --> P06B-D["P06B-D · Lecture PICO<br/>et arbitrage"]
  P06B-D --> P06B-E["P06B-E · Build puis retour<br/>à la collecte"]
  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P06B-A "#p06b-a" "Lire l’explication"
  click P06B-B "#p06b-b" "Lire l’explication"
  click P06B-C "#p06b-c" "Lire l’explication"
  click P06B-D "#p06b-d" "Lire l’explication"
  click P06B-E "#p06b-e" "Lire l’explication"
  click P06B-F "#p06b-f" "Lire l’explication"
```


Repères : [P06B-A](#p06b-a) · [P06B-B](#p06b-b) · [P06B-C](#p06b-c) · [P06B-D](#p06b-d) · [P06B-E](#p06b-e) · [P06B-F](#p06b-f).

**Comment chaque nœud fonctionne**

<a id="p06b-a"></a>

**P06B-A · Nouvelles entrées.** Entrée : nouvelles notices importées. Mécanisme : transmettre leurs identifiants à la cascade générale d’import.

<a id="p06b-b"></a>

**P06B-B · File persistante.** Entrée : identifiants du lot. Mécanisme : sauvegarder la file avant traitement et la conserver en cas d’échec.

<a id="p06b-c"></a>

**P06B-C · Proposer les rattachements — aux questions existantes.** Entrée : publications du lot et questions existantes. Mécanisme : [gerer_questions.py](../../scripts/gerer_questions.py) --publications avec --top 0 --appliquer.

<a id="p06b-d"></a>

**P06B-D · Lecture PICO — et arbitrage.** Entrée : couples proposés et documents disponibles. Mécanisme : [arbitrer_liens.py](../../scripts/arbitrer_liens.py) évalue et enregistre pertinence et incertitudes.

<a id="p06b-e"></a>

**P06B-E · Build puis retour — à la collecte.** Entrée : décisions du lot. Mécanisme : construire le site ; retirer le lot de la file après succès puis poursuivre la collecte.


<a id="p06b-f"></a>

**P06B-F · Enrichir notices, métriques et listes de références.** Entrée : identifiants du lot conservés dans la file. Mécanisme : [enrichir_publications.py](../../scripts/enrichir_publications.py) complète les dossiers avant la proposition et l’arbitrage ; ce parcours n’impose plus un statut retenu pour obtenir la bibliométrie.

Fichiers concernés : [lib_import_publications.py](../../scripts/lib_import_publications.py), [gerer_questions.py](../../scripts/gerer_questions.py), [arbitrer_liens.py](../../scripts/arbitrer_liens.py).


[Ouvrir la cascade seule](../diagrammes_pipeline/06b_cascade_import.mmd).

- **Veille PubMed :** reprise au dernier succès moins trois jours de recouvrement ; filet général de réanimation avec `--global`.
- **Registre :** découverte d’essais interventionnels adultes actifs, effectif prévu ≥ 300 ; actualisation également des NCT connus. Un enregistrement n’est pas un résultat publié.
- **OpenAlex :** exploration activée par défaut, désactivable avec `--sans-references` ; profondeur bornée selon le type de publication.
- **Compléments :** bibliométrie systématique dans le socle commun ; paysage PubMed mensuel ou `--paysage` ; panel général d’organisation avec `--organiser`.
- **Limite :** un article nouveau sans question correspondante ne crée pas systématiquement une nouvelle question. La file des lots reste conservée en cas d’échec technique.

[Ouvrir le diagramme seul](../diagrammes_pipeline/06_collecte_generale.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="site"></a>

## 7 · Ce qui apparaît sur le site

Les trois builds de la chaîne par source rendent successivement la bibliographie, les nouvelles questions rangées, puis les décisions visibles. Les questions encore non rangées restent hors de la carte.

```mermaid
flowchart TD
  P07-A["P07-A · Après l’import<br/>Bibliographie disponible"] --> P07-D["P07-D · Contrôle et assemblage<br/>par build.py"]
  P07-B["P07-B · Après le rangement<br/>Nouvelles questions visibles"] --> P07-D
  P07-C["P07-C · Après l’évaluation<br/>États des liens actualisés"] --> P07-D
  P07-D --> P07-E["P07-E · Fichiers du site local<br/>HTML, CSS, JS et données"]
  P07-E --> P07-F["P07-F · Carte et fiche de question"]
  P07-F --> P07-G["P07-G · PICO, origine<br/>et variantes"]
  P07-F --> P07-H["P07-H · Bibliographie citée<br/>Provenance et état d’évaluation"]
  P07-F --> P07-I["P07-I · Autres candidats et rattachements<br/>Résultats déjà interprétés"]
  P07-E -. "Action distincte" .-> P07-J["P07-J · Commit et push<br/>puis GitHub Pages"]
  class P07-A,P07-H doc;
  class P07-J warn;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P07-A "#p07-a" "Lire l’explication"
  click P07-D "#p07-d" "Lire l’explication"
  click P07-B "#p07-b" "Lire l’explication"
  click P07-C "#p07-c" "Lire l’explication"
  click P07-E "#p07-e" "Lire l’explication"
  click P07-F "#p07-f" "Lire l’explication"
  click P07-G "#p07-g" "Lire l’explication"
  click P07-H "#p07-h" "Lire l’explication"
  click P07-I "#p07-i" "Lire l’explication"
  click P07-J "#p07-j" "Lire l’explication"
```


Repères : [P07-A](#p07-a) · [P07-D](#p07-d) · [P07-B](#p07-b) · [P07-C](#p07-c) · [P07-E](#p07-e) · [P07-F](#p07-f) · [P07-G](#p07-g) · [P07-H](#p07-h) · [P07-I](#p07-i) · [P07-J](#p07-j).

**Comment chaque nœud fonctionne**

<a id="p07-a"></a>

**P07-A · Après l’import — Bibliographie disponible.** Entrée : bibliographie documentaire enregistrée. Déclenchement : premier build de la chaîne par source.

<a id="p07-d"></a>

**P07-D · Contrôle et assemblage — par build.py.** Entrée : CSV et contenus. Mécanisme : [build.py](../../scripts/build.py) contrôle et assemble questions, références, preuves et états des liens.

<a id="p07-b"></a>

**P07-B · Après le rangement — Nouvelles questions visibles.** Entrée : nouvelles décisions de classement. Déclenchement : deuxième build après rangement des questions.

<a id="p07-c"></a>

**P07-C · Après l’évaluation — États des liens actualisés.** Entrée : décisions cliniques sauvegardées. Déclenchement : troisième build à la fin de la chaîne source.

<a id="p07-e"></a>

**P07-E · Fichiers du site local — HTML, CSS, JS et données.** Entrée : données assemblées et interface src/. Sortie : docs/, dont data/atlas.json et atlas.js, plus les ressources du site.

<a id="p07-f"></a>

**P07-F · Carte et fiche de question.** Entrée : dernier jeu de données construit. Mécanisme : [app.js](../../src/app.js) affiche navigation et fiches ; aucune collecte au clic.

<a id="p07-g"></a>

**P07-G · PICO, origine — et variantes.** Entrée : question, origines et relations entre questions. Sortie : formulation PICO, provenance et variantes consultables.

<a id="p07-h"></a>

**P07-H · Bibliographie citée — Provenance et état d’évaluation.** Entrée : [bibliographie_question.csv](../../data/bibliographie_question.csv) et états cliniques. Sortie : références citées, source et passages ; les rejets restent visibles comme citations.

<a id="p07-i"></a>

**P07-I · Autres candidats et rattachements — Résultats déjà interprétés.** Entrée : autres candidats et publication_question.csv. Sortie : liens à examiner et résultats déjà interprétés, sans doublonner la bibliographie.

<a id="p07-j"></a>

**P07-J · Commit et push — puis GitHub Pages.** Entrée : fichiers docs/ générés. Mécanisme : publication par commit et push séparés ; aucune publication distante par build.py.

Fichiers concernés : [build.py](../../scripts/build.py), [lib_bibliographie.py](../../scripts/lib_bibliographie.py), [app.js](../../src/app.js).


Le navigateur affiche le dernier build. **Ouvrir une fiche ne lance aucune recherche ni lecture automatique.** Il faut recharger pour consulter les fichiers actualisés. La publication GitHub reste une opération distincte ; le traitement ne réactive pas le cron.

[Ouvrir le diagramme seul](../diagrammes_pipeline/07_site.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="fiabilite"></a>

## 8 · Contrôles et reprises

Une indétermination documentaire est une issue du traitement. Une erreur technique laisse du travail à reprendre. Ces deux situations sont distinguées dans les rapports.

```mermaid
flowchart TD
  P08-A["P08-A · Exécuter une étape<br/>avec caches et contrôles"] --> P08-B{"P08-B · Issue"}
  P08-B -->|Succès| P08-C["P08-C · Conserver faits et décisions<br/>Poursuivre le traitement"]
  P08-B -->|Incertitude documentaire| P08-D["P08-D · Conserver une issue indéterminée<br/>Poursuivre sans inventer de conclusion"]
  P08-B -->|Erreur technique| P08-E["P08-E · Restaurer les écritures invalides<br/>Conserver les dossiers déjà décidés"]
  P08-E --> P08-F{"P08-F · Reprise encore disponible ?"}
  P08-F -->|Oui| P08-G["P08-G · Temporisation<br/>puis nouvelle tentative"]
  P08-G --> P08-A
  P08-F -->|Non| P08-H["P08-H · État a_reprendre<br/>Sortie non nulle, arrêt de la suite"]
  P08-C --> P08-I["P08-I · Rapports et historique"]
  P08-D --> P08-I
  P08-H --> P08-I
  class P08-C ok;
  class P08-D,P08-H uncertain;

  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef warn fill:#fff2d6,stroke:#b78521,color:#624711;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P08-A "#p08-a" "Lire l’explication"
  click P08-B "#p08-b" "Lire l’explication"
  click P08-C "#p08-c" "Lire l’explication"
  click P08-D "#p08-d" "Lire l’explication"
  click P08-E "#p08-e" "Lire l’explication"
  click P08-F "#p08-f" "Lire l’explication"
  click P08-G "#p08-g" "Lire l’explication"
  click P08-H "#p08-h" "Lire l’explication"
  click P08-I "#p08-i" "Lire l’explication"
```


Repères : [P08-A](#p08-a) · [P08-B](#p08-b) · [P08-C](#p08-c) · [P08-D](#p08-d) · [P08-E](#p08-e) · [P08-F](#p08-f) · [P08-G](#p08-g) · [P08-H](#p08-h) · [P08-I](#p08-i).

**Comment chaque nœud fonctionne**

<a id="p08-a"></a>

**P08-A · Exécuter une étape — avec caches et contrôles.** Entrée : tâche, données et protocole. Mécanisme : réutiliser les caches compatibles ; contrôler format et citations des réponses.

<a id="p08-c"></a>

**P08-C · Conserver faits et décisions — Poursuivre le traitement.** Entrée : résultat valide. Sortie : faits et décisions sauvegardés ; poursuite sans retraiter les décisions préservées.

<a id="p08-d"></a>

**P08-D · Conserver une issue indéterminée — Poursuivre sans inventer de conclusion.** Entrée : documentation insuffisante malgré le traitement. Sortie : issue indéterminée terminale ; le lot peut terminer.

<a id="p08-e"></a>

**P08-E · Restaurer les écritures invalides — Conserver les dossiers déjà décidés.** Entrée : exception ou écriture invalide. Mécanisme : transaction sur les CSV touchés ; restaurer ces écritures et garder les succès antérieurs.

<a id="p08-g"></a>

**P08-G · Temporisation — puis nouvelle tentative.** Entrée : erreur de transport ou de format récupérable. Mécanisme : attente puis reprise bornée ; trois tentatives de lot par défaut.

<a id="p08-h"></a>

**P08-H · État a_reprendre — Sortie non nulle, arrêt de la suite.** Entrée : erreur persistante après les reprises. Sortie : état a_reprendre, code non nul ; la suite ne continue pas comme un succès.

<a id="p08-i"></a>

**P08-I · Rapports et historique.** Entrée : événements et résultats du passage. Sortie : etat.json, requêtes, citations, analyses, quarantaines et historique des tentatives.

<a id="p08-b"></a>

**P08-B · Issue** Un résultat valide, une documentation insuffisante et une erreur technique ont des issues distinctes. Seule l’erreur technique déclenche restauration et reprise.

<a id="p08-f"></a>

**P08-F · Reprise encore disponible ?** Le compteur de tentatives et la nature récupérable de l’erreur déterminent la reprise. Une fois le budget épuisé, le lot devient a_reprendre et la commande échoue.

Fichiers concernés : [lib_execution.py](../../scripts/lib_execution.py), [schema_base.py](../../scripts/schema_base.py), [pipeline_source.py](../../scripts/pipeline_source.py).


- Verrou commun entre commandes coopérantes et contrôle du schéma à l’écriture.
- Caches par contenu et protocole : notices, lectures, méthodes et votes ; réponses réutilisées contrôlées.
- Deux appels au lecteur au maximum simultanément. Complétions structurées du profil Hermes configuré, sans outils.
- Reprises bornées des erreurs de transport et de format ; jusqu’à trois tentatives de lot par défaut.
- Rapports : `etat.json`, requêtes, citations, analyses, quarantaines et états des tentatives précédentes.
- Les scores de maturité et verdicts ne sont pas attribués automatiquement. Les lectures du même modèle ne constituent pas une validation scientifique indépendante.

[Ouvrir le diagramme seul](../diagrammes_pipeline/08_fiabilite.mmd) · [Retour à la vue d’ensemble](#vue-ensemble)

---

<a id="donnees"></a>

## Données conservées

Ce tableau récapitule les stockages mentionnés dans les explications sous les diagrammes.

| Donnée | Stockage | Sens |
|---|---|---|
| Questions | `questions.csv` | PICO, état éditorial, rangement et requête. |
| Origines | `enonces.csv`, `question_sources.csv` | Énoncé et provenance de la formulation. |
| Publications | `publications.csv` | Identité et état de tri. |
| Bibliographie citée | `bibliographie_question.csv` | Relation documentaire conservée après rejet clinique. |
| Propositions | `liens_candidats.csv` | Candidats, motifs, preuves et décisions mémorisées. |
| Rattachements cliniques | `publication_question.csv` | Pertinence et état d’interprétation du couple. |
| Faits scientifiques | Sous-tables physio, observationnel, essais, revues, recos | Caractéristiques documentées selon le type de publication. |
| Organisation | `decisions.csv`, `taxonomie.yaml` | Rangement, historique et structure de la carte. |
| Registre | `content/registre/latest.json` | Faits des essais enregistrés. |
| Dossiers communs | `content/publications/` | Notices, textes acquis, métriques, références et limites de chaque fournisseur. |
| Citations | `content/citations/latest.json` | Graphe orienté, preuves et références non résolues. |
| Origines de recherche | `content/veille/origines_questions.json` | Appariements persistants entre requêtes ciblées et publications. |
| Enrichissements | `bibliometrie.csv`, paysages par question | Métriques systématiques et recherches complémentaires. |

**À retenir pour la lecture du site :** « cité dans la source », « pertinent pour la question » et « résultats interprétés » correspondent à trois informations distinctes.

[Mode autonome et commandes](../07_Pipeline_autonome.md) · [README](../../README.md).
