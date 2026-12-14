---
type: methode
projet: ICU-APP
version: 1.0
date: 2026-12-15
statut: en vigueur
remplace: "01_Methode_taxonomie · 01_Squelettes_existants · 01_Taxonomie_v0.3"
liens: "[[02_Grille_maturite]] · [[03_Exhaustivite]] · [[05_Bibliométrie - caractériser une étude sans la lire]] · [[11_Journal_decisions]]"
---

# Architecture de la carte : où se range chaque publication

> [!summary] En bref
> Toute publication de réanimation se range dans un **arbre à 3 niveaux**, puis s'accroche à une ou plusieurs **questions** :
> ```
> DOMAINE           13   organe ou défaillance               « Respiration »
>  └─ THÉMATIQUE    87   situation ou traitement             « SDRA »
>      └─ QUESTION   …   une décision au lit, format PICO    « Curariser 48 h un SDRA P/F < 150 ? »
>          └─ PUBLICATIONS  physiologie · observationnel · essais · méta-analyses · recommandations
> ```
> - **Règle n° 1 : lisibilité.** Un réanimateur qui arrive sur le site doit comprendre la carte en quelques secondes.
> - **Domaines et thématiques** sont fixés à l'avance, à partir des référentiels de la spécialité (ABIM, EDIC/CoBaTrICE, CeMIR) et des recommandations, puis complétés par ce qui fait débat dans la recherche.
> - **Les questions** naissent des recommandations, des essais en cours et des publications qui ne trouvent pas leur place.
> - **Les publications ne sont jamais classées directement dans une thématique** : elles sont reliées à des questions. Une publication peut servir plusieurs questions.

---

## 1. Les quatre étages

| Étage | Ce que c'est | Combien | Exemple | Où c'est défini |
|---|---|---|---|---|
| **Domaine** | Un organe ou une défaillance, en 1 à 3 mots du lit du malade | 13 (fixe) | Respiration | `config/taxonomie.yaml` → `domaines` |
| **Thématique** | Une **situation** (ce que le patient a) ou un **traitement** (ce que l'on fait, y compris surveillance et organisation) | 87 (≈ 4 à 12 par domaine) | SDRA *(situation)* ; Sevrage *(traitement)* | `config/taxonomie.yaml` → `problematiques` (clé technique) |
| **Question** | Une décision à laquelle on répond par faire, ne pas faire, ou « laquelle » ; format PICO court ; c'est elle qui porte le **statut de maturité** | ouvert | « SDRA P/F < 150 dans les 48 premières heures : curarisation continue 48 h ou sédation légère ? » | `questions.csv` |
| **Publication** | Un article ou un essai en cours, avec ses identifiants vérifiés (PMID, DOI, NCT) | ouvert | ACURASYS 2010, ROSE 2019 | `publications.csv` + tables par type |

Le lien publication ↔ question est une table à part (`publication_question.csv`) qui porte le **jugement** : rôle de la publication, sens du résultat, pertinence. Les **faits** (ce que dit l'étude) restent dans le bloc publications : revoir un statut ne modifie jamais une étude.

---

## 2. Règle n° 1 : lisibilité pour l'utilisateur du site

Toute décision sur la carte est jugée d'abord sur cette question : **un réanimateur qui arrive sur le site la comprend-il en quelques secondes ?** La couverture vient ensuite.

- **Domaine** : un organe ou une défaillance (« Respiration », « Circulation & choc »). Trois libellés : `nom` (affiché), `court` (mot de secours quand la place manque), `description` (infobulle). Les codes (HEMO, NUTRI…) ne s'affichent jamais.
- **Thématique** : le nom d'une situation que le clinicien reconnaît (titre de recommandation ou de chapitre de référentiel). `court` sur la carte, `nom` complet en infobulle.
- **Deux groupes dans chaque domaine** : d'abord les **situations**, puis les **traitements et surveillance** (champ `type`). Sur la carte : bandeau extérieur plein / clair, pointillé de séparation en zoom, sous-titres dans les listes. Celui qui pense « mon patient a un SDRA » et celui qui pense « je dois remplir » trouvent chacun leur entrée. C'est aussi la distinction de l'examen européen (maladies 50 %, suppléances d'organe 30 %).
- **Peu de thématiques par domaine** (cible ≈ 6, tolérance jusqu'à 12) : regrouper plutôt qu'empiler.
- **Deux niveaux de lecture sur la carte** : la vue d'ensemble n'affiche que les 13 domaines ; les thématiques apparaissent quand on clique un domaine. *Raison : avec 87 thématiques, les afficher toutes rendait la vue d'ensemble illisible.*
- L'interface dit « **thématique** » ; « problématique » ne reste que dans les clés techniques.

---

## 3. Niveau 1 : les 13 domaines

| Code | Domaine (affiché) | Contenu | ABIM | EDIC | CeMIR (chap.) |
|---|---|---|---|---|---|
| HEMO | **Circulation & choc** | Hémodynamique, chocs, cardiologie de réa | 1 Choc (15 %), 3 Cardio (13 %) | Cardiovasculaire 20 % | 6, 8, 10-19 |
| VENT | **Respiration** | Ventilation, oxygénation, voies aériennes, plèvre | 4 Pulmonaire (17 %) | Respiratoire 15 % | 4, 20-26 |
| INFECTIO | **Infections** | Infectiologie, antibiothérapie | 5 Infectieux (10 %) | Infections 20 % | 42-50 |
| REIN | **Rein & électrolytes** | IRA, EER, hydro-électrolytique, acide-base | 2 (13 %) | Rein 10 % | 34-39 |
| NEURO | **Neurologie** | Neuroréanimation | 7 Neuro (9 %) | Neuro 15 % | 27-33 |
| ACR | **Arrêt cardiaque** | RCP, soins post-arrêt | dispersé | Réanimation initiale | 13 |
| SEDA | **Sédation & délirium** | Sédation, analgésie, délirium, sommeil | 7.8-7.9 | Confort et récupération | 7 |
| NUTRI | **Métabolisme, nutrition, endocrino** | Nutrition, glycémie, urgences endocriniennes | 2.8-2.12 | Métabolique, endocrinien | 40-41 |
| DIG | **Digestif & foie** | Digestif, hépatologie | 6 (5 %) | Gastro-intestinal 10 % | 51-54 |
| HEMATO | **Sang & coagulation** | Hématologie, hémostase, immunodéprimé | 8 (5 %) | Hémato-onco | 8, 44, 62-63 |
| TRAUMA | **Trauma & chirurgie** | Traumatologie, brûlés, postopératoire, grossesse | 9 Chirurgie (5 %) | Péri-opératoire | 18, 57-58, 61 |
| TOX | **Toxicologie & environnement** | Intoxications, sevrages, hypo/hyperthermie, noyade | 10 (5 %), 9.4 | Métabolique-toxique | 56, 59-60 |
| ORGA | **Organisation & éthique** | Organisation, éthique, familles, don d'organes, après-réa | 11 (1 %) | Fin de vie, sécurité, récupération | 2, 3, 9, 55 |

**Choix assumés**
- **Sepsis** : pas de domaine propre. Choc septique dans Circulation & choc, anti-infectieux dans Infections, immunomodulation dans INF-IMMUNO ; l'étiquette transversale `sepsis` reconstitue la vue complète. *Raison : un domaine sepsis dupliquerait la moitié de la carte.*
- **Arrêt cardiaque** : domaine propre, alors qu'aucun référentiel n'en fait un. *Raison : entité immédiatement reconnue, recommandations propres (ERC).*
- **Hors périmètre** : pédiatrie, transport (réa adulte uniquement). L'**échographie** n'est pas un domaine : c'est une facette (`type_intervention = monitorage`).

---

## 4. Niveau 2 : les 87 thématiques

Liste générée depuis `config/taxonomie.yaml` (v0.5, 15/12/2026) : 46 situations, 41 traitements. Libellé affiché, puis code entre parenthèses.

### Circulation & choc (`HEMO`, 10)
- **Situations** : Choc septique (`HEMO-CHOC`) · Défaillance cardiaque (`HEMO-CARDIO` : choc cardiogénique, insuffisance cardiaque aiguë, OAP, SCA compliqué) · Troubles du rythme (`HEMO-RYTHME`) · EP grave (`HEMO-EP`) · Anaphylaxie (`HEMO-ANAPH`)
- **Traitements et surveillance** : Remplissage (`HEMO-REMP`) · Déplétion (`HEMO-DEPL`) · Cibles de PAM (`HEMO-PERF`) · Monitorage (`HEMO-PREC`) · Transfusion (`HEMO-TRANSF`)

### Respiration (`VENT`, 9)
- **Situations** : SDRA (`VENT-SDRA`) · IRA hypoxémique (`VENT-IRA`) · BPCO / asthme (`VENT-BPCO`) · Plèvre / hémoptysie (`VENT-PLEV`)
- **Traitements et surveillance** : Intubation (`VENT-INTUB`) · Cibles d'O₂ (`VENT-O2`) · ECMO (`VENT-ECMO`) · Sevrage (`VENT-SEVR`) · Trachéotomie (`VENT-TRACH`)

### Infections (`INFECTIO`, 12)
- **Situations** : PAC grave (`INF-PAC`) · PAVM (`INF-PAVM`) · Autres infections graves (`INF-GRAV` : endocardite, dermohypodermite nécrosante, purpura fulminans, paludisme grave) · Infections urinaires (`INF-URO`) · BMR (`INF-BMR`) · Infections fongiques (`INF-FONG`)
- **Traitements et surveillance** : Antibiothérapie initiale (`INF-ABX`) · Doses (PK/PD) (`INF-PKPD`) · Durée (`INF-DUREE`) · Diagnostic rapide (`INF-DIAG`) · Prévention (`INF-PREV`) · Immunomodulation (`INF-IMMUNO`)

### Rein & électrolytes (`REIN`, 6)
- **Situations** : Insuffisance rénale (`REIN-IRA`) · Acidose (`REIN-ACID`) · Sodium / potassium (`REIN-ELEC`) · Rhabdomyolyse (`REIN-RHAB`)
- **Traitements et surveillance** : EER : quand ? (`REIN-EERT`) · EER : comment ? (`REIN-EERM`)

### Neurologie (`NEURO`, 9)
- **Situations** : TC grave (`NEURO-TC`) · HSA (`NEURO-HSA`) · AVC / HIC (`NEURO-AVC`) · État de mal (`NEURO-EME`) · Méningo-encéphalite (`NEURO-INF`) · Neuromusculaire (`NEURO-NM`) · Coma (`NEURO-COMA` : coma et encéphalopathies non traumatiques)
- **Traitements et surveillance** : Cibles neuro (`NEURO-CIBLE`) · Neuropronostic (`NEURO-PRONO`)

### Arrêt cardiaque (`ACR`, 5)
- **Traitements et surveillance** : RCP (`ACR-RCP`) · ECPR (`ACR-ECPR`) · Coronarographie (`ACR-CORO`) · Température (`ACR-TEMP`) · Cibles post-ACR (`ACR-CIBLE`)

### Sédation & délirium (`SEDA`, 5)
- **Situations** : Délirium (`SEDA-DELIR`)
- **Traitements et surveillance** : Niveau de sédation (`SEDA-NIV`) · Molécules (`SEDA-MOL`) · Analgésie (`SEDA-ANALG`) · Sommeil (`SEDA-SOMM`)

### Métabolisme, nutrition, endocrino (`NUTRI`, 5)
- **Situations** : Urgences endocriniennes (`NUTRI-ENDO` : acidocétose, insuffisance surrénale, thyroïde)
- **Traitements et surveillance** : Voie et moment (`NUTRI-VOIE`) · Calories / protéines (`NUTRI-DOSE`) · Glycémie (`NUTRI-GLY`) · Micronutriments (`NUTRI-MICRO`)

### Digestif & foie (`DIG`, 5)
- **Situations** : Hémorragie digestive (`DIG-HD`) · Pancréatite (`DIG-PANC`) · Foie (`DIG-FOIE`) · Abdomen aigu (`DIG-ABDO` : péritonites et infections intra-abdominales, ischémie mésentérique, hypertension intra-abdominale)
- **Traitements et surveillance** : Ulcère de stress (`DIG-SUP`)

### Sang & coagulation (`HEMATO`, 4)
- **Situations** : CIVD / thrombopénie (`HEMATO-CIVD`) · Immunodéprimé (`HEMATO-IMMUNO`)
- **Traitements et surveillance** : Plaquettes / plasma (`HEMATO-PROD`) · Anticoagulation (`HEMATO-THROMB`, y compris accidents des anticoagulants)

### Trauma & chirurgie (`TRAUMA`, 6)
- **Situations** : Choc hémorragique (`TRAUMA-HEMO`) · Coagulopathie (`TRAUMA-COAG`) · Thorax (`TRAUMA-THOR`) · Brûlés (`TRAUMA-BRUL`) · Postopératoire (`TRAUMA-POSTOP`, dont chirurgie cardiaque) · Grossesse (`TRAUMA-OBST` : pré-éclampsie, HELLP, hémorragie du post-partum)

### Toxicologie & environnement (`TOX`, 4)
- **Situations** : Intoxications (`TOX-MED`) · Cardiotropes (`TOX-CARDIO`) · Sevrage alcoolique (`TOX-ALCO`) · Hypo/hyperthermie (`TOX-ENV` : hypothermie, coup de chaleur, noyade)

### Organisation & éthique (`ORGA`, 7)
- **Situations** : Don d'organes (`ORGA-DON` : mort encéphalique, réanimation du donneur) · Après la réa (`ORGA-PICS`)
- **Traitements et surveillance** : Admission (`ORGA-ADM`) · Fin de vie (`ORGA-FDV`) · Familles (`ORGA-FAM`) · Mobilisation (`ORGA-MOB`) · Organisation (`ORGA-SYST`)

> [!warning] Domaines chargés
> **Infections (12)** et **Circulation & choc (10)** dépassent la cible d'environ 6. La carte reste lisible en zoom ; si ces domaines grossissent encore, regrouper (par exemple Remplissage + Déplétion, ou Diagnostic rapide + Durée).

**Où ranger une thématique qui touche deux domaines ?** Là où le clinicien la cherchera en premier. Exemples : péritonite → Digestif (Abdomen aigu), même si l'antibiothérapie en est le cœur ; curares du SDRA → Respiration (SDRA), pas Sédation.

---

## 5. Niveau 3 : les questions

### D'où elles viennent (du plus au moins rentable)
1. **Questions PICO des recommandations GRADE** (SSC, ESICM, RFE SRLF/SFAR…) : chaque recommandation est déjà une question formulée, avec sa force.
2. Zones d'incertitude des *research agendas* (*Intensive Care Med* 2017) et sections « future research » des recommandations.
3. Priorités **James Lind Alliance** (patients, familles et soignants ; critères centrés sur le patient).
4. « Implications for research » des revues Cochrane.
5. **Essais en cours** (ClinicalTrials.gov, ISRCTN, ANZCTR, via l'ICTRP de l'OMS) : un essai en cours = une question ouverte.
6. **Publications orphelines** de la veille (§ 6).

### Comment les écrire
1. **Une question = une décision.** ✅ « Faut-il associer l'hydrocortisone dans le choc septique sous vasopresseurs ? » ❌ « Les corticoïdes en réanimation » (c'est un thème).
2. **PICO court** : population, intervention, comparateur, critère principal.
3. **Granularité des essais** : si des essais répondent à des variantes, on fait des questions distinctes. « Curarisation dans le SDRA » est trop large ; la version avec P/F < 150, 48 premières heures et comparateur sédation légère explique pourquoi ACURASYS et ROSE divergent.
4. **Une seule thématique**, donc un seul domaine principal ; `domaines_secondaires` si besoin (ex. corticoïdes dans la PAC grave : Infections, secondaire Respiration).
5. **Identifiant immuable** `DOMAINE-PB-NN` (ex. `HEMO-CHOC-03`), même si le titre change.
6. Une **requête PubMed** dont le rappel est de 100 % sur les études clés ([[03_Exhaustivite]]) ; statut de maturité selon [[02_Grille_maturite]].

---

## 6. Ranger une publication : la procédure

```
Nouvelle publication (veille, recherche, import)
   │  identifiants vérifiés : PMID / DOI / NCT          → publications.csv (+ table de son type)
   ▼
1. De quelle(s) DÉCISION(S) parle-t-elle ?
   ├─ une question existe      → lien publication ↔ question (rôle, sens, pertinence)
   ├─ plusieurs questions       → un lien par question (méta-analyse, recommandation, essai factoriel)
   └─ aucune question           → ORPHELINE
            ▼
2. Orpheline : la thématique existe-t-elle ?
   ├─ oui  → le cartographe crée la question (PICO) dans cette thématique, puis le lien
   └─ non  → proposition de nouvelle thématique (règle des 2 sources, § 8), consignée au journal
```

**Règles de rangement**
| Cas | Où va la publication |
|---|---|
| Essai randomisé sur une décision | Lien vers **la** question correspondante ; rôle selon le type (RCT, RCT pilote) |
| Méta-analyse ou revue couvrant plusieurs comparaisons | **Un lien par question** traitée |
| Recommandation | **Un lien par recommandation** (chaque énoncé et sa force vont sur la question visée) |
| Étude physiologique ou observationnelle | Lien vers la question qu'elle éclaire, rôle « physiologie » ou « observationnel » : elle forme le début de l'histoire de la question |
| Une même intervention dans plusieurs situations (corticoïdes : choc septique, PAC, SDRA) | Les questions sont distinctes, chacune dans sa thématique ; l'étiquette transversale (`corticoides`) les relie |
| Étude générale sans décision (épidémiologie, scores, organisation) | Question de type pronostic ou organisation dans la thématique concernée ; sinon orpheline à trier |
| Essai en cours | Même règle ; il signale une question **ouverte** |

Le **poids** d'une publication (citations normalisées, confirmation ou contradiction, rupture) se mesure sans la lire : voir [[05_Bibliométrie - caractériser une étude sans la lire]].

**Indicateur de bonne santé de la carte** : la part de publications orphelines chaque semaine. Une thématique qui reçoit beaucoup d'orphelines manque de questions ; des orphelines hors de toute thématique signalent un trou dans l'arbre.

---

## 7. Étiquettes transversales (facettes)

Elles permettent des vues qui traversent l'arbre (« tout le sevrage », « tout le monitorage ») sans dupliquer les questions.

| Facette | Valeurs | Statut |
|---|---|---|
| `type_intervention` | pharmacologique · ventilatoire · liquide/transfusion · stratégie/protocole · monitorage (dont échographie) · diagnostic/biomarqueur · organisation · procédure/dispositif | en vigueur |
| `phase` | prévention · diagnostic · réanimation initiale · optimisation/stabilisation · désescalade/sevrage · après la réanimation | en vigueur |
| `contexte` | médecine · chirurgie/post-op · cardio · traumatologie · immunodéprimé · tout patient | en vigueur |
| `themes` | étiquettes libres (`sepsis`, `corticoides`, `oxygene`, `curares`…) | en vigueur |
| `type_question` | traitement · diagnostic · pronostic · monitorage · organisation | proposition |
| `phenotype` | P/F, hyper/hypo-inflammatoire, immunodéprimé… | proposition |
| `critere` | mortalité · défaillance d'organe · centré patient (fonction, qualité de vie) | proposition |

---

## 8. Comment l'arbre a été construit et comment il évolue

### Sources des niveaux 1 et 2
Règle : un élément est retenu s'il apparaît dans **au moins 2 sources** de familles différentes, ou si le cartographe le justifie au journal.

| Source | Apport |
|---|---|
| **ABIM Critical Care Medicine**, blueprint détaillé 2026 ([PDF](https://www.abim.org/media/xjac1aqe/critical-care-medicine-cert-expanded.pdf)) | 12 catégories, 96 sujets pondérés : le squelette le plus détaillé |
| **EDIC** (ESICM), grille 2026 ([EDIC Guidelines, table 1](https://www.esicm.org/wp-content/uploads/2026/04/EDIC-Guidelines.pdf)), dérivée de **CoBaTrICE** ([syllabus](https://cobatrice.esicm.org/wp-content/uploads/2025/10/COBATRICE_SYLLABUS_2006_with_2021_updates.pdf)) | Référence européenne ; distinction maladies / suppléances d'organe |
| **CeMIR**, référentiel 8e édition ([63 chapitres](https://www.ce-mir.fr/enseignements/dfasm-edn/livre-referentiel-deuxieme-cycle-r2c-8eme-edition)) | Version française, découpée par défaillance |
| Plans des recommandations (SSC, ESICM, RFE SRLF/SFAR, IDSA/ESCMID/SPILF, ERC, KDIGO, ESPEN) | Une thématique par chapitre |
| Congrès (LIVES, Réanimation SRLF, SFAR, ISICEM, ATS) ; ClinicalTrials.gov par *condition* | Ce qui fait débat ; une thématique très active absente de l'arbre = un trou |
| *Research agendas* ESICM (*Intensive Care Med* 2017, ex. PMID 28785882) ; **James Lind Alliance** (Reay, J Intensive Care Soc 2014 ; [ICS 2026](https://ics.ac.uk/resource/the-intensive-care-society-publishes-the-top-10-research-priorities-for-intensive-care-in-partnership-with-the-james-lind-alliance-jla-priority-setting-partnership.html)) | Domaines non organiques et priorités des patients |

**Ce que la carte apporte en plus des référentiels d'enseignement** : nutrition, mobilisation, sommeil, après-réa, familles, cibles physiologiques, PK/PD, ECMO. Ces thèmes sont peu présents dans les programmes d'examen, mais ce sont là que portent les décisions débattues et les priorités des patients (James Lind Alliance 2026 : délirium, séquelles psychologiques, PICS, familles, environnement).

### Historique
| Version | Date | Changement |
|---|---|---|
| 0.2 | 14/12/2026 | 13 domaines, 76 thématiques |
| 0.3 | 14/12/2026 | Comparaison ABIM / EDIC / CeMIR. Domaines renommés pour la lisibilité ; +6 thématiques (Troubles du rythme, Don d'organes, Neuromusculaire, Autres infections graves, Postopératoire, Hypo/hyperthermie) ; 4 élargies (Défaillance cardiaque, Urgences endocriniennes, CIVD / thrombopénie, Anticoagulation) ; champ `type` situation / traitement ; « thématique » dans l'interface |
| 0.4 | 14/12/2026 | +3 : Anaphylaxie, Plèvre / hémoptysie, Grossesse |
| 0.5 | 15/12/2026 | +2 : Coma (non traumatique), Infections urinaires ; Abdomen aigu élargi aux infections intra-abdominales. **Toutes les thématiques manquantes repérées dans les référentiels sont maintenant présentes** |

### Règles de modification
1. **Les codes ne changent jamais** une fois publiés ; on peut changer les libellés.
2. Tout ajout, fusion ou suppression de domaine ou de thématique se fait dans `config/taxonomie.yaml` et se consigne dans [[11_Journal_decisions]] (date, changement, raison).
3. Chaque ajout est rejugé par la règle n° 1 (lisibilité) avant la règle des 2 sources.
4. Après modification : reconstruire le site (`scripts/build.py`) et vérifier la carte en vue d'ensemble et en zoom.

---

## 9. Prochaines étapes (une par une, avec validation)
1. Créer `questions.csv` et y importer les questions PICO des recommandations SSC et ESICM SDRA (premier remplissage du niveau 3).
2. Décider des facettes proposées (`type_question`, `phenotype`, `critere`).
3. Brancher la veille sur la procédure de rangement (§ 6) et suivre la part d'orphelines.
