# ICU Atlas

ICU Atlas relie les questions cliniques de réanimation adulte aux publications et recommandations qui les éclairent. La carte permet de parcourir les domaines, les thématiques et les questions, puis d'ouvrir une fiche avec son PICO et ses sources. La maturité d'une question et la certitude d'une recommandation sont deux informations distinctes.

**État vérifié dans ce dépôt le 18 décembre 2026 :** 150 publications (30 retenues, 120 à trier), 124 questions (dont 23 variantes), 79 liens publication–question, 130 décisions d'organisation. Parmi les questions, 39 ont au moins une publication liée, 85 n'en ont aucune. Aucune question n'a encore de statut de maturité ni de requête PubMed. La taxonomie publiée comporte 13 domaines et 92 thématiques. Ces nombres décrivent le dépôt local, pas nécessairement la version publique.

La collecte hebdomadaire est indiquée comme **en pause** dans la documentation du projet. Le dépôt contient toujours son script ; le code seul ne permet pas de confirmer l'état du cron Hermes extérieur au dépôt. La méthode et les décisions de conception font foi dans Obsidian : `ICU/03_PROJETS/ICU-APP/`.

## Pipeline réelle, étape par étape

Il n'existe pas encore une chaîne entièrement automatique qui transforme une publication collectée en question évaluée. La collecte, le tri scientifique, l'organisation et la publication du site sont des opérations distinctes.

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

- `scripts/veille_pubmed.py [jours=7]` interroge PubMed sur les entrées récentes en réanimation adulte, avec filtres de plan d'étude et exclusions. Il récupère les identifiants par pages de 2 000, puis les notices par lots de 200. Au-delà de la limite ESearch de 10 000 résultats, ou si une page est incomplète, il s’arrête explicitement pour demander une période plus courte, sans dépôt partiel. Pour chaque question ayant `pubmed_requete`, il croise la requête avec les nouveaux PMID par lots de 300.
- Il ajoute les publications nouvelles de type essai, revue ou recommandation à `publications.csv`, avec `statut_tri=a_trier`, dédoublonnage par PMID et identifiant lisible unique. Les types incertains sont signalés dans le rapport, sans ajout automatique. Il produit `content/veille/DATE.md` et `latest.json`. Un appariement dans ce rapport est une piste : il **ne crée pas** de ligne dans `publication_question.csv`.
- `scripts/fetch_ct.py` cherche globalement des essais interventionnels adultes actifs, effectif prévu ≥ 300, sur une liste large de conditions de réanimation. Il dépose les NCT inconnus dans `publications.csv`, type `essai_en_cours`, à trier. Il actualise les faits de registre des lignes `essais.csv` déjà présentes, sans créer de PICO ou de lien vers les questions. Les notices collectées, même encore à trier, sont conservées dans `content/registre/latest.json`, indexées par NCT et utilisées lors du build.

**Améliorations appliquées :** ClinicalTrials.gov parcourt toutes les pages et relit aussi les NCT déjà connus, même terminés, suspendus ou sortis des critères de découverte. L'année des nouveaux essais provient de la date de début ; sans date, aucun millésime n'est inventé. Un article portant déjà un NCT évite l'ajout d'une entrée de registre en double. Les statuts terminés/suspendus/inconnus restent visibles dans les fiches mais ne comptent plus comme essais actifs. Une erreur réseau ou un NCT connu manquant interrompt la mise à jour avant écriture.

**Limites restantes :** les 124 requêtes PubMed sont vides ; l'interface et le rapport indiquent désormais la couverture de recherche. Les résultats sont appelés « non appariés » et non interprétés comme des trous de taxonomie. Il faut définir une stratégie clinique par question avant de qualifier l'exhaustivité. Le ciblage registre reste global et le seuil de 300 reste à adapter si des sujets rares sont ajoutés.

### 2. Vérification et tri scientifique

`verify_pubmed.py` parcourt les lignes non vérifiées : lecture directe du PMID s'il existe, sinon recherche par titre et année. Il vérifie le titre (identité après normalisation de forme), la revue et l'année (± 1), récupère DOI/PMID et inscrit `verifie=oui` en cas de succès. La recherche par titre essaie aussi une fenêtre ± 2 ans, mais l'acceptation reste ± 1.

Les essais uniquement enregistrés (`essai_en_cours`) et les publications exclues sont ignorés par la vérification PubMed. Une correspondance d'identité ne constitue pas une validation scientifique ; des titres différents doivent être examinés plutôt qu'acceptés par simple proximité de revue et d'année. Les publications déjà vérifiées ne sont pas revérifiées automatiquement.

Le tri consiste ensuite à exclure avec un motif, ou retenir et renseigner la sous-table correspondante (`physio`, `observationnel`, `essais`, `revues`, `recos`). Il faut relier la publication à une ou plusieurs questions dans `publication_question`, avec sens, rôle et pertinence. Le dépôt ne fournit pas de script général réalisant cette lecture et ce jugement ; les noms `papers`, `guidelines` et `arbitre` désignent des rôles, pas une chaîne exécutable ici.

**Simplification conseillée :** vérifier l'identité au moment de l'import, réserver les appels suivants aux notices modifiées ; séparer le contrôle PubMed du contrôle registre. Une action de tri devrait enregistrer ensemble la sous-table et les liens, avec validation finale, plutôt que multiplier les éditions CSV isolées.

### 3. Ajout et organisation des questions

`ajouter_questions.py nouvelles.csv` importe un lot (une seule ligne suffit), contrôle les colonnes, identifiants et champs obligatoires, complète la date et contrôle la base. Si ce contrôle échoue, l'ajout est annulé. Une thématique vide signifie « à ranger ».

Par défaut, le script appelle ensuite `panel_agents.py --questions ID,ID --appliquer`, contrôle à nouveau le schéma, puis lance `build.py`. `--sans-panel` conserve l'ajout et la construction sans organiser les questions. Si le panel échoue, les questions ajoutées restent présentes, la commande renvoie son échec et la construction est interrompue. Les échecs du contrôle et du build sont également propagés.

Le panel exécute des appels Hermes sous trois consignes : Rassembleur, Délimiteur et Décomposeur. Par défaut chacun fait deux passages de propositions, puis les trois votent. L'unanimité adopte ; une majorité peut passer par conciliation et second vote. Les protections des décisions antérieures et les cas de nouvelles questions imposent des règles particulières : une nouvelle question doit être rangée, avec choix de secours et conflit à arbitrer si nécessaire. Les propositions isolées sont filtrées, sauf rangement obligatoire. Le panel peut modifier les questions, la taxonomie et le journal ; il conserve ses rapports et sa mémoire dans `data/propositions/`.

Les questions parent regroupent des variantes sur un seul niveau. Les thématiques provisoires deviennent actives à partir de trois questions rangées. Le domaine est déduit de la thématique de rangement ; il n'est pas saisi dans la table des questions.

**Simplification conseillée :** conserver l'import par lot et le journal, mais réserver le panel complet aux questions nouvelles ou aux conflits identifiés. Le second passage de propositions de chaque rôle et la revue générale répétée sont des coûts à mesurer avant de les rendre systématiques. Les votes multiples relèvent d'un choix méthodologique déjà documenté dans Obsidian ; ils n'ont pas été changés ici.

### 4. Enrichissements indépendants

| Script | Entrée | Sortie réelle | Utilité / simplification |
|---|---|---|---|
| `bibliometrie.py` | DOI/PMID des publications | `bibliometrie.csv`, parfois PMID complété | OpenAlex, iCite, Semantic Scholar et Crossref. Les métriques ne sont pas assemblées par `build.py` : lancer à la demande sur les publications retenues, plutôt que sur toute la boîte d'entrée. Plusieurs colonnes sont réservées à des sources ou calculs encore absents. |
| `paysage_pubmed.py [question_id ...]` | Requête de chaque question et publications liées | `rappel`, `date_recherche` dans questions ; `content/paysage/ID.json` | Environ 21 comptages par question (total, 5 types, 15 années), plus un contrôle par PMID connu. Sans requête : aucune recherche. Cache de 30 jours, invalidé par changement de requête, de PMID de référence, de filtres ou d’année ; `--force` recalcule. Un échec réseau arrête le calcul sans créer un faux rappel de 100 %. le rappel mesure la récupération d'études connues, pas toute l'exhaustivité du sujet. |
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

`collecte_hebdo.sh` est maintenant un wrapper minimal vers `scripts/collecte.py`. Le chemin du dépôt est dérivé du fichier ; la commande tourne au premier plan, ce qui donne au cron son véritable code de sortie. Elle enchaîne contrôle initial → veille → registre → paysage (première semaine du mois ou `--paysage`) → build → diagnostic de la base. Tout échec interrompt la suite.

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

Le diagnostic liste les publications à trier, les publications retenues sans lien, les questions à ranger, celles sans requête, celles sans publication et les questions avec sources mais sans statut. Il prépare le travail restant ; il n'invente ni requête validée ni maturité. Les scores et verdicts nécessitent toujours une évaluation des publications. Le cron externe n'a pas été réactivé et aucune collecte de production n'a été exécutée pendant ces changements.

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

Les fichiers sont des CSV UTF-8 séparés par `;`, avec `|` pour certaines listes. Il y a **10 tables principales**, plus la mémoire du panel dans `data/propositions/`. Le détail des colonnes se trouve dans `data/colonnes.md`, généré depuis `scripts/schema_base.py`.

| Table | Clé unique | Relation vers les autres données |
|---|---|---|
| `publications` | `pub_id` | Racine des publications ; DOI et PMID identifient les articles, NCT identifie un essai enregistré. |
| `physio` | `pub_id` | 0 ou 1 détail par publication de type physio. |
| `observationnel` | `pub_id` | 0 ou 1 détail par publication de type obs. |
| `essais` | `pub_id` | 0 ou 1 détail par publication de type essai ou essai en cours. |
| `revues` | `pub_id` | Détail d'une revue ; `etudes_incluses` référence d'autres `pub_id`. |
| `recos` | `pub_id` | Détail d'un document ; `remplace` référence le `pub_id` de la version précédente. |
| `bibliometrie` | `pub_id` | 0 ou 1 état bibliométrique par publication. |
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
5. **Énoncés multiples.** La clé du couple publication–question suppose un seul jugement et un seul énoncé par couple. Si une recommandation contient plusieurs énoncés distincts pour la même question, ajouter `enonce_id` et une table dédiée ; ne pas contourner le contrôle par des doublons.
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

Les tests Python vérifient les relations, la pagination des deux sources, l’actualisation d’un essai terminé, le cache et son invalidation, la vérification du titre, l’arrêt sur erreur et le verrou transmis aux sous-processus. Les appels réseau sont simulés : ils ne modifient pas les publications de production. Le test JavaScript vérifie la consultation sur les données générées, la recherche des variantes, les questions sans statut et la séparation des sélections. Il ne remplace pas une vérification visuelle dans un navigateur.

`docs/` est généré : modifier `src/`, `data/`, `config/` ou les scripts, puis reconstruire. Les changements de cet audit sont locaux ; aucun commit, push ou changement de cron n'est effectué automatiquement.

Les mécanismes de pagination et les limites PubMed suivent la [documentation ESearch du NCBI](https://www.ncbi.nlm.nih.gov/sites/books/NBK25499/). Les champs de registre et la pagination s'appuient sur l'[API ClinicalTrials.gov](https://clinicaltrials.gov/data-api/api).
