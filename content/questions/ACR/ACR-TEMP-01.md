---
type: question
id: ACR-TEMP-01
titre: Hypothermie thérapeutique (33 °C) vs prévention de la fièvre après ACR
domaine: ACR
domaines_secondaires: []
problematique: ACR-TEMP
themes:
- arret-cardiaque
- temperature
pico:
  population: Comateux après ACR
  intervention: Hypothermie 32–34 °C
  comparateur: Normothermie / prévention de la fièvre
  critere_principal: Mortalité, pronostic neurologique
facettes:
  type_intervention:
  - stratégie/protocole
  phase:
  - après la réanimation
  contexte:
  - tout patient
scores:
  preuve: 3
  coherence: discordants
  consensus: 2
  activite: active
drapeaux:
  divergence_FR_INT: false
  reco_obsolete: false
statut: 3-debat
sens: indetermine
statut_valide: false
verdict: L'hypothermie des années 2000 (HACA) n'a pas résisté à TTM puis TTM2 ; HYPERION reste positif en rythme non choquable. Le standard actuel est d'éviter la fièvre ; profondeur et durée restent débattues.
essais_cles:
- acronyme: HACA
  annee: 2002
  n: 275
  resultat: positif
  journal: N Engl J Med
  pubmed_query: mild therapeutic hypothermia to improve the neurologic outcome after cardiac arrest
  note: ''
  pmid: '11856793'
  verifie: true
  type: rct_pilote
  doi: 10.1056/NEJMoa012689
  titre_pubmed: Mild therapeutic hypothermia to improve the neurologic outcome after cardiac arrest.
  annee_pubmed: 2002
- acronyme: TTM
  annee: 2013
  n: 950
  resultat: neutre
  journal: N Engl J Med
  pubmed_query: targeted temperature management at 33 versus 36 after cardiac arrest
  note: ''
  pmid: '24237006'
  verifie: true
  type: rct
  doi: 10.1056/NEJMoa1310519
  titre_pubmed: Targeted temperature management at 33°C versus 36°C after cardiac arrest.
  annee_pubmed: 2013
- acronyme: HYPERION
  annee: 2019
  n: 584
  resultat: positif
  journal: N Engl J Med
  pubmed_query: targeted temperature management for cardiac arrest with nonshockable rhythm
  note: ''
  pmid: '31577396'
  verifie: true
  type: rct
  doi: 10.1056/NEJMoa1906661
  titre_pubmed: Targeted Temperature Management for Cardiac Arrest with Nonshockable Rhythm.
  annee_pubmed: 2019
- acronyme: TTM2
  annee: 2021
  n: 1900
  resultat: neutre
  journal: N Engl J Med
  pubmed_query: 34133859[pmid]
  note: ''
  pmid: '34133859'
  verifie: true
  type: rct
  doi: 10.1056/NEJMoa2100591
  titre_pubmed: Hypothermia versus Normothermia after Out-of-Hospital Cardiac Arrest.
  annee_pubmed: 2021
essais_en_cours:
- nct: NCT07579390
  acronyme: STEPCARE-MAKE
  titre: Effects of Sedation, TEmperature and Pressure After Cardiac Arrest and REsuscitation on Major Adverse Kidney Events (STEPCARE-MAKE)
  n_prevu: 3500
  fin_prevue: 2026-12
  statut_ct: ACTIVE_NOT_RECRUITING
  phase: NA
  promoteur: Helsinki University Central Hospital
  pays:
  - Australia
  - Belgium
  - Estonia
  - Finland
  - Germany
  - Italy
  auto: true
- nct: NCT05564754
  acronyme: STEPCARE
  titre: Sedation, Temperature and Pressure After Cardiac Arrest and Resuscitation
  n_prevu: 3500
  fin_prevue: 2027-01
  statut_ct: ACTIVE_NOT_RECRUITING
  phase: NA
  promoteur: Region Skane
  pays:
  - Australia
  - Belgium
  - Estonia
  - Finland
  - Germany
  - Ireland
  auto: true
- nct: NCT07086703
  acronyme: IH-TTM
  titre: Targeted Temperature Management at 33°C Versus Controlled Normothermia for In-hospital Cardiac Arrest
  n_prevu: 788
  fin_prevue: '2029-08-13'
  statut_ct: RECRUITING
  phase: NA
  promoteur: Nantes University Hospital
  pays:
  - Belgium
  - France
  - Guadeloupe
  auto: true
- nct: NCT07769086
  acronyme: BPT-PCAS
  titre: Breakthrough Platform Trial for PCAS
  n_prevu: 630
  fin_prevue: '2031-03-31'
  statut_ct: NOT_YET_RECRUITING
  phase: NA
  promoteur: Kagawa University
  pays:
  - Japan
  auto: true
- nct: NCT06207942
  acronyme: ''
  titre: Stepcare Extended Follow-up Substudy
  n_prevu: 600
  fin_prevue: 2027-01
  statut_ct: RECRUITING
  phase: NA
  promoteur: Region Skane
  pays:
  - Australia
  - Belgium
  - Finland
  - Germany
  - Luxembourg
  - New Zealand
  auto: true
- nct: NCT06776549
  acronyme: J-NEURO
  titre: Hypothermia Versus Normothermia After Extracorporeal Cardiopulmonary Resuscitation for Out-of-hospital Cardiac Arrest
  n_prevu: 468
  fin_prevue: '2029-01-31'
  statut_ct: RECRUITING
  phase: NA
  promoteur: Kagawa University
  pays:
  - Japan
  auto: true
recommandations:
- societe: ERC/ESICM
  annee: 2021
  texte_court: Surveiller la température et prévenir activement la fièvre ≥ 72 h
  force: faible
  origine: INT
  verifie: false
veille:
  ct_cond: cardiac arrest
  ct_intr: hypothermia OR temperature OR fever
  derniere_maj_ct: '2026-12-14'
pubmed:
  requete: ("heart arrest"[mh] OR "cardiac arrest"[tiab]) AND ("hypothermia, induced"[mh] OR "targeted temperature management"[tiab] OR hypotherm*[tiab] OR normotherm*[tiab] OR "fever prevention"[tiab])
  comptes:
    total: 6871
    physio: 1953
    obs: 1539
    rct: 290
    ma: 176
    reco: 131
  par_annee:
    '2012': 334
    '2013': 377
    '2014': 435
    '2015': 442
    '2016': 361
    '2017': 394
    '2018': 366
    '2019': 365
    '2020': 359
    '2021': 354
    '2022': 322
    '2023': 238
    '2024': 232
    '2025': 229
    '2026': 199
  rappel:
    trouves: 4
    total: 4
    manquants: []
  date: '2026-12-14'
historique:
- date: '2026-12-14'
  ancien: null
  nouveau: 3-debat
  raison: Création (fiche de démonstration)
  valide: false
source_donnees: 'démo : saisie de mémoire, à vérifier par le bibliographe'
derniere_revue: '2026-12-14'
prochaine_revue: '2027-12-14'
---

# Hypothermie thérapeutique (33 °C) vs prévention de la fièvre après ACR

## Verdict
> L'hypothermie des années 2000 (HACA) n'a pas résisté à TTM puis TTM2 ; HYPERION reste positif en rythme non choquable. Le standard actuel est d'éviter la fièvre ; profondeur et durée restent débattues.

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
