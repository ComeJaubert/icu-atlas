# Consultation d’une question

La fiche suit le même ordre pour une question documentée, une question proposée ou une question
sans résultat interprété : origine et PICO, état documentaire, recommandations, synthèse, publications.
La navigation permet d’atteindre directement ces sections et d’agrandir la fiche sur ordinateur.

Les recommandations présentent leur contenu et leur origine. L’énoncé exact et les propos reformulés
par la synthèse sont distingués. La force, la certitude et la position explicite sont séparées.
Une publication utilisée comme origine d’une question n’est pas automatiquement une recommandation.

## Publications

Trois vues partagent les filtres et la sélection d’une publication :

- **Frise** : année de publication et lignes par type. Elle n’attend pas une interprétation des résultats.
  Les revues restent nommées « revues » tant que leur sous-type n’est pas documenté. L’effectif connu
  module la taille des études primaires ; les années absentes apparaissent séparément.
- **Citations** : liens orientés du citant vers le cité, exclusivement issus des données collectées.
  Un lien sélectionné affiche sa provenance et les passages disponibles. Une citation ne démontre
  ni soutien, ni contradiction, ni inclusion dans une méta-analyse.
- **Liste** : alternative textuelle, paginée, avec année, type et état pour la question.

La vue initiale comprend les publications évaluées et les sources. Le corpus repéré donne aussi
accès aux candidates. Les rejets restent consultables dans les décisions détaillées ; ils ne font
pas disparaître la citation d’une source. Les filtres de type et d’année s’appliquent au corpus affiché.

Les voisins d’une publication peuvent être explorés dans le graphe : références, articles citants
collectés ou les deux. Cette exploration ne change aucune appartenance clinique. Les voisins restent
identifiés comme extérieurs au corpus. Les grands graphes sont paginés par 25 nœuds au maximum,
avec décompte explicite et conservation du nœud sélectionné. La couverture et les références non
résolues sont indiquées pour la **base entière**, sans leur attribuer un périmètre par question.

La fiche de publication rassemble métadonnées, documents sources, PICO de l’étude lorsqu’il est
structuré, résultats et limites de la synthèse actuelle, justification du rattachement et bibliométrie
disponible. Un champ absent reste inconnu. Une synthèse périmée n’alimente pas les résultats affichés.

## Implémentation et vérifications

`scripts/lib_vue_question.py` construit le catalogue des publications et les projections par question.
`scripts/build.py` les publie avec le graphe et ses provenances. `src/question.js` gère les vues et
les interactions, sans bibliothèque externe ni appel réseau pendant la consultation.

```bash
/usr/bin/python3 -B scripts/build.py
/usr/bin/python3 -B -m unittest discover -s tests -p 'test_vue_question.py'
node tests/test_carte.cjs
node tests/test_question.cjs
```

`tests/test_question_browser.cjs` vérifie aussi le clavier, la sélection commune, les filtres et le
mobile dans un Chrome temporaire disposant d’un port DevTools local (9338 par défaut,
configurable avec `ATLAS_CHROME_PORT`). Il utilise uniquement les API standard de Node.
