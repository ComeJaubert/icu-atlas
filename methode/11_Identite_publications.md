# Une œuvre, plusieurs éditions

Une recommandation publiée conjointement dans plusieurs revues ne représente
qu'une œuvre. Ses éditions gardent chacune leurs DOI, PMID, revue et notice
originale dans `content/publications/editions.json`. Les tables actives utilisent
un seul `pub_id`. La fiche du site expose les liens vers chaque édition.

`lib_identite_publications.reconcile` intervient à la sortie des imports et avant
les traitements communs, y compris après les recherches complémentaires. Il
regroupe les recommandations ayant exactement le même titre complet normalisé
(au moins 80 caractères), premier auteur et année, dans des revues différentes.
La normalisation porte uniquement sur la casse, les espaces et la ponctuation.
Une nouvelle année, un autre titre ou un autre auteur empêchent le rapprochement.
Les autres catégories de publication ne sont pas fusionnées automatiquement sur
ces seules métadonnées : elles peuvent correspondre à des travaux distincts.

La notice déjà retenue est prioritaire, puis la plus ancienne à statut égal.
Les rattachements, candidats et bibliographies utilisent l'identifiant commun.
Si une ligne existe déjà pour cet identifiant et cette question, son
interprétation est conservée ; les lignes secondaires sont archivées dans le
registre avant toute réécriture, avec leurs preuves et décisions originales.
Les dossiers acquis et les historiques originaux restent sur disque.

Les adaptateurs PubMed et OpenAlex consultent tous les identifiants d'édition.
Une édition connue ne crée donc ni nouvelle notice, ni nouvelle identité de
traitement. La file de travail suit aussi les alias et les anciens identifiants
restent réservés lors de la création de nouveaux `pub_id`.

Une synthèse valide peut garder son résultat si seules les lignes candidates ou
les rattachements en conflit changent : son texte justificatif, les publications,
les décisions retenues, les sources et la question doivent rester strictement
identiques. Toute autre modification conserve le mécanisme de péremption normal.
L'ancienne synthèse est archivée avant migration de son empreinte.
