---
type: methode
projet: ICU-APP
version: 0.1
statut: en vigueur
---

# Méthode de classement des sujets

## Principe : un arbre court et des facettes
Une seule hiérarchie à 3 niveaux, que l'on affiche sous forme de carte, complétée par des **étiquettes transversales (facettes)** pour filtrer. On évite ainsi les arbres trop profonds et les doublons.

```
DOMAINE          (≈ 10 au total, 3 pour le pilote)
 └─ PROBLÉMATIQUE (syndrome ou situation clinique, 5 à 10 par domaine)
     └─ QUESTION  (une décision au lit du malade, au format PICO court)
```

## Règles pour écrire une QUESTION
1. **Une question correspond à une décision.** On peut y répondre par oui, non ou « laquelle ».
   - ✅ « Faut-il associer l'hydrocortisone dans le choc septique sous vasopresseurs ? »
   - ❌ « Les corticoïdes en réanimation » (c'est un thème, pas une question)
2. **Au format PICO court**, avec population, intervention, comparateur et critère de jugement principal.
3. **Une granularité adaptée aux essais** : si des RCT différents répondent à des variantes, on fait des questions distinctes. Exemple : cible d'O₂ *libérale vs conservatrice* d'un côté, *dans l'arrêt cardiaque* de l'autre.
4. **Un seul domaine principal.** Si la question est transversale, on ajoute des liens `domaines_secondaires`. Exemple : les corticoïdes dans la PAC grave ont pour domaine principal INFECTIO et pour domaine secondaire VENT.
5. **Un identifiant stable**, `DOMAINE-PB-NN` (ex. `HEMO-CHOC-03`), qui ne change jamais même si le titre évolue.

## Facettes (étiquettes transversales)
| Facette | Valeurs |
|---|---|
| `type_intervention` | pharmacologique · ventilatoire · liquide/transfusion · stratégie/protocole · monitorage · diagnostic/biomarqueur · organisation · procédure/dispositif |
| `phase` | prévention · diagnostic · réanimation initiale · optimisation/stabilisation · désescalade/sevrage · après la réanimation |
| `contexte` | médecine · chirurgie/post-op · cardio · traumatologie · immunodéprimé · tout patient |

Ces facettes permettront des filtres du type « tout ce qui concerne le monitorage » ou « tout ce qui concerne le sevrage », quel que soit le domaine.

## D'où vient la liste des problématiques (pour éviter le biais du « ce qui me vient en tête »)
On construit la liste en **croisant les chapitres de références existantes**, puis on dédoublonne :
1. Les plans des recommandations majeures : SSC (sepsis), ESICM (SDRA), RFE SFAR/SRLF, IDSA/ESCMID/SPILF.
2. Les sessions des congrès récents (SRLF, ESICM LIVES, ISICEM, ATS) : elles font apparaître les **débats actuels**.
3. Les essais en cours sur ClinicalTrials.gov, regroupés par condition : ils font apparaître les **questions ouvertes**.
4. Le référentiel de compétences européen (CoBaTrICE) : il garantit qu'aucun pan classique n'est oublié.

L'agent **cartographe** fait ce croisement. Une problématique est retenue si elle apparaît dans au moins 2 sources, ou si le cartographe la justifie explicitement (consigné dans le journal des décisions).

## Squelette proposé pour les 3 domaines pilotes
*(Liste des problématiques uniquement. Les questions viendront à l'étape 2.)*

### HEMO : hémodynamique
| Code | Problématique |
|---|---|
| HEMO-CHOC | Choc septique : vasopresseurs, cibles, traitements adjuvants |
| HEMO-REMP | Remplissage : type de soluté, volume, stratégie restrictive ou libérale |
| HEMO-PREC | Précharge-dépendance et monitorage hémodynamique |
| HEMO-CARDIO | Choc cardiogénique et assistances (inotropes, ECMO-VA, Impella) |
| HEMO-TRANSF | Transfusion et seuils |
| HEMO-PERF | Cibles de perfusion (PAM, lactate, temps de recoloration) |
| HEMO-EP | Embolie pulmonaire grave |
| HEMO-DEPL | Désescalade et déplétion |

### VENT : ventilation et oxygénation
| Code | Problématique |
|---|---|
| VENT-SDRA | SDRA : ventilation protectrice, PEP, décubitus ventral, curares |
| VENT-ECMO | ECMO-VV et épuration extracorporelle de CO₂ |
| VENT-O2 | Cibles d'oxygénation |
| VENT-IRA | IRA hypoxémique non intubée : OHD, VNI, casque, décubitus ventral vigile |
| VENT-INTUB | Intubation : préoxygénation, drogues, matériel |
| VENT-SEVR | Sevrage, épreuve de ventilation spontanée, extubation, relais post-extubation |
| VENT-BPCO | Décompensation de BPCO et asthme aigu grave |
| VENT-TRACH | Trachéotomie (indication, délai) |

### INFECTIO : infectiologie
| Code | Problématique |
|---|---|
| INF-ABX | Antibiothérapie probabiliste : délai, spectre, désescalade |
| INF-PKPD | PK/PD : perfusion prolongée, suivi thérapeutique pharmacologique |
| INF-DUREE | Durée d'antibiothérapie et biomarqueurs (PCT) |
| INF-PAVM | PAVM : prévention, diagnostic, traitement |
| INF-PAC | Pneumonie communautaire grave (corticoïdes, couverture des atypiques) |
| INF-BMR | Bactéries multirésistantes et nouveaux antibiotiques |
| INF-PREV | Prévention : décontamination digestive sélective, cathéters, hygiène |
| INF-FONG | Infections fongiques invasives |
| INF-IMMUNO | Immunomodulation dans le sepsis |

## Décisions (2026-12-14)
- [x] **Sepsis** : pas de domaine propre. Le choc va dans HEMO, les anti-infectieux dans INFECTIO, l'immunomodulation dans INF-IMMUNO. Un **tag transversal `sepsis`** permet d'afficher la vue « sepsis » complète dans le dashboard. *Raison : le sepsis traverse tous les domaines ; un domaine propre créerait des doublons.*
- [x] **Sédation/analgésie** : futur domaine **SEDA**. Seuls les curares du SDRA restent dans VENT-SDRA, car ce sont des questions ventilatoires.
- [x] **EER/IRA** : futur domaine **REIN**, hors pilote.
- [x] Ajout de **INF-DIAG** : diagnostic microbiologique rapide et biomarqueurs diagnostiques.
- [x] Un tag libre `themes` est ajouté (ex. `sepsis`, `corticoides`, `oxygene`) pour les vues transversales.
