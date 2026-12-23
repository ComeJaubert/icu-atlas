> Archive de documentation. Voir le [README actuel](../../README.md).

# ICU Atlas

ICU Atlas relie les questions cliniques de réanimation adulte aux publications et recommandations qui les éclairent. La carte permet de parcourir les domaines, les thématiques et les questions, puis d'ouvrir une fiche avec son PICO et ses sources. La maturité d'une question et la certitude d'une recommandation sont deux informations distinctes.

**État vérifié dans ce dépôt le 18 décembre 2026 :** 2 095 publications (30 retenues, 2 065 à trier), 124 questions (dont 23 variantes), 79 liens publication–question, 130 décisions d'organisation. Parmi les questions, 39 ont au moins une publication liée, 85 n'en ont aucune. Aucune question n'a encore de statut de maturité ; les colonnes de requête CSV sont vides, mais la configuration fournit maintenant 4 stratégies ciblées couvrant 7 questions (héritage compris), ainsi que 2 recherches thématiques de découverte. Ces stratégies initiales restent à évaluer. La taxonomie publiée comporte 13 domaines et 92 thématiques. Ces nombres décrivent le dépôt local, pas nécessairement la version publique.

La collecte hebdomadaire est indiquée comme **en pause** dans la documentation du projet. Le dépôt contient toujours son script ; le code seul ne permet pas de confirmer l'état du cron Hermes extérieur au dépôt. La méthode et les décisions de conception font foi dans Obsidian : `ICU/03_PROJETS/ICU-APP/`.

## Pipeline réelle, étape par étape

### Dossier et synthèse systématiques — 23 décembre 2026

Les fiches affichent désormais l'état du dossier, le bilan des couples, les périodes de recherche
documentées et les énoncés sources. La force et la certitude sont extraites uniquement lorsqu'elles
sont explicitement publiées. Les rejets sont consultables, les couvertures inconnues sont signalées.

Après l'analyse clinique, `dossiers_questions.py` recherche aussi les textes ouverts des recommandations
antérieures citées, complète les faits disponibles et réexamine les conflits sur documents nouveaux.
Il produit une synthèse distinguant recommandation, protocole, résultats et applicabilité. Chaque
constat exige une citation exacte ; les résultats exigent un couple accepté. Une contre-lecture
défavorable masque les constats. Les deux lectures utilisent le même modèle et ne constituent pas
une validation indépendante ; les scores de maturité restent distincts.

Cette étape est branchée sur la chaîne source, les nouveaux lots d'import et la fin de collecte.
Les synthèses inchangées sont réutilisées ; celles dont les documents ou décisions ont changé
sont signalées à actualiser. Les versions sont conservées dans `content/dossiers_questions/`.

```bash
# Compléter un dossier et reconstruire le site local
/usr/bin/python3 -B scripts/dossiers_questions.py SSC26-96

# Traiter toutes les questions actives
/usr/bin/python3 -B scripts/dossiers_questions.py --toutes
```

La chaîne source et les imports alimentent automatiquement les dossiers documentaires et leur synthèse sourcée. L'évaluation méthodologique complète, l'attribution de la maturité et la publication en ligne restent distinctes.

```mermaid
flowchart TD
  A[PubMed : veille] --> P[publications.csv : a_trier]
  C[ClinicalTrials.gov] --> P
  P --> T[Tri et lecture : étape manuelle ou agent externe]
  T --> S[Sous-table du type de publication]
  T --> L[publication_question.csv]
  I[Import de questions PICO] --> Q[questions.csv]
  Q --> O[Panel : rangement et liens thématiques]
  O --> Q
  O --> X[taxonomie.yaml et decisions.csv]
  L --> B[build.py : contrôle puis assemblage]
  Q --> B
  S --> B
  X --> B
  R[Paysage PubMed par question] --> B
  B --> D[docs : HTML, CSS, JS, atlas.js et atlas.json]
  D --> G[Commit et push sur main]
  G --> H[GitHub Pages]
```

### 1. Entrée des publications

- `scripts/veille_pubmed.py [jours=7]` collecte par défaut le pilote choc septique/SDRA défini dans `config/recherches.yaml`. `--global` ajoute la veille générale historique. Les blocs population/intervention sont composés une fois, les variantes peuvent hériter d'une question parent et les requêtes identiques sont mutualisées.
- Au premier passage, la période couvre 7 jours. Ensuite elle repart du **dernier succès PubMed moins 3 jours de recouvrement**, et non d'une fenêtre glissante qui pourrait perdre une période après un échec. La signature des stratégies sépare les points de reprise. Une recherche modifiée ouvre un nouveau point de reprise ; pour étendre l'historique, utiliser `--depuis` / `--jusqua`. Une exécution avec bornes explicites ne déplace pas le point de reprise automatique.
- Les recherches donnent des PMID ; leur union est dédoublonnée **avant** de télécharger les notices. Le client commun `lib_pubmed.py` récupère par lots de 200 les notices absentes ou périmées, via EFetch. Titre, auteurs, revue, année, DOI, résumé, MeSH, types et références aux corrections sont conservés avec le XML source. La vérification réutilise ces notices.
- Pagination ESearch par pages de 2 000, historique serveur pour stabiliser les pages quand disponible. Une plage de dates dépassant 10 000 résultats est divisée automatiquement ; au-delà de cette limite sur une seule journée, la recherche échoue explicitement. Les appariements et contrôles du rappel sont aussi groupés par lots de 200 PMID.
- `publications.csv` reçoit les nouveaux essais, revues et recommandations avec `statut_tri=a_trier`. Les DOI sont normalisés ; dédoublonnage par PMID **et** DOI. Les collisions entre identifiants arrêtent le dépôt pour examen. Les types incertains restent dans les notices et dans le rapport, sans type clinique inventé. Un appariement est une piste : il **ne crée pas** de lien scientifique dans `publication_question.csv`.
- Le rapport `content/veille/latest.json` indique les bornes, le périmètre, la couverture par question, les stratégies et les statistiques d'appels/cache. Le point de reprise est enregistré **après** écriture des publications et des rapports ; un échec ne l'avance pas. Les écritures déjà réussies sont rejouables grâce au dédoublonnage.
- `scripts/fetch_ct.py` cherche globalement des essais interventionnels adultes actifs, effectif prévu ≥ 300, sur une liste large de conditions de réanimation. Il dépose les NCT inconnus dans `publications.csv`, type `essai_en_cours`, à trier. Il actualise les faits de registre des lignes `essais.csv` déjà présentes, sans créer de PICO ou de lien vers les questions. Les notices collectées, même encore à trier, sont conservées dans `content/registre/latest.json`, indexées par NCT et utilisées lors du build.

**Améliorations appliquées :** ClinicalTrials.gov parcourt toutes les pages et relit aussi les NCT déjà connus, même terminés, suspendus ou sortis des critères de découverte. L'année des nouveaux essais provient de la date de début ; sans date, aucun millésime n'est inventé. Un article portant déjà un NCT évite l'ajout d'une entrée de registre en double. Les statuts terminés/suspendus/inconnus restent visibles dans les fiches mais ne comptent plus comme essais actifs. Une erreur réseau ou un NCT connu manquant interrompt la mise à jour avant écriture.

**Limites restantes :** la plupart des questions n’ont pas encore de stratégie ciblée et les stratégies du pilote ne sont pas validées ; l'interface et le rapport indiquent désormais la couverture de recherche. Les résultats sont appelés « non appariés » et non interprétés comme des trous de taxonomie. Il faut définir une stratégie clinique par question avant de qualifier l'exhaustivité. Le ciblage registre reste global et le seuil de 300 reste à adapter si des sujets rares sont ajoutés.

### 2. Vérification et tri scientifique

`verify_pubmed.py` récupère ensemble les notices des PMID à vérifier, en réutilisant le cache commun. Pour une ligne sans PMID, il cherche par titre et année ± 1, puis récupère les notices candidates en lot. Il exige l'identité du titre après normalisation de forme, une revue compatible, une année ± 1 et l'absence de contradiction avec un DOI déjà renseigné. Il complète les identifiants manquants et inscrit `verifie=oui` en cas de succès.

Les essais uniquement enregistrés (`essai_en_cours`) et les publications exclues sont ignorés par la vérification PubMed. Une correspondance d'identité ne constitue pas une validation scientifique ; des titres différents doivent être examinés plutôt qu'acceptés par simple proximité de revue et d'année. Les publications déjà vérifiées ne changent pas automatiquement de jugement ; `notices_pubmed.py` actualise néanmoins leurs notices retenues après 30 jours, y compris les informations sur les corrections d'articles anciens.

Le tri consiste ensuite à exclure avec un motif, ou retenir et renseigner la sous-table correspondante (`physio`, `observationnel`, `essais`, `revues`, `recos`). Le workflow `gerer_questions.py` propose les rattachements dans `liens_candidats.csv`. Un rattachement accepté dans `publication_question.csv` peut rester `etat_lien=a_evaluer`, sans sens ni rôle interprété. Le moteur ne remplace pas la lecture critique ; les noms `papers`, `guidelines` et `arbitre` désignent des rôles.

**Simplification conseillée :** vérifier l'identité au moment de l'import, réserver les appels suivants aux notices modifiées ; séparer le contrôle PubMed du contrôle registre. Une action de tri devrait enregistrer ensemble la sous-table et les liens, avec validation finale, plutôt que multiplier les éditions CSV isolées.

### 3. Ajout et organisation des questions

`ajouter_questions.py nouvelles.csv` importe un lot (une seule ligne suffit), contrôle les colonnes, identifiants et champs obligatoires, complète la date et contrôle la base. Si ce contrôle échoue, l'ajout est annulé. Une thématique vide signifie « à ranger ».

Par défaut, le script appelle ensuite `panel_agents.py --questions ID,ID --appliquer`, contrôle à nouveau le schéma, puis lance `build.py`. `--sans-panel` conserve l'ajout et la construction sans organiser les questions. Si le panel échoue, les questions ajoutées restent présentes, la commande renvoie son échec et la construction est interrompue. Les échecs du contrôle et du build sont également propagés.

Le panel exécute des appels Hermes sous trois consignes : Rassembleur, Délimiteur et Décomposeur. Par défaut chacun fait deux passages de propositions, puis les trois votent. L'unanimité adopte ; une majorité peut passer par conciliation et second vote. Les protections des décisions antérieures et les cas de nouvelles questions imposent des règles particulières : une nouvelle question doit être rangée, avec choix de secours et conflit à arbitrer si nécessaire. Les propositions isolées sont filtrées, sauf rangement obligatoire. Le panel peut modifier les questions, la taxonomie et le journal ; il conserve ses rapports et sa mémoire dans `data/propositions/`.

Les questions parent regroupent des variantes sur un seul niveau. Les thématiques provisoires deviennent actives à partir de trois questions rangées. Le domaine est déduit de la thématique de rangement ; il n'est pas saisi dans la table des questions.

**Simplification conseillée :** conserver l'import par lot et le journal, mais réserver le panel complet aux questions nouvelles ou aux conflits identifiés. Le second passage de propositions de chaque rôle et la revue générale répétée sont des coûts à mesurer avant de les rendre systématiques. Les votes multiples relèvent d'un choix méthodologique déjà documenté dans Obsidian ; ils n'ont pas été changés ici.

### Deux étapes regroupées : acquisition puis analyse clinique

La [pipeline détaillée](../08_Pipeline_complete.md) regroupe désormais **3 + 9** en une étape 3 « Recherche et enrichissement », puis **4 + 5** en une étape 4 « Analyse clinique commune ». Les anciens identifiants de nœuds restent stables.

Dans le parcours source, chaque publication est caractérisée une fois, puis son dossier est comparé à toutes ses questions candidates dans le même traitement. Les méthodes acquises pendant le tri sont partagées avec les lectures PICO. Le statut scientifique de la publication et la pertinence pour chaque question restent enregistrés séparément. Les contre-lectures sont conservées ; ce regroupement ne signifie pas un unique appel au modèle. La cascade générale conserve son arbitrage PICO, sans transformer le passage d’enrichissement `--all` en tri scientifique intégral.

### Enrichissement commun systématique

Depuis le 23 décembre 2026, les imports de sources, les imports de veille/registre/références et le lanceur général utilisent [enrichir_publications.py](../../scripts/enrichir_publications.py). Le traitement précède l’évaluation clinique du nouveau lot ; un passage `--all` de la collecte reprend aussi les publications déjà présentes, sans filtre de canal d’entrée ni de statut de tri.

- **Dossier de publication :** notice PubMed brute et XML, résumé, MeSH et types ; notice OpenAlex complète ; métadonnées Crossref ; méthodes ouvertes accessibles via Europe PMC/PMC. Les résumés OpenAlex/Crossref complètent les notices sans résumé PubMed.
- **Bibliométrie systématique :** OpenAlex (citations, percentile, FWCI, rétraction, signal de revue), iCite (RCR, APT, citants cliniques), Semantic Scholar (citations influentes), Crossref (mises à jour). Les réponses sources sont conservées, puis les champs disponibles alimentent `data/bibliometrie.csv`.
- **Graphe orienté :** références OpenAlex, Crossref et PubMed, plus citations contextualisées déjà importées. `content/citations/latest.json` relie les identifiants locaux par des preuves ; les références externes ou non résolues restent visibles dans le rapport et pourront être rapprochées lors des prochains imports.
- **Questions :** conservation des origines et bibliographies contextualisées ; propositions depuis une publication source ou une requête PubMed ciblée ; comparaison PICO sur les textes acquis. Les références d’une étude source peuvent fournir des candidats. La bibliographie globale d’une recommandation ou d’une revue n’est jamais distribuée à toutes ses questions. Une citation ne crée pas de lien clinique accepté.

Les dossiers sont dans `content/publications/publication_<empreinte>.json` ; le bilan est dans `content/publications/latest.json`. Les compteurs, métriques et liens de citation entre publications sont exportés dans les données du site par `build.py`. Les réponses brutes et textes ne sont pas copiés dans le site. L’interface ne propose pas encore de visualisation du graphe.

```bash
# Compléter toute la base existante, sans lancer de lecture par modèle
/usr/bin/python3 -B scripts/enrichir_publications.py --all

# Retraiter un lot explicite ; les données fraîches sont réutilisées
/usr/bin/python3 -B scripts/enrichir_publications.py ARMA-2000 PROSEVA-2013
```

« Systématique » signifie que chaque publication entre dans ce traitement. Cela ne garantit pas que chaque fournisseur possède toutes les données : textes fermés, références absentes, articles récents non indexés et métriques payantes restent des limites. Les états `disponible`, `absent`, `non_applicable`, `erreur` et `quarantaine` les distinguent. Les registres NCT ne sont pas assimilés à des articles publiés. Un fournisseur en échec est mis en temporisation pendant 60 secondes pour éviter de répéter la même panne sur tout le lot ; les succès en cache restent utilisables. Les erreurs d’une source n’effacent pas les données antérieures ; les dossiers partiels sont à nouveau éligibles après un jour, les autres après 30 jours, et `--force` ignore les caches. Les erreurs de fournisseur sont signalées sans bloquer les autres acquisitions ; une conclusion PICO peut donc encore rester indéterminée. La commande ne déclenche pas de collecte récursive de toute la littérature.

### 4. Enrichissements indépendants

| Script | Entrée | Sortie réelle | Utilité / simplification |
|---|---|---|---|
| `bibliometrie.py [pub_id ...]` | DOI/PMID | `bibliometrie.csv` | Sans cible : publications retenues absentes ou âgées de ≥90 jours. OpenAlex par 50 DOI, iCite par 200 PMID ; cache source 30 jours, partagé entre publications d'une même revue. Les anciennes métriques sont conservées si une source échoue. `--all` inclut la boîte d'entrée, `--force` ignore les caches. Les métriques sont exportées dans les données du site ; leur affichage reste à développer. |
| `paysage_pubmed.py [question_id ...]` | Stratégie effective et publications liées | `rappel`, `date_recherche`, `content/paysage/ID.json` | 21 comptages par **stratégie distincte**, puis rappel en lots. Cache paysage 30 jours, invalidé par requête, études connues, filtres ou année. Pas de faux rappel de 100 % sur une erreur réseau. |
| `notices_pubmed.py` | PMID des publications retenues | Cache partagé PubMed | Actualisation indépendante des dates d'entrée de veille. `--all`, `--max-age`, `--force` disponibles. Aucun jugement scientifique modifié. |
| `recherches.py` | Configuration, publications liées et requêtes | Contrôle local ou `content/recherches/latest.json` | Rapports de rappel sur les études connues, traduction PubMed, avertissements et échantillons de titres/résumés à relire. Aucune validation automatique. |
| `graphe_citations.py` | PMID donnés en arguments | `content/graphe_citations/prototype_DATE.json` | Prototype exploratoire OpenAlex, sans écriture dans les CSV ni restitution dans le site. Hors chemin de publication. |
| `extracteur_questions.py` | Texte source sans PICO explicite | Candidatures et résultats de test dans `data/propositions/` | Prototype, pas un import de production. Une formulation implicite n'est pas un fait extrait sans interprétation. |

**Correction faite ici :** les JSON du paysage PubMed étaient produits mais ignorés par `build.py`. La construction les reprend maintenant si leur requête correspond exactement à la requête actuelle. Un ancien résultat ne remplace donc pas une nouvelle stratégie de recherche.

### 5. Contrôle et construction du site

`schema_base.py --check` contrôle les en-têtes, champs obligatoires, valeurs autorisées, types des sous-tables, liens et taxonomie. Les contrôles renforcés vérifient aussi les clés uniques de chaque table, le couple publication–question, les PMID dupliqués, le registre des essais en cours, les références des revues, les recommandations remplacées et la méta-analyse de référence.

`build.py` commence désormais par ce contrôle et s'arrête si la base est invalide. Il lit les CSV et la taxonomie, écarte de la carte les questions à ranger, et sépare les questions avec publication des questions sans publication. Il assemble PICO, études, recommandations, essais en cours et journal en données destinées à l'interface. Les thématiques supprimées ou fusionnées restent en source pour l'historique mais sont retirées de la taxonomie publiée.

Il calcule également un statut indicatif depuis les scores existants, sans l'écrire dans les CSV : le site peut signaler un écart avec le statut enregistré. **Aucun script du dépôt n'attribue actuellement les scores ou le verdict à partir des études.** La règle de projet prévoit un arbitre, mais ce maillon reste externe ou à implémenter.

Sorties : copie de `src/index.html` et `src/app.{css,js}` vers `docs/`, puis `docs/data/atlas.json` et `atlas.js` avec les mêmes données. Le navigateur charge `atlas.js` ; le JSON est une sortie alternative. Le doublon permet l'ouverture locale sans serveur (`file://`) ; il est volontaire tant que cet usage est conservé.

**Simplification conseillée :** conserver un seul modèle de question à terme au lieu des deux formes « avec publication » et « proposition ». La transformation vers les noms historiques (`problematique`, `essais_cles`) ajoute une couche de compatibilité. Ne migrer ce contrat qu'avec le code de l'interface, pas par renommage isolé. Le chargement répétitif des mêmes CSV peut être remplacé par un chargement unique et des index en mémoire.

### 6. Collecte, diagnostic et publication

En local : ouvrir `docs/index.html`. En ligne : [ICU Atlas](https://comejaubert.github.io/icu-atlas/), avec GitHub Pages configuré pour `/docs` de `main` selon le projet. Un build local ne publie rien : les fichiers générés doivent être committés et poussés.

`collecte_hebdo.sh` est maintenant un wrapper minimal vers `scripts/collecte.py`. Le chemin du dépôt est dérivé du fichier ; la commande tourne au premier plan, ce qui donne au cron son véritable code de sortie. Elle enchaîne contrôle initial → contrôle des stratégies → veille → actualisation des notices retenues → vérification → registre → exploration des références (par défaut) → enrichissement commun systématique de toute la base → paysage (première semaine du mois ou `--paysage`) → gestion des questions/liens → build → diagnostic de la base. Tout échec interrompt la suite.

Un verrou commun `.atlas.lock` empêche les commandes coopérantes de lire/modifier la base pendant une autre opération. Les sous-processus autorisés héritent du verrou ; il est libéré à la fin ou après une erreur. Les principales commandes de collecte, édition, organisation, enrichissement et build utilisent ce même verrou. Ce mécanisme évite les collisions entre scripts ; il ne rend pas les modifications manuelles dans l'éditeur transactionnelles et ne restaure pas automatiquement les étapes déjà réussies après un échec ultérieur.

**Par défaut, aucun appel d'agent, commit ni push.** `--organiser` appelle le panel seulement s'il existe des questions à ranger (leurs identifiants lui sont donnés en priorité). Le script du panel garde ses règles et son contexte global. La publication se fait séparément après revue des changements ; la collecte ne stage plus de fichiers étrangers au travail.

```bash
# Collecter et reconstruire localement ; première semaine du mois : paysage avec cache
/usr/bin/python3 scripts/collecte.py --jours 7

# Actualiser aussi le paysage, ou organiser les nouvelles questions avec le panel
/usr/bin/python3 scripts/collecte.py --paysage
/usr/bin/python3 scripts/collecte.py --organiser

# Diagnostic local, sans appel réseau et sans modification des jugements
/usr/bin/python3 scripts/etat_base.py
/usr/bin/python3 scripts/etat_base.py --json
```

Le diagnostic liste les publications à trier, les publications retenues sans lien, les questions à ranger, celles sans requête, celles sans publication et les questions avec sources mais sans statut. Il prépare le travail restant ; il n'invente ni requête validée ni maturité. Les scores et verdicts nécessitent toujours une évaluation des publications. Le cron externe n'a pas été réactivé. L’exploration des bibliographies a été exécutée et importée à la demande de l’utilisateur ; la collecte générale PubMed/registre n’a pas été relancée.

## Recherches : configuration, qualité et caches

`config/recherches.yaml` contient trois blocs de configuration :

- `blocs` : expressions PubMed réutilisables (population, intervention, synonymes MeSH et texte libre).
- `thematiques` : recherches de découverte larges, actuellement sepsis/choc septique et SDRA. Elles n'imposent pas de filtre de plan d'étude ou d'âge, afin de conserver les candidats récents/non indexés et physiologiques ; le tri du bruit reste nécessaire.
- `questions` : listes de blocs combinés par AND, avec `validee: false` tant que leur performance n'a pas été examinée. Les synonymes d'un bloc sont combinés par OR.

La priorité d'une question est : **requête CSV explicite → configuration de la question → héritage du parent → pas de recherche ciblée**. La découverte thématique ne remplit pas artificiellement la requête d'une question. Les recherches initiales sont population + intervention ; comparateur et critère de jugement ne sont pas ajoutés systématiquement. Les liens vers des sources déjà connues servent au test de rappel, pas à restreindre la découverte à ces seules sources.

```bash
# Contrôle de configuration, sans réseau
/usr/bin/python3 scripts/recherches.py --check

# Évaluer le rappel connu et obtenir 10 premières notices récentes par stratégie
/usr/bin/python3 scripts/recherches.py --echantillon 10

# Après annotation manuelle de pertinent: true/false dans le rapport
/usr/bin/python3 scripts/recherches.py --evaluer content/recherches/latest.json

# Veille pilote ; ajouter --global pour le filet général
/usr/bin/python3 scripts/veille_pubmed.py

# Récupération historique explicite, sans déplacer le point de reprise automatique
/usr/bin/python3 scripts/veille_pubmed.py --depuis 2026-01-01 --jusqua 2026-01-31

# Actualisation des notices et bibliométrie des publications retenues
/usr/bin/python3 scripts/notices_pubmed.py
/usr/bin/python3 scripts/bibliometrie.py
```

Le rappel compare les résultats aux études liées déjà connues ; un rappel de 100 % ne démontre pas l'exhaustivité. Le rapport donne aussi un échantillon des premières notices des 31 derniers jours : annoter leur pertinence permet de calculer une précision **sur cet échantillon**, sans estimation représentative de tout le corpus. Les annotations partielles indiquent le nombre examiné. `--evaluer` ne change pas `validee` ; les stratégies restent à examiner et à versionner. Un nouveau rapport d'évaluation réseau remplace `latest.json` : archiver une copie annotée si elle doit être conservée.

| Données conservées localement | Durée / renouvellement |
|---|---|
| `.cache/pubmed/records/PMID.json` | Notice structurée et XML brut ; 30 jours par défaut. `--force` ou `--max-age 0` pour récupérer à nouveau. |
| `.cache/pubmed/queries/` et `counts/` | Résultats de recherche et comptages : 1 jour, clé incluant les termes et les bornes. |
| `.cache/pubmed/attempts/` | Dernier succès/échec de récupération ; une erreur n'est pas mise en cache comme une absence. |
| `.cache/veille/state.json` | Dernier succès par signature des recherches ; **à conserver entre les passages**. |
| `.cache/bibliometrie/responses/` | Réponses sources : 30 jours ; 404 conservées 1 jour. Une panne ne remplace pas un succès par une absence. |
| `.cache/bibliometrie/attempts/` | Suivi des enrichissements partiels ; nouvelle tentative après un jour, même si la ligne existe déjà. |
| `content/paysage/ID.json` | Vue par question, datée et reproductible ; 30 jours, invalidation sur changement de stratégie/références. |

`.cache/` est ignoré par Git. Une exécution sur un autre ordinateur ou un environnement éphémère doit préserver cet état par un volume persistant ou un artefact ; sinon le premier passage repart sur 7 jours. Ne pas supprimer l'état de reprise pour simplement vider les notices. Le XML source permet de relire la provenance ; le cache ne remplace pas les tables validées.

Configurer `NCBI_EMAIL` avec un contact réel ; `NCBI_API_KEY` est facultative. Le client espace les appels (~2,9/s sans clé, ~9/s avec clé), respecte les erreurs 429 et `Retry-After`, puis réessaie les erreurs réseau/serveur. `OPENALEX_API_KEY` est transmise si définie. Les clés ne sont enregistrées ni dans les caches ni dans les messages d'erreur. Il n'y a pas de contact fictif ajouté aux appels.

Le cache et la diminution des appels remplacent une parallélisation agressive. L’enrichissement commun, y compris la bibliométrie, est systématique ; `collecte.py --bibliometrie` reste accepté pour compatibilité. `enrichir_publications.py --all --force` force une réacquisition complète et ne constitue pas le fonctionnement normal.

## Recherche par bibliographies, jusqu’à trois niveaux

`collecter_references.py` complète la recherche par mots-clés en explorant les **références citées** (liens sortants). Ce parcours ne recherche pas les articles plus récents qui citent un travail. Les deux approches sont complémentaires : une bibliographie ne contient pas les publications parues après sa rédaction.

Les racines par défaut sont les recommandations et les revues **retenues** de la base. Le niveau 0 est la publication de départ ; ses références sont au niveau 1, leurs références au niveau 2, puis le dernier niveau est 3. Le parcours en largeur évite les cycles et dédoublonne les découvertes. Les racines, les nœuds, les arêtes et les niveaux permettent de retrouver le chemin de découverte d’une publication.

La priorité dépend du type : recommandations/revues, budget maximal de 3 ; études primaires et publications non classées, budget de 1 ; physiologie déjà identifiée, budget de 0 par défaut. Le budget restant diminue à chaque lien et est plafonné par le type rencontré : une branche primaire est donc raccourcie, même lorsqu’elle provient d’une revue. Une étude physiologique citée peut être récupérée, mais sa propre bibliographie n’est pas développée. Les publications exclues ne sont ni réimportées ni développées.

Pour les recommandations et les revues, la source est la liste complète fournie par OpenAlex (`/works/ID/references`), comprenant les références non appariées. Pour les études ordinaires, le parcours réutilise la liste `referenced_works` déjà récupérée avec leur notice : les références non appariées de ces études ne sont pas recherchées, ce qui limite les appels et est indiqué dans le rapport. Les DOI des lignes non appariées sont recherchés par lots. Si cette liste n’est pas disponible, le repli `referenced_works` est indiqué explicitement. Les références qui ne peuvent toujours pas être identifiées sont conservées dans le rapport, avec leur texte/DOI disponible ; elles ne sont pas assimilées à une absence de publication. Les notices disposant d’un PMID réutilisent le client PubMed et son cache.

Les références nouvelles ayant un DOI ou un PMID, un titre et une année entrent avec `source_entree=citations`, `statut_tri=a_trier` et `verifie=non`. Aucun sens de résultat ni lien scientifique vers une question n’est déduit du fait d’être cité. Si le type ne peut pas être déterminé, `type=non_classe` permet de garder la publication sans la qualifier arbitrairement d’essai, de physiologie ou d’observationnel. Le schéma interdit de retenir une publication encore non classée. Les références aux identifiants contradictoires sont mises à part dans le rapport (identifiants OpenAlex/PubMed conservés), sans import ni développement de leur branche. Une erreur réseau interrompt l’opération avant toute écriture dans les publications.

```bash
# Aperçu depuis les recommandations et revues retenues ; rapport sans ajout aux tables
/usr/bin/python3 scripts/collecter_references.py

# Ajouter les publications nouvelles à trier
/usr/bin/python3 scripts/collecter_references.py --appliquer

# Depuis une recommandation précise, avec un budget de 3 pour les études aussi
/usr/bin/python3 scripts/collecter_references.py ESICM-2023 --profondeur-etudes 3 --appliquer

# Exploration légère des bibliographies de physiologie si souhaitée
/usr/bin/python3 scripts/collecter_references.py --profondeur-physio 1

# La collecte de base explore maintenant les bibliographies
/usr/bin/python3 scripts/collecte.py

# Désactiver cette étape pour un passage ponctuel
/usr/bin/python3 scripts/collecte.py --sans-references
```

`collecte.py` exécute cette étape avec `--appliquer` par défaut, après les collectes et avant le passage commun sur toute la base et la construction du site. `--references` reste accepté pour compatibilité ; `--sans-references` permet de la désactiver pour un passage. Le cron externe n’est pas modifié par ce choix.

Les rapports sont conservés dans `content/references/DATE_HEURE.json`, plus `latest.json`. Ils indiquent les ajouts proposés/appliqués, les références non résolues, les identifiants absents d’OpenAlex et les raisons d’arrêt. Une limite explicite de **2 000 nœuds** par passage évite une expansion incontrôlée ; si atteinte, le rapport le signale et liste les nœuds différés. On peut relever cette limite avec `--max-noeuds`. Les caches sont réutilisés lors d’un nouveau passage, mais le rapport ne promet aucune exhaustivité si une limite ou une référence non résolue subsiste. Les publications déjà présentes sont reconnues par PMID/DOI et peuvent être traversées sans être ajoutées une seconde fois.

**Passage importé le 18 décembre 2026 :** 7 racines, 2 000 nœuds explorés, **1 945 publications nouvelles** ajoutées à trier. La base passe de 150 à 2 095 publications. Le plafond de nœuds a été atteint : 38 407 arrêts par limite ont été consignés (entrées d’arrêt, pas un nombre garanti de publications distinctes). Les 1 608 éléments non résolus comprennent 1 571 références non identifiées par OpenAlex, 30 notices sans identifiant/titre/année exploitable et 7 conflits d’identifiants. Le parcours a atteint le troisième niveau, mais reste partiel ; ce passage n’est pas une clôture exhaustive des bibliographies. Rapport : `content/references/20261218T110817925892.json`.

Cette méthode aide à retrouver les travaux fondateurs ou mal récupérés par les requêtes. Elle ne garantit pas de ne manquer aucune publication : listes incomplètes, références mal identifiées, accès aux sources et choix des racines restent des limites. Le [format des bibliographies OpenAlex](https://help.openalex.org/data/works/references/) décrit la différence entre références brutes et références appariées.

## Gestion des questions et des liens : cinq étapes implémentées

`gerer_questions.py` s’exécute par défaut dans `collecte.py`, avant le build, avec `--appliquer`. Il ne lance ni réseau ni modèle : il utilise les données déjà disponibles. Sans `--appliquer`, il écrit seulement un rapport d’aperçu. Le panel garde la responsabilité de l’organisation des nouvelles questions ; les décisions scientifiques ne sont pas déduites d’un vote de rangement.

1. **Consolidation.** Identifiants préservés, état éditorial explicite (`proposee`, `active`, `fusionnee`, `abandonnee`), `question_canonique` pour garder un ancien identifiant comme alias après fusion. Active signifie « décision suivie », sans certification clinique. Les 124 questions existantes ont été migrées vers cet état, indépendamment de leurs publications. Les groupes de PICO identiques sont rapportés, sans fusion automatique : le moteur distingue notamment une phase d’initiation d’une phase d’arrêt et reconnaît une famille parent–variantes déjà constituée. Une fusion explicite de variantes/parents est refusée tant que son organisation n’a pas été arbitrée.
2. **Publications candidates.** Un index de concepts FR/EN et des champs PICO structurés présélectionne les publications, puis classe les couples question–publication. `config/rapprochement.yaml` contient le vocabulaire initial, notamment du pilote vasopressine, curarisation, corticoïdes et SDRA. Jusqu’à 15 propositions par question et passage sont retenues, avec conservation de la mémoire antérieure. Le score classe les résultats ; ce n’est ni une confiance calibrée ni un niveau de preuve. Le graphe de citations ne devient pas automatiquement un lien clinique.
3. **Vérification PICO.** Chaque axe est marqué `confirme`, `compatible`, `different` ou `non_documente` ; les modèles non humains identifiés portent une réserve explicite. `confirme` exige l’égalité normalisée du champ structuré. Les simples mentions dans un titre/résumé ne dépassent pas `compatible`. Les preuves conservent le passage exact, le fichier, le champ et les positions dans le texte ; pour une étude observationnelle, le champ d’exposition est identifié. Le code détecte également une phase de décision non confirmée et bloque le rattachement automatique si le critère principal, lorsqu’il est spécifié par la question, est différent ou non documenté. L’absence de texte intégral, de comparateur ou de contexte demeure une limite visible.
4. **Rattachement distinct de l’interprétation.** Seul un PICO structuré confirmé sur tous les axes, pour une publication retenue et sans refus antérieur, peut être rattaché automatiquement. Le moteur revérifie les données actuelles avant cette action, sans faire confiance à un score édité dans le CSV. Le rattachement porte alors `etat_lien=a_evaluer`, `sens=indetermine`, `role=a_evaluer`. Sens, rôle et éventuel poids ne sont pas inventés. Le site sépare ces rattachements des études dont les résultats ont déjà été interprétés. Les 79 liens historiques et toutes leurs anciennes colonnes sont conservés ; l’état ajouté `interprete` décrit la présence de leurs jugements antérieurs, pas une nouvelle validation.
5. **Nouvelles questions après contrôle de nouveauté.** À partir d’un PICO structuré disponible, une publication sans lien peut produire une formulation candidate, avec passages sources. La comparaison aux questions existantes renvoie `doublon`, `variante`, `a_arbitrer` ou `nouvelle`. Seule une candidate réellement nouvelle peut être intégrée par décision explicite ; elle commence à l’état proposé, éventuellement « à ranger ». La comparaison est rejouée au moment de l’intégration pour éviter deux créations concurrentes au sein du même lot. Aucune question n’est inventée depuis un titre ou un résumé sans PICO structuré exploitable. Les formulations du prototype `extracteur_questions.py` restent expérimentales.

La mémoire des couples figure dans `data/liens_candidats.csv` : `propose`, `accepte`, `rejete`, `a_reexaminer`. Un refus exige une justification et n’est pas reproposé si la source, le PICO et la configuration n’ont pas changé. Un changement pertinent d’empreinte déclenche un réexamen en gardant la raison précédente. Un lien déjà accepté n’est jamais retiré par une nouvelle recherche de mots-clés. Les rapports versionnés `content/questions/DATE_HEURE.json` conservent les décisions et les modifications avant/après ; `latest.json` contient le dernier rapport. Les écritures de tables sont restaurées si le contrôle global échoue.

Les énoncés et les sources sont séparés : `enonces.csv` identifie les formulations d’un document ; `question_sources.csv` relie une question à plusieurs documents/énoncés. Les 39 formulations historiques ont été reprises avec une provenance explicite indiquant qu’il s’agit de textes locaux conservés, sans les présenter comme des citations littérales vérifiées dans les PDF. Plusieurs énoncés peuvent traiter le même couple publication–question.

```bash
# Migration d’un ancien checkout (idempotente) ; déjà exécutée sur cette base
/usr/bin/python3 scripts/migrer_questions.py

# Aperçu sur les quatre identifiants du pilote (trois décisions, dont une famille)
/usr/bin/python3 scripts/gerer_questions.py --pilote

# Persister les propositions et la provenance sur toutes les questions présentes
/usr/bin/python3 scripts/gerer_questions.py --appliquer

# Analyser une sélection et appliquer des décisions explicites
/usr/bin/python3 scripts/gerer_questions.py --questions SSC26-56,ATS24-01 --decisions decisions.json --appliquer
```

Le fichier de décisions est une **liste JSON** ; chaque action doit avoir une `justification` non vide :

| Action | Champs spécifiques | Résultat |
|---|---|---|
| `accepter` | `pub_id`, `question_id`, `pertinence` (`directe` ou `indirecte`) | Accepte un candidat sans attribuer un résultat. |
| `rejeter` | `pub_id`, `question_id` | Mémorise le refus d’un candidat ; refuse de supprimer un lien déjà accepté. |
| `retirer` | `pub_id`, `question_id` | Retrait explicite d’un lien accepté et mémorisation du refus. |
| `interpreter` | `pub_id`, `question_id`, `sens` (`pour`, `contre`, `neutre`), `role` | Enregistre un jugement explicite sur un lien déjà accepté. |
| `rattacher_enonce` | `pub_id`, `question_id`, `texte`, `localisation`, `provenance`, `pertinence` ; force/GRADE facultatifs | Ajoute un énoncé distinct et sa provenance, sans inventer le sens du résultat. |
| `etat_question` | `question_id`, `etat` (`active`, `proposee`, `abandonnee`) | Change l’état éditorial, pas la maturité. |
| `fusionner_question` | `question_id`, `cible` active | Conserve l’identifiant ancien comme alias ; les sources restent traçables. |
| `rejeter_question_candidate` | `candidat_id` | Mémorise le refus dans les propositions. |
| `integrer_question` | `candidat_id`, éventuellement `thematique` | Réexamine la nouveauté, puis crée une question proposée avec sa source. |

Les propositions de questions sont dans `data/propositions/questions_cliniques.json`. Le moteur n’oblige pas à créer des questions : actuellement les publications avec un PICO structuré sont déjà reliées, et les nouvelles notices n’ont pas encore ce PICO. Elles restent donc à examiner, plutôt que de produire artificiellement des centaines de questions.

**Test sur les données présentes :** 124 questions analysées ; 334 nouvelles pistes de rattachement, 39 énoncés et 153 références de provenance structurées. Les 79 liens historiques sont conservés, aucun lien scientifique supplémentaire n’a été accepté automatiquement. Les tests de non-régression retrouvent les correspondances documentaires VASST pour `SSC26-56`, ROSE et ACURASYS pour `ESICM23-8.1`, DEXA-ARDS pour `ATS24-01`. Cela teste le repérage et les passages, sans nouvelle lecture critique des résultats. Le contrôle de consolidation sépare correctement `SSC26-32` (débuter un antifongique) et `SSC26-38` (l’arrêter), malgré leur PICO historique identique ; la famille parent–variante de `ESICM23-9.2` n’est pas proposée comme doublon à fusionner.

**Limites du pilote :** la comparaison est déterministe et son dictionnaire est encore limité. Un vocabulaire compatible ne résout pas la posologie, le moment du traitement, les sous-groupes ou le contexte. Les résumés ne suffisent pas à attribuer un sens clinique ou la force d’une recommandation. Les questions hors des concepts configurés ne bénéficient pas encore du même repérage ; les liens historiques restent conservés. Les deux sens d’une décision (débuter/arrêter) doivent continuer à être distingués même si les champs PICO sont trop généraux.

Dans le site, « Question suivie » est indépendant de « Sans publication rattachée ». Les publications candidates et les énoncés apparaissent dans des sections repliables avec leur provenance ; les rattachements non interprétés sont séparés de l’histoire des preuves. Les questions fusionnées/abandonnées sortent de la carte et les anciens liens directs de questions fusionnées redirigent vers leur cible.

## Carte : fonctionnement et utilisation

La vue graphique suit trois colonnes : domaine → thématique → question. Une question a une thématique de rangement et peut en concerner plusieurs autres. Ouvrir une thématique montre ses questions rangées et liées. Les traits et pointillés distinguent les liens ; les questions sans publication restent repérables sans leur inventer une maturité. Une question parent se déplie pour montrer ses variantes.

Un clic sur une question ouvre sa fiche et isole les chemins qui y mènent. Un second clic ou le retour réaffiche les questions. Le survol souligne les liens. Sur petit écran, la carte devient des listes. Le mode « ✎ liens », ou ⌘/Ctrl-clic, sélectionne des objets pour modifier leur organisation : il reste distinct de la consultation.

### Améliorations appliquées

- Suppression du sélecteur de tags vide : le build ne fournit aucune propriété `themes` pour l'alimenter.
- Suppression du long mode d'emploi et des paragraphes de gouvernance répétés dans la page. Les sources et conflits effectifs restent consultables.
- Trois compteurs utiles : questions cliniques (variantes regroupées), questions avec publications, thématiques renseignées. Les autres indicateurs vides sont retirés.
- Paysage, maturité, alertes et frise masqués tant que leurs données utiles sont absentes ; la dernière veille conserve sa date. La fiche de détail est masquée à l'accueil, pour donner la largeur à la carte.
- Thématiques vides masquées par défaut, accessibles avec « Thématiques vides ».
- « Choisir des thématiques » permet de cocher deux, trois ou davantage de thèmes, y compris dans plusieurs domaines. La consultation affiche leur **union**, sans doublonner les questions communes. Des boutons permettent de retirer les thèmes un par un et de tout réafficher.
- Recherche dans toutes les questions, y compris sans publication, leurs identifiants, libellés de thématique et essais. La recherche retrouve aussi une variante sous son parent. Elle se combine avec le choix des thématiques.
- Pour une recherche ou un choix multiple : liste de résultats par pages de 25. Cocher les questions puis « Afficher les questions cochées » permet de ne garder que deux ou trois décisions. Cette sélection ne modifie aucun lien. Le retour aux résultats conserve les thématiques.
- Zone de carte à hauteur limitée avec défilement, pour éviter une page graphique démesurée.

La navigation graphique par domaine/thématique reste disponible. La liste de sélection multiple privilégie la lecture de plusieurs décisions ; elle ne dessine pas un second réseau dense. La liste des thèmes est regroupée par domaine ; une recherche dédiée aux options, un filtre intersection (« questions communes aux thèmes »), des favoris et une sélection persistante dans l'URL seraient les améliorations suivantes. Pour des milliers de questions, ajouter des index thème/question et une liste virtualisée ; la pagination actuelle limite déjà le nombre de résultats rendus.

### Modification des liens

Relier, dénouer, ranger ou créer une thématique produit des modifications stockées dans le navigateur (`localStorage`). Le site public et les CSV ne sont pas modifiés par ces gestes. Exporter le JSON, puis :

```bash
/usr/bin/python3 scripts/appliquer_modifications.py export.json
/usr/bin/python3 scripts/appliquer_modifications.py export.json --appliquer
/usr/bin/python3 scripts/build.py
```

Le premier appel montre l'aperçu. Les modifications appliquées sont historisées dans `decisions.csv`. Ce passage navigateur → export → application est la contrepartie du site statique ; pour une édition partagée immédiate, il faudrait une API et une gestion des droits. Supprimer simplement l'export ferait perdre la persistance dans la base.

## Tables : rangement et relations

Les fichiers sont des CSV UTF-8 séparés par `;`, avec `|` pour certaines listes. Il y a **13 tables principales**, plus la mémoire du panel dans `data/propositions/`. Le détail des colonnes se trouve dans `data/colonnes.md`, généré depuis `scripts/schema_base.py`.

| Table | Clé unique | Relation vers les autres données |
|---|---|---|
| `publications` | `pub_id` | Racine des publications ; DOI et PMID identifient les articles, NCT identifie un essai enregistré. |
| `physio` | `pub_id` | 0 ou 1 détail par publication de type physio. |
| `observationnel` | `pub_id` | 0 ou 1 détail par publication de type obs. |
| `essais` | `pub_id` | 0 ou 1 détail par publication de type essai ou essai en cours. |
| `revues` | `pub_id` | Détail d'une revue ; `etudes_incluses` référence d'autres `pub_id`. |
| `recos` | `pub_id` | Détail d'un document ; `remplace` référence le `pub_id` de la version précédente. |
| `bibliometrie` | `pub_id` | 0 ou 1 état bibliométrique par publication. |
| `liens_candidats` | **(`pub_id`, `question_id`)** | Pistes et décisions mémorisées, empreintes et preuves localisées. |
| `enonces` | `enonce_id` | Plusieurs énoncés d’une même publication, indépendants du couple publication–question. |
| `question_sources` | `source_id` | `question_id`, `pub_id`, éventuellement `enonce_id` : provenance multiple d’une décision. |
| `questions` | `question_id` | `thematique` et `thematiques_liees` → taxonomie ; `question_parent` → autre question ; `ma_reference` → publication de type revue. |
| `publication_question` | **(`pub_id`, `question_id`)** | Relation plusieurs-à-plusieurs ; sens, rôle et pertinence propres au couple. |
| `decisions` | `id` | `objet` détermine le sens de `objet_id` : question, thématique ou décision ; avant/après et conflits référencent ces objets selon l'action. |
| `propositions/memoire_panel` | Pas de clé primaire formalisée | Journal d'options et de votes ; rapprochement par scrutin, passage et objet, utilisé par le panel. |

La taxonomie utilise `domaines[].code` et `problematiques[].code`. L'appartenance thématique → domaine est portée par l'imbrication YAML. Ne pas recopier le domaine dans `questions.csv` évite des contradictions lors d'un rangement.

### Est-ce optimisé ?

**La séparation centrale est bonne pour cette taille de base** : une publication peut éclairer plusieurs questions sans être recopiée ; les caractéristiques propres au type sont séparées des jugements sur une décision clinique. Une grande table unique multiplierait les colonnes vides. Une sous-table vide comme `physio.csv` ne coûte pratiquement rien : la supprimer casserait le schéma sans simplifier la consultation.

Les limites concernent surtout l'intégrité, le modèle et les écritures concurrentes, plutôt que le volume actuel :

1. **Clés présentes, contraintes partielles.** Les CSV ne garantissent pas eux-mêmes les clés étrangères. Le contrôle renforcé traite les doublons et plusieurs références jusque-là non vérifiées ; le build le lance automatiquement. Il reste à typer les nombres/dates, normaliser les DOI et formaliser davantage le journal polymorphe.
2. **Listes dans les cellules.** `thematiques_liees` et `etudes_incluses` demandent du découpage de texte ; elles compliquent les jointures. Pour grandir : `question_thematique(question_id, thematique_id, role)` et `revue_etude(revue_pub_id, etude_pub_id)`, chacune avec clé composée. À ce stade, migrer tous les scripts uniquement pour cela aurait un coût supérieur au gain.
3. **Essai ≠ publication.** Le même NCT peut être cité par plusieurs articles : il ne faut pas imposer son unicité à tous les articles. La règle actuelle « un essai en cours devient une publication avec le même pub_id » gère mal protocole, résultats principaux et analyses secondaires. À terme : table `etudes(etude_id, registre)` reliée à `publications` ; les caractéristiques du protocole appartiennent à l'étude.
4. **Un résultat par publication.** Les colonnes d'effet actuelles ne représentent qu'un résultat principal ; plusieurs critères, sous-groupes ou comparaisons exigeraient une table `resultats(resultat_id, pub_id, critere, comparaison, effet...)`. Ne pas ajouter cette complexité avant de savoir quels résultats doivent être comparés.
5. **Énoncés multiples.** Désormais gérés par `enonces` et `question_sources`. La colonne historique `publication_question.enonce` reste compatible avec les fiches existantes ; les énoncés supplémentaires ne nécessitent plus de dupliquer le couple publication–question.
6. **Écriture de fichiers entiers.** `lib_notes.write_table` remplace atomiquement chaque CSV, mais ne verrouille pas le lot de tables : deux scripts peuvent perdre des modifications et une panne peut laisser un ensemble partiellement mis à jour. Le verrou commun impose désormais une exécution séquentielle des commandes ; envisager SQLite avec transactions et clés étrangères pour plusieurs utilisateurs ou automatisations concurrentes.
7. **Journal et données dérivées.** Conserver `decisions` et la mémoire protège les choix précédents ; ce ne sont pas des doublons de la base courante. Les comptes de domaines, liens entre thèmes et indicateurs doivent rester calculés. `age_ans` en bibliométrie est dérivable de l'année et de la date de mesure ; les métriques non alimentées peuvent rester hors interface tant que leur usage n'est pas défini.

**Suite proposée :** compléter le tri et les liens du pilote → définir les requêtes et l'arbitrage de maturité → mesurer l'usage de la carte → normaliser les relations multiples et migrer vers SQLite si la concurrence le justifie. Ni les données scientifiques ni les règles de vote n'ont été modifiées par cet audit.

## Commandes de travail et vérification

```bash
/usr/bin/python3 scripts/schema_base.py --check
/usr/bin/python3 scripts/build.py
/usr/bin/python3 -m unittest discover -s tests -v
node --check src/app.js
node tests/test_carte.cjs
```

Les tests Python vérifient aussi la mémoire des refus, les décisions explicites, la séparation rattachement/interprétation, les multiples énoncés, le contrôle des nouvelles questions, la phase début/arrêt, les passages exacts et les quatre publications du pilote. Ils vérifient les relations, la pagination et le découpage des plages, le parsing XML (y compris les DOI des références à ne pas confondre avec celui de l’article), les téléchargements partagés, les caches et erreurs HTTP, le regroupement des stratégies, les lots bibliométriques, le rappel, la précision annotée, les points de reprise et les verrous. Les appels réseau sont simulés : ils ne modifient pas les publications de production. Le test JavaScript vérifie la consultation sur les données générées, la recherche des variantes, les questions sans statut et la séparation des sélections. Il ne remplace pas une vérification visuelle dans un navigateur.

`docs/` est généré : modifier `src/`, `data/`, `config/` ou les scripts, puis reconstruire. Les changements de cet audit sont locaux ; aucun commit, push ou changement de cron n'est effectué automatiquement.

Les mécanismes de pagination et les limites PubMed suivent la [documentation ESearch du NCBI](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/). Les champs de registre et la pagination s'appuient sur l'[API ClinicalTrials.gov](https://clinicaltrials.gov/data-api/api).

Un test réseau optionnel et reproductible utilise uniquement des caches temporaires, sans modifier les tables :

```bash
/usr/bin/python3 tests/smoke_sources.py --bibliometrie
```

Il vérifie les six requêtes du pilote, une recherche par PMID, un téléchargement EFetch et sa réutilisation, puis deux publications par lot OpenAlex/iCite. Ces tests réels ont réussi pendant l'implémentation. Ils attestent du fonctionnement technique des API, pas de la validité scientifique des stratégies.

Documentation des sources : [EFetch et ESearch](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/), [quotas NCBI](https://www.ncbi.nlm.nih.gov/sites/books/NBK25497/), [filtres OpenAlex par identifiants](https://help.openalex.org/api/filtering/).

### Comparaison sémantique PICO et traitement des ambiguïtés

Le repérage déterministe précédent reste le premier filtre. `scripts/pico_semantique.py` ajoute une lecture du protocole par le service ChatGPT déjà configuré dans le profil Hermes `cartographe`. Il utilise une complétion structurée, sans boucle d’agent ni outils. Il transmet les formulations des questions et les extraits documentaires ; cette étape externe est désactivée par défaut. L’autorisation actuelle porte uniquement sur `GORDON-2016`, `ALHAZZANI-2013` et `CHAUDHURI-2021` : aucun passage sur tout le corpus n’a été lancé.

La séquence est : candidats non refusés → extraction du PICO de la publication → comparaison population/intervention/comparateur/critère/dose/moment → validation des citations → contre-lecture si le couple paraît rattachable → rattachement ou tâche de clarification. Un résultat clinique, le sens de l’effet et la maturité de la question ne sont jamais déduits de cette comparaison.

- Chaque axe équivalent, partiel ou différent exige une citation présente littéralement dans les extraits fournis. Une citation inventée, une réponse mal structurée ou une information obligatoire absente bloque l’action.
- Un comparateur différent écarte le couple. Un comparateur partiellement couvert ou non documenté reste ambigu. Les différences de dose, de moment ou de critère bloquent aussi le rattachement ; les axes explicitement renseignés dans la question ne peuvent pas être ignorés.
- Une population ou une intervention partiellement couverte peut donner un lien indirect si les restrictions sont explicites, les autres axes compatibles et les deux lectures concordantes. La contre-lecture cherche les divergences sans recevoir la première réponse. Les deux lectures utilisent le même modèle : leur accord et la présence de citations ne constituent pas une validation scientifique indépendante.
- Avec `--completer-ambigus`, les méthodes du texte ouvert sont cherchées via le PMCID connu : Europe PMC puis PMC/NCBI en secours. Seules les sections méthodologiques sont ajoutées, sans les références ni les résultats. Un échec réseau est signalé comme technique, jamais comme une absence de preuve. Pour une recommandation, fournir l’énoncé précis avec sa population et sa portée ; son résumé général ne suffit pas.
- Un extrait supplémentaire peut être déposé dans `data/textes/PUB_ID.txt`. Une nouvelle empreinte entraîne une nouvelle lecture. Au-delà de 100 000 caractères, le script demande une sélection de passages au lieu de tronquer silencieusement le document.

```bash
# Aperçu externe limité au pilote autorisé ; écrit un rapport, sans modifier les tables
/usr/bin/python3 scripts/pico_semantique.py \
  --publications GORDON-2016,ALHAZZANI-2013,CHAUDHURI-2021 \
  --limite 3 --completer-ambigus

# Même pilote, avec application des seuls rattachements concordants
/usr/bin/python3 scripts/pico_semantique.py \
  --publications GORDON-2016,ALHAZZANI-2013,CHAUDHURI-2021 \
  --limite 3 --completer-ambigus --appliquer

# Étape intégrée après la gestion déterministe des questions, avant le build ; mêmes trois publications
/usr/bin/python3 scripts/collecte.py --lecture-pico
```

Les réponses validées sont mises en cache par contenu et version du protocole dans `.cache/pico_semantique/`. Les méthodes ont un cache distinct, versionné avec le lecteur XML. Le lecteur nécessite l’installation Hermes locale existante et son authentification ; `PICO_PYTHON` permet de préciser son interpréteur. La collecte ordinaire fonctionne sans cette dépendance.

`content/pico/DATE_HEURE.json` et `latest.json` conservent les PICO extraits, citations, restrictions, désaccords, actions et erreurs. La liste `ambiguities` indique les axes à préciser et l’action suivante : obtenir le texte ou l’énoncé, ou examiner l’exclusion du couple. Un couple hors sujet n’est pas transformé en refus définitif sans décision explicite. Les rattachements concordants sont écrits dans les tables habituelles avec `etat_lien=a_evaluer`, sans interprétation des résultats. Les refus mémorisés restent exclus de la lecture automatique. Le site affiche le dernier pilote, daté, dans « Comparaisons PICO », séparément du classement lexical et des résultats interprétés. Il faut relancer le pilote après modification des questions ou des sources ; cet affichage est un rapport daté, pas un recalcul en direct.

Pour un cas ambigu : compléter d’abord le passage qui manque, relancer la comparaison, puis garder le couple en attente si le doute persiste. Une décision humaine peut accepter avec portée explicite, rejeter avec motif, ou corriger la question ; elle passe par le workflow `gerer_questions.py --decisions`. Accumuler les votes du même modèle ne remplace pas l’information documentaire manquante.
