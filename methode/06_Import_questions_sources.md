> **Méthode historique.** Le parcours opérationnel actuel est décrit dans [07](07_Pipeline_autonome.md) et [08](08_Pipeline_complete.md). L’adaptateur `importer_source.py` reste utilisable en aperçu ; avec `--appliquer`, il dépose le travail puis appelle désormais le traitement commun. Les descriptions historiques « build seul sans évaluation » ci-dessous ne décrivent plus ce déclenchement.

# Import documentaire bas niveau

Le mode de production est désormais la [pipeline autonome](07_Pipeline_autonome.md). Les commandes et garanties ci-dessous décrivent l’import bas niveau et le premier test documentaire, antérieur à l’automatisation du tri.

Le document source fournit un ensemble d'énoncés, de formulations PICO et de références contextualisées. La veille et PubMed complètent ensuite les dossiers. La collecte historique et le rattachement général restent disponibles ; l'import d'une source ne lance pas un arbitrage sur toute la base.

## Exécution

```bash
# Aperçu local : aucun réseau, aucun CSV modifié
/usr/bin/python3 -B scripts/importer_source.py config/sources/ssc2026.json

# Recherche complémentaire bornée, puis import et reconstruction locale
/usr/bin/python3 -B scripts/collecte.py \
  --source config/sources/ssc2026.json --sources-seulement \
  --pubmed-sources-depuis 2025-01-01
```

Le texte intégral de test est conservé localement dans `.cache/sources/ssc2026.txt`, exclu de Git. Pour reproduire le test sur une autre machine, fournir ce même texte : le SHA-256 du manifeste doit correspondre. Un autre texte nécessite un nouveau manifeste et une vérification des sections et de la numérotation. Le rapport contient les passages utilisés et leur localisation ; il permet de revoir les candidats indépendamment de la présence du texte intégral.

`importer_source.py` accepte `--pubmed --depuis AAAA-MM-JJ --jusqua AAAA-MM-JJ`, `--appliquer` et `--rapport CHEMIN`. Le mode PubMed résout les références inconnues, exécute les stratégies effectives des seules questions importées, conserve les résultats nouveaux dans un rapport de tri. `--selection-pubmed fichier.json` importe une sélection explicite (`question_id` → liste de chaînes PMID) et prépare ses liens candidats ; `--importer-resultats-pubmed` permet un import complet explicite. Les résultats d'une recherche restent des candidats. L'import vérifie la base puis appelle le build ; il ne publie pas sur GitHub.

Pour rejouer la sélection du test (trois notices lues au stade du résumé, sans évaluation clinique définitive) :

```bash
/usr/bin/python3 -B scripts/importer_source.py config/sources/ssc2026.json \
  --pubmed --depuis 2025-01-01 --jusqua 2026-12-18 \
  --selection-pubmed config/sources/ssc2026_selection_pubmed.json --appliquer
```

La sélection retient une synthèse sur les cibles de perfusion périphérique, un essai pilote d'hydrocortisone et BICARICU-2. Pour ce dernier, la population ne se limite pas au choc septique : la pertinence pour SSC26-96 reste à évaluer. Les trois notices et leurs couples restent candidats. Un diagnostic de l'import massif écarté et de quatre notices aux DOI/PMID contradictoires est conservé dans `diagnostic_recherches_larges.json` ; ces notices n'ont pas été ajoutées.

## Contrat du manifeste

`config/sources/ssc2026.json` est un exemple complet :

- `source` : notice source déjà présente dans `publications`, chemin du texte, empreinte, URL, état de vérification de version et de correction ;
- `lot` : identifiant stable de l'import ;
- `adaptateur: ssc` : extraction des titres présents au sommaire, des énoncés numérotés et des citations entre crochets ; les nombres attendus sont obligatoirement contrôlés ;
- `rattachements` : numéro d'énoncé → liste d'identifiants de questions existantes ou nouvelles ; ce mapping explicite prime sur les provenances historiques ;
- `reprendre_provenance_existante` : réutiliser les correspondances documentées dans `question_sources.csv` ;
- `nouvelles_questions` : formulations éditoriales PICO complètes, numéros d'énoncés et validation de formulation explicite. Elles entrent avec `etat_question=proposee`, sans score ni maturité. Les comparateurs implicites sont des reformulations éditoriales, pas des citations de la recommandation.

Pour une revue, une synthèse SRLF, MIR ou un compte rendu, un adaptateur peut fournir directement `sections` et `references` sans `adaptateur: ssc`. Chaque section contient `titre`, `localisation`, `enonces` et `citations`. Un énoncé a `numero` et `preuve` ; une citation a `reference_id` et `preuve`. Chaque preuve porte `debut`, `fin`, `passage` (positions de caractères dans le texte) et éventuellement `ligne`. Ces extraits sont contrôlés contre le texte. Les références sont un dictionnaire indexé par leur identifiant, avec `titre`, `revue`, `annee` et `reference`. Ces autres formats disposent du contrat d'import ; leur extraction automatique depuis les sites, PDF ou vidéos n'est pas encore implémentée.

## Étapes et garanties

1. Vérifier l'empreinte et la structure. L'adaptateur SSC impose l'ordre et le nombre des énoncés et des références. Une citation orpheline interrompt l'import.
2. Reprendre les questions canoniques et les provenances. Une nouvelle formulation exige un PICO explicite et ne remplace aucune question existante. Les rapprochements sémantiques et les variantes restent à examiner lors de l'organisation ; seul un doublon PICO normalisé exact bloque automatiquement une création.
3. Conserver les énoncés littéraux et leurs sources. Les reformulations historiques sont conservées séparément des extraits de ce nouvel import. La force et la certitude ne sont pas inventées lorsque non extraites.
4. Résoudre chaque référence par titre normalisé exact, année à ±1 et même abréviation de revue. Les références non résolues restent visibles ; PubMed peut compléter l'identité. Les conflits DOI/PMID bloquent ou isolent les correspondances concernées, sans fusion approximative par titre.
5. Préparer les couples question–publication avec leurs citations localisées. Une section partagée porte explicitement `section_partagee`. Aucun rattachement à une question précise ne peut être considéré comme cliniquement validé du seul fait de cette proximité documentaire.
6. Compléter via les stratégies PubMed configurées ou explicites de chaque question. Conserver la période, la traduction PubMed, ses avertissements, les PMID et un échantillon de notices à relire. Les questions sans stratégie sont signalées. Le taux de récupération des citations du document n'est pas un rappel clinique : les références de section ne sont pas toutes pertinentes pour chaque question.
7. Écrire le lot sous verrou, avec restauration des CSV touchés si l'écriture ou le contrôle échoue. Reconstruire le site après succès. Si le build échoue après validation, le lot reste importé et l'erreur est propagée.
8. Relire les candidats, organiser les nouvelles questions et évaluer les études avec les outils existants. `gerer_questions.py` conserve les candidats marqués `source-question-v1:` au lieu de remplacer leurs preuves par un rapprochement lexical. Les décisions déjà enregistrées sont conservées ; les nouvelles preuves d'un couple déjà décidé sont dans le rapport pour revue.

L'import est rejouable : il n'ajoute pas une deuxième fois les mêmes questions, provenances ou couples. `publication_question.csv` n'est jamais écrit par cet import. Les résultats complémentaires sélectionnés ne déclenchent pas automatiquement les lectures externes et votes du rattachement général.

## Test SSC 2026

Le manifeste couvre les 129 énoncés et les 629 références du texte local. Les énoncés 16–20 sont affectés explicitement aux variantes de timing antibiotique ; l'énoncé 35 reçoit sa propre question. Les énoncés 114 et 118, identiques dans ce texte, partagent une question. Les questions nouvelles sont proposées et restent à ranger ; les variantes sepsis/SDRA et les comparateurs éditoriaux doivent être revus.

La notice publiée signale une correction (`42084789`, DOI `10.1007/s00134-026-08410-9`). L'identité du fichier local avec la version corrigée n'est pas certifiée : cette limite est enregistrée dans le manifeste et le rapport. Le test valide l'import de cette version figée, sans certifier la couverture clinique de la SSC.

Le bilan réel et les résultats des recherches sont dans `content/imports_sources/SSC2026/rapport.md` et `rapport.json`. Les tests automatisés couvrent extraction, pagination des références, portée partagée, identités ambiguës, refus mémorisés, rejouabilité, alias, erreurs réseau, rollback et orchestration.
