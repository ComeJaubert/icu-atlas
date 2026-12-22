# Pipeline autonome

La commande de collecte utilise désormais `pipeline_source.py` pour les sources déclarées dans `config/sources_automatiques.json`. Aucune sélection de PMID, validation de formulaire ou opération de rangement n'est demandée pendant le traitement.

```bash
# Traiter toutes les sources configurées, sans lancer en plus la veille générale
/usr/bin/python3 -B scripts/collecte.py --sources-seulement

# Traiter une source supplémentaire, jusqu'au build
/usr/bin/python3 -B scripts/collecte.py --source config/sources/ssc2026.json --sources-seulement

# Exécution directe, par défaut sur toutes les questions de la source
/usr/bin/python3 -B scripts/pipeline_source.py config/sources/ssc2026.json
```

La fenêtre PubMed par défaut va du 1er janvier de l'année précédente au jour du passage. `--depuis` / `--jusqua` sur `pipeline_source.py`, ou `--pubmed-sources-depuis` sur la collecte, permettent une reprise historique explicite. Le rapport donne les bornes : le traitement automatique ne constitue pas une garantie d'exhaustivité historique.

## Étapes automatiques

1. Lire le texte local, ou récupérer l'URL publique configurée si le cache manque (texte, HTML ou PDF). Le document source doit avoir sa notice dans la base. L'empreinte configurée protège contre un changement silencieux de version. Les sources payantes exigent un accès configuré ou un document disponible ; la pipeline ne contourne pas les accès.
2. Extraire les décisions et les références. L'adaptateur SSC contrôle la numérotation complète. Pour un texte libre sans sections préparées, le lecteur repère les décisions et les citations par fenêtres avec recouvrement, en vérifiant leurs extraits exacts. L'acquisition des replays vidéo et l'authentification MIR ne sont pas des connecteurs implémentés ici.
3. Retrouver les questions existantes à partir des provenances précises. Une provenance d'énoncé précis prime sur une ancienne plage d'énoncés. Pour les décisions absentes, formuler un PICO sourcé et le contre-lire ; un comparateur reconstruit est explicitement signalé. Les entrées `nouvelles_questions` préparées à la main ne sont pas une dépendance du mode autonome. Un désaccord persistant de formulation est enregistré comme indéterminé, sans demande d'approbation.
4. Pour chaque question sans rangement ou sans recherche, effectuer trois lectures directes de l'organisation (Rassembleur, Délimiteur, Décomposeur), choisir la majorité puis le Délimiteur en secours, et journaliser le rangement. Les rangements existants sont conservés. Une question proposée rangée devient active, sans certification clinique ni score de maturité. Les requêtes manquantes sont générées avec synonymes MeSH et texte libre. Les avertissements PubMed déclenchent une correction et un nouvel essai.
5. Interroger PubMed pour toutes les questions du périmètre, importer automatiquement les résultats ciblés et leurs candidats. Les doublons sont évités et les collisions DOI/PMID isolées. Les résultats n'ont pas besoin d'un fichier de sélection.
6. Présélectionner tous les couples par lots : deux lectures indépendantes doivent citer une contradiction clinique exacte et s'accorder sur son axe pour écarter un couple. Les informations manquantes et les preuves indirectes possibles poursuivent la lecture complète. Aucun résultat n'est retenu sur une simple proximité de mots.
7. Lire les publications restantes, extraire leurs faits dans les sous-tables, contre-lire les faits, rechercher les méthodes ouvertes si nécessaire, puis appliquer le moteur de rattachement avec lecture, contre-lecture et panel existants. Une notice à trier peut devenir retenue, exclue ou `indetermine`. Ce dernier état signifie que le traitement automatique a été exécuté mais que les faits ne permettent pas une classification complète. Aucun champ obligatoire ni score méthodologique n'est inventé pour le faire disparaître.
8. Persister sous verrou, contrôler la base, reconstruire le site et produire un rapport. Les écritures invalides sont restaurées, y compris les mutations en mémoire d'un résultat échoué. Les lectures validées sont mises en cache par contenu et les décisions déjà appliquées sont conservées lors des reprises. Les appels au lecteur sont limités à deux simultanés ; les erreurs de connexion et les réponses mal formées font l’objet de reprises temporisées. Le lot complet est repris automatiquement jusqu’à trois fois par défaut (`--tentatives`).

L'acceptation d'un rattachement porte sur la pertinence pour la question. Elle ne constitue pas automatiquement une interprétation du sens de l'effet, une évaluation complète du risque de biais ou une attribution de maturité de la question. Les statuts scientifiques inconnus restent inconnus.

## Bibliographie visible avant l’évaluation

Les références identifiées dans l’argumentaire d’une question sont conservées dans `bibliographie_question.csv`, avec le document citant et ses passages exacts. Cette relation documentaire n’a pas à attendre une décision de pertinence clinique. Elle est conservée après acceptation, rejet ou indétermination, y compris si la publication est exclue du corpus.

Le site affiche cette bibliographie dès l’import. La fiche de `SSC26-42` comporte ainsi ses 16 références identifiées, avec provenance et état d’évaluation ; elles ne sont pas dupliquées en candidats. La classification clinique dans `publication_question.csv` reste distincte.

La pipeline construit le site après l’import documentaire, après le rangement, puis après l’évaluation. L’enrichissement des liens est déclenché par le traitement de la source dans `pipeline_source.py` ou `collecte.py`, pas par l’ouverture d’une fiche. Le cron reste indiqué en pause.

## État et reprise

Les résultats sont dans `content/automatique/<lot>/` :

- `etat.json` : phase, périmètre, progression, erreurs et nombre de couples restants ;
- `manifeste_automatique.json` : formulations et correspondances réellement utilisées ;
- `organisation_requetes.json` : votes, raisons et stratégies ;
- `pubmed.json` et `recherches_progressives.json` : résultats, bornes et quarantaines ;
- `preselection.json` : rejets concordants avec leurs citations ;
- `analyses/` : tri et lectures détaillées ;
- `tentatives/` : états des passages précédents ;
- `rapport.md` : bilan du passage terminé.

Une erreur technique n'est pas une décision clinique. Après les tentatives automatiques, elle laisse le passage `a_reprendre`, avec sortie non nulle ; la prochaine collecte rejoue les dossiers encore non décidés. Un état `termine` signifie que tous les couples sélectionnés ont reçu une issue, même si certaines sont indéterminées. Les réponses JSON rejetées sont conservées dans le cache de diagnostic.

Le code ne lance aucun agent autonome avec outils : le lecteur configuré effectue des complétions structurées sans outils. Le modèle et l'authentification proviennent du profil Hermes existant. Le réseau et ce lecteur doivent être disponibles.

## Test réel SSC

Le test de fonctionnement réel utilise l'ensemble de la recherche de la question `SSC26-96`, du 1er janvier 2025 au 18 décembre 2026, sans sélection de PMID :

```bash
/usr/bin/python3 -B scripts/pipeline_source.py config/sources/ssc2026.json \
  --questions SSC26-96 --depuis 2025-01-01 --jusqua 2026-12-18 \
  --workers 8 --rapport content/automatique/SSC2026_test_bicarbonate
```

`--questions` borne explicitement ce test ; il n'existe aucun plafond caché en production. Ce test n'est pas un passage autonome sur les 116 questions SSC. Les tests isolés exercent également une source nouvelle sans PICO préparé, la génération des requêtes, le traitement de tous les résultats, le rejet des citations invalides, les réparations, la reprise et la reconstruction.

Le déclenchement périodique externe reste distinct de l'exécution autonome de la chaîne. Le cron Hermes précédemment indiqué en pause n'est pas réactivé par ces changements. Aucun commit ni push automatique n'est exécuté.
