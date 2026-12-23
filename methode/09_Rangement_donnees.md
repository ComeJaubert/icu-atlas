# Rangement des données — ICU Atlas

État décrit au **23 décembre 2026**, d’après [schema_base.py](../scripts/schema_base.py) et les scripts de dossiers.

**La base est actuellement constituée de fichiers CSV et JSON, pas d’une base SQL.** Les relations et les clés sont contrôlées par le code. Les diagrammes montrent une sélection de champs utiles à la compréhension ; le dictionnaire complet est [data/colonnes.md](../data/colonnes.md).

Dans les schémas relationnels, `PK` indique une clé primaire et `FK` une référence à un autre objet. `||` signifie un seul, `o|` zéro ou un, `o{` zéro ou plusieurs. Les clés composées des tables de liaison sont précisées sous les diagrammes.

1. [Les zones du dépôt](#les-zones-du-depot)
2. [Questions et rattachements](#questions-et-rattachements)
3. [Origines et bibliographie](#origines-et-bibliographie)
4. [Faits et bibliométrie](#faits-et-bibliometrie)
5. [Dossiers et suivi](#dossiers-et-suivi)

<a id="les-zones-du-depot"></a>

## 1 · Les grandes zones du dépôt

```mermaid
flowchart TD
  D00-A["D00-A · config/<br/>Règles, sources et taxonomie"]
  D00-B["D00-B · data/<br/>14 tables CSV : état de la base"]
  D00-C["D00-C · content/<br/>Dossiers, preuves, graphe et suivi"]
  D00-D["D00-D · .cache/<br/>Notices, XML et réponses des lecteurs"]
  D00-E["D00-E · src/<br/>Interface du site"]
  D00-F["D00-F · scripts/build.py<br/>Contrôle et assemblage"]
  D00-G["D00-G · docs/<br/>Site généré et données exportées"]
  D00-A --> D00-F
  D00-B --> D00-F
  D00-C --> D00-F
  D00-D -. "Textes et notices utilisés par les dossiers" .-> D00-F
  D00-E --> D00-F
  D00-F --> D00-G
  classDef generated fill:#e5f5e9,stroke:#428452,color:#214b2b;
  class D00-G generated;
```

**D00-A — Configuration.** [taxonomie.yaml](../config/taxonomie.yaml) définit domaines et thématiques ; [recherches.yaml](../config/recherches.yaml) définit des stratégies PubMed ; [sources_automatiques.json](../config/sources_automatiques.json) déclare les manifestes à importer.

**D00-B — Base normalisée.** [data/](../data) contient l’identité des publications, les questions, les faits, les origines et les décisions. Les tables sont reliées par des identifiants, pas par leur position dans les fichiers. Leur définition est dans [schema_base.py](../scripts/schema_base.py) et leur dictionnaire dans [colonnes.md](../data/colonnes.md).

**D00-C — Dossiers et preuves.** [content/](../content) conserve les réponses documentaires, citations, synthèses, graphes et fichiers de reprise. Ces fichiers complètent les CSV ; ils ne sont pas tous de simples exports jetables.

**D00-D — Caches techniques.** [.cache/](../.cache) contient notamment les notices PubMed, XML PMC, lectures et textes sources. Certains manifestes désignent un texte placé ici : supprimer ce dossier sans vérifier les sources disponibles peut empêcher un rejeu exact.

**D00-E — Interface.** [src/](../src) contient HTML, CSS et JavaScript éditables.

**D00-F — Assemblage.** [build.py](../scripts/build.py) vérifie la base et assemble configuration, CSV, dossiers et interface. Il peut utiliser les notices en cache pour construire les dossiers affichés.

**D00-G — Site généré.** [docs/](../docs) contient les fichiers à consulter ou publier, dont [atlas.json](../docs/data/atlas.json) et [atlas.js](../docs/data/atlas.js). Modifier ces exports ne modifie pas la base et sera écrasé au prochain build.

[Ouvrir le diagramme seul](09_Rangement_donnees.mmd).

---

<a id="questions-et-rattachements"></a>

## 2 · Questions, rangement et rattachements

```mermaid
erDiagram
  DOMAINES ||--o{ THEMATIQUES : contient
  THEMATIQUES o|--o{ QUESTIONS : range
  QUESTIONS ||--o{ LIENS_CANDIDATS : recoit
  PUBLICATIONS ||--o{ LIENS_CANDIDATS : est_candidate
  QUESTIONS ||--o{ PUBLICATION_QUESTION : est_evaluee
  PUBLICATIONS ||--o{ PUBLICATION_QUESTION : est_placee

  DOMAINES {
    string code PK
    string nom
  }
  THEMATIQUES {
    string code PK
    string nom
  }
  QUESTIONS {
    string question_id PK
    string thematique FK
    string question_parent FK
    string question_canonique FK
    string question
    string population
    string intervention
    string comparateur
    string pubmed_requete
    string etat_question
  }
  PUBLICATIONS {
    string pub_id PK
    string doi
    string pmid
    string nct
    string titre
    string type
    string statut_tri
  }
  LIENS_CANDIDATS {
    string pub_id FK
    string question_id FK
    string etat
    string evaluation_pico
    string preuves
    string decision_motif
  }
  PUBLICATION_QUESTION {
    string pub_id FK
    string question_id FK
    string etat_lien
    string pertinence
    string sens
    string role
    string justification
  }
```

**Domaines et thématiques** sont des objets de [taxonomie.yaml](../config/taxonomie.yaml), représentés ici comme des entités pour rendre le rangement lisible. Ce ne sont pas deux tables CSV supplémentaires.

**[questions.csv](../data/questions.csv)** contient une ligne par décision clinique. `thematique` donne son classement principal ; le domaine s’en déduit. Une question peut être non rangée. `thematiques_liees` conserve les autres classements, séparés par `|`. `question_parent` désigne un regroupement de variantes sur un niveau ; `question_canonique` permet de conserver l’identifiant d’une question fusionnée comme alias.

**[publications.csv](../data/publications.csv)** contient une ligne par publication ou essai enregistré. `pub_id` est la clé locale stable ; DOI, PMID et NCT sont des identifiants externes. Une publication existe avant de disposer de faits scientifiques complets ou d’un rattachement.

**[liens_candidats.csv](../data/liens_candidats.csv)** mémorise les pistes, leurs preuves et leurs décisions, y compris les refus. La clé est le couple `(pub_id, question_id)`.

**[publication_question.csv](../data/publication_question.csv)** porte le jugement propre au même couple : pertinence directe/indirecte, conflit éventuel, état d’interprétation, sens et rôle. Un placement peut encore être en conflit : sa présence ne signifie pas toujours acceptation scientifique. Cette table peut coexister avec la ligne de mémoire correspondante dans `liens_candidats.csv`.

Les deux tables de liaison permettent une relation **plusieurs publications ↔ plusieurs questions**. Les caractéristiques d’une étude ne sont pas recopiées pour chacune de ses questions.

[Ouvrir le diagramme seul](diagrammes_donnees/02_questions_rattachements.mmd).

---

<a id="origines-et-bibliographie"></a>

## 3 · Origine des questions et bibliographie citée

```mermaid
erDiagram
  PUBLICATIONS ||--o{ ENONCES : contient
  ENONCES o|--o{ QUESTION_SOURCES : precise
  PUBLICATIONS ||--o{ QUESTION_SOURCES : est_source
  QUESTIONS ||--o{ QUESTION_SOURCES : a_pour_origine
  QUESTIONS ||--o{ BIBLIOGRAPHIE_QUESTION : a_pour_bibliographie
  PUBLICATIONS ||--o{ BIBLIOGRAPHIE_QUESTION : publication_citee
  PUBLICATIONS ||--o{ BIBLIOGRAPHIE_QUESTION : document_citant

  PUBLICATIONS {
    string pub_id PK
    string titre
  }
  QUESTIONS {
    string question_id PK
    string question
  }
  ENONCES {
    string enonce_id PK
    string pub_id FK
    string localisation
    string texte
    string force
    string certitude_grade
    string provenance
  }
  QUESTION_SOURCES {
    string source_id PK
    string question_id FK
    string pub_id FK
    string enonce_id FK
    string localisation
    string provenance
  }
  BIBLIOGRAPHIE_QUESTION {
    string question_id FK
    string pub_id FK
    string source_pub_id FK
    string preuves
    string ajoute_le
  }
```

**[enonces.csv](../data/enonces.csv)** conserve un énoncé identifié dans une publication source, sa localisation, son texte, sa provenance et les qualificatifs publiés lorsqu’ils sont disponibles.

**[question_sources.csv](../data/question_sources.csv)** répond à « d’où vient la formulation de cette question ? ». Elle relie une question à sa publication d’origine et, si disponible, à un énoncé précis. Plusieurs sources peuvent alimenter la même question. La clé de chaque provenance est `source_id`.

**[bibliographie_question.csv](../data/bibliographie_question.csv)** répond à « quelle publication ce document cite-t-il pour cette question ? ». `source_pub_id` désigne le document **citant** et `pub_id` la publication **citée** ; tous deux renvoient à `publications.csv`. Sa clé est le triplet `(question_id, pub_id, source_pub_id)`.

Le champ `preuves` contient une liste JSON de passages localisés, sections, références et empreintes du texte source. Cette relation documentaire reste conservée si l’évaluation clinique rejette ensuite la publication pour la question.

**Exemple :** une question issue de la SSC est reliée à son énoncé via `question_sources` ; un essai cité par la SSC pour cette question figure dans `bibliographie_question` ; son applicabilité clinique est jugée séparément dans les tables du diagramme précédent.

[Ouvrir le diagramme seul](diagrammes_donnees/03_origines_bibliographie.mmd).

---

<a id="faits-et-bibliometrie"></a>

## 4 · Faits scientifiques et bibliométrie

```mermaid
erDiagram
  PUBLICATIONS ||--o| PHYSIO : decrit
  PUBLICATIONS ||--o| OBSERVATIONNEL : decrit
  PUBLICATIONS ||--o| ESSAIS : decrit
  PUBLICATIONS ||--o| REVUES : decrit
  PUBLICATIONS ||--o| RECOS : decrit
  PUBLICATIONS ||--o| BIBLIOMETRIE : caracterise

  PUBLICATIONS {
    string pub_id PK
    string type
    string statut_tri
  }
  PHYSIO {
    string pub_id PK
    string modele
    string mecanisme
    string resultat_principal
  }
  OBSERVATIONNEL {
    string pub_id PK
    string design
    string population
    string exposition
    string resultat
  }
  ESSAIS {
    string pub_id PK
    string population
    string intervention
    string comparateur
    string critere_principal
    string resultat
  }
  REVUES {
    string pub_id PK
    string type_revue
    string etudes_incluses
    string effet
  }
  RECOS {
    string pub_id PK
    string societe
    string origine
    string methode
    string remplace
  }
  BIBLIOMETRIE {
    string pub_id PK
    string date_maj
    string citations
    string percentile
    string fwci
    string rcr
    string retracte
  }
```

Les cinq sous-tables [physio](../data/physio.csv), [observationnel](../data/observationnel.csv), [essais](../data/essais.csv), [revues](../data/revues.csv) et [recos](../data/recos.csv) décrivent la publication selon son `type`. Leur `pub_id` est à la fois leur clé et une référence à `publications.csv`. Chaque relation est facultative tant que les faits nécessaires ne sont pas documentés ; ce diagramme ne signifie pas qu’une étude doit avoir cinq fiches.

**[essais.csv](../data/essais.csv)** accueille aussi les essais en cours, avec effectif prévu et statut de registre ; leurs résultats restent inconnus. **[revues.csv](../data/revues.csv)** peut référencer les études incluses avec leurs `pub_id`, séparés par `|`. **[recos.csv](../data/recos.csv)** décrit le document de recommandations ; les énoncés précis sont conservés séparément. `remplace` peut désigner une recommandation antérieure.

**[bibliometrie.csv](../data/bibliometrie.csv)** contient les métriques disponibles par publication. La bibliométrie est distincte du résultat de l’étude et de sa pertinence pour une question. Une valeur absente reste vide ; le détail des fournisseurs et des tentatives est dans le dossier documentaire.

[Ouvrir le diagramme seul](diagrammes_donnees/04_faits_bibliometrie.mmd).

---

<a id="dossiers-et-suivi"></a>

## 5 · Dossiers JSON, graphe et suivi du travail

```mermaid
flowchart TD
  D05-A["D05-A · pub_id et question_id<br/>Identifiants de liaison"]
  D05-B["D05-B · content/publications/<br/>Un dossier JSON par publication"]
  D05-C["D05-C · content/citations/latest.json<br/>Graphe citant vers cité"]
  D05-D["D05-D · content/dossiers_questions/<br/>Synthèse JSON, sources et rapport Markdown"]
  D05-E["D05-E · File de travail<br/>content/rattachements/lots_en_attente.json"]
  D05-F["D05-F · Suivi et mémoire<br/>content/traitements/ et content/analyses/"]
  D05-A --> D05-B
  D05-B --> D05-C
  D05-A --> D05-D
  D05-A --> D05-E
  D05-E --> D05-F
  D05-F -. "Décisions utilisées pour la synthèse" .-> D05-D
```

**D05-A — Identifiants.** Les fichiers se raccordent aux CSV par `pub_id` et `question_id`. Les noms de fichiers contenant une empreinte sont des noms techniques ; les identifiants lisibles restent conservés dans les JSON.

**D05-B — Dossier de publication.** `content/publications/publication_<empreinte>.json` conserve identité, réponses des fournisseurs, dates, parties de texte, références, métriques et limites. Le nom est construit par [dossier_path](../scripts/enrichir_publications.py). `latest.json` est un bilan global, pas le dossier de la dernière publication.

**D05-C — Graphe de citations.** `content/citations/latest.json` contient `noeuds`, `liens` et `non_resolues`. Chaque arête identifiée utilise les `pub_id` citant/cité et conserve ses preuves. Les références à des cibles absentes ou ambiguës restent non résolues ; une absence d’arête n’établit pas une absence de citation.

**D05-D — Dossier de question.** `content/dossiers_questions/question_<empreinte>.json` contient la synthèse, les citations et la contre-lecture. Le fichier `.sources.json` rassemble des sections déjà acquises ; le rapport `QUESTION_ID.md` en fournit une lecture humaine. L’empreinte des entrées permet de repérer une synthèse périmée. Voir [dossiers_questions.py](../scripts/dossiers_questions.py).

**D05-E — File durable.** Le JSON conserve les publications et questions à traiter, ainsi que les chemins de travaux source éventuels. Ce sont des références à la base, pas une deuxième copie des publications. La file est acquittée après le build réussi.

**D05-F — Suivi et mémoire.** `content/traitements/etat.json` décrit la progression ; `content/analyses/` conserve empreintes et décisions automatiques. `content/automatique/<lot>/` conserve les imports source et leurs recherches. `content/veille/`, `content/references/` et `content/registre/` conservent les rapports propres à leurs acquisitions. Le journal éditorial [decisions.csv](../data/decisions.csv) enregistre séparément les changements de rangement et d’organisation.

[Ouvrir le diagramme seul](diagrammes_donnees/05_dossiers_et_suivi.mmd).

## Les 14 tables, avec leur clé

| Table | Clé | Une ligne représente |
|---|---|---|
| [publications](../data/publications.csv) | `pub_id` | Une publication ou un essai enregistré. |
| [questions](../data/questions.csv) | `question_id` | Une question clinique. |
| [physio](../data/physio.csv) | `pub_id` | Les faits d’une étude physiologique. |
| [observationnel](../data/observationnel.csv) | `pub_id` | Les faits d’une étude observationnelle. |
| [essais](../data/essais.csv) | `pub_id` | Les faits d’un essai publié ou en cours. |
| [revues](../data/revues.csv) | `pub_id` | Les faits d’une revue. |
| [recos](../data/recos.csv) | `pub_id` | Les caractéristiques d’un document de recommandations. |
| [bibliometrie](../data/bibliometrie.csv) | `pub_id` | Les métriques disponibles d’une publication. |
| [liens_candidats](../data/liens_candidats.csv) | `pub_id` + `question_id` | Une piste et sa décision mémorisée. |
| [publication_question](../data/publication_question.csv) | `pub_id` + `question_id` | Le jugement propre à un couple. |
| [enonces](../data/enonces.csv) | `enonce_id` | Un énoncé d’un document source. |
| [question_sources](../data/question_sources.csv) | `source_id` | Une provenance de formulation. |
| [bibliographie_question](../data/bibliographie_question.csv) | `question_id` + `pub_id` + `source_pub_id` | Une publication citée pour une question par une source. |
| [decisions](../data/decisions.csv) | `id` | Une modification d’organisation, avec avant/après. |

Les CSV utilisent `;` comme séparateur. Certaines cellules contiennent du JSON (`preuves`, `evaluation_pico`) ou une liste d’identifiants séparés par `|`. Les relations de ces listes sont aussi vérifiées par le code ; elles ne sont pas toutes dessinées pour garder les figures lisibles.

[Comprendre le traitement des données : pipeline](08_Pipeline_complete.md) · [README](../README.md).
