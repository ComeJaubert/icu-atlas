---
type: methode
projet: ICU-APP
version: 0.1
---

# Comment garantir l'exhaustivité

L'exhaustivité ne se décrète pas, elle se **mesure**. On la contrôle à 3 niveaux, chacun avec un indicateur affiché dans le dashboard.

## Niveau 1 : exhaustivité des SUJETS (a-t-on oublié une question ?)
| Mécanisme | Outil | Indicateur |
|---|---|---|
| Taxonomie construite en croisant 4 sources : plans des recommandations, sessions de congrès, essais en cours, référentiel CoBaTrICE | agent `cartographe` | problématiques couvertes / totales |
| **Détection des orphelines** : chaque semaine, *toutes* les publications de réa adulte (RCT, méta-analyses, recommandations) sont confrontées aux requêtes des questions. Celles qui ne tombent dans aucune question révèlent un trou de la carte ou une requête trop étroite | `veille_pubmed.py` → `cartographe` | nombre d'orphelines/semaine ; objectif : moins de 20 % une fois la carte mûre |
| Essais en cours sans question correspondante | `fetch_ct.py` (à étendre par domaine) | essais non rattachés |

## Niveau 2 : exhaustivité des ÉTUDES par question (a-t-on raté un essai ?)
| Mécanisme | Outil | Indicateur |
|---|---|---|
| **Requête PubMed reproductible** par question (MeSH + texte libre), enregistrée avec la question (`taxonomie.csv`) et datée | `pubmed.requete` | date de la dernière recherche |
| **Test de rappel** : la requête doit retrouver 100 % des études clés connues (PMID vérifiés). Un rappel < 100 % signifie que la stratégie rate des articles connus, donc probablement aussi des inconnus | `paysage_pubmed.py` | rappel x/y (rouge si < 100 %) |
| **Contre-vérification par la dernière méta-analyse** : tous les RCT inclus dans la revue systématique la plus récente doivent être placés sur la question (`publication_question.csv`) ou explicitement exclus (`statut_tri`) | `papers` (bibliographe) + `arbitre` | case « MA de référence contrôlée » |
| **Recherche par citations** (OpenAlex) : articles citant les essais pivots et références des méta-analyses | `papers` (prochaine version) | nombre de candidats examinés |
| **Paysage complet par type d'étude** : physiologie/expérimental → observationnel → RCT → méta-analyses → recommandations | `paysage_pubmed.py` | pyramide des preuves par question |

## Niveau 3 : exhaustivité des ESSAIS EN COURS et biais de publication
| Mécanisme | Outil | Indicateur |
|---|---|---|
| ClinicalTrials.gov (API v2), adultes, ≥ 300 patients, interventionnels | `fetch_ct.py` | essais suivis |
| Registres hors États-Unis : ISRCTN (API), EU CTIS, ANZCTR (ex. Mega-ROX), via le portail OMS ICTRP | à ajouter (`atlasdev`) | registres interrogés |
| Essais **terminés sans publication** (plus de 2 ans après la fin) : un signal de biais de publication | à ajouter | essais non publiés |

## Limites assumées
- PubMed indexe avec retard (1 à 3 mois pour les types de publication). La veille rattrape par les mots du titre.
- Les comptes PubMed par type sont des **ordres de grandeur** (filtres imparfaits), pas des revues systématiques.
- Les congrès (abstracts) et la littérature grise ne sont pas couverts automatiquement.
- L'exhaustivité finale repose sur les mesures ci-dessus (orphelines, rappel, registres) et sur la réévaluation par l'arbitre ; il n'y a pas de relecture humaine obligatoire.
