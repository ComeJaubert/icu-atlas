---
type: methode
projet: ICU-APP
version: 0.1
date: 2026-12-14
statut: proposition
liens: "[[00_Projet_et_structure]] · [[01_Methode_classement]] · [[03_Exhaustivite]]"
---

# Lister les 3 niveaux à partir de la littérature

> [!summary] En bref
> L'arbre **DOMAINE → THÉMATIQUE → QUESTION** (ex. VENT → SDRA → curarisation) ne doit pas venir de mémoire. Pour chaque niveau, on **croise des sources indépendantes** : un élément est retenu s'il apparaît dans **au moins 2 sources**. On arrête quand une nouvelle source n'apporte presque plus rien (**saturation**).
> Correspondance dans le dépôt : niveau 1 = `domaines`, niveau 2 = `problematiques` (`config/taxonomie.yaml`), niveau 3 = fiches `content/questions/<DOMAINE>/<ID>.md`.

## Règles communes aux 3 niveaux
1. **Triangulation** : au moins 2 sources de familles différentes (référentiel de formation, recommandations, congrès, registres d'essais, priorités des patients).
2. **Traçabilité** : chaque élément ajouté garde ses sources (référence, URL, DOI/PMID) dans le journal des décisions ([[11_Journal_decisions]]) ou dans la fiche.
3. **Saturation** : noter pour chaque source examinée le nombre d'éléments **nouveaux** qu'elle apporte. Quand 2 sources successives apportent moins de 5 % de nouveaux éléments, le niveau est considéré saturé.
4. **Pondération** : chaque élément reçoit une **fréquence clinique** (haute, moyenne ou basse) pour fixer l'ordre de remplissage.
5. Aucune donnée tapée de mémoire n'est publiée sans vérification (PMID, DOI ou NCT réels).

---

## Niveau 1 : DOMAINES (organes et systèmes)

**But** : une liste courte (≈ 10 à 15) et stable, qui couvre **toute** la réanimation adulte, y compris ce qui n'est pas un organe.

| Source | Ce qu'on en tire | Accès |
|---|---|---|
| **CoBaTrICE** (ESICM) : 12 domaines, 102 compétences ; le domaine 3 « Disease management » se décline par défaillance d'organe | Le squelette international de la spécialité | [Syllabus 2006 + mises à jour 2021](https://cobatrice.esicm.org/wp-content/uploads/2025/10/COBATRICE_SYLLABUS_2006_with_2021_updates.pdf) |
| **Série « The intensive care medicine research agenda… »** (*Intensive Care Med*, 2017) : un article par grand champ (ventilation, choc septique, BMR et antibiotiques, nutrition…) | Les champs que l'ESICM considère comme des domaines de recherche | ex. ventilation : PMID 28785882 ; choc septique : doi 10.1007/s00134-017-4821-1 ; BMR : doi 10.1007/s00134-017-4682-7 |
| **Sections de l'ESICM** et **commissions de la SRLF / SFAR** | Découpage des sociétés savantes | sites des sociétés |
| **Arborescence MeSH** (branche C : maladies ; E : techniques) | Vocabulaire contrôlé, utile pour les requêtes PubMed | [MeSH Browser](https://meshb.nlm.nih.gov/) |
| **Priorités des patients et des soignants** : James Lind Alliance (Royaume-Uni, 2014 et 2026) | Les domaines **non organiques** (délirium, après-réa, familles, environnement) | [ICS 2026](https://ics.ac.uk/resource/the-intensive-care-society-publishes-the-top-10-research-priorities-for-intensive-care-in-partnership-with-the-james-lind-alliance-jla-priority-setting-partnership.html) ; Reay *et al.*, J Intensive Care Soc 2014;15:288-96 |

**Procédure**
1. Lister les domaines de chaque source dans un tableau (une colonne par source).
2. Fusionner les synonymes (ex. « Respiratory failure » = « Ventilation & oxygénation »).
3. Retenir ceux présents dans au moins 2 sources.
4. **Contrôle obligatoire** : vérifier qu'il existe des domaines **transversaux** (infection et sepsis, sédation-confort-délirium, nutrition-métabolisme, pharmacologie, organisation-éthique-familles, après-réa). Dans le Top 10 JLA 2026, une seule priorité sur dix (l'infection) se rattache à un domaine d'organe : un arbre purement « organe » passerait à côté de ce que les patients jugent prioritaire.

**Résultat attendu** : `domaines` de `config/taxonomie.yaml` (actuellement 13).

---

## Niveau 2 : THÉMATIQUES (problématiques par domaine)

**But** : les syndromes, situations et grandes stratégies réellement débattus, environ 5 à 10 par domaine.

| Source | Ce qu'on en tire |
|---|---|
| **Plans des recommandations** : SSC (Surviving Sepsis Campaign), ESICM (SDRA, choc…), RFE SRLF et SFAR, ATS, ERC, KDIGO, ESPEN | Chaque chapitre est une thématique |
| **Programmes de congrès** : ESICM LIVES, Congrès Réanimation (SRLF), Congrès de la SFAR | Ce qui est discuté maintenant ; sessions « pro/con » = thématiques en débat |
| **ClinicalTrials.gov** : champ *conditions* des essais interventionnels adultes en réa, triés par nombre d'essais | Là où la recherche investit |
| **Groupe Cochrane Emergency & Critical Care** : titres des revues et protocoles | Thématiques déjà synthétisées |
| **Sommaires des traités de référence** et du référentiel des items de DES MIR | Exhaustivité « enseignement » |

**Procédure**
1. Pour chaque domaine, extraire les chapitres des 2 ou 3 recommandations majeures (une française, une internationale).
2. Compléter avec les sessions des 2 derniers congrès (LIVES + SRLF).
3. Croiser avec le nombre d'essais par *condition* sur ClinicalTrials.gov : une thématique très active sans entrée dans l'arbre est un **trou**.
4. Formuler chaque thématique comme une **situation clinique** (« SDRA : ventilation protectrice, PEP, DV, curares »), pas comme une molécule.
5. Lorsqu'une intervention concerne plusieurs thématiques (curares, corticoïdes), **ne pas la dupliquer** : elle relève d'un index transversal (voir plus bas).

**Résultat attendu** : `problematiques` de `config/taxonomie.yaml`, avec un code stable (`VENT-SDRA`).

---

## Niveau 3 : QUESTIONS (une décision au lit du malade)

**But** : des questions **PICO décisionnelles**, précises au point de pouvoir y répondre par « faire / ne pas faire / équivalent ».
Exemple insuffisant : « curarisation dans le SDRA ». Exemple correct : « SDRA avec P/F < 150 dans les 48 premières heures : curarisation continue 48 h **ou** sédation légère sans curare ? » (sinon ACURASYS et ROSE paraissent contradictoires).

Sources, de la plus rentable à la moins rentable :

| # | Source | Pourquoi |
|---|---|---|
| 1 | **Questions PICO des recommandations GRADE** (SSC, ESICM, RFE SRLF/SFAR) | Chaque recommandation **est** déjà une question formulée, avec sa force et son niveau de preuve |
| 2 | **Zones d'incertitude des research agendas** (*Intensive Care Med* 2017) et des sections « Future research » des recommandations | Questions ouvertes identifiées par les experts |
| 3 | **Priorités James Lind Alliance** (patients, familles et soignants) | Questions centrées sur le patient, souvent absentes des recommandations |
| 4 | **Conclusions des revues Cochrane** : « implications for research » | Questions où la preuve est insuffisante |
| 5 | **Essais en cours** (ClinicalTrials.gov, ISRCTN, ANZCTR, via le portail OMS ICTRP) | Un essai en cours = une question ouverte |
| 6 | **Veille hebdomadaire** : publications « orphelines » sans question correspondante (`veille_pubmed.py`) | Questions émergentes |

**Procédure**
1. Pour une thématique, extraire toutes les questions PICO des recommandations récentes (française + internationale).
2. Ajouter les questions ouvertes (sources 2 à 5).
3. Fusionner les doublons, puis découper les questions trop larges jusqu'à une décision unique (population, intervention, comparateur, critère).
4. Attribuer un `id` immuable `DOMAINE-PB-NN` et créer la fiche selon [[01_Methode_classement]].
5. Écrire la `pubmed.requete` et vérifier un **rappel de 100 %** sur les études clés ([[03_Exhaustivite]]).

---

## Facettes à poser sur chaque question (proposition, non appliquée)

L'arbre sert à naviguer ; les **facettes** évitent les doublons et permettent d'autres vues :

| Facette | Valeurs | Utilité |
|---|---|---|
| `domaines_secondaires` | autres domaines | Une question, plusieurs entrées |
| `type_question` | traitement · diagnostic · pronostic · monitorage · organisation | Ces types ne se jugent pas avec les mêmes preuves |
| `phase` | pré-réa · réanimation initiale · optimisation · stabilisation · désescalade/sevrage · après-réa | Entrée par moment de prise en charge |
| `intervention` | curares, corticoïdes, PEP, EER… | Index transversal (toutes les questions sur les curares) |
| `phenotype` | P/F, hyper/hypo-inflammatoire, immunodéprimé… | Hétérogénéité de l'effet du traitement |
| `critere` | mortalité · défaillance d'organe · critère centré patient (fonction, qualité de vie) | Intégrer les priorités JLA |

## Indicateurs de suivi
- Niveau 1 : nombre de sources croisées, domaines retenus et domaines rejetés (avec raison).
- Niveau 2 : thématiques par domaine ; thématiques « actives » sur ClinicalTrials.gov sans entrée dans l'arbre.
- Niveau 3 : % des questions PICO des recommandations majeures couvertes par une fiche ; nombre de questions orphelines par semaine.

## Prochaines étapes (à valider une par une)
1. **Inventaire en lecture seule** : extraire les questions PICO de la SSC et des recommandations SDRA de l'ESICM et les comparer aux fiches existantes (taux de couverture et liste des manques).
2. Décider des facettes à ajouter au schéma des fiches.
3. Étendre à un autre domaine, puis aux RFE françaises.
