---
type: question
id: INF-DUREE-03
titre: Arrêt de l'antibiothérapie guidé par la procalcitonine
domaine: INFECTIO
domaines_secondaires: []
problematique: INF-DUREE
themes:
- antibiotiques
- biomarqueurs
- sepsis
pico:
  population: Infection en réanimation
  intervention: Algorithme d'arrêt guidé par la PCT
  comparateur: Durée usuelle
  critere_principal: Jours d'antibiotiques, mortalité
facettes:
  type_intervention:
  - diagnostic/biomarqueur
  - stratégie/protocole
  phase:
  - désescalade/sevrage
  contexte:
  - tout patient
scores:
  preuve: 2
  coherence: concordants
  consensus: 2
  activite: active
drapeaux:
  divergence_FR_INT: false
  reco_obsolete: false
statut: 4-consensus
sens: faire
statut_valide: false
verdict: La PCT réduit l'exposition antibiotique sans surmortalité (PRORATA, SAPS) ; elle s'utilise en complément de l'évaluation clinique.
essais_cles:
- acronyme: PRORATA
  annee: 2010
  n: 630
  resultat: neutre
  journal: Lancet
  pubmed_query: use of procalcitonin to reduce patients exposure to antibiotics intensive care PRORATA
  note: non-infériorité ; moins d'antibiotiques
  pmid: '20097417'
  verifie: true
  doi: 10.1016/S0140-6736(09)61879-1
  titre_pubmed: 'Use of procalcitonin to reduce patients'' exposure to antibiotics in intensive care units (PRORATA trial): a multicentre randomised controlled trial.'
  annee_pubmed: 2010
  type: rct
- acronyme: SAPS
  annee: 2016
  n: 1575
  resultat: positif
  journal: Lancet Infect Dis
  pubmed_query: efficacy and safety of procalcitonin guidance reducing duration antibiotic treatment critically ill de Jong 2016
  note: ''
  pmid: '26947523'
  verifie: true
  doi: 10.1016/S1473-3099(16)00053-0
  titre_pubmed: 'Efficacy and safety of procalcitonin guidance in reducing the duration of antibiotic treatment in critically ill patients: a randomised, controlled, open-label trial.'
  annee_pubmed: 2016
  type: rct
essais_en_cours: []
recommandations:
- societe: SSC
  annee: 2021
  texte_court: Suggère la PCT associée à la clinique pour décider de l'arrêt
  force: faible
  origine: INT
  verifie: false
veille:
  ct_cond: sepsis OR infection
  ct_intr: procalcitonin
  derniere_maj_ct: '2026-12-14'
historique:
- date: '2026-12-14'
  ancien: null
  nouveau: 4-consensus
  raison: Création (fiche de démonstration)
  valide: false
source_donnees: démo — saisie de mémoire, à vérifier par le bibliographe
derniere_revue: '2026-12-14'
prochaine_revue: '2027-12-14'
pubmed:
  requete: (procalcitonin[mh] OR procalcitonin[tiab]) AND ("critical illness"[mh] OR "intensive care units"[mh] OR "critically ill"[tiab] OR sepsis[tiab]) AND (antibiotic*[tiab] OR antimicrobial*[tiab])
  comptes:
    total: 1166
    physio: 25
    obs: 325
    rct: 51
    ma: 55
    reco: 24
  par_annee:
    '2012': 36
    '2013': 50
    '2014': 51
    '2015': 56
    '2016': 48
    '2017': 77
    '2018': 63
    '2019': 88
    '2020': 79
    '2021': 105
    '2022': 77
    '2023': 73
    '2024': 74
    '2025': 114
    '2026': 144
  rappel:
    trouves: 2
    total: 2
    manquants: []
  date: '2026-12-14'
---

# Arrêt de l'antibiothérapie guidé par la procalcitonine

## Verdict
> La PCT réduit l'exposition antibiotique sans surmortalité (PRORATA, SAPS) ; elle s'utilise en complément de l'évaluation clinique.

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
| 2026-12-14 | — | 4-consensus | Création (fiche de démonstration) | non |

## Notes personnelles
