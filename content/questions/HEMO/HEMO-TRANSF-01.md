---
type: question
id: HEMO-TRANSF-01
titre: Seuil transfusionnel restrictif (Hb 7 g/dL)
domaine: HEMO
domaines_secondaires: []
problematique: HEMO-TRANSF
themes:
- transfusion
pico:
  population: Réanimation générale, y compris choc septique
  intervention: Transfusion si Hb < 7 g/dL
  comparateur: Seuil 9–10 g/dL
  critere_principal: Mortalité
facettes:
  type_intervention:
  - liquide/transfusion
  phase:
  - optimisation/stabilisation
  contexte:
  - tout patient
scores:
  preuve: 3
  coherence: concordants
  consensus: 3
  activite: calme
drapeaux:
  divergence_FR_INT: false
  reco_obsolete: false
statut: 5-etabli
sens: faire
statut_valide: false
verdict: 'Seuil de 7 g/dL sûr en réanimation générale et dans le choc septique (TRICC, TRISS). Exceptions débattues : SCA, neuro-réanimation.'
essais_cles:
- acronyme: TRICC
  annee: 1999
  n: 838
  resultat: neutre
  journal: N Engl J Med
  pubmed_query: multicenter randomized controlled clinical trial transfusion requirements critical care Hebert 1999
  note: non-infériorité
  pmid: '9971864'
  verifie: true
  doi: 10.1056/NEJM199902113400601
  titre_pubmed: A multicenter, randomized, controlled clinical trial of transfusion requirements in critical care. Transfusion Requirements in Critical Care Investigators, Canadian Critical Care Trials Group.
  annee_pubmed: 1999
  type: rct
- acronyme: TRISS
  annee: 2014
  n: 1005
  resultat: neutre
  journal: N Engl J Med
  pubmed_query: lower versus higher hemoglobin threshold transfusion septic shock Holst 2014
  note: ''
  pmid: '25270275'
  verifie: true
  doi: 10.1056/NEJMoa1406617
  titre_pubmed: Lower versus higher hemoglobin threshold for transfusion in septic shock.
  annee_pubmed: 2014
  type: rct
essais_en_cours: []
recommandations:
- societe: SSC
  annee: 2021
  texte_court: Recommande une stratégie transfusionnelle restrictive
  force: forte
  origine: INT
  verifie: false
veille:
  ct_cond: anemia AND critical illness
  ct_intr: transfusion threshold
  derniere_maj_ct: '2026-12-14'
historique:
- date: '2026-12-14'
  ancien: null
  nouveau: 5-etabli
  raison: Création (fiche de démonstration)
  valide: false
source_donnees: démo — saisie de mémoire, à vérifier par le bibliographe
derniere_revue: '2026-12-14'
prochaine_revue: '2027-12-14'
pubmed:
  requete: ("erythrocyte transfusion"[mh] OR "red blood cell transfusion"[tiab] OR "transfusion threshold*"[tiab] OR "transfusion strateg*"[tiab]) AND ("critical illness"[mh] OR "intensive care units"[mh] OR "critically ill"[tiab] OR "septic shock"[tiab])
  comptes:
    total: 1229
    physio: 93
    obs: 471
    rct: 108
    ma: 53
    reco: 53
  par_annee:
    '2012': 58
    '2013': 69
    '2014': 68
    '2015': 65
    '2016': 56
    '2017': 79
    '2018': 81
    '2019': 77
    '2020': 65
    '2021': 57
    '2022': 62
    '2023': 33
    '2024': 46
    '2025': 79
    '2026': 71
  rappel:
    trouves: 2
    total: 2
    manquants: []
  date: '2026-12-14'
---

# Seuil transfusionnel restrictif (Hb 7 g/dL)

## Verdict
> Seuil de 7 g/dL sûr en réanimation générale et dans le choc septique (TRICC, TRISS). Exceptions débattues : SCA, neuro-réanimation.

## Histoire de la question
*(Généré à partir de `essais_cles` ; le bibliographe complète.)*

## Recommandations
*(Voir `recommandations` dans le YAML.)*

## Essais en cours
*(Alimenté automatiquement chaque semaine depuis ClinicalTrials.gov ; à valider.)*

## Pourquoi ce statut
*(À rédiger par l'arbitre, avec références.)*

## Historique des statuts
| Date | Ancien | Nouveau | Raison | Validé |
|---|---|---|---|---|
| 2026-12-14 | — | 5-etabli | Création (fiche de démonstration) | non |

## Notes personnelles
