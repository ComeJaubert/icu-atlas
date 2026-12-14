---
type: methode
projet: ICU-APP
version: 0.2
date: 2026-12-14
statut: en vigueur
remplace: "[[01_Methode_classement]] + [[04_Sources_taxonomie]]"
liens: "[[02_Grille_maturite]] · [[03_Exhaustivite]] · [[11_Journal_decisions]]"
---

# Méthode : construire la carte DOMAINE → THÉMATIQUE → QUESTION

> [!summary] En bref
> Un **arbre court à 3 niveaux** (ex. VENT → SDRA → curarisation), construit **à partir de la littérature** et non de mémoire, complété par des **facettes** pour les vues transversales.
> Chaque niveau est obtenu en **croisant au moins 2 sources indépendantes**. La question finale est **une décision au lit du malade**.

```
DOMAINE      organe, système ou domaine transversal      ≈ 10 à 15
 └─ THÉMATIQUE   syndrome ou situation clinique          5 à 10 par domaine
     └─ QUESTION     une décision, format PICO court     identifiant stable
```

es systèmes Correspondance dans le dépôt `~/code/icu-atlas` : une ligne de `data/taxonomie.csv` = une question (colonnes domaine, problématique, question). En attendant sa création, la liste de départ est `config/taxonomie.yaml` (reprise ou non : à décider, voir [[10_TODO]]).

## Règles communes
1. **Triangulation** : un élément est retenu s'il apparaît dans **au moins 2 sources** de familles différentes, ou si le cartographe le justifie dans [[11_Journal_decisions]].
2. **Saturation** : on note combien d'éléments nouveaux chaque source apporte ; on arrête quand 2 sources successives apportent moins de 5 % de nouveautés.
3. **Priorité** par fréquence clinique (haute, moyenne, basse) pour l'ordre de remplissage.
4. **Rien de mémoire** : chaque étude ou recommandation citée a un PMID, DOI ou NCT vérifié.

---

## Niveau 1 : DOMAINES

- liste d'organe / dtoute bête

| Source                                                                                                                                                                                                                                                                                                                  | Apport                                                                                                                                                      |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **CoBaTrICE** (ESICM, 12 domaines, 102 compétences)                                                                                                                                                                                                                                                                     | Squelette international de la spécialité ([syllabus](https://cobatrice.esicm.org/wp-content/uploads/2025/10/COBATRICE_SYLLABUS_2006_with_2021_updates.pdf)) |
| **« The intensive care medicine research agenda… »** (*Intensive Care Med* 2017 ; ex. ventilation PMID 28785882, choc septique doi 10.1007/s00134-017-4821-1, BMR doi 10.1007/s00134-017-4682-7)                                                                                                                        | Grands champs de recherche selon l'ESICM                                                                                                                    |
| Sections ESICM, commissions SRLF et SFAR ; arborescence MeSH                                                                                                                                                                                                                                                            | Découpage des sociétés et vocabulaire des requêtes                                                                                                          |
| **James Lind Alliance** (priorités patients, familles et soignants ; Reay, J Intensive Care Soc 2014 ; [ICS 2026](https://ics.ac.uk/resource/the-intensive-care-society-publishes-the-top-10-research-priorities-for-intensive-care-in-partnership-with-the-james-lind-alliance-jla-priority-setting-partnership.html)) | Domaines **non organiques**                                                                                                                                 |


## Niveau 2 : THÉMATIQUES

| Source                                                                                          | Apport                                                                           |
| ----------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| **Plans des recommandations** : SSC, ESICM, RFE SRLF/SFAR, IDSA/ESCMID/SPILF, ERC, KDIGO, ESPEN | Chaque chapitre = une thématique                                                 |
| **Congrès récents** : ESICM LIVES, Réanimation (SRLF - e-ICU), SFAR, ISICEM, ATS                | Les débats actuels (sessions pro/con)                                            |
| **ClinicalTrials.gov**, essais interventionnels adultes regroupés par *condition*               | Les questions ouvertes ; une thématique très active absente de l'arbre = un trou |
| Revues Cochrane Emergency & Critical Care ; référentiel du DES MIR                              | Exhaustivité « classique »                                                       |

Une thématique se formule comme une **situation clinique** (« SDRA : ventilation protectrice, PEP, DV, curares »), jamais comme une molécule. Une intervention présente dans plusieurs thématiques (curares, corticoïdes) n'est pas dupliquée : elle passe par la facette `intervention`.

## Niveau 3 : QUESTIONS

### Où les trouver (du plus au moins rentable)
1. **Questions PICO des recommandations GRADE** : chaque recommandation est déjà une question formulée, avec sa force.
2. Zones d'incertitude des *research agendas* et sections « future research » des recommandations.
3. Priorités **James Lind Alliance** (critères centrés sur le patient).
4. « Implications for research » des revues Cochrane.
5. **Essais en cours** (ClinicalTrials.gov, ISRCTN, ANZCTR via l'ICTRP de l'OMS) : un essai en cours = une question ouverte.
6. Publications « orphelines » de la veille hebdomadaire (`veille_pubmed.py`).

### Comment les écrire
1. **Une question = une décision**, à laquelle on répond par faire, ne pas faire ou « laquelle ».
   - ✅ « Faut-il associer l'hydrocortisone dans le choc septique sous vasopresseurs ? »
   - ❌ « Les corticoïdes en réanimation » (c'est une thématique).
2. **Format PICO court** : population, intervention, comparateur, critère principal.
3. **Granularité des essais** : si des RCT répondent à des variantes, on fait des questions distinctes. Ex. « curarisation dans le SDRA » est trop large ; « SDRA P/F < 150 dans les 48 premières heures : curarisation continue 48 h ou sédation légère ? » explique pourquoi ACURASYS et ROSE divergent.
4. **Un seul domaine principal**, plus des `domaines_secondaires` si besoin (ex. corticoïdes dans la PAC grave : INFECTIO, secondaire VENT).
5. **Identifiant immuable** `DOMAINE-PB-NN` (ex. `HEMO-CHOC-03`), même si le titre change.
6. Une requête PubMed avec **rappel de 100 %** sur les études clés ([[03_Exhaustivite]]) ; maturité selon [[02_Grille_maturite]].

---

## Facettes (vues transversales)

| Facette | Valeurs | Statut |
|---|---|---|
| `type_intervention` | pharmacologique · ventilatoire · liquide/transfusion · stratégie/protocole · monitorage · diagnostic/biomarqueur · organisation · procédure/dispositif | en vigueur |
| `phase` | prévention · diagnostic · réanimation initiale · optimisation/stabilisation · désescalade/sevrage · après la réanimation | en vigueur |
| `contexte` | médecine · chirurgie/post-op · cardio · traumatologie · immunodéprimé · tout patient | en vigueur |
| `themes` | tags libres (`sepsis`, `corticoides`, `oxygene`, `curares`…) | en vigueur |
| `type_question` | traitement · diagnostic · pronostic · monitorage · organisation | proposition |
| `phenotype` | P/F, hyper/hypo-inflammatoire, immunodéprimé… | proposition |
| `critere` | mortalité · défaillance d'organe · centré patient (fonction, qualité de vie) | proposition |

## Prochaines étapes (une par une, avec validation)
1. Inventaire en lecture seule : questions PICO de la SSC et des recommandations SDRA de l'ESICM comparées aux fiches existantes (couverture et manques).
2. Décider des facettes proposées.
3. Étendre aux autres domaines, puis aux RFE françaises.
