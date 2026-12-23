# Pipeline complète — quatre phases

État du code : **23 décembre 2026**. Le parcours décrit ici remplace les cascades d’analyse propres à chaque import.

Chaque nœud a un identifiant unique et un paragraphe explicatif lié sous le diagramme. Les identifiants **P10-* à P15-*** désignent le parcours actuel. Les anciens identifiants ne sont pas réattribués : leurs liens et explications restent accessibles dans la concordance en fin de document.

- [Vue d’ensemble](#vue-ensemble)
- [1 · Importer](#importer)
- [2 · Compléter les dossiers](#completer)
- [3 · Analyser](#analyser)
- [4 · Synthétiser et construire le site](#publier)
- [Contrôles transversaux](#controles)
- [Déclenchement et commandes](#commandes)
- [Expérience de lecture groupée](#lecture-groupee)
- [Données conservées](#donnees)
- [Anciens identifiants](#anciens-identifiants)

<a id="vue-ensemble"></a>

## Vue d’ensemble

Un seul parcours s’applique aux sources enregistrées et à la veille. Les adaptateurs importent d’abord ; le moteur commun termine le lot. La planification externe et la publication distante restent séparées.

```mermaid
flowchart TD
  P10-A["P10-A · Lancer la collecte"] --> P10-B["P10-B · 1 · Importer et mettre en file"]
  P10-B --> P10-C["P10-C · 2 · Compléter les dossiers"]
  P10-C --> P10-D["P10-D · 3 · Analyser publications et rattachements"]
  P10-D --> P10-E["P10-E · 4 · Synthétiser et construire le site"]
  P10-E --> P10-F["P10-F · Acquitter la file après succès"]
  class P10-C doc;
  class P10-F ok;
  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P10-A "#p10-a" "Lire l’explication"
  click P10-B "#p10-b" "Lire l’explication"
  click P10-C "#p10-c" "Lire l’explication"
  click P10-D "#p10-d" "Lire l’explication"
  click P10-E "#p10-e" "Lire l’explication"
  click P10-F "#p10-f" "Lire l’explication"
```

Repères : [P10-A](#p10-a) · [P10-B](#p10-b) · [P10-C](#p10-c) · [P10-D](#p10-d) · [P10-E](#p10-e) · [P10-F](#p10-f).

<a id="p10-a"></a>

**P10-A · Lancer la collecte.** [collecte.py](../scripts/collecte.py) déclenche la collecte complète. Un import autonome appelle le même [traiter_lot.py](../scripts/traiter_lot.py) après son dépôt. Aucun clic sur le site ne lance de traitement.

<a id="p10-b"></a>

**P10-B · Importer et mettre en file.** Les sources, PubMed, ClinicalTrials.gov et les références déposent publications, questions et provenances. Pendant la collecte générale, la variable interne `ICU_ATLAS_DEFER_PROCESSING=1` empêche chaque import de lancer sa propre analyse ou son propre build.

<a id="p10-c"></a>

**P10-C · Compléter les dossiers.** La phase 2 effectue les recherches complémentaires et l’acquisition commune, dont la bibliométrie systématique. Les dossiers frais sont réutilisés.

<a id="p10-d"></a>

**P10-D · Analyser publications et rattachements.** Le même moteur [analyse_lot](../scripts/pipeline_source.py) caractérise chaque publication puis compare son dossier aux questions candidates, quel que soit le canal d’entrée.

<a id="p10-e"></a>

**P10-E · Synthétiser et construire le site.** Les synthèses consomment les faits et décisions, sans les modifier. Un build final produit le site ; `--apercu-documentaire` autorise explicitement un build supplémentaire avant les lectures.

<a id="p10-f"></a>

**P10-F · Acquitter la file après succès.** La file persistante n’est vidée qu’après synthèses et build réussis. En cas d’échec, le travail reste à reprendre ; les lectures dont les entrées sont inchangées sont réutilisées.

[Diagramme seul](08_Pipeline_complete.mmd) · [Vue d’ensemble](#vue-ensemble).


---

<a id="sources"></a>
<a id="questions"></a>
<a id="collecte"></a>
<a id="importer"></a>

## 1 · Importer

Cette phase réunit les anciennes entrées par sources et par collecte générale. Elle ne déclenche aucune lecture clinique ni construction du site pendant une collecte groupée.

```mermaid
flowchart TD
  P11-A["P11-A · Contrôler la base et prendre le verrou"] --> P11-B["P11-B · Lire les sources configurées"]
  P11-A --> P11-C["P11-C · Veille, registre et bibliographies"]
  P11-B --> P11-D["P11-D · Extraire questions, énoncés et références"]
  P11-D --> P11-E["P11-E · Conserver identités et origines"]
  P11-C --> P11-E
  P11-E --> P11-F["P11-F · Fusionner le travail dans la file durable"]
  class P11-F ok;
  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P11-A "#p11-a" "Lire l’explication"
  click P11-B "#p11-b" "Lire l’explication"
  click P11-C "#p11-c" "Lire l’explication"
  click P11-D "#p11-d" "Lire l’explication"
  click P11-E "#p11-e" "Lire l’explication"
  click P11-F "#p11-f" "Lire l’explication"
```

Repères : [P11-A](#p11-a) · [P11-B](#p11-b) · [P11-C](#p11-c) · [P11-D](#p11-d) · [P11-E](#p11-e) · [P11-F](#p11-f).

<a id="p11-a"></a>

**P11-A · Contrôler la base et prendre le verrou.** [schema_base.py](../scripts/schema_base.py) vérifie la base à l’entrée. [lib_execution.py](../scripts/lib_execution.py) garde un verrou commun et le transmet aux sous-processus. Les validations aux écritures restent actives.

<a id="p11-b"></a>

**P11-B · Lire les sources configurées.** [config/sources_automatiques.json](../config/sources_automatiques.json) déclare les manifestes, actuellement SSC 2026. `collecte.py` lance `pipeline_source.py --import-seulement`. Un document local ou une URL publique est nécessaire ; MIR authentifié et les replays n’ont pas de connecteur automatique.

<a id="p11-c"></a>

**P11-C · Veille, registre et bibliographies.** [veille_pubmed.py](../scripts/veille_pubmed.py) récupère les résultats des stratégies connues, avec recouvrement de trois jours depuis le dernier succès. [fetch_ct.py](../scripts/fetch_ct.py) actualise les NCT. [collecter_references.py](../scripts/collecter_references.py) explore les références avec ses budgets bornés. `--sans-references` désactive la découverte récursive, pas l’acquisition des références des publications déjà présentes.

<a id="p11-d"></a>

**P11-D · Extraire questions, énoncés et références.** [pipeline_source.py](../scripts/pipeline_source.py) utilise l’adaptateur SSC ou l’extraction structurée par fenêtres. Les questions existantes sont réutilisées ; un PICO nouveau exige une formulation sourcée et une contre-lecture. Les références citées sont identifiées sans inventer de notice.

<a id="p11-e"></a>

**P11-E · Conserver identités et origines.** [publications.csv](../data/publications.csv) conserve les identifiants. [question_sources.csv](../data/question_sources.csv), [enonces.csv](../data/enonces.csv) et [bibliographie_question.csv](../data/bibliographie_question.csv) conservent les origines et passages. Les appariements de veille sont persistés dans `content/veille/origines_questions.json`, y compris pour une publication déjà connue.

<a id="p11-f"></a>

**P11-F · Fusionner le travail dans la file durable.** [lib_import_publications.py](../scripts/lib_import_publications.py) fusionne les identifiants nouveaux ou modifiés, les questions concernées et les chemins de travaux source dans `content/rattachements/lots_en_attente.json`. Un import autonome appelle ensuite le lanceur commun ; pendant une collecte groupée, il s’arrête à la file.

[Diagramme seul](diagrammes_pipeline/11_importer.mmd) · [Vue d’ensemble](#vue-ensemble).


---

<a id="recherche"></a>
<a id="enrichissement"></a>
<a id="completer"></a>

## 2 · Compléter les dossiers

Une seule acquisition commune précède les lectures cliniques. L’ancienne actualisation séparée des notices et la commande séparée de vérification ne sont plus exécutées par le lanceur : leurs fonctions utiles sont intégrées ici.

```mermaid
flowchart TD
  P12-A["P12-A · Compléter rangement et stratégies manquants"] --> P12-B["P12-B · Rechercher les publications complémentaires"]
  P12-B --> P12-C["P12-C · Sélectionner dossiers nouveaux ou périmés"]
  P12-C --> P12-D["P12-D · Acquérir notices et textes ouverts"]
  P12-D --> P12-E["P12-E · Vérifier l’identité et isoler les contradictions"]
  P12-C --> P12-F["P12-F · Collecter systématiquement la bibliométrie"]
  P12-E --> P12-G["P12-G · Conserver références et provenance"]
  P12-F --> P12-G
  P12-G --> P12-H["P12-H · Réconcilier le graphe et préparer les candidats"]
  class P12-G doc;
  class P12-H ok;
  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P12-A "#p12-a" "Lire l’explication"
  click P12-B "#p12-b" "Lire l’explication"
  click P12-C "#p12-c" "Lire l’explication"
  click P12-D "#p12-d" "Lire l’explication"
  click P12-E "#p12-e" "Lire l’explication"
  click P12-F "#p12-f" "Lire l’explication"
  click P12-G "#p12-g" "Lire l’explication"
  click P12-H "#p12-h" "Lire l’explication"
```

Repères : [P12-A](#p12-a) · [P12-B](#p12-b) · [P12-C](#p12-c) · [P12-D](#p12-d) · [P12-E](#p12-e) · [P12-F](#p12-f) · [P12-G](#p12-g) · [P12-H](#p12-h).

<a id="p12-a"></a>

**P12-A · Compléter rangement et stratégies manquants.** [organise_and_search](../scripts/pipeline_source.py) ne sollicite le lecteur que pour les métadonnées manquantes. Une proposition B est demandée ; les rôles A et C n’interviennent que si un nouveau rangement est explicitement incertain. Les codes sont vérifiés contre [taxonomie.yaml](../config/taxonomie.yaml). Une question déjà rangée conserve son classement même si sa requête manque.

<a id="p12-b"></a>

**P12-B · Rechercher les publications complémentaires.** Les travaux source déposés à la phase 1 sont complétés par `complete_source_searches`. Une nouvelle stratégie hors source reçoit également une recherche initiale. La fenêtre source par défaut va du 1er janvier de l’année précédente au jour du passage ; les avertissements PubMed déclenchent des corrections bornées. Les résultats sont importés sans sélection manuelle de PMID.

<a id="p12-c"></a>

**P12-C · Sélectionner dossiers nouveaux ou périmés.** [enrichir_publications.py](../scripts/enrichir_publications.py) traite le lot ; le lanceur général vérifie aussi les dossiers absents ou périmés de toute la base. La sélection est enregistrée avant les lectures. Un cache frais n’implique pas un nouveau téléchargement. Les dossiers partiels redeviennent éligibles après un jour ; les autres après 30 jours ; `--force` force une réacquisition.

<a id="p12-d"></a>

**P12-D · Acquérir notices et textes ouverts.** [lib_pubmed.py](../scripts/lib_pubmed.py) conserve XML, résumés, MeSH, types et corrections. OpenAlex et Crossref complètent les métadonnées et résumés. [pico_textes.py](../scripts/pico_textes.py) partage un même XML PMC entre méthodes et sections du texte ouvert. Les bibliographies et suppléments sont exclus des passages scientifiques. Un texte fermé n’est pas contourné.

<a id="p12-e"></a>

**P12-E · Vérifier l’identité et isoler les contradictions.** DOI et PMID sont réconciliés. La notice PubMed est aussi comparée au titre normalisé, à la revue et à l’année à ±1 via [verify_pubmed.py](../scripts/verify_pubmed.py). Les publications dépourvues d’identifiants peuvent être recherchées par titre exact. Les contradictions sont mises en quarantaine et ne deviennent pas des preuves cliniques.

<a id="p12-f"></a>

**P12-F · Collecter systématiquement la bibliométrie.** OpenAlex, iCite, Semantic Scholar et Crossref alimentent les champs disponibles de [bibliometrie.csv](../data/bibliometrie.csv). OpenAlex est groupé par 50 DOI et iCite par 200 PMID. Une panne entraîne une temporisation de fournisseur ; une absence ou une métrique payante reste explicitement signalée, sans valeur inventée. Les NCT seuls ne sont pas assimilés à des articles.

<a id="p12-g"></a>

**P12-G · Conserver références et provenance.** Chaque dossier `content/publications/publication_<empreinte>.json` conserve les réponses sources, dates, textes, références, métriques et états de disponibilité. Les listes OpenAlex, Crossref et PubMed sont gardées, y compris leurs références non résolues. Une panne ne supprime pas les succès acquis antérieurement.

<a id="p12-h"></a>

**P12-H · Réconcilier le graphe et préparer les candidats.** `content/citations/latest.json` contient les arêtes orientées `citant → cité`, les preuves et les cibles non résolues. Les identifiants exacts ou les citations contextualisées fondent les arêtes. Les origines de question et requêtes ciblées proposent des candidats ; la bibliographie entière d’une recommandation n’est pas distribuée à toutes ses questions. Les références d’une étude source peuvent proposer des candidats, sans acceptation clinique automatique.

[Diagramme seul](diagrammes_pipeline/12_completer.mmd) · [Vue d’ensemble](#vue-ensemble).


---

<a id="tri"></a>
<a id="rattachement"></a>
<a id="analyser"></a>

## 3 · Analyser publications et rattachements

Le moteur commun utilise les dossiers acquis, sans acquisition documentaire cachée. Le statut scientifique de la publication et la pertinence pour chaque question restent deux sorties distinctes.

```mermaid
flowchart TD
  P13-A["P13-A · Détecter les entrées modifiées"] --> P13-B["P13-B · Caractériser chaque publication une fois"]
  P13-B --> P13-C["P13-C · Proposer les questions candidates"]
  P13-C --> P13-D["P13-D · Présélection sourcée des couples"]
  P13-D --> P13-E["P13-E · Comparer le PICO et contre-lire"]
  P13-E --> P13-F{"P13-F · Désaccord persistant ?"}
  P13-F -->|Oui| P13-G["P13-G · Panel ciblé et conciliation"]
  P13-F -->|Non| P13-H["P13-H · Enregistrer décision et preuve"]
  P13-G --> P13-H
  class P13-H ok;
  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P13-A "#p13-a" "Lire l’explication"
  click P13-B "#p13-b" "Lire l’explication"
  click P13-C "#p13-c" "Lire l’explication"
  click P13-D "#p13-d" "Lire l’explication"
  click P13-E "#p13-e" "Lire l’explication"
  click P13-F "#p13-f" "Lire l’explication"
  click P13-G "#p13-g" "Lire l’explication"
  click P13-H "#p13-h" "Lire l’explication"
```

Repères : [P13-A](#p13-a) · [P13-B](#p13-b) · [P13-C](#p13-c) · [P13-D](#p13-d) · [P13-E](#p13-e) · [P13-F](#p13-f) · [P13-G](#p13-g) · [P13-H](#p13-h).

<a id="p13-a"></a>

**P13-A · Détecter les entrées modifiées.** [analyse_lot](../scripts/pipeline_source.py) compare les empreintes des textes, du PICO demandé et du protocole. `content/analyses/faits_entrees.json` et `decisions_entrees.json` mémorisent les évaluations. Un dossier scientifique indéterminé n’est pas relu à l’identique. Les refus non suivis par cette mémoire automatique sont conservés ; un changement explicite d’entrée peut rouvrir une décision automatique, jamais simplement une nouvelle date de passage.

<a id="p13-b"></a>

**P13-B · Caractériser chaque publication une fois.** Les faits sont lus par publication, même si elle n’a pas encore de question candidate. Les champs obligatoires du type d’étude exigent des citations exactes ; les faits sont contre-lus avant rétention. Une information manquante reste inconnue. Une publication retenue ou exclue conserve sa décision existante ; une publication indéterminée peut être complétée sur texte nouveau. Un essai uniquement enregistré garde son traitement distinct.

<a id="p13-c"></a>

**P13-C · Proposer les questions candidates.** Après la caractérisation, [gerer_questions.py](../scripts/gerer_questions.py) fournit son repérage déterministe sur les faits et textes disponibles. Tous les candidats du lot peuvent être traités, sans plafond implicite. Les liens issus de l’import, les décisions existantes et les origines explicites sont conservés. Les nouveaux sujets sans correspondance ne deviennent pas systématiquement de nouvelles questions actives.

<a id="p13-d"></a>

**P13-D · Présélection sourcée des couples.** Le protocole conservé exige deux contradictions concordantes sur le même axe du PICO pour rejeter précocement un couple. Les extraits sont vérifiés. Un doute conduit à la comparaison complète. La citation dans la source reste visible après rejet clinique.

<a id="p13-e"></a>

**P13-E · Comparer le PICO et contre-lire.** Le dossier documentaire commun est réutilisé pour chaque question ; l’énoncé propre d’une source peut compléter sa comparaison, mais l’argumentaire d’une recommandation n’est jamais pris pour le protocole d’un essai cité. Les axes population, intervention, comparateur, critère, dose et moment sont comparés selon les exigences de la question. Les acceptations sémantiques passent par une contre-lecture.

<a id="p13-f"></a>

**P13-F · Désaccord persistant.** Une règle structurée peut suffire si tous ses contrôles sont satisfaits. Sinon, des lectures non concordantes ou une ambiguïté réelle déclenchent le panel. L’absence de texte suffisant reste une indétermination documentaire, sans inférence depuis le titre seul.

<a id="p13-g"></a>

**P13-G · Panel ciblé et conciliation.** [arbitrer_liens.py](../scripts/arbitrer_liens.py) fournit le panel de trois rôles seulement aux cas ambigus. Une conciliation et un second vote sont possibles. Un vote ne crée ni document manquant ni preuve nouvelle ; une indétermination peut persister.

<a id="p13-h"></a>

**P13-H · Enregistrer décision et preuve.** Les faits et liens sont écrits avec contrôle et restauration en cas d’échec. Les décisions sont propres à chaque question : acceptée directe/indirecte, rejetée ou indéterminée. Elles ne fixent pas automatiquement le sens de l’effet, le rôle historique ou la maturité. Une erreur technique conserve le lot à reprendre.

[Diagramme seul](diagrammes_pipeline/13_analyser.mmd) · [Vue d’ensemble](#vue-ensemble).


---

<a id="site"></a>
<a id="publier"></a>

## 4 · Synthétiser et construire le site

La synthèse est désormais sans effet de bord scientifique : elle ne télécharge pas de document, ne remplit pas une sous-table et ne modifie pas un rattachement.

```mermaid
flowchart TD
  P14-A["P14-A · Identifier les questions concernées"] --> P14-B["P14-B · Assembler les preuves déjà acquises"]
  P14-B --> P14-C["P14-C · Produire ou réutiliser la synthèse sourcée"]
  P14-C --> P14-D["P14-D · Contre-lire les affirmations"]
  P14-D --> P14-E["P14-E · Construire le site une fois"]
  P14-E --> P14-F["P14-F · Acquitter la file et terminer"]
  class P14-F ok;
  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P14-A "#p14-a" "Lire l’explication"
  click P14-B "#p14-b" "Lire l’explication"
  click P14-C "#p14-c" "Lire l’explication"
  click P14-D "#p14-d" "Lire l’explication"
  click P14-E "#p14-e" "Lire l’explication"
  click P14-F "#p14-f" "Lire l’explication"
```

Repères : [P14-A](#p14-a) · [P14-B](#p14-b) · [P14-C](#p14-c) · [P14-D](#p14-d) · [P14-E](#p14-e) · [P14-F](#p14-f).

<a id="p14-a"></a>

**P14-A · Identifier les questions concernées.** [traiter_lot.py](../scripts/traiter_lot.py) rassemble les questions importées et celles concernées par les publications traitées. Il ne demande pas systématiquement une nouvelle lecture de toutes les synthèses de la base.

<a id="p14-b"></a>

**P14-B · Assembler les preuves déjà acquises.** [dossiers_questions.py](../scripts/dossiers_questions.py) sélectionne localement les passages acquis et les énoncés sources. Les recommandations peuvent être rapportées comme propos attribués à leur source. Les résultats comparatifs exigent un rattachement accepté. Un nouveau besoin documentaire est signalé comme limite, à traiter dans la phase 2 d’un passage ultérieur.

<a id="p14-c"></a>

**P14-C · Produire ou réutiliser la synthèse sourcée.** Une empreinte des documents et décisions permet de réutiliser une synthèse validée inchangée. Sinon, le lecteur formule constats, applicabilité, limites et prochaines actions ; chaque constat exige une citation exacte. Le JSON et un exemplaire Markdown sont conservés dans `content/dossiers_questions/`.

<a id="p14-d"></a>

**P14-D · Contre-lire les affirmations.** La contre-lecture vérifie chiffres, population et citations. Un refus masque les affirmations proposées et produit une synthèse insuffisante. Ce n’est pas une validation scientifique indépendante : les lectures utilisent le même modèle.

<a id="p14-e"></a>

**P14-E · Construire le site une fois.** [build.py](../scripts/build.py) valide la base et assemble `docs/`. La bibliographie documentaire, les candidats, les décisions, les résultats et les synthèses restent distingués. Les métriques et le graphe sont exportés dans les données ; le navigateur ne lance aucun traitement. Un seul build final est effectué par défaut.

<a id="p14-f"></a>

**P14-F · Acquitter la file et terminer.** L’acquittement intervient après succès du build. Si la synthèse ou le build échoue, la file reste intacte. La publication distante par commit/push et l’activation d’une planification restent des opérations séparées.

[Diagramme seul](diagrammes_pipeline/14_synthetiser_site.mmd) · [Vue d’ensemble](#vue-ensemble).


---

<a id="fiabilite"></a>
<a id="controles"></a>

## Contrôles transversaux et reprises

Ces mécanismes protègent chacune des quatre phases ; ils ne constituent plus une étape métier supplémentaire.

```mermaid
flowchart TD
  P15-A["P15-A · Verrou et validation à l’écriture"] --> P15-B["P15-B · Sauvegarder preuves et caches"]
  P15-B --> P15-C{"P15-C · Issue du traitement ?"}
  P15-C -->|Document insuffisant| P15-D["P15-D · Conserver une indétermination"]
  P15-C -->|Erreur technique| P15-E["P15-E · Restaurer et reprendre le lot"]
  P15-C -->|Succès complet| P15-F["P15-F · Acquitter après le build"]
  class P15-D,P15-E uncertain;
  class P15-F ok;
  classDef default fill:#f5f7fb,stroke:#8795aa,color:#17243b;
  classDef doc fill:#e4f1ff,stroke:#347bb4,color:#163d60;
  classDef ok fill:#e5f5e9,stroke:#428452,color:#214b2b;
  classDef uncertain fill:#fce8ee,stroke:#b65e78,color:#682d41;
  click P15-A "#p15-a" "Lire l’explication"
  click P15-B "#p15-b" "Lire l’explication"
  click P15-C "#p15-c" "Lire l’explication"
  click P15-D "#p15-d" "Lire l’explication"
  click P15-E "#p15-e" "Lire l’explication"
  click P15-F "#p15-f" "Lire l’explication"
```

Repères : [P15-A](#p15-a) · [P15-B](#p15-b) · [P15-C](#p15-c) · [P15-D](#p15-d) · [P15-E](#p15-e) · [P15-F](#p15-f).

<a id="p15-a"></a>

**P15-A · Verrou et validation à l’écriture.** Les commandes coopérantes partagent `.atlas.lock`. Les écritures invalides sont restaurées. La lecture de preuves et les décisions cliniques restent traçables.

<a id="p15-b"></a>

**P15-B · Sauvegarder preuves et caches.** Les notices sont partagées, les lecteurs sont cachés par données et protocole, et le XML PMC est mutualisé. Les appels au modèle sont limités par le sémaphore commun à deux simultanés. Le statut global est dans `content/traitements/etat.json`.

<a id="p15-c"></a>

**P15-C · Issue du traitement.** Le protocole distingue données absentes, accès indisponible, identité contradictoire, réponse de lecteur invalide et décision clinique indéterminée. Une erreur ne devient pas une absence de preuve.

<a id="p15-d"></a>

**P15-D · Conserver une indétermination.** Une information manquante n’est pas inventée pour achever le lot. Une indétermination documentaire peut être une issue terminale ; une synthèse reste partielle ou insuffisante.

<a id="p15-e"></a>

**P15-E · Restaurer et reprendre le lot.** La file n’est pas acquittée après échec. Les dossiers réussis sont conservés ; les entrées et versions déterminent ce qui reste à relire. Le CLI source garde ses tentatives temporisées bornées ; les erreurs du traitement commun restent visibles et entraînent une sortie non nulle.

<a id="p15-f"></a>

**P15-F · Acquitter après le build.** Seul l’orchestrateur commun acquitte. Un import autonome et une collecte groupée ont la même condition de succès. Aucun script ne fait de commit, de push ou de modification du cron.

[Diagramme seul](diagrammes_pipeline/15_controles.mmd) · [Vue d’ensemble](#vue-ensemble).

<a id="commandes"></a>

## Déclenchement et commandes

| Commande | Déclenchement réel |
|---|---|
| `collecte.py` | Tous les imports configurés, puis un seul traitement commun et un build final. |
| `collecte.py --sources-seulement` | Imports source seuls, puis les mêmes phases 2 à 4. |
| `collecte.py --sans-sources` | Veille/registre/références, puis les mêmes phases 2 à 4. |
| `pipeline_source.py MANIFESTE` | Import source, mise en file et traitement commun ; `--questions` permet un périmètre clinique explicite de test. |
| `pipeline_source.py MANIFESTE --import-seulement` | Phase 1 seule ; le lot reste en file. |
| `veille_pubmed.py`, `fetch_ct.py`, `collecter_references.py --appliquer` | Import autonome puis traitement commun ; le lanceur général diffère ce traitement jusqu’à la fin des imports. |
| `importer_source.py MANIFESTE --appliquer` | Adaptateur documentaire historique, puis le traitement commun. L’aperçu sans `--appliquer` reste sans analyse. |
| `traiter_lot.py` | Reprendre la file existante jusqu’au build. |
| `traiter_lot.py --actualiser-base` | Reprendre la file et vérifier aussi les dossiers absents/périmés de toute la base. |
| `enrichir_publications.py --all` | Acquisition et propositions documentaires seules ; ne lance pas l’analyse clinique ni la synthèse. |
| `dossiers_questions.py QID` | Synthèse seulement, avec les données existantes ; aucun rattrapage scientifique caché. |

Les options historiques `--bibliometrie`, `--rattacher-publications`, `--organiser` et `--lecture-pico` de `collecte.py` restent acceptées pour compatibilité. Elles ne lancent plus des parcours concurrents ni un pilote limité à des publications codées en dur. La bibliométrie, l’analyse et le rangement nécessaire sont intégrés au parcours commun.

Le paysage PubMed reste un rapport complémentaire mensuel ou demandé par `--paysage`, avant le build final. Les délais de cache ne sont pas des minuteurs : ils rendent le travail éligible au prochain lancement. La planification externe n’a pas été activée par cette refonte.

<a id="lecture-groupee"></a>

## Expérience de lecture groupée

[evaluer_lecture_groupee.py](../scripts/evaluer_lecture_groupee.py) permet de produire en une lecture initiale les faits d’une publication et ses comparaisons PICO. Les mêmes validateurs contrôlent faits, citations et axes. L’outil compare les conclusions aux décisions historiques et écrit un rapport ; il n’applique aucune décision.

Les tests locaux vérifient le contrat, le traitement de toutes les questions et le rejet des citations inventées. **Ils ne mesurent pas la qualité clinique.** Le test réel sur JUNG-2025 / SSC26-96 a été bloqué par la revue automatique d’autorisation de l’appel au lecteur externe. Le protocole groupé n’est donc pas activé en production, et les contre-lectures actuelles restent conservées. Un accord avec une décision historique ne suffirait pas, seul, à démontrer la qualité clinique.

<a id="donnees"></a>

## Données conservées

Voir les [schémas du rangement des données et des relations](09_Rangement_donnees.md).

| Fichier ou dossier | Rôle |
|---|---|
| `data/publications.csv` | Identité et statut scientifique des publications. |
| `data/questions.csv` | PICO, classement et stratégie des questions. |
| `data/enonces.csv`, `question_sources.csv` | Énoncés et provenance exacte de la formulation. |
| `data/bibliographie_question.csv` | Citations contextualisées, conservées après rejet clinique. |
| `data/liens_candidats.csv`, `publication_question.csv` | Propositions, décisions, pertinence et état d’interprétation. |
| Sous-tables scientifiques | Faits documentés selon le type d’étude. |
| `data/bibliometrie.csv` | Métriques acquises ; les champs inconnus restent vides. |
| `content/publications/` | Dossiers communs, réponses sources, références et limites. |
| `content/citations/latest.json` | Graphe orienté et références non résolues. |
| `content/veille/origines_questions.json` | Origines persistantes des appariements de recherche. |
| `content/rattachements/lots_en_attente.json` | File durable commune. |
| `content/automatique/<lot>/importation.json` | Travaux source et recherche complémentaire à exécuter. |
| `content/analyses/` | Mémoire des entrées scientifiques et cliniques. |
| `content/traitements/` | Progression et bilan du traitement commun. |
| `content/dossiers_questions/` | Synthèses, versions et rapports lisibles. |
| `docs/` | Site local construit ; publication distante séparée. |

<a id="anciens-identifiants"></a>

## Concordance des anciens identifiants

Les anciens nœuds sont archivés, sans réutilisation de leurs identifiants. Les liens suivants donnent leur explication d’origine et la phase actuelle correspondante.

| Ancien repère | Explication conservée | Parcours actuel |
|---|---|---|
| <a id="p00-a"></a>P00-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-a) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-b"></a>P00-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-b) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-c"></a>P00-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-c) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-d"></a>P00-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-d) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-e"></a>P00-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-e) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-f"></a>P00-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-f) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-g"></a>P00-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-g) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-h"></a>P00-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-h) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-i"></a>P00-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-i) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-j"></a>P00-J | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-j) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-k"></a>P00-K | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-k) | [Phase actuelle](#vue-ensemble) |
| <a id="p00-l"></a>P00-L | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p00-l) | [Phase actuelle](#vue-ensemble) |
| <a id="p01-a"></a>P01-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-a) | [Phase actuelle](#importer) |
| <a id="p01-b"></a>P01-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-b) | [Phase actuelle](#importer) |
| <a id="p01-c"></a>P01-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-c) | [Phase actuelle](#importer) |
| <a id="p01-d"></a>P01-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-d) | [Phase actuelle](#importer) |
| <a id="p01-e"></a>P01-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-e) | [Phase actuelle](#importer) |
| <a id="p01-f"></a>P01-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-f) | [Phase actuelle](#importer) |
| <a id="p01-g"></a>P01-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-g) | [Phase actuelle](#importer) |
| <a id="p01-h"></a>P01-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-h) | [Phase actuelle](#importer) |
| <a id="p01-i"></a>P01-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p01-i) | [Phase actuelle](#importer) |
| <a id="p02-a"></a>P02-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-a) | [Phase actuelle](#importer) |
| <a id="p02-b"></a>P02-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-b) | [Phase actuelle](#importer) |
| <a id="p02-c"></a>P02-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-c) | [Phase actuelle](#importer) |
| <a id="p02-d"></a>P02-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-d) | [Phase actuelle](#importer) |
| <a id="p02-e"></a>P02-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-e) | [Phase actuelle](#importer) |
| <a id="p02-f"></a>P02-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-f) | [Phase actuelle](#importer) |
| <a id="p02-g"></a>P02-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-g) | [Phase actuelle](#importer) |
| <a id="p02-h"></a>P02-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-h) | [Phase actuelle](#importer) |
| <a id="p02-i"></a>P02-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-i) | [Phase actuelle](#importer) |
| <a id="p02-j"></a>P02-J | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-j) | [Phase actuelle](#importer) |
| <a id="p02-k"></a>P02-K | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-k) | [Phase actuelle](#importer) |
| <a id="p02-l"></a>P02-L | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p02-l) | [Phase actuelle](#importer) |
| <a id="p03-a"></a>P03-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-a) | [Phase actuelle](#completer) |
| <a id="p03-b"></a>P03-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-b) | [Phase actuelle](#completer) |
| <a id="p03-c"></a>P03-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-c) | [Phase actuelle](#completer) |
| <a id="p03-d"></a>P03-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-d) | [Phase actuelle](#completer) |
| <a id="p03-e"></a>P03-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-e) | [Phase actuelle](#completer) |
| <a id="p03-f"></a>P03-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-f) | [Phase actuelle](#completer) |
| <a id="p03-g"></a>P03-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-g) | [Phase actuelle](#completer) |
| <a id="p03-h"></a>P03-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-h) | [Phase actuelle](#completer) |
| <a id="p03-i"></a>P03-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-i) | [Phase actuelle](#completer) |
| <a id="p03-j"></a>P03-J | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-j) | [Phase actuelle](#completer) |
| <a id="p03-k"></a>P03-K | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-k) | [Phase actuelle](#completer) |
| <a id="p03-l"></a>P03-L | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-l) | [Phase actuelle](#completer) |
| <a id="p03-m"></a>P03-M | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p03-m) | [Phase actuelle](#completer) |
| <a id="p04-a"></a>P04-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-a) | [Phase actuelle](#analyser) |
| <a id="p04-b"></a>P04-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-b) | [Phase actuelle](#analyser) |
| <a id="p04-c"></a>P04-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-c) | [Phase actuelle](#analyser) |
| <a id="p04-d"></a>P04-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-d) | [Phase actuelle](#analyser) |
| <a id="p04-e"></a>P04-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-e) | [Phase actuelle](#analyser) |
| <a id="p04-f"></a>P04-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-f) | [Phase actuelle](#analyser) |
| <a id="p04-g"></a>P04-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-g) | [Phase actuelle](#analyser) |
| <a id="p04-h"></a>P04-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-h) | [Phase actuelle](#analyser) |
| <a id="p04-i"></a>P04-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-i) | [Phase actuelle](#analyser) |
| <a id="p04-j"></a>P04-J | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-j) | [Phase actuelle](#analyser) |
| <a id="p04-k"></a>P04-K | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p04-k) | [Phase actuelle](#analyser) |
| <a id="p05-a"></a>P05-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-a) | [Phase actuelle](#analyser) |
| <a id="p05-b"></a>P05-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-b) | [Phase actuelle](#analyser) |
| <a id="p05-c"></a>P05-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-c) | [Phase actuelle](#analyser) |
| <a id="p05-d"></a>P05-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-d) | [Phase actuelle](#analyser) |
| <a id="p05-e"></a>P05-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-e) | [Phase actuelle](#analyser) |
| <a id="p05-f"></a>P05-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-f) | [Phase actuelle](#analyser) |
| <a id="p05-g"></a>P05-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-g) | [Phase actuelle](#analyser) |
| <a id="p05-h"></a>P05-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-h) | [Phase actuelle](#analyser) |
| <a id="p05-i"></a>P05-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-i) | [Phase actuelle](#analyser) |
| <a id="p05-j"></a>P05-J | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-j) | [Phase actuelle](#analyser) |
| <a id="p05-k"></a>P05-K | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-k) | [Phase actuelle](#analyser) |
| <a id="p05-r"></a>P05-R | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-r) | [Phase actuelle](#analyser) |
| <a id="p05-u"></a>P05-U | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-u) | [Phase actuelle](#analyser) |
| <a id="p05-v"></a>P05-V | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p05-v) | [Phase actuelle](#analyser) |
| <a id="p06-a"></a>P06-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-a) | [Phase actuelle](#importer) |
| <a id="p06-b"></a>P06-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-b) | [Phase actuelle](#importer) |
| <a id="p06-c"></a>P06-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-c) | [Phase actuelle](#importer) |
| <a id="p06-d"></a>P06-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-d) | [Phase actuelle](#importer) |
| <a id="p06-e"></a>P06-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-e) | [Phase actuelle](#importer) |
| <a id="p06-f"></a>P06-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-f) | [Phase actuelle](#importer) |
| <a id="p06-g"></a>P06-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-g) | [Phase actuelle](#importer) |
| <a id="p06-h"></a>P06-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-h) | [Phase actuelle](#importer) |
| <a id="p06-i"></a>P06-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06-i) | [Phase actuelle](#importer) |
| <a id="p06b-a"></a>P06B-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06b-a) | [Phase actuelle](#vue-ensemble) |
| <a id="p06b-b"></a>P06B-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06b-b) | [Phase actuelle](#vue-ensemble) |
| <a id="p06b-c"></a>P06B-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06b-c) | [Phase actuelle](#vue-ensemble) |
| <a id="p06b-d"></a>P06B-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06b-d) | [Phase actuelle](#vue-ensemble) |
| <a id="p06b-e"></a>P06B-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06b-e) | [Phase actuelle](#vue-ensemble) |
| <a id="p06b-f"></a>P06B-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p06b-f) | [Phase actuelle](#vue-ensemble) |
| <a id="p07-a"></a>P07-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-a) | [Phase actuelle](#publier) |
| <a id="p07-b"></a>P07-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-b) | [Phase actuelle](#publier) |
| <a id="p07-c"></a>P07-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-c) | [Phase actuelle](#publier) |
| <a id="p07-d"></a>P07-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-d) | [Phase actuelle](#publier) |
| <a id="p07-e"></a>P07-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-e) | [Phase actuelle](#publier) |
| <a id="p07-f"></a>P07-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-f) | [Phase actuelle](#publier) |
| <a id="p07-g"></a>P07-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-g) | [Phase actuelle](#publier) |
| <a id="p07-h"></a>P07-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-h) | [Phase actuelle](#publier) |
| <a id="p07-i"></a>P07-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-i) | [Phase actuelle](#publier) |
| <a id="p07-j"></a>P07-J | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p07-j) | [Phase actuelle](#publier) |
| <a id="p08-a"></a>P08-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-a) | [Phase actuelle](#controles) |
| <a id="p08-b"></a>P08-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-b) | [Phase actuelle](#controles) |
| <a id="p08-c"></a>P08-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-c) | [Phase actuelle](#controles) |
| <a id="p08-d"></a>P08-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-d) | [Phase actuelle](#controles) |
| <a id="p08-e"></a>P08-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-e) | [Phase actuelle](#controles) |
| <a id="p08-f"></a>P08-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-f) | [Phase actuelle](#controles) |
| <a id="p08-g"></a>P08-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-g) | [Phase actuelle](#controles) |
| <a id="p08-h"></a>P08-H | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-h) | [Phase actuelle](#controles) |
| <a id="p08-i"></a>P08-I | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p08-i) | [Phase actuelle](#controles) |
| <a id="p09-a"></a>P09-A | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p09-a) | [Phase actuelle](#completer) |
| <a id="p09-b"></a>P09-B | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p09-b) | [Phase actuelle](#completer) |
| <a id="p09-c"></a>P09-C | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p09-c) | [Phase actuelle](#completer) |
| <a id="p09-d"></a>P09-D | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p09-d) | [Phase actuelle](#completer) |
| <a id="p09-e"></a>P09-E | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p09-e) | [Phase actuelle](#completer) |
| <a id="p09-f"></a>P09-F | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p09-f) | [Phase actuelle](#completer) |
| <a id="p09-g"></a>P09-G | [Explication d’origine](archives/08_Pipeline_complete_avant_simplification_2026-12-23.md#p09-g) | [Phase actuelle](#completer) |

[README](../README.md) · [Commandes du parcours autonome](07_Pipeline_autonome.md).
