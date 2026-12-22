# Base ICU Atlas : description des colonnes

> Généré par `scripts/schema_base.py` : **ne pas éditer à la main** (modifier `SCHEMA` puis relancer).

- Fichiers CSV UTF-8, séparateur `;`, une ligne d'en-tête. Valeurs multiples dans une cellule : séparées par `|`.
- Dates `AAAA-MM-JJ` ; nombres avec point décimal.
- Domaines et thématiques : codes de `config/taxonomie.yaml` (seule source ; jamais recopiés dans les CSV).
- Contrôle : `/usr/bin/python3 scripts/schema_base.py --check`.

```
publications ─┬─ physio | observationnel | essais | revues | recos   (selon type, même pub_id)
              ├─ bibliometrie                                       (automatique)
              └─ publication_question ── questions ──┬── config/taxonomie.yaml (thematique → domaine, thematiques_liees)
                                                     ├── questions (question_parent : variantes → question parent)
                                                     └── decisions (journal de toutes les modifications de l'organisation)
```

## Fichiers hors tables

### `config/taxonomie.yaml` : domaines et thématiques (seule source)

| Champ | Description |
|---|---|
| `version` | Version de la taxonomie (historique : note Obsidian `01_Architecture_carte.md`). |
| `types[]` : `code`, `nom`, `description` | Types de thématiques, dans l'ordre d'affichage : `situation` (ce que le patient a), `diagnostic` (examens, biomarqueurs, scores, pronostic), `traitement` (ce que l'on fait, surveillance comprise), `organisation` (admission, fin de vie, familles, organisation des soins). |
| `domaines[]` : `code`, `nom`, `court`, `description`, `couleur` | Domaine (porte d'entrée par organe) : code immuable, nom de 1 à 3 mots, `court` = 1 mot si la place manque, `description` = infobulle, couleur de la carte. |
| `domaines[].problematiques[]` : `code`, `type`, `nom`, `court` | Thématique (clé technique historique : `problematiques`) : code immuable `DOMAINE-XXX`, jamais réutilisé ; `type` (liste `types` ; attribué et vérifié par l'agent Délimiteur du panel) ; `nom` complet (infobulle, fiche) ; `court` (libellé de la carte). |
| `origine`, `creee_le` | `initiale` (taxonomie de départ, valeur par défaut si absent), `automatique` (regroupement) ou `utilisateur` (carte) ; date de création. |
| `etat` | `active` (défaut si absent), `provisoire` (créée pour une question sans thématique pertinente, devient active à 3 questions), `supprimee`, `fusionnee:CODE`. Une thématique supprimée ou fusionnée reste dans le fichier (le journal y fait référence) mais n'est plus affichée ni utilisable pour ranger. |
| `origine` : `automatique` | Créée par le panel d'agents ou l'ancien regroupement automatique. |

### `data/propositions/`

Travail du panel de trois agents (`scripts/panel_agents.py`) : `panel_AAAA-MM-JJ.json` (propositions du tour 1 et votes du tour 2, réponses brutes des agents) et `panel_AAAA-MM-JJ.md` (rapport : adoptés, à arbitrer, rejetés). `memoire_panel.csv` : mémoire du panel (1 ligne = 1 option d'un scrutin d'un passage appliqué : date, passage, scrutin, clé, option, libellé, résultat adopte / rejete, votes, raisons, objet) ; donnée aux agents dans la consigne et utilisée pour l'inertie (une proposition rejetée depuis moins de 90 jours exige l'unanimité dès le premier vote). `regroupements_2026-12-17.json` : export du premier regroupement automatique (méthode par mots-clés abandonnée le 17/12), cité par le journal. Les questions candidates du pilote, autrefois dans `questions_pilote.csv`, sont dans `questions.csv` depuis le 17/12 (R1).

## `publications.csv`

1 ligne = 1 publication ou 1 essai en cours. Table d'entrée : tout ce qui arrive (veille, Zotero, ajout manuel) y est déposé, même avant tri.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Identifiant lisible et immuable : ACRONYME-ANNEE ou AUTEUR-ANNEE (ex. ARMA-2000). Clé de toutes les autres tables. |
| `type` | ✔ | `physio` · `obs` · `essai` · `essai_en_cours` · `revue` · `reco` · `non_classe` | non_classe : référence récupérée à trier avant attribution du type. Détermine la sous-table qui décrit la publication. Un essai en cours garde son pub_id : à sa publication, type passe à essai et on ajoute DOI/PMID. |
| `doi` |  | texte libre | DOI sans préfixe https://doi.org/. Obligatoire s'il existe ; unique. |
| `pmid` |  | texte libre | PMID PubMed. |
| `nct` |  | texte libre | Numéro de registre (NCT, ISRCTN, ACTRN…). Obligatoire pour essai_en_cours. |
| `acronyme` |  | texte libre | Acronyme de l'étude (ARMA, ROSE…). |
| `premier_auteur` |  | texte libre | Nom du premier auteur, ou groupe (ARDSNet). |
| `annee` | ✔ | texte libre | Année de publication (ou de début pour un essai en cours). |
| `revue` |  | texte libre | Abréviation PubMed de la revue (N Engl J Med). |
| `titre` | ✔ | texte libre | Titre original. |
| `statut_tri` | ✔ | `a_trier` · `retenu` · `exclu` · `indetermine` | a_trier : pas encore examinée ; retenu : décrite dans sa sous-table ; exclu : hors sujet (motif obligatoire) ; indetermine : traitement automatique terminé mais faits insuffisamment documentés, réévalué si de nouvelles sources apparaissent. |
| `motif_exclusion` |  | `pediatrie` · `hors_reanimation` · `hors_sujet` · `doublon` · `publication_secondaire` · `autre` | Si statut_tri = exclu. |
| `source_entree` | ✔ | `veille` · `zotero` · `manuel` · `registre` · `citations` · `reco` | Par où la publication est entrée (citations : recherche par citations OpenAlex ; reco : bibliographie d'une recommandation). |
| `date_entree` | ✔ | texte libre | AAAA-MM-JJ. |
| `verifie` | ✔ | `oui` · `non` | oui : identifiants contrôlés (verify_pubmed.py : titre, revue, année). Une ligne non vérifiée est signalée en rouge. |
| `cle_zotero` |  | texte libre | Clé de l'item Zotero. |
| `fiche_lecture` |  | texte libre | Chemin de la fiche de lecture Obsidian (01_SOURCES) si elle existe. |

## `physio.csv`

1 ligne = 1 étude physiologique ou expérimentale (type = physio).

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Clé (publications). |
| `modele` | ✔ | `in_vitro` · `animal` · `volontaire_sain` · `patient` · `simulation` | Modèle étudié. |
| `espece` |  | texte libre | Si animal (rat, porc…). |
| `n` |  | texte libre | Effectif (animaux ou sujets). |
| `mecanisme` | ✔ | texte libre | Mécanisme étudié, en quelques mots (VILI : volume ou pression). |
| `intervention` |  | texte libre | Intervention ou exposition testée. |
| `variable_mesuree` |  | texte libre | Variable principale mesurée. |
| `resultat_principal` | ✔ | texte libre | Résultat en une phrase. |
| `transposabilite` | ✔ | `directe` · `indirecte` · `speculative` | Transposabilité au patient de réanimation. |

## `observationnel.csv`

1 ligne = 1 étude observationnelle (type = obs), y compris analyse secondaire d'essai.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Clé (publications). |
| `design` | ✔ | `cohorte` · `cas_temoin` · `transversal` · `registre` · `analyse_secondaire_essai` · `serie_de_cas` | Plan de l'étude. |
| `prospectif` |  | `oui` · `non` |  |
| `source_donnees` |  | texte libre | Base, registre ou essais d'origine (MIMIC, 9 RCT ARDSNet…). |
| `n` | ✔ | texte libre | Effectif analysé. |
| `nb_centres` |  | texte libre |  |
| `pays` |  | texte libre | Pays, séparés par \|. |
| `population` | ✔ | texte libre | P du PICO de l'étude. |
| `exposition` | ✔ | texte libre | Exposition étudiée. |
| `comparateur` |  | texte libre |  |
| `critere_principal` | ✔ | texte libre |  |
| `resultat` | ✔ | `positif` · `negatif` · `neutre` · `nocif` | Sens de l'association principale (positif = association favorable à l'exposition). |
| `effet_type` |  | `RR` · `OR` · `HR` · `DM` · `DMS` · `autre` |  |
| `effet` |  | texte libre | Valeur ponctuelle (nombre, point décimal). |
| `ic95_bas` |  | texte libre |  |
| `ic95_haut` |  | texte libre |  |
| `ajustement` |  | `aucun` · `multivariable` · `score_propension` · `variable_instrumentale` · `autre` | Méthode de contrôle des facteurs de confusion. |
| `risque_biais` |  | `faible` · `modere` · `serieux` · `critique` | ROBINS-I. |

## `essais.csv`

1 ligne = 1 essai interventionnel publié ou en cours (type = essai ou essai_en_cours).

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Clé (publications). |
| `randomise` | ✔ | `oui` · `non` |  |
| `pilote` | ✔ | `oui` · `non` | oui : essai pilote / faisabilité. |
| `plan` |  | `parallele` · `cluster` · `factoriel` · `croise` · `adaptatif` · `plateforme` |  |
| `hypothese` |  | `superiorite` · `non_inferiorite` · `equivalence` |  |
| `aveugle` |  | `ouvert` · `evaluateur` · `simple` · `double` | Niveau d'insu. |
| `n` |  | texte libre | Effectif randomisé (vide si en cours). |
| `n_prevu` |  | texte libre | Effectif prévu (essai en cours). |
| `nb_centres` |  | texte libre |  |
| `pays` |  | texte libre | Pays, séparés par \|. |
| `population` | ✔ | texte libre | P du PICO de l'essai. |
| `intervention` | ✔ | texte libre |  |
| `comparateur` | ✔ | texte libre |  |
| `critere_principal` | ✔ | texte libre |  |
| `resultat` |  | `positif` · `negatif` · `neutre` · `nocif` | Sur le critère principal (vide si en cours). |
| `taux_intervention` |  | texte libre | Critère principal, bras intervention (ex. 31,0 %). |
| `taux_controle` |  | texte libre | Critère principal, bras contrôle (ex. 39,8 %). |
| `effet_type` |  | `RR` · `OR` · `HR` · `DM` · `DMS` · `autre` |  |
| `effet` |  | texte libre |  |
| `ic95_bas` |  | texte libre |  |
| `ic95_haut` |  | texte libre |  |
| `p` |  | texte libre |  |
| `arret_precoce` |  | `non` · `efficacite` · `futilite` · `nocivite` · `recrutement` |  |
| `fragility_index` |  | texte libre |  |
| `risque_biais` |  | `faible` · `quelques_doutes` · `eleve` | RoB 2. |
| `statut_registre` |  | `pas_commence` · `recrutement` · `actif` · `termine` · `arrete` · `suspendu` · `inconnu` | Essai en cours : statut dans le registre. |
| `fin_prevue` |  | texte libre | Essai en cours : AAAA-MM. |

## `revues.csv`

1 ligne = 1 revue systématique ou méta-analyse (type = revue).

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Clé (publications). |
| `type_revue` | ✔ | `ma_essais` · `ma_observationnelle` · `ma_reseau` · `ma_donnees_individuelles` · `rs_sans_ma` · `narrative` |  |
| `nb_etudes` |  | texte libre |  |
| `nb_patients` |  | texte libre |  |
| `etudes_incluses` |  | texte libre | pub_id des études incluses présentes dans la base, séparés par \| (sert au contrôle d'exhaustivité). |
| `date_fin_recherche` |  | texte libre | Date de fin de la recherche bibliographique (AAAA-MM). |
| `population` | ✔ | texte libre |  |
| `intervention` | ✔ | texte libre |  |
| `comparateur` |  | texte libre |  |
| `critere_principal` | ✔ | texte libre |  |
| `resultat` |  | `positif` · `negatif` · `neutre` · `nocif` |  |
| `effet_type` |  | `RR` · `OR` · `HR` · `DM` · `DMS` · `autre` |  |
| `effet` |  | texte libre | Effet poolé. |
| `ic95_bas` |  | texte libre |  |
| `ic95_haut` |  | texte libre |  |
| `i2` |  | texte libre | Hétérogénéité I² (%). |
| `certitude_grade` |  | `elevee` · `moderee` · `faible` · `tres_faible` | Certitude GRADE du critère principal. |
| `amstar2` |  | `haute` · `moderee` · `faible` · `critique` | Qualité méthodologique de la revue. |

## `recos.csv`

1 ligne = 1 document de recommandations (type = reco). Les énoncés et leur force vont dans publication_question, car un énoncé vise une question.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Clé (publications). |
| `societe` | ✔ | texte libre | Sociétés, séparées par \| (SFAR\|SRLF). |
| `origine` | ✔ | `FR` · `INT` | Française ou internationale. |
| `methode` |  | `grade` · `consensus_formalise` · `avis_experts` |  |
| `population_cible` |  | texte libre |  |
| `remplace` |  | texte libre | pub_id de la version précédente. |
| `prochaine_maj` |  | texte libre | AAAA si annoncée. |

## `bibliometrie.csv`

1 ligne = 1 publication. Rempli automatiquement depuis le DOI/PMID (OpenAlex, iCite, Crossref) ; ne pas saisir à la main. Méthode : methode/05_Bibliométrie.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Clé (publications). |
| `date_maj` | ✔ | texte libre | AAAA-MM-JJ de la dernière actualisation au moins partiellement réussie ; dates par source dans le cache. |
| `age_ans` |  | texte libre | Âge de l'article ; < 3 ans : métriques de citation non interprétables. |
| `citations` |  | texte libre | Citations totales (OpenAlex). |
| `citations_an` |  | texte libre | Citations de la dernière année complète. |
| `percentile` |  | texte libre | Percentile normalisé par domaine et année (OpenAlex, 0-100). Métrique de poids prioritaire. |
| `top` |  | `1` · `10` · `non` | Top 1 % / top 10 % de son domaine et de son année. |
| `fwci` |  | texte libre | Field-Weighted Citation Impact (1 = moyenne mondiale). |
| `rcr` |  | texte libre | Relative Citation Ratio (iCite ; 1 = médiane, > 3 fort). |
| `apt` |  | texte libre | Approximate Potential to Translate (iCite, 0-1). |
| `cite_par_cliniques` |  | texte libre | Nombre de citations par des articles cliniques (iCite). |
| `citations_influentes` |  | texte libre | Semantic Scholar. |
| `cite_dans_recos` |  | texte libre | Nombre de recos de la base qui la citent (calculé avec OpenAlex). |
| `inclus_dans_ma` |  | texte libre | Nombre de méta-analyses de la base qui l'incluent (calculé). |
| `editorial` |  | `oui` · `non` | Éditorial associé dans le même numéro. |
| `scite_pour` |  | texte libre | Citations « supporting » (scite, payant). |
| `scite_contre` |  | texte libre | Citations « contrasting » (scite, payant). |
| `cd_index` |  | texte libre | Indice de disruption (-1 consolidation … +1 rupture) ; calcul ultérieur. |
| `quartile_revue` |  | `Q1` · `Q2` · `Q3` · `Q4` | SJR de la revue (indicateur secondaire). |
| `revue_citedness_2ans` |  | texte libre | Citedness moyenne 2 ans de la revue (OpenAlex, proxy IF) ; seul signal gratuit disponible pour un article trop jeune (< 2-3 ans) pour avoir ses propres citations. |
| `retracte` |  | `oui` · `non` | Rétraction ou expression of concern (OpenAlex, Crossref). |

## `questions.csv`

1 ligne = 1 question clinique (une décision, format PICO). L’état éditorial est indépendant du nombre de publications rattachées. La thématique est un CODE de config/taxonomie.yaml ; le domaine s'en déduit (jamais saisi). Les thématiques sans question (trous) sont calculées, pas saisies.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `question_id` | ✔ | texte libre | Identifiant immuable, indépendant du rangement (une question peut changer de thématique) : SOURCE-N° pour une question reprise d'une recommandation (SSC26-16a, ESICM23-3.1), PQ-… pour une question parent créée par regroupement. |
| `etat_question` | ✔ | `proposee` · `active` · `fusionnee` · `abandonnee` | Active = décision suivie, sans certification clinique ni statut de maturité implicite. |
| `question_canonique` |  | question_id existant | Si fusionnée : identifiant conservé comme alias d’une question active. |
| `question` | ✔ | texte libre | La décision, formulée comme une question (« SDRA P/F < 150 : curarisation 48 h ou sédation légère ? »). |
| `thematique` |  | code de thématique (taxonomie.yaml) | Thématique de rangement (code de config/taxonomie.yaml, thématique active ou provisoire) : la thématique de la DÉCISION (règle D2). Trait plein sur la carte ; donne le domaine. Vide = « à ranger » : question tout juste ajoutée (scripts/ajouter_questions.py), rangée par le panel d'agents au passage suivant ; absente de la carte en attendant (compteur « à ranger »). |
| `thematiques_liees` |  | codes de thématiques (taxonomie.yaml), séparés par \| | Autres thématiques (tout type) que la question concerne, séparées par \| (HEMO-CHOC\|VENT-SDRA). Pointillés sur la carte : la question apparaît aussi quand on ouvre ces thématiques ; leurs domaines sont les domaines secondaires. |
| `question_parent` |  | question_id existant | Question parent (D5) : regroupe les variantes d'une même décision (population ou recommandation différente). Un seul niveau : une question parent n'a pas elle-même de parent. Remplie par le panel d'agents (agent Décomposeur, vote tracé) ou depuis la carte. |
| `hors_reanimation` |  | `oui` · `non` | oui = question gardée mais hors du champ strict de la réanimation (préhospitalier, programme hospitalier, suivi en ville) ; marquée « hors réa » sur la carte (D3). |
| `population` | ✔ | texte libre | P du PICO. |
| `intervention` | ✔ | texte libre | I du PICO : l'objet de la décision (sert au typage et au regroupement). |
| `comparateur` | ✔ | texte libre | C du PICO. |
| `critere_principal` |  | texte libre | O du PICO, s'il est donné par la source (souvent absent des PICO de recommandations). |
| `source_question` | ✔ | texte libre | D'où vient la question, vérifiable : « SSC 2026 (PMID 41870560), énoncé 16a » ; « Regroupement automatique des variantes : … » pour une question parent. |
| `origine_question` |  | `reco` · `research_agenda` · `james_lind` · `cochrane` · `essai_en_cours` · `orpheline` · `regroupement` · `autre` | Nature de la source (méthode § 5) ; regroupement = question parent créée pour réunir des variantes (panel d'agents). |
| `ajoutee_le` | ✔ | texte libre | AAAA-MM-JJ de l'ajout. |
| `ajoutee_par` | ✔ | `reco` · `veille` · `agent` · `utilisateur` · `automatique` | Canal d'ajout : reco = import d'une recommandation, veille = veille hebdomadaire, agent, utilisateur (carte), automatique = question parent créée par regroupement. Déclenche le rangement des nouvelles questions (R2, R4). |
| `lot` |  | texte libre | Identifiant d'un ajout massif (ex. SSC26, ESICM23) : la passe de regroupement attend la fin du lot (R4). |
| `score_preuve` |  | `0` · `1` · `2` · `3` | Grille de maturité A. |
| `coherence` |  | `concordants` · `discordants` · `na` |  |
| `score_consensus` |  | `0` · `1` · `2` · `3` | Grille de maturité B. |
| `activite` |  | `calme` · `active` · `brulante` | Grille de maturité C. |
| `divergence_fr_int` |  | `oui` · `non` | Drapeau. |
| `reco_obsolete` |  | `oui` · `non` | Drapeau. |
| `statut` |  | `5-etabli` · `4-consensus` · `3-debat` · `2-ouvert` · `1-signal` · `renverse` | Attribué par l'arbitre selon la grille. |
| `sens` |  | `faire` · `ne_pas_faire` · `equivalent` · `indetermine` |  |
| `verdict` |  | texte libre | 1 à 2 phrases compréhensibles en 5 secondes. |
| `statut_precedent` |  | texte libre | Dernier changement de statut (l'historique complet est dans git). |
| `date_statut` |  | texte libre | AAAA-MM-JJ du dernier changement. |
| `raison_statut` |  | texte libre | Raison du dernier changement. |
| `pubmed_requete` |  | texte libre | Requête PubMed explicite, prioritaire sur config/recherches.yaml et sur l’héritage du parent. Vide ne signifie pas absence de stratégie effective. |
| `date_recherche` |  | texte libre | AAAA-MM-JJ de la dernière exécution. |
| `rappel` |  | texte libre | Rappel sur les études connues (x/y). Un rappel de 100 % ne démontre pas l’exhaustivité de la recherche. |
| `ma_reference` |  | texte libre | pub_id de la méta-analyse de référence contrôlée (exhaustivité). |
| `derniere_revue` |  | texte libre | AAAA-MM-JJ. |
| `prochaine_revue` |  | texte libre | AAAA-MM-JJ (≤ 12 mois). |

## `publication_question.csv`

1 ligne = 1 publication placée sur 1 question. Porte le JUGEMENT propre à ce couple ; les faits restent dans les tables publications.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | pub_id existant | Clé (publications). |
| `question_id` | ✔ | question_id existant | Clé (questions). |
| `etat_lien` | ✔ | `a_evaluer` · `interprete` · `en_conflit` | En conflit : placement provisoire soumis à arbitrage humain, sans valeur de preuve. |
| `justification` |  | texte libre | Pourquoi cette publication éclaire cette question. |
| `sens` | ✔ | `pour` · `contre` · `neutre` · `indetermine` | Vis-à-vis de l'intervention de la question. |
| `role` | ✔ | `a_evaluer` · `fondateur` · `pivot` · `confirmatoire` · `renversant` · `signal` · `consensus` · `contexte` | Place dans l'histoire de la question. |
| `pertinence` | ✔ | `directe` · `indirecte` · `a_confirmer` | a_confirmer : conflit de rattachement ; directe : le PICO de la publication correspond à celui de la question. |
| `poids` |  | `0` · `1` · `2` · `3` | Calculé (type, qualité, bibliométrie, pertinence) ; ne pas saisir. |
| `enonce` |  | texte libre | Reco : texte court de l'énoncé visant cette question. |
| `force` |  | `forte` · `faible` · `avis_experts` · `pas_de_reco` | Reco : force de l'énoncé. |
| `certitude_grade` |  | `elevee` · `moderee` · `faible` · `tres_faible` | Reco : certitude publiée (hors calcul du statut). |
| `date_lien` | ✔ | texte libre | AAAA-MM-JJ. |
| `par` |  | `papers` · `cartographe` · `guidelines` · `arbitre` · `humain` | Qui a créé le lien. |
| `commentaire` |  | texte libre |  |

## `decisions.csv`

1 ligne = 1 modification de l'organisation (rangement, liens, thématiques, questions parent), quelle qu'en soit l'origine : utilisateur (carte), regroupement automatique, réviseur, agent. Mémoire de toutes les modifications et moyen de revenir en arrière (avant / après). Écrite par les scripts (scripts/lib_liens.py), jamais à la main. Ex-liens_decisions.csv.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `id` | ✔ | texte libre | Numéro de la décision (1, 2, 3…), jamais réutilisé ; sert à désigner une décision en conflit ou à annuler. |
| `date` | ✔ | texte libre | AAAA-MM-JJ. |
| `objet` | ✔ | `question` · `thematique` · `decision` | Sur quoi porte la décision (decision : arbitrage d'une décision antérieure). |
| `objet_id` | ✔ | texte libre | question_id, code de thématique, ou id de la décision arbitrée. |
| `action` | ✔ | `relier` · `denouer` · `ranger` · `creer_thematique` · `renommer` · `changer_type` · `fusionner` · `supprimer` · `creer_parent` · `rattacher_parent` · `detacher_parent` · `annuler` · `arbitrer` · `activer` | relier / denouer : lien question → thématique (apres / avant = code) ; ranger : changement de thématique de rangement (avant → apres) ; creer_thematique ; renommer (avant → apres = noms) ; changer_type (avant → apres = types) ; fusionner (apres = thématique qui absorbe) ; supprimer ; creer_parent (apres = variantes, séparées par \|) ; rattacher_parent / detacher_parent (apres / avant = question parent) ; annuler (objet_id = id annulé) ; arbitrer (décision du développeur sur une décision en conflit : apres = confirmee \| annulee). |
| `avant` |  | texte libre | Valeur avant la décision (code, nom, type, question parent selon l'action). |
| `apres` |  | texte libre | Valeur après la décision. |
| `par` | ✔ | `utilisateur` · `regroupement` · `reviseur` · `agent` · `developpeur` | Qui a décidé : utilisateur (carte), agent (panel de trois agents, scripts/panel_agents.py), regroupement (ancienne méthode par mots-clés, abandonnée le 17/12), reviseur (réservé), developpeur (arbitrage). |
| `vote` |  | texte libre | Bulletins du panel : choix de chaque agent, ex. « A:HEMO-VASO B:HEMO-VASO C:statu_quo » (Rassembleur, Délimiteur, Décomposeur) ; la modification de l'utilisateur comptera pour la moitié des voix (R6). |
| `conflit` |  | texte libre | Vide si accord. Sinon : vote_echoue (pas de majorité : choix du Délimiteur appliqué quand même, R5), et/ou id de la décision de l'utilisateur que celle-ci défait (plusieurs valeurs séparées par \|). Une décision en conflit figure dans la liste « à arbitrer » tant qu'aucune décision arbitrer ne la vise. |
| `statut` | ✔ | `appliquee` · `annulee` | annulee : défaite par une décision annuler ou arbitrer (la ligne reste, pour l'historique). |
| `source` |  | texte libre | Script et règle, fichier d'export, ou nom de l'agent. |
| `commentaire` |  | texte libre |  |

## `liens_candidats.csv`

Pistes de rattachement, séparées des liens scientifiques acceptés. Refus mémorisés.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | pub_id existant | Publication candidate. |
| `question_id` | ✔ | question_id existant | Question visée. |
| `etat` | ✔ | `propose` · `accepte` · `rejete` · `a_reexaminer` · `en_conflit` | Un changement de source ne supprime pas un refus ; il déclenche un réexamen. |
| `score` | ✔ | texte libre | Score de classement, jamais un niveau de preuve. |
| `empreinte` | ✔ | texte libre | Version du moteur et contenu PICO/source à l’origine du jugement. |
| `justification` | ✔ | texte libre | Motifs de rapprochement et limites. |
| `evaluation_pico` | ✔ | texte libre | JSON : confirmé, compatible, différent ou non documenté, par axe. |
| `preuves` | ✔ | texte libre | JSON : passages exacts et localisation dans le cache ou les sous-tables. |
| `decision_motif` |  | texte libre | Justification conservée d’une acceptation ou d’un refus. |
| `date_decision` |  | texte libre | Date de décision. |
| `date_proposition` | ✔ | texte libre | Premier repérage de cette piste. |

## `enonces.csv`

Énoncés distincts d’un document ; plusieurs énoncés peuvent concerner une même question.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `enonce_id` | ✔ | texte libre | Clé immuable de l’énoncé. |
| `pub_id` | ✔ | pub_id existant | Document d’origine. |
| `localisation` | ✔ | texte libre | Numéro d’énoncé ou emplacement source. |
| `texte` | ✔ | texte libre | Texte conservé ; ne pas assimiler une reformulation locale à une citation littérale du document. |
| `force` |  | `forte` · `faible` · `avis_experts` · `pas_de_reco` | Force publiée si renseignée. |
| `certitude_grade` |  | `elevee` · `moderee` · `faible` · `tres_faible` | Certitude publiée si renseignée. |
| `provenance` | ✔ | texte libre | Champ source exact, y compris pour les données historiques. |

## `question_sources.csv`

Provenance des formulations : une question peut être issue de plusieurs documents/énoncés.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `source_id` | ✔ | texte libre | Clé de cette provenance. |
| `question_id` | ✔ | question_id existant | Question clinique indépendante de la source. |
| `pub_id` | ✔ | pub_id existant | Publication d’origine. |
| `enonce_id` |  | enonce_id existant | Énoncé précis quand son texte est disponible. |
| `localisation` | ✔ | texte libre | Référence donnée dans les données sources. |
| `provenance` | ✔ | texte libre | Champ ou fichier d’origine. |

## `bibliographie_question.csv`

Publications citées dans l’argumentaire d’une question. Relation documentaire conservée indépendamment du jugement clinique.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `question_id` | ✔ | question_id existant | Question concernée. |
| `pub_id` | ✔ | pub_id existant | Publication citée. |
| `source_pub_id` | ✔ | pub_id existant | Document qui cite cette publication pour la question. |
| `preuves` | ✔ | texte libre | JSON : liste des citations localisées, avec passage, section, référence et empreinte du texte source. |
| `ajoute_le` | ✔ | texte libre | AAAA-MM-JJ du premier import de cette relation documentaire. |
