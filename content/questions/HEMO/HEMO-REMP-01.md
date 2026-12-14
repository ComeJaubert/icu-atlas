---
type: question
id: HEMO-REMP-01
titre: Cristalloïdes balancés vs NaCl 0,9 %
domaine: HEMO
domaines_secondaires: []
problematique: HEMO-REMP
themes:
- sepsis
- solutes
pico:
  population: Patients de réanimation
  intervention: Cristalloïde balancé
  comparateur: NaCl 0,9 %
  critere_principal: Mortalité / MAKE30
facettes:
  type_intervention:
  - liquide/transfusion
  phase:
  - réanimation initiale
  contexte:
  - tout patient
scores:
  preuve: 2
  coherence: discordants
  consensus: 2
  activite: calme
drapeaux:
  divergence_FR_INT: false
  reco_obsolete: false
statut: 3-debat
sens: indetermine
statut_valide: false
verdict: Signal favorable aux balancés (SMART, critère rénal composite) non confirmé sur la mortalité (BaSICS, PLUS). Différence au mieux faible.
essais_cles:
- acronyme: SMART
  annee: 2018
  n: 15802
  resultat: positif
  journal: N Engl J Med
  pubmed_query: balanced crystalloids versus saline critically ill adults Semler 2018
  note: ''
  pmid: '29485925'
  verifie: true
  doi: 10.1056/NEJMoa1711584
  titre_pubmed: Balanced Crystalloids versus Saline in Critically Ill Adults.
  annee_pubmed: 2018
  type: rct
- acronyme: BaSICS
  annee: 2021
  n: 11052
  resultat: neutre
  journal: JAMA
  pubmed_query: balanced solution saline fluid infusion rate mortality critically ill[ti]
  note: ''
  pmid: '34547081'
  verifie: true
  doi: 10.1001/jama.2021.11444
  titre_pubmed: 'Effect of Slower vs Faster Intravenous Fluid Bolus Rates on Mortality in Critically Ill Patients: The BaSICS Randomized Clinical Trial.'
  annee_pubmed: 2021
  type: rct
- acronyme: PLUS
  annee: 2022
  n: 5037
  resultat: neutre
  journal: N Engl J Med
  pubmed_query: balanced multielectrolyte solution versus saline critically ill adults Finfer 2022
  note: ''
  pmid: '35041780'
  verifie: true
  doi: 10.1056/NEJMoa2114464
  titre_pubmed: Balanced Multielectrolyte Solution versus Saline in Critically Ill Adults.
  annee_pubmed: 2022
  type: rct
essais_en_cours:
- nct: NCT05179499
  acronyme: EVIS
  titre: Early Vasopressors in Sepsis
  n_prevu: 1006
  fin_prevue: 2026-11
  statut_ct: RECRUITING
  phase: PHASE3
  promoteur: NHS Greater Glasgow and Clyde
  pays:
  - United Kingdom
  auto: true
- nct: NCT07464431
  acronyme: ESCALATE
  titre: Sodium Bicarbonate for Critically Ill Patients With Metabolic Acidosis and Acute Kidney Injury
  n_prevu: 660
  fin_prevue: 2028-06
  statut_ct: RECRUITING
  phase: PHASE4
  promoteur: Universität Münster
  pays:
  - Germany
  auto: true
recommandations:
- societe: SSC
  annee: 2021
  texte_court: Suggère les cristalloïdes balancés plutôt que le NaCl 0,9 %
  force: faible
  origine: INT
  verifie: false
veille:
  ct_cond: critical illness OR sepsis OR septic shock
  ct_intr: balanced crystalloid OR Plasma-Lyte OR Ringer lactate OR balanced solution
  derniere_maj_ct: '2026-12-14'
historique:
- date: '2026-12-14'
  ancien: null
  nouveau: 3-debat
  raison: Création (fiche de démonstration)
  valide: false
source_donnees: démo — saisie de mémoire, à vérifier par le bibliographe
derniere_revue: '2026-12-14'
prochaine_revue: '2027-12-14'
pubmed:
  requete: ("critical illness"[mh] OR "intensive care units"[mh] OR sepsis[tiab] OR "critically ill"[tiab]) AND ("balanced crystalloid*"[tiab] OR "balanced solution*"[tiab] OR "plasma-lyte"[tiab] OR "ringer*"[tiab]) AND (saline[tiab] OR "sodium chloride"[tiab])
  comptes:
    total: 284
    physio: 47
    obs: 35
    rct: 38
    ma: 22
    reco: 2
  par_annee:
    '2012': 8
    '2013': 6
    '2014': 15
    '2015': 8
    '2016': 16
    '2017': 18
    '2018': 25
    '2019': 24
    '2020': 14
    '2021': 24
    '2022': 21
    '2023': 26
    '2024': 27
    '2025': 29
    '2026': 19
  rappel:
    trouves: 3
    total: 3
    manquants: []
  date: '2026-12-14'
---

# Cristalloïdes balancés vs NaCl 0,9 %

## Verdict
> Signal favorable aux balancés (SMART, critère rénal composite) non confirmé sur la mortalité (BaSICS, PLUS). Différence au mieux faible.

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
| 2026-12-14 | — | 3-debat | Création (fiche de démonstration) | non |

## Notes personnelles
