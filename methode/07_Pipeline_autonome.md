# Pipeline autonome — parcours commun

Le parcours actuel comporte **quatre phases** : importer, compléter les dossiers, analyser les publications et leurs rattachements, puis synthétiser et construire le site. Les imports source et veille n’ont plus leurs propres cascades d’analyse.

[Diagrammes détaillés et identifiants](08_Pipeline_complete.md) · [README](../README.md).

## Commandes principales

```bash
/usr/bin/python3 -B scripts/collecte.py
/usr/bin/python3 -B scripts/collecte.py --sources-seulement
/usr/bin/python3 -B scripts/collecte.py --sans-sources --global
/usr/bin/python3 -B scripts/pipeline_source.py config/sources/ssc2026.json
/usr/bin/python3 -B scripts/traiter_lot.py
```

`collecte.py` prend le verrou, contrôle la base et lance les adaptateurs en mode différé. `pipeline_source.py --import-seulement` extrait questions, énoncés et bibliographie puis dépose le travail. Les imports PubMed, registre et références ajoutent leurs publications et provenances à la même file.

[traiter_lot.py](../scripts/traiter_lot.py) complète ensuite les stratégies et recherches source, acquiert et vérifie les dossiers, collecte systématiquement la bibliométrie et réconcilie le graphe. Le mode `--actualiser-base` vérifie également les dossiers absents ou périmés de la base ; le lanceur général l’utilise par défaut. Les notices déjà fraîches sont réutilisées.

Le rangement et la stratégie ne sont demandés que lorsqu’ils manquent. Une proposition initiale est utilisée ; les vues supplémentaires sont réservées à un nouveau rangement explicitement incertain. La fenêtre PubMed source par défaut va du 1er janvier de l’année précédente au jour du passage. `--depuis` / `--jusqua` permettent un historique explicite.

Le moteur unique `analyse_lot` caractérise chaque publication puis compare les questions candidates, avec les contrôles et contre-lectures existants. Les méthodes ne sont plus téléchargées à l’intérieur de cette phase. Les empreintes des entrées évitent de relire les faits indéterminés inchangés et permettent de réexaminer des décisions automatiques sur document nouveau. Les décisions explicites et les refus non suivis par cette mémoire restent conservés.

La synthèse de [dossiers_questions.py](../scripts/dossiers_questions.py) est désormais consommatrice des données, sans acquisition, tri ni arbitrage. Elle produit une synthèse avec citations, limites et contre-lecture, ou réutilise la version valide inchangée. Aucun score de maturité n’est inventé.

Un seul build final est effectué par défaut. `--apercu-documentaire` ajoute explicitement un aperçu avant les lectures. La bibliographie citée reste visible après un rejet clinique. Ouvrir une fiche ne déclenche aucun traitement.

## État et reprise

- `content/rattachements/lots_en_attente.json` conserve publications, questions et chemins de travaux source.
- `content/automatique/<lot>/importation.json` décrit les imports et recherches complémentaires à terminer.
- `content/traitements/etat.json` décrit la phase commune, les erreurs et le bilan.
- `content/analyses/` mémorise les entrées des évaluations et les décisions automatiques.
- `content/dossiers_questions/` conserve les synthèses et rapports lisibles.

La file est acquittée uniquement après succès de la synthèse et du build. En cas d’échec, `traiter_lot.py` reprend le même travail en réutilisant les dossiers inchangés. Les publications validées restent conservées. La commande source garde ses reprises temporisées bornées à trois tentatives par défaut. La planification externe, le commit et le push restent séparés et n’ont pas été activés par cette refonte.

## Tests et limites

Le test historique SSC26-96 (`content/automatique/SSC2026_test_bicarbonate/`) porte sur une question, pas sur toute la SSC. Il précède la refonte de l’orchestration et n’est pas une validation de toute la nouvelle chaîne. Les tests isolés du parcours commun vérifient l’ordre des phases, la reprise, les caches, l’analyse par publication, les décisions par question et l’absence d’effets de bord de la synthèse.

L’expérience [evaluer_lecture_groupee.py](../scripts/evaluer_lecture_groupee.py) compare une lecture initiale combinée des faits/PICO aux décisions historiques sans les appliquer. Ses contrats sont testés localement. Le test réel du lecteur externe a été bloqué par la revue automatique d’autorisation ; le protocole de production conserve donc ses contre-lectures.

MIR authentifié, replays et découverte systématique des ressources SRLF/SFAR restent à implémenter. Les données inaccessibles et les incertitudes restent explicites ; l’acquisition ne garantit ni exhaustivité historique ni PICO toujours complet.
