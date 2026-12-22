# Pipeline complète — état du code au 22 décembre 2026

Ce schéma décrit les chemins implémentés, pas une attestation qu’ils ont tous été exécutés. La source actuellement configurée est la SSC 2026 ; le test autonome clinique complet porte sur SSC26-96. La planification externe reste indiquée en pause.

Les flèches pleines représentent les enchaînements ; les pointillés, les échanges de données, les dépendances et les extensions explicitement signalées. Bleu : relations documentaires et visibilité de la bibliographie. Rose : incertitudes ou incidents. Orange : composants non branchés, limites et opérations distinctes.

Le mode direct `pipeline_source.py` termine après sa source. Dans la collecte, la fin d’une source conduit à la source suivante puis, sauf `--sources-seulement`, à la collecte générale. Les cascades déclenchées par les imports généraux s’exécutent avant que la collecte poursuive son étape suivante.

```mermaid
flowchart TB
  subgraph START["1 · Déclenchement et périmètre"]
    CMD["collecte.py<br/>Lancement explicite de la collecte"]
    CRON["Planification externe<br/>Indiquée en pause ; non réactivée"]
    DIRECT["pipeline_source.py MANIFESTE<br/>Source seule ; écritures et évaluation automatiques"]
    DOCONLY["importer_source.py --appliquer<br/>Outil documentaire bas niveau<br/>Import et build, sans évaluation clinique"]
    LOCK["Verrou .atlas.lock<br/>Contrôle initial du schéma pour la collecte"]
    MODE{"Sources activées ?"}
    CONFIG["sources_automatiques.json ou --source<br/>Actuellement : SSC 2026 seulement"]
    CRON -. "Déclencheur possible si réactivé" .-> CMD
    CMD --> LOCK --> MODE
    MODE -->|Oui| CONFIG
    DIRECT --> INPUT
    CONFIG --> INPUT
  end

  subgraph INPUTS["2 · Documents et sources disponibles"]
    INPUT["Notice de la source déjà dans la base<br/>Manifeste : identité, texte, version, paramètres"]
    TEXT["Texte local ; sinon URL publique<br/>Lecture de texte, HTML ou PDF disponible"]
    VERSION["Contrôle de l’empreinte et de la structure<br/>SSC configurée : 129 énoncés et 629 références"]
    FUTURE["À brancher : découverte automatique SRLF / SFAR<br/>Authentification MIR ; acquisition des replays<br/>Veille par liste de journaux prioritaires"]
    HIST["Imports antérieurs déjà présents<br/>ESICM 2023 · ATS 2024 · RFE SRLF 2019<br/>Questions, variantes et publications historiques"]
    INPUT --> TEXT --> VERSION
    FUTURE -. "Intégration future" .-> INPUT
    HIST -. "Données existantes" .-> DQ
  end

  subgraph EXTRACT["3 · Questions et bibliographie de la source"]
    EX["Extraction des décisions, énoncés et références<br/>Adaptateur SSC ou extraction de texte libre<br/>Passages exacts et positions conservés"]
    MATCH{"Question existante retrouvée<br/>par provenance ou rapprochement PICO ?"}
    REUSE["Réutiliser l’identifiant canonique<br/>Conserver la provenance du nouvel énoncé"]
    FORM["Formuler le PICO manquant<br/>Signaler le comparateur implicite<br/>Contrôler les citations et contre-lire"]
    FORMOK{"Formulation suffisamment fondée<br/>après les tentatives de révision ?"}
    NEWQ["Créer une question proposée<br/>Sans score de maturité ni verdict"]
    UNCQ["Formulation indéterminée signalée<br/>Aucune question inventée"]
    RESOLVE["Identifier les références : base puis PubMed<br/>Titre normalisé exact, revue, année ±1<br/>Conserver les références non résolues dans le rapport"]
    BIB["Enregistrer la citation pour cette question<br/>Document citant, section, énoncé, référence, passage<br/>Conserver la portée des sections partagées"]
    SEED["Créer les couples cliniques proposés si nécessaires<br/>Préserver les décisions déjà enregistrées"]
    EARLY["Contrôle des tables puis premier build<br/>Bibliographie visible pour les questions déjà rangées"]
    VERSION --> EX
    EX --> MATCH
    MATCH -->|Oui| REUSE
    MATCH -->|Non| FORM --> FORMOK
    FORMOK -->|Oui| NEWQ
    FORMOK -->|Non| UNCQ
    EX --> RESOLVE
    REUSE --> BIB
    NEWQ --> BIB
    RESOLVE --> BIB
    BIB --> SEED --> EARLY
    BIB -. "Lien documentaire immédiat" .-> DBIB
    REUSE -.-> DORIGIN
    NEWQ -.-> DQ
    REUSE -.-> DQ
    EX -.-> DORIGIN
    RESOLVE -.-> DPUB
    SEED -.-> DCAND
    UNCQ -.-> REPORT
  end

  subgraph ORGANIZE["4 · Rangement et stratégies de recherche"]
    ORG["Pour les questions sans rangement ou sans requête<br/>Lectures Rassembleur, Délimiteur et Décomposeur<br/>Rangement parmi les thématiques existantes"]
    VOTE["Choix majoritaire ; Délimiteur en secours<br/>Journaliser les votes et les désaccords<br/>Question proposée rangée : devient active"]
    QUERY["Réutiliser la stratégie effective<br/>Priorité : requête CSV, configuration, parent<br/>Générer une requête manquante : MeSH et texte libre"]
    ORGBUILD["Deuxième build<br/>Questions nouvellement rangées visibles<br/>avec leur bibliographie, avant les lectures longues"]
    EARLY --> ORG --> VOTE --> QUERY --> ORGBUILD
    VOTE -.-> DQ
    VOTE -.-> DDEC
    QUERY -.-> DQ
  end

  subgraph SEARCH["5 · Complément PubMed de la source"]
    DATES["Fenêtre explicite<br/>Par défaut : 1er janvier de l’année précédente → passage<br/>Bornes historiques modifiables"]
    SEARCHPM["Rechercher pour chaque question du périmètre<br/>Conserver requête, traduction, avertissements et PMID"]
    WARNING{"Avertissement ou requête à corriger ?"}
    REPAIR["Correction automatique de la requête<br/>Nouvel essai ; reprises bornées"]
    IDENT["Récupérer les notices et dédoublonner<br/>PMID et DOI ; contrôle des identités"]
    QUAR["Quarantaine des identités contradictoires<br/>Conserver les cas dans le rapport"]
    IMPORT["Déposer les nouvelles notices à trier<br/>Proposer leurs couples publication–question<br/>Sans sélection manuelle de PMID"]
    ORGBUILD --> DATES --> SEARCHPM --> WARNING
    WARNING -->|Oui| REPAIR --> SEARCHPM
    WARNING -->|Non| IDENT
    IDENT -->|Identité contradictoire| QUAR
    IDENT -->|Identité exploitable| IMPORT
    QUAR -.-> REPORT
    IMPORT -.-> DPUB
    IMPORT -.-> DCAND
  end

  subgraph EVALUATE["6 · Évaluation automatique des publications et des couples"]
    ELIGIBLE["Sélectionner les couples proposés ou à réexaminer<br/>Écarter les publications déjà exclues<br/>Préserver les rattachements déjà acceptés"]
    SCREEN["Présélection par lots<br/>Deux lectures indépendantes du même modèle<br/>Contradictions cliniques avec citations exactes"]
    DROP{"Rejet concordant sur le même axe ?"}
    REJECT["Couple rejeté avec motif<br/>La citation dans la bibliographie reste visible"]
    STUDY["Lire la publication : résumé et faits disponibles<br/>Distinguer l’étude de ses références citées"]
    TRI["Tri de la publication et contre-lecture<br/>Compléter par les méthodes ouvertes si disponibles<br/>Préserver les décisions de tri déjà retenues ou exclues"]
    TRIOUT{"Issue du tri documentaire"}
    KEEP["Publication retenue<br/>Renseigner les faits obligatoires de sa sous-table"]
    INDETER["Publication indéterminée<br/>Faits insuffisants ; aucun champ inventé"]
    EXCLUDE["Publication exclue avec motif<br/>Rejeter ses couples du périmètre traité"]
    CONTENT{"Texte au-delà du titre disponible ?"}
    RULE{"PICO structuré égal<br/>et contrôles complémentaires satisfaits ?"}
    LINKREAD["Lecture PICO sourcée<br/>Population, intervention, comparateur, critère, dose, moment"]
    FIRST{"Première conclusion"}
    METHODS{"Méthodes ouvertes disponibles<br/>et pas encore ajoutées à cette lecture ?<br/>Europe PMC puis PMC, via PMCID"}
    COUNTER["Contre-lecture des acceptations proposées<br/>Validation des citations et restrictions"]
    LINKOUT{"Conclusion du rattachement"}
    PANEL["Ambiguïté : panel de trois rôles<br/>Unanimité ; sinon conciliation et second vote<br/>Majorité au second tour ; sinon indétermination"]
    ACCEPT["Pertinence directe ou indirecte acceptée<br/>Résultats et rôle encore à interpréter si inconnus"]
    UNCLINK["Pertinence indéterminée : en_conflit<br/>Placement documentaire sans valeur de preuve interprétée"]
    SAVE["Persister les faits et les décisions sous contrôle<br/>Restaurer les tables si l’écriture ou le schéma échoue"]
    IMPORT --> ELIGIBLE --> SCREEN --> DROP
    DROP -->|Oui| REJECT
    DROP -->|Non ou doute| STUDY --> TRI --> TRIOUT
    TRIOUT -->|Documentée| KEEP
    TRIOUT -->|Insuffisamment documentée| INDETER
    TRIOUT -->|Hors champ| EXCLUDE --> REJECT
    KEEP --> CONTENT
    INDETER --> CONTENT
    CONTENT -->|Titre seul| UNCLINK
    CONTENT -->|Texte exploitable| RULE
    RULE -->|Oui| ACCEPT
    RULE -->|Non| LINKREAD --> FIRST
    FIRST -->|Directe ou indirecte proposée| COUNTER --> LINKOUT
    FIRST -->|Hors sujet| REJECT
    FIRST -->|Ambiguë| METHODS
    LINKOUT -->|Directe ou indirecte concordante| ACCEPT
    LINKOUT -->|Désaccord ou ambiguïté| METHODS
    METHODS -->|Oui : compléter les extraits| LINKREAD
    METHODS -->|Non, ou déjà consultées| PANEL
    PANEL -->|Directe ou indirecte| ACCEPT
    PANEL -->|Hors sujet| REJECT
    PANEL -->|Toujours indéterminée| UNCLINK
    REJECT -. "Si tous ses couples sont écartés et encore à trier" .-> SCREENPUB["Publication globale indéterminée<br/>Pas de rétention scientifique inventée"]
    SCREENPUB -.-> DPUB
    REJECT --> SAVE
    ACCEPT --> SAVE
    UNCLINK --> SAVE
    KEEP -.-> DFACT
    INDETER -.-> DPUB
    EXCLUDE -.-> DPUB
    SAVE -.-> DCAND
    SAVE -.-> DLINK
    SAVE --> SOURCEBUILD["Build final de la source<br/>Actualiser les états d’évaluation sur le site"]
    SOURCEBUILD --> SOURCEOK{"Erreurs techniques ou couples encore en attente ?"}
    SOURCEOK -->|Non| DONE["Lot terminé<br/>Des issues indéterminées peuvent subsister"]
    SOURCEOK -->|Oui| RETRY
  end

  subgraph GENERAL["7 · Collecte générale complémentaire"]
    CALLER{"Source appelée par collecte.py ?"}
    MORE{"Autre source à traiter ?"}
    ONLY{"Option --sources-seulement ?"}
    GPM["Veille PubMed<br/>Sepsis / SDRA et requêtes connues<br/>Filet général de réanimation avec --global<br/>Reprise au dernier succès moins 3 jours"]
    NOTICES["Actualiser les notices retenues<br/>Vérifier l’identité bibliographique<br/>Conserver les signalements de correction"]
    CT["ClinicalTrials.gov<br/>Découverte d’essais adultes actifs, effectif prévu ≥ 300<br/>Actualiser aussi les NCT déjà connus"]
    REFS{"Explorer les bibliographies ?<br/>Oui par défaut"}
    OA["OpenAlex : bibliographies<br/>Jusqu’à 3 niveaux, bornes selon le type de publication"]
    BATCH["Sous-chaîne synchrone de chaque import général<br/>File persistante des lots à rattacher<br/>Retour à la collecte après succès"]
    GCAND["gerer_questions.py puis arbitrer_liens.py<br/>Propositions vers les questions existantes<br/>Règle structurée, lecture PICO, panel, décisions"]
    GAP["Limite actuelle<br/>Un article nouveau sans question correspondante<br/>ne crée pas systématiquement une nouvelle question"]
    ENRICH["Enrichissements complémentaires<br/>Bibliométrie en option<br/>Paysage PubMed mensuel ou --paysage<br/>Panel général avec --organiser"]
    LAST["Gestion finale des questions et liens<br/>Build puis diagnostic etat_base.py"]
    DONE --> CALLER
    CALLER -->|Non : exécution directe| EXIT
    CALLER -->|Oui| MORE
    MORE -->|Oui| INPUT
    MORE -->|Non| ONLY
    MODE -->|Non : --sans-sources| GPM
    ONLY -->|Non| GPM --> NOTICES --> CT --> REFS
    REFS -->|Oui| OA --> ENRICH --> LAST
    REFS -->|Non : --sans-references| ENRICH
    ONLY -->|Oui| EXIT
    GPM -. "Nouvelles publications" .-> BATCH
    CT -. "Nouveaux essais enregistrés" .-> BATCH
    OA -. "Nouvelles références" .-> BATCH
    BATCH --> GCAND --> SAVEGENERAL["Sauvegarder les décisions et reconstruire<br/>Vider la file après succès ; la conserver après échec"]
    SAVEGENERAL -.-> DCAND
    SAVEGENERAL -.-> DLINK
    SAVEGENERAL -.-> REPORT
    GCAND -.-> GAP
    CT -.-> DPUB
    CT -.-> DREG
    OA -.-> DPUB
    ENRICH -.-> DMETRIC
    LAST --> EXIT
  end

  subgraph DATA["8 · Données conservées : liens documentaires et jugements séparés"]
    DQ[("questions.csv<br/>PICO, état éditorial, rangement et requête")]
    DORIGIN[("enonces.csv + question_sources.csv<br/>Énoncés et provenance des formulations")]
    DPUB[("publications.csv<br/>Identité et état de tri")]
    DBIB[("bibliographie_question.csv<br/>Publication citée pour une question par une source<br/>Conservée après rejet clinique")]
    DCAND[("liens_candidats.csv<br/>Propositions, refus, preuves et décisions mémorisées")]
    DLINK[("publication_question.csv<br/>Pertinence clinique et état d’interprétation du couple")]
    DFACT[("Sous-tables scientifiques<br/>physio · observationnel · essais · revues · recos")]
    DDEC[("decisions.csv + taxonomie.yaml<br/>Organisation et historique")]
    DREG[("content/registre/latest.json<br/>Faits des essais enregistrés ; pas des résultats publiés")]
    DMETRIC[("bibliometrie.csv et paysages par question<br/>Enrichissements distincts du jugement clinique")]
    DOCONLY -.-> DQ
    DOCONLY -.-> DPUB
    DOCONLY -.-> DBIB
    DOCONLY -.-> DORIGIN
    DOCONLY --> BUILDSITE
  end

  subgraph RELIABILITY["9 · Contrôles, reprises et limites de l’autonomie"]
    LLM["Lecteur Hermes configuré<br/>Complétions structurées sans outils<br/>Deux appels simultanés au maximum"]
    CACHE["Caches par contenu et protocole<br/>Notices PubMed, lectures, méthodes et votes<br/>Revalider les réponses réutilisées"]
    FAILURE["Erreur technique : réseau, JSON ou citation invalide,<br/>identité source incohérente, contrôle des tables en échec<br/>Aucune acceptation clinique créée par défaut"]
    RETRY["Reprises et temporisation<br/>Jusqu’à 3 tentatives de lot par défaut<br/>Dossiers déjà décidés conservés"]
    PENDING["Échec persistant : a_reprendre, sortie non nulle<br/>Arrêt de la suite de la collecte<br/>Reprise possible au passage suivant"]
    REPORT["Rapports par source et par passage<br/>État, requêtes, citations, analyses, quarantaines<br/>Historique des tentatives et erreurs"]
    MATURITY["Pas d’attribution automatique actuelle<br/>des scores de maturité ou du verdict clinique<br/>L’accord du même modèle ne vaut pas validation indépendante"]
    LLM -. "Formulation, organisation et lectures" .-> FORM
    LLM -.-> SCREEN
    CACHE -. "Réutilisation des données disponibles" .-> STUDY
    SAVE -. "Contrôle ou écriture en échec" .-> FAILURE
    VERSION -. "Source non exploitable" .-> FAILURE
    LLM -. "Erreur de transport ou réponse toujours invalide" .-> FAILURE
    SEARCHPM -. "Échec technique persistant" .-> FAILURE
    FAILURE --> RETRY
    RETRY -->|Tentatives disponibles| INPUT
    RETRY -->|Tentatives épuisées| PENDING
    DONE -.-> REPORT
    PENDING -.-> REPORT
    MATURITY -. "Limite scientifique" .-> ACCEPT
  end

  subgraph SITE["10 · Présentation et publication du site"]
    BUILDSITE["build.py<br/>Contrôle global puis assemblage des données<br/>Questions non rangées gardées hors de la carte"]
    FILES["docs/index.html + assets<br/>atlas.json et atlas.js<br/>Site statique ; lecture du dernier build"]
    MAP["Carte : domaine → thématique → question<br/>PICO, origine, variantes et état de maturité renseigné"]
    BIBVIEW["Bibliographie citée visible dès l’import<br/>Source, passage et portée<br/>Puis état : à évaluer, accepté, rejeté ou indéterminé"]
    CLINVIEW["Autres candidats et rattachements évalués<br/>Histoire des preuves pour les résultats déjà interprétés<br/>Essais enregistrés et paysage lorsqu’ils sont disponibles"]
    STATIC["Ouvrir une fiche ne déclenche aucune recherche<br/>Ni PubMed ni lecteur appelé par le navigateur<br/>Recharger pour consulter les fichiers actualisés"]
    PUBLISH["Publication séparée<br/>Commit et push, puis GitHub Pages"]
    EXIT["Fin du passage local<br/>Aucun commit, push ni réactivation du cron automatique"]
    EARLY -. "Premier affichage" .-> BUILDSITE
    ORGBUILD -. "Après rangement" .-> BUILDSITE
    SOURCEBUILD -. "Après évaluation" .-> BUILDSITE
    LAST -.-> BUILDSITE
    BUILDSITE --> FILES
    FILES --> MAP
    FILES --> BIBVIEW
    FILES --> CLINVIEW
    FILES --> STATIC
    FILES -. "Action distincte" .-> PUBLISH
    DQ -.-> BUILDSITE
    DORIGIN -.-> BUILDSITE
    DBIB -.-> BUILDSITE
    DPUB -.-> BUILDSITE
    DLINK -.-> BUILDSITE
    DFACT -.-> BUILDSITE
    DDEC -.-> BUILDSITE
    DREG -.-> BUILDSITE
    DMETRIC -.-> BUILDSITE
  end

  classDef planned fill:#fff0d0,stroke:#a66b00,color:#402a00;
  classDef documentary fill:#e0f0ff,stroke:#2f6fa3,color:#102d47;
  classDef uncertain fill:#ffe8ed,stroke:#b24662,color:#4b1725;
  classDef complete fill:#e3f4e8,stroke:#347c49,color:#173d21;
  class CRON,FUTURE,GAP,MATURITY,PUBLISH planned;
  class BIB,DBIB,EARLY,BIBVIEW,DORIGIN documentary;
  class UNCQ,INDETER,UNCLINK,FAILURE,PENDING,QUAR,SCREENPUB uncertain;
  class ACCEPT,DONE,EXIT complete;
```

[Source Mermaid](08_Pipeline_complete.mmd) · [Mode autonome](07_Pipeline_autonome.md) · [README](../README.md).
