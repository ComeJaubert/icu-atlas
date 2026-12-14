---
type: question
id: INF-PKPD-01
titre: Bêta-lactamines en perfusion prolongée ou continue
domaine: INFECTIO
domaines_secondaires: []
problematique: INF-PKPD
themes:
- sepsis
- antibiotiques
pico:
  population: Sepsis en réanimation
  intervention: Perfusion continue/prolongée
  comparateur: Perfusion intermittente
  critere_principal: Mortalité J90
facettes:
  type_intervention:
  - pharmacologique
  phase:
  - réanimation initiale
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
verdict: 'BLING III non significatif, mais la méta-analyse associée suggère un bénéfice de survie : la perfusion prolongée est raisonnable. Essais en cours sur le suivi thérapeutique pharmacologique (STP).'
essais_cles:
- acronyme: BLING III
  annee: 2024
  n: 7031
  resultat: neutre
  journal: JAMA
  pubmed_query: continuous vs intermittent beta-lactam antibiotic infusions sepsis BLING III 2024
  note: ''
  pmid: '38864155'
  verifie: true
  doi: 10.1001/jama.2024.9779
  titre_pubmed: 'Continuous vs Intermittent β-Lactam Antibiotic Infusions in Critically Ill Patients With Sepsis: The BLING III Randomized Clinical Trial.'
  annee_pubmed: 2024
  type: rct
- acronyme: Abdul-Aziz 2024
  annee: 2024
  n: 9108
  resultat: positif
  journal: JAMA
  pubmed_query: 38864162[pmid]
  note: ''
  pmid: '38864162'
  verifie: true
  type: ma
  doi: 10.1001/jama.2024.9803
  titre_pubmed: 'Prolonged vs Intermittent Infusions of β-Lactam Antibiotics in Adults With Sepsis or Septic Shock: A Systematic Review and Meta-Analysis.'
  annee_pubmed: 2024
essais_en_cours:
- nct: NCT06184659
  acronyme: EMPRESS
  titre: Empirical Meropenem Versus Piperacillin/Tazobactam for Adult Patients With Sepsis
  n_prevu: 5800
  fin_prevue: '2028-06-30'
  statut_ct: RECRUITING
  phase: PHASE4
  promoteur: Scandinavian Critical Care Trials Group
  pays:
  - Denmark
  auto: true
- nct: NCT06537609
  acronyme: BALANCE+
  titre: A Platform Trial for Gram Negative Bloodstream Infections
  n_prevu: 2500
  fin_prevue: 2027-04
  statut_ct: RECRUITING
  phase: NA
  promoteur: Sunnybrook Health Sciences Centre
  pays:
  - Australia
  - Canada
  - Colombia
  - Israel
  - New Zealand
  auto: true
- nct: NCT07442357
  acronyme: PAPPI
  titre: The Per-procedural Antibiotic Prophylaxis in Patients Undergoing Transcatheter Aortic Valve Implantation Trial
  n_prevu: 1986
  fin_prevue: '2030-03-31'
  statut_ct: RECRUITING
  phase: NA
  promoteur: Copenhagen University Hospital, Rigshospitalet
  pays:
  - Denmark
  - Sweden
  auto: true
- nct: NCT06712641
  acronyme: AGES
  titre: Aminoglycosides in Early Sepsis
  n_prevu: 1900
  fin_prevue: 2028-06
  statut_ct: RECRUITING
  phase: PHASE4
  promoteur: University Hospital, Akershus
  pays:
  - Norway
  auto: true
- nct: NCT03671967
  acronyme: PETERPEN
  titre: PipEracillin Tazobactam Versus mERoPENem for Treatment of Bloodstream Infections Caused by Cephalosporin-resistant Enterobacteriaceae (PETERPEN)
  n_prevu: 1084
  fin_prevue: '2027-01-01'
  statut_ct: RECRUITING
  phase: PHASE4
  promoteur: Rambam Health Care Campus
  pays:
  - Canada
  - Israel
  auto: true
- nct: NCT06766461
  acronyme: BULLSEYE
  titre: Beta-Lactam Antibiotics InitiaL ExpoSure OptimisEd in CriticallY Ill Patients with SEpsis
  n_prevu: 980
  fin_prevue: '2026-12-01'
  statut_ct: RECRUITING
  phase: PHASE4
  promoteur: Erasmus Medical Center
  pays:
  - Netherlands
  auto: true
- nct: NCT07556107
  acronyme: VPS
  titre: The Vancomycin Piperacillin/Tazobactam (VPT) Patient Safety Trial (VPS)
  n_prevu: 852
  fin_prevue: '2028-06-30'
  statut_ct: RECRUITING
  phase: PHASE4
  promoteur: Bassett Healthcare
  pays:
  - United States
  auto: true
- nct: NCT05681442
  acronyme: BICCS
  titre: Beta-lactam Intermittent Versus Continuous Infusion and Combination Antibiotic Therapy in Sepsis
  n_prevu: 600
  fin_prevue: '2026-10-04'
  statut_ct: ACTIVE_NOT_RECRUITING
  phase: PHASE4
  promoteur: Assistance Publique - Hôpitaux de Paris
  pays:
  - France
  auto: true
recommandations:
- societe: SSC
  annee: 2021
  texte_court: Suggère une perfusion prolongée des bêta-lactamines
  force: faible
  origine: INT
  verifie: false
veille:
  ct_cond: sepsis OR septic shock OR critical illness
  ct_intr: beta-lactam OR meropenem OR piperacillin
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
  requete: ("sepsis"[mh] OR sepsis[tiab] OR "critically ill"[tiab]) AND ("beta-lactams"[mh] OR "beta-lactam*"[tiab] OR meropenem[tiab] OR piperacillin[tiab]) AND ("continuous infusion"[tiab] OR "prolonged infusion"[tiab] OR "extended infusion"[tiab])
  comptes:
    total: 537
    physio: 13
    obs: 168
    rct: 44
    ma: 28
    reco: 12
  par_annee:
    '2012': 14
    '2013': 11
    '2014': 22
    '2015': 22
    '2016': 24
    '2017': 27
    '2018': 31
    '2019': 28
    '2020': 37
    '2021': 47
    '2022': 69
    '2023': 54
    '2024': 39
    '2025': 51
    '2026': 61
  rappel:
    trouves: 2
    total: 2
    manquants: []
  date: '2026-12-14'
---

# Bêta-lactamines en perfusion prolongée ou continue

## Verdict
> BLING III non significatif, mais la méta-analyse associée suggère un bénéfice de survie : la perfusion prolongée est raisonnable. Essais en cours sur le suivi thérapeutique pharmacologique (STP).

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
