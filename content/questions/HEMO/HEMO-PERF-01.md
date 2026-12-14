---
type: question
id: HEMO-PERF-01
titre: Cible de PAM 65 mmHg vs cible plus élevée
domaine: HEMO
domaines_secondaires: []
problematique: HEMO-PERF
themes:
- sepsis
pico:
  population: Choc vasoplégique / septique
  intervention: PAM cible 80–85 mmHg
  comparateur: PAM 65–70 mmHg
  critere_principal: Mortalité J28/J90
facettes:
  type_intervention:
  - stratégie/protocole
  phase:
  - réanimation initiale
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
sens: ne_pas_faire
statut_valide: false
verdict: 'Viser plus haut que 65 mmHg n''améliore pas la survie (SEPSISPAM, 65 trial). Cible initiale : 65 mmHg.'
essais_cles:
- acronyme: SEPSISPAM
  annee: 2014
  n: 776
  resultat: neutre
  journal: N Engl J Med
  pubmed_query: high versus low blood-pressure target septic shock Asfar 2014
  note: ''
  pmid: '24635770'
  verifie: true
  doi: 10.1056/NEJMoa1312173
  titre_pubmed: High versus low blood-pressure target in patients with septic shock.
  annee_pubmed: 2014
  type: rct
- acronyme: 65 trial
  annee: 2020
  n: 2600
  resultat: neutre
  journal: JAMA
  pubmed_query: permissive hypotension vasopressor older patients 65 trial Lamontagne 2020
  note: ''
  pmid: '32049269'
  verifie: true
  doi: 10.1001/jama.2020.0930
  titre_pubmed: 'Effect of Reduced Exposure to Vasopressors on 90-Day Mortality in Older Critically Ill Patients With Vasodilatory Hypotension: A Randomized Clinical Trial.'
  annee_pubmed: 2020
  type: rct
essais_en_cours: []
recommandations:
- societe: SSC
  annee: 2021
  texte_court: Recommande une PAM cible initiale de 65 mmHg plutôt que plus élevée
  force: forte
  origine: INT
  verifie: false
veille:
  ct_cond: septic shock OR vasodilatory shock
  ct_intr: blood pressure target OR mean arterial pressure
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
  requete: ("shock, septic"[mh] OR "septic shock"[tiab] OR "vasodilatory shock"[tiab]) AND ("mean arterial pressure"[tiab] OR "blood pressure target*"[tiab] OR "permissive hypotension"[tiab])
  comptes:
    total: 1611
    physio: 776
    obs: 408
    rct: 144
    ma: 44
    reco: 18
  par_annee:
    '2012': 35
    '2013': 38
    '2014': 49
    '2015': 61
    '2016': 61
    '2017': 52
    '2018': 57
    '2019': 66
    '2020': 66
    '2021': 72
    '2022': 78
    '2023': 79
    '2024': 70
    '2025': 92
    '2026': 103
  rappel:
    trouves: 1
    total: 2
    manquants:
    - '32049269'
  date: '2026-12-14'
---

# Cible de PAM 65 mmHg vs cible plus élevée

## Verdict
> Viser plus haut que 65 mmHg n'améliore pas la survie (SEPSISPAM, 65 trial). Cible initiale : 65 mmHg.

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
