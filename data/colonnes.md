# Base ICU Atlas : description des colonnes

> Généré par `scripts/schema_base.py` : **ne pas éditer à la main** (modifier `SCHEMA` puis relancer).

- Fichiers CSV UTF-8, séparateur `;`, une ligne d'en-tête. Valeurs multiples dans une cellule : séparées par `|`.
- Dates `AAAA-MM-JJ` ; nombres avec point décimal.
- Domaines et thématiques : codes de `config/taxonomie.yaml` (seule source ; jamais recopiés dans les CSV).
- Contrôle : `/usr/bin/python3 scripts/schema_base.py --check`.

```
publications ─┬─ physio | observationnel | essais | revues | recos   (selon type, même pub_id)
              ├─ bibliometrie                                       (automatique)
              └─ publication_question ── questions ── config/taxonomie.yaml
```

## `publications.csv`

1 ligne = 1 publication ou 1 essai en cours. Table d'entrée : tout ce qui arrive (veille, Zotero, ajout manuel) y est déposé, même avant tri.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | texte libre | Identifiant lisible et immuable : ACRONYME-ANNEE ou AUTEUR-ANNEE (ex. ARMA-2000). Clé de toutes les autres tables. |
| `type` | ✔ | `physio` · `obs` · `essai` · `essai_en_cours` · `revue` · `reco` | Détermine la sous-table qui décrit la publication. Un essai en cours garde son pub_id : à sa publication, type passe à essai et on ajoute DOI/PMID. |
| `doi` |  | texte libre | DOI sans préfixe https://doi.org/. Obligatoire s'il existe ; unique. |
| `pmid` |  | texte libre | PMID PubMed. |
| `nct` |  | texte libre | Numéro de registre (NCT, ISRCTN, ACTRN…). Obligatoire pour essai_en_cours. |
| `acronyme` |  | texte libre | Acronyme de l'étude (ARMA, ROSE…). |
| `premier_auteur` |  | texte libre | Nom du premier auteur, ou groupe (ARDSNet). |
| `annee` | ✔ | texte libre | Année de publication (ou de début pour un essai en cours). |
| `revue` |  | texte libre | Abréviation PubMed de la revue (N Engl J Med). |
| `titre` | ✔ | texte libre | Titre original. |
| `statut_tri` | ✔ | `a_trier` · `retenu` · `exclu` | a_trier : pas encore examinée ; retenu : décrite dans sa sous-table ; exclu : hors sujet (motif obligatoire). |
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
| `statut_registre` |  | `pas_commence` · `recrutement` · `actif` · `termine` · `arrete` | Essai en cours : statut dans le registre. |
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
| `date_maj` | ✔ | texte libre | AAAA-MM-JJ de l'interrogation. |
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
| `retracte` |  | `oui` · `non` | Rétraction ou expression of concern (OpenAlex, Crossref). |

## `questions.csv`

1 ligne = 1 question clinique (une décision, format PICO). Domaine et thématique sont des CODES de config/taxonomie.yaml (non recopiés ici). Les thématiques sans question (trous) sont calculées, pas saisies.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `question_id` | ✔ | texte libre | DOMAINE-THEMATIQUE-NN (ex. VENT-SDRA-01). Immuable. |
| `question` | ✔ | texte libre | La décision, formulée comme une question (« SDRA P/F < 150 : curarisation 48 h ou sédation légère ? »). |
| `domaine` | ✔ | code de domaine (taxonomie.yaml) | Code du domaine principal (config/taxonomie.yaml). |
| `thematique` | ✔ | code de thématique (taxonomie.yaml) | Code de la thématique (config/taxonomie.yaml), qui doit appartenir au domaine. |
| `domaines_secondaires` |  | texte libre | Codes de domaine, séparés par \|. |
| `thematiques_liees` |  | codes de thématiques (taxonomie.yaml), séparés par \| | Autres thématiques (tout type) que la question concerne, séparées par \| (HEMO-CHOC\|VENT-SDRA). Crée les liens de la carte : la question apparaît aussi quand on ouvre ces thématiques. |
| `population` | ✔ | texte libre | PICO. |
| `intervention` | ✔ | texte libre | PICO. |
| `comparateur` | ✔ | texte libre | PICO. |
| `critere_principal` | ✔ | texte libre | PICO. |
| `origine_question` |  | `reco` · `research_agenda` · `james_lind` · `cochrane` · `essai_en_cours` · `orpheline` · `autre` | D'où vient la question (méthode § 5). |
| `type_intervention` |  | `pharmacologique` · `ventilatoire` · `liquide_transfusion` · `strategie_protocole` · `monitorage` · `diagnostic_biomarqueur` · `organisation` · `procedure_dispositif` | Facette ; plusieurs valeurs séparées par \|. |
| `phase` |  | `prevention` · `diagnostic` · `reanimation_initiale` · `optimisation_stabilisation` · `desescalade_sevrage` · `apres_reanimation` | Facette ; plusieurs valeurs séparées par \|. |
| `hors_reanimation` |  | `oui` · `non` | oui = question gardée mais hors du champ strict de la réanimation (préhospitalier, programme hospitalier, suivi en ville) ; marquée « hors réa » sur la carte (D3). |
| `contexte` |  | `medecine` · `chirurgie_postop` · `cardio` · `traumatologie` · `immunodeprime` · `tout_patient` | Facette ; plusieurs valeurs séparées par \|. |
| `themes` |  | texte libre | Étiquettes transversales libres (sepsis\|corticoides). |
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
| `pubmed_requete` |  | texte libre | Requête PubMed reproductible. |
| `date_recherche` |  | texte libre | AAAA-MM-JJ de la dernière exécution. |
| `rappel` |  | texte libre | Rappel sur les études clés (x/y) ; doit être 100 %. |
| `ma_reference` |  | texte libre | pub_id de la méta-analyse de référence contrôlée (exhaustivité). |
| `derniere_revue` |  | texte libre | AAAA-MM-JJ. |
| `prochaine_revue` |  | texte libre | AAAA-MM-JJ (≤ 12 mois). |

## `publication_question.csv`

1 ligne = 1 publication placée sur 1 question. Porte le JUGEMENT propre à ce couple ; les faits restent dans les tables publications.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `pub_id` | ✔ | pub_id existant | Clé (publications). |
| `question_id` | ✔ | question_id existant | Clé (questions). |
| `sens` | ✔ | `pour` · `contre` · `neutre` | Vis-à-vis de l'intervention de la question. |
| `role` | ✔ | `fondateur` · `pivot` · `confirmatoire` · `renversant` · `signal` · `consensus` · `contexte` | Place dans l'histoire de la question. |
| `pertinence` | ✔ | `directe` · `indirecte` | directe : le PICO de la publication correspond à celui de la question. |
| `poids` |  | `0` · `1` · `2` · `3` | Calculé (type, qualité, bibliométrie, pertinence) ; ne pas saisir. |
| `enonce` |  | texte libre | Reco : texte court de l'énoncé visant cette question. |
| `force` |  | `forte` · `faible` · `avis_experts` · `pas_de_reco` | Reco : force de l'énoncé. |
| `certitude_grade` |  | `elevee` · `moderee` · `faible` · `tres_faible` | Reco : certitude publiée (hors calcul du statut). |
| `date_lien` | ✔ | texte libre | AAAA-MM-JJ. |
| `par` |  | `papers` · `cartographe` · `guidelines` · `arbitre` · `humain` | Qui a créé le lien. |
| `commentaire` |  | texte libre |  |

## `liens_decisions.csv`

1 ligne = 1 décision sur le rangement ou les liens d'une question (modification faite dans la carte, regroupement automatique). Mémoire et garde-fou : un traitement automatique ne défait jamais une décision de l'utilisateur (la dernière décision sur un couple question × thématique fait foi). Écrite par appliquer_modifications.py et regrouper_questions.py, jamais à la main.

| Colonne | Oblig. | Valeurs autorisées | Description |
|---|---|---|---|
| `date` | ✔ | texte libre | AAAA-MM-JJ. |
| `question_id` |  | texte libre | Question (questions.csv ou propositions) ; vide pour creer_thematique. |
| `action` | ✔ | `relier` · `denouer` · `ranger` · `creer_thematique` · `renommer_thematique` | relier / denouer : lien vers une autre thématique ; ranger : nouvelle thématique de rangement ; creer_thematique : ajout à taxonomie.yaml ; renommer_thematique : nom raccourci parce qu'un sujet a désormais sa propre thématique (commentaire = ancien → nouveau). |
| `thematique` | ✔ | code de thématique (taxonomie.yaml), domaine quelconque | Thématique concernée. |
| `ancienne_thematique` |  | code de thématique (taxonomie.yaml), domaine quelconque | ranger : rangement précédent (qui devient une thématique liée). |
| `par` | ✔ | `utilisateur` · `automatique` | utilisateur = décision verrouillée pour les traitements automatiques. |
| `source` |  | texte libre | Fichier d'export, ou script et règle de regroupement. |
| `commentaire` |  | texte libre |  |
