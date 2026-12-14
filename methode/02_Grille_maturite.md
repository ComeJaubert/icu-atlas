---
type: methode
projet: ICU-APP
version: 0.1
statut: en vigueur
---

# Grille de maturité d'une question

## Trois sous-scores, puis un statut global
Pour éviter un statut « au feeling », chaque question reçoit 3 sous-scores indépendants. Le statut global (la couleur sur la carte) en découle.

### A. Preuve : qu'a-t-on démontré ? (0 à 3)
| Score | Critère |
|---|---|
| 0 | Physiologie, opinion, séries de cas |
| 1 | Études observationnelles, ou RCT de petite taille ou monocentriques |
| 2 | Au moins un RCT multicentrique de bonne qualité, **ou** des RCT discordants |
| 3 | Au moins 2 RCT multicentriques concordants et/ou une méta-analyse sur données individuelles concordante |

On indique aussi la **cohérence** des résultats : `concordants` / `discordants` / `n/a`.

### B. Consensus : que recommandent les sociétés savantes ? (0 à 3)
| Score | Critère |
|---|---|
| 0 | Aucune recommandation |
| 1 | Avis d'experts ou « pas de recommandation possible » |
| 2 | Recommandation faible (GRADE 2, « probablement ») |
| 3 | Recommandation forte (GRADE 1), cohérente entre sociétés |

🚩 **Drapeau `divergence_FR_INT`** si les recommandations françaises et internationales diffèrent.
🚩 **Drapeau `reco_obsolete`** si un RCT majeur est paru après la recommandation et la contredit.

### C. Activité de recherche : la question bouge-t-elle encore ?
| Valeur | Critère |
|---|---|
| `calme` | Aucun essai majeur en cours |
| `active` | Au moins 1 RCT ≥ 300 patients ou multicentrique en cours |
| `brûlante` | Plusieurs RCT en cours, et/ou publication majeure ou controverse dans les 12 derniers mois |

## Statut global (couleur sur le dashboard)
| Statut | Règle de décision | Couleur |
|---|---|---|
| **5 · Paradigme établi** | Preuve = 3 **et** Consensus = 3 | 🟢 vert foncé |
| **4 · Consensus émergent** | (Preuve ≥ 2 concordants **et** Consensus ≥ 2) **ou** Preuve = 3 concordants. Dans ce second cas, les recommandations sont en retard sur la preuve | 🟢 vert clair |
| **3 · Débat actif** | Preuve discordante, **ou** drapeau `divergence_FR_INT`, **ou** recommandation sans preuve solide (Consensus ≥ 2 avec Preuve ≤ 1) | 🟠 orange |
| **2 · Question ouverte, essais en cours** | Preuve ≤ 1 **et** Activité ≥ `active` | 🔵 bleu |
| **1 · Signal faible / terra incognita** | Preuve ≤ 1 **et** Activité = `calme` | ⚪ gris |
| **↺ Paradigme renversé** | Une pratique autrefois recommandée a été invalidée par des RCT | 🔴 rouge, à garder visible pour la pédagogie |

> L'**activité** s'affiche en plus du statut, sous forme de halo ou de pulsation sur la carte. Une question « établie » mais avec Activité = `brûlante` signale qu'**un paradigme est peut-être en train de vaciller**.

## Règles de gouvernance
1. Chaque sous-score est **justifié par des références vérifiées** (DOI, PMID ou NCT). Sans référence vérifiée, pas de score.
2. L'agent **arbitre** attribue le statut et le sens en appliquant la grille (colonnes de `taxonomie.csv`). **Aucune validation humaine n'est requise** ; un écart entre le statut et le calcul de la grille est signalé dans le dashboard (« à arbitrer »).
3. Chaque changement de statut est historisé, avec la date, l'ancien et le nouveau statut, et la raison (références). Ce journal alimente le fil « ce qui a bougé ».
4. La veille hebdomadaire ne modifie jamais un statut directement : elle **signale** les questions à revoir à l'arbitre.
5. Chaque question est revue au plus tard **12 mois** après sa dernière révision.

## Décisions (2026-12-14)
- [x] **Seuils conservés.** Un « RCT majeur » est défini comme multicentrique **et** (≥ 300 patients **ou** critère de mortalité). Une méta-analyse sur données individuelles concordante compte comme un 2e RCT.
- [x] **Certitude GRADE** : elle est enregistrée telle que publiée (`certitude: élevée/modérée/faible/très faible`) dans chaque recommandation, mais n'entre pas dans le calcul. *Raison : les sociétés ne la rapportent pas toutes de façon homogène.*
- [x] **Sens de la conclusion**, champ `sens`, affiché par une icône :
  - ✓ `faire` : l'intervention est bénéfique ;
  - ✕ `ne_pas_faire` : l'intervention est inutile ou délétère (résultats négatifs robustes) ;
  - ≈ `equivalent` : les options se valent ;
  - ? `indetermine`.

  *Raison : « on sait que ça ne marche pas » est une vérité aussi utile que « on sait que ça marche ».*
