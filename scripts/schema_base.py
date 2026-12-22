#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""Schéma de la base ICU Atlas : source unique des colonnes.

    /usr/bin/python3 scripts/schema_base.py           crée les CSV manquants (en-têtes) et régénère data/colonnes.md
    /usr/bin/python3 scripts/schema_base.py --check   vérifie en-têtes, valeurs autorisées, clés et codes de thématique

Ne jamais éditer data/colonnes.md à la main : modifier SCHEMA ci-dessous puis relancer.
Les domaines et thématiques ne sont PAS recopiés ici : ils sont lus dans config/taxonomie.yaml.
"""
import csv, io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SEP = ";"          # séparateur de colonnes
MULTI = "|"        # séparateur de valeurs multiples dans une cellule

OUI_NON = ["oui", "non"]
RESULTAT = ["positif", "negatif", "neutre", "nocif"]
EFFET_TYPE = ["RR", "OR", "HR", "DM", "DMS", "autre"]

# (colonne, obligatoire, valeurs autorisées | None, description)
SCHEMA = {
"publications": ("1 ligne = 1 publication ou 1 essai en cours. Table d'entrée : tout ce qui arrive (veille, Zotero, ajout manuel) y est déposé, même avant tri.", [
    ("pub_id", True, None, "Identifiant lisible et immuable : ACRONYME-ANNEE ou AUTEUR-ANNEE (ex. ARMA-2000). Clé de toutes les autres tables."),
    ("type", True, ["physio", "obs", "essai", "essai_en_cours", "revue", "reco", "non_classe"], "non_classe : référence récupérée à trier avant attribution du type. Détermine la sous-table qui décrit la publication. Un essai en cours garde son pub_id : à sa publication, type passe à essai et on ajoute DOI/PMID."),
    ("doi", False, None, "DOI sans préfixe https://doi.org/. Obligatoire s'il existe ; unique."),
    ("pmid", False, None, "PMID PubMed."),
    ("nct", False, None, "Numéro de registre (NCT, ISRCTN, ACTRN…). Obligatoire pour essai_en_cours."),
    ("acronyme", False, None, "Acronyme de l'étude (ARMA, ROSE…)."),
    ("premier_auteur", False, None, "Nom du premier auteur, ou groupe (ARDSNet)."),
    ("annee", True, None, "Année de publication (ou de début pour un essai en cours)."),
    ("revue", False, None, "Abréviation PubMed de la revue (N Engl J Med)."),
    ("titre", True, None, "Titre original."),
    ("statut_tri", True, ["a_trier", "retenu", "exclu", "indetermine"], "a_trier : pas encore examinée ; retenu : décrite dans sa sous-table ; exclu : hors sujet (motif obligatoire) ; indetermine : traitement automatique terminé mais faits insuffisamment documentés, réévalué si de nouvelles sources apparaissent."),
    ("motif_exclusion", False, ["pediatrie", "hors_reanimation", "hors_sujet", "doublon", "publication_secondaire", "autre"], "Si statut_tri = exclu."),
    ("source_entree", True, ["veille", "zotero", "manuel", "registre", "citations", "reco"], "Par où la publication est entrée (citations : recherche par citations OpenAlex ; reco : bibliographie d'une recommandation)."),
    ("date_entree", True, None, "AAAA-MM-JJ."),
    ("verifie", True, OUI_NON, "oui : identifiants contrôlés (verify_pubmed.py : titre, revue, année). Une ligne non vérifiée est signalée en rouge."),
    ("cle_zotero", False, None, "Clé de l'item Zotero."),
    ("fiche_lecture", False, None, "Chemin de la fiche de lecture Obsidian (01_SOURCES) si elle existe."),
]),
"physio": ("1 ligne = 1 étude physiologique ou expérimentale (type = physio).", [
    ("pub_id", True, None, "Clé (publications)."),
    ("modele", True, ["in_vitro", "animal", "volontaire_sain", "patient", "simulation"], "Modèle étudié."),
    ("espece", False, None, "Si animal (rat, porc…)."),
    ("n", False, None, "Effectif (animaux ou sujets)."),
    ("mecanisme", True, None, "Mécanisme étudié, en quelques mots (VILI : volume ou pression)."),
    ("intervention", False, None, "Intervention ou exposition testée."),
    ("variable_mesuree", False, None, "Variable principale mesurée."),
    ("resultat_principal", True, None, "Résultat en une phrase."),
    ("transposabilite", True, ["directe", "indirecte", "speculative"], "Transposabilité au patient de réanimation."),
]),
"observationnel": ("1 ligne = 1 étude observationnelle (type = obs), y compris analyse secondaire d'essai.", [
    ("pub_id", True, None, "Clé (publications)."),
    ("design", True, ["cohorte", "cas_temoin", "transversal", "registre", "analyse_secondaire_essai", "serie_de_cas"], "Plan de l'étude."),
    ("prospectif", False, OUI_NON, ""),
    ("source_donnees", False, None, "Base, registre ou essais d'origine (MIMIC, 9 RCT ARDSNet…)."),
    ("n", True, None, "Effectif analysé."),
    ("nb_centres", False, None, ""),
    ("pays", False, None, "Pays, séparés par |."),
    ("population", True, None, "P du PICO de l'étude."),
    ("exposition", True, None, "Exposition étudiée."),
    ("comparateur", False, None, ""),
    ("critere_principal", True, None, ""),
    ("resultat", True, RESULTAT, "Sens de l'association principale (positif = association favorable à l'exposition)."),
    ("effet_type", False, EFFET_TYPE, ""),
    ("effet", False, None, "Valeur ponctuelle (nombre, point décimal)."),
    ("ic95_bas", False, None, ""),
    ("ic95_haut", False, None, ""),
    ("ajustement", False, ["aucun", "multivariable", "score_propension", "variable_instrumentale", "autre"], "Méthode de contrôle des facteurs de confusion."),
    ("risque_biais", False, ["faible", "modere", "serieux", "critique"], "ROBINS-I."),
]),
"essais": ("1 ligne = 1 essai interventionnel publié ou en cours (type = essai ou essai_en_cours).", [
    ("pub_id", True, None, "Clé (publications)."),
    ("randomise", True, OUI_NON, ""),
    ("pilote", True, OUI_NON, "oui : essai pilote / faisabilité."),
    ("plan", False, ["parallele", "cluster", "factoriel", "croise", "adaptatif", "plateforme"], ""),
    ("hypothese", False, ["superiorite", "non_inferiorite", "equivalence"], ""),
    ("aveugle", False, ["ouvert", "evaluateur", "simple", "double"], "Niveau d'insu."),
    ("n", False, None, "Effectif randomisé (vide si en cours)."),
    ("n_prevu", False, None, "Effectif prévu (essai en cours)."),
    ("nb_centres", False, None, ""),
    ("pays", False, None, "Pays, séparés par |."),
    ("population", True, None, "P du PICO de l'essai."),
    ("intervention", True, None, ""),
    ("comparateur", True, None, ""),
    ("critere_principal", True, None, ""),
    ("resultat", False, RESULTAT, "Sur le critère principal (vide si en cours)."),
    ("taux_intervention", False, None, "Critère principal, bras intervention (ex. 31,0 %)."),
    ("taux_controle", False, None, "Critère principal, bras contrôle (ex. 39,8 %)."),
    ("effet_type", False, EFFET_TYPE, ""),
    ("effet", False, None, ""),
    ("ic95_bas", False, None, ""),
    ("ic95_haut", False, None, ""),
    ("p", False, None, ""),
    ("arret_precoce", False, ["non", "efficacite", "futilite", "nocivite", "recrutement"], ""),
    ("fragility_index", False, None, ""),
    ("risque_biais", False, ["faible", "quelques_doutes", "eleve"], "RoB 2."),
    ("statut_registre", False, ["pas_commence", "recrutement", "actif", "termine", "arrete", "suspendu", "inconnu"], "Essai en cours : statut dans le registre."),
    ("fin_prevue", False, None, "Essai en cours : AAAA-MM."),
]),
"revues": ("1 ligne = 1 revue systématique ou méta-analyse (type = revue).", [
    ("pub_id", True, None, "Clé (publications)."),
    ("type_revue", True, ["ma_essais", "ma_observationnelle", "ma_reseau", "ma_donnees_individuelles", "rs_sans_ma", "narrative"], ""),
    ("nb_etudes", False, None, ""),
    ("nb_patients", False, None, ""),
    ("etudes_incluses", False, None, "pub_id des études incluses présentes dans la base, séparés par | (sert au contrôle d'exhaustivité)."),
    ("date_fin_recherche", False, None, "Date de fin de la recherche bibliographique (AAAA-MM)."),
    ("population", True, None, ""),
    ("intervention", True, None, ""),
    ("comparateur", False, None, ""),
    ("critere_principal", True, None, ""),
    ("resultat", False, RESULTAT, ""),
    ("effet_type", False, EFFET_TYPE, ""),
    ("effet", False, None, "Effet poolé."),
    ("ic95_bas", False, None, ""),
    ("ic95_haut", False, None, ""),
    ("i2", False, None, "Hétérogénéité I² (%)."),
    ("certitude_grade", False, ["elevee", "moderee", "faible", "tres_faible"], "Certitude GRADE du critère principal."),
    ("amstar2", False, ["haute", "moderee", "faible", "critique"], "Qualité méthodologique de la revue."),
]),
"recos": ("1 ligne = 1 document de recommandations (type = reco). Les énoncés et leur force vont dans publication_question, car un énoncé vise une question.", [
    ("pub_id", True, None, "Clé (publications)."),
    ("societe", True, None, "Sociétés, séparées par | (SFAR|SRLF)."),
    ("origine", True, ["FR", "INT"], "Française ou internationale."),
    ("methode", False, ["grade", "consensus_formalise", "avis_experts"], ""),
    ("population_cible", False, None, ""),
    ("remplace", False, None, "pub_id de la version précédente."),
    ("prochaine_maj", False, None, "AAAA si annoncée."),
]),
"bibliometrie": ("1 ligne = 1 publication. Rempli automatiquement depuis le DOI/PMID (OpenAlex, iCite, Crossref) ; ne pas saisir à la main. Méthode : methode/05_Bibliométrie.", [
    ("pub_id", True, None, "Clé (publications)."),
    ("date_maj", True, None, "AAAA-MM-JJ de la dernière actualisation au moins partiellement réussie ; dates par source dans le cache."),
    ("age_ans", False, None, "Âge de l'article ; < 3 ans : métriques de citation non interprétables."),
    ("citations", False, None, "Citations totales (OpenAlex)."),
    ("citations_an", False, None, "Citations de la dernière année complète."),
    ("percentile", False, None, "Percentile normalisé par domaine et année (OpenAlex, 0-100). Métrique de poids prioritaire."),
    ("top", False, ["1", "10", "non"], "Top 1 % / top 10 % de son domaine et de son année."),
    ("fwci", False, None, "Field-Weighted Citation Impact (1 = moyenne mondiale)."),
    ("rcr", False, None, "Relative Citation Ratio (iCite ; 1 = médiane, > 3 fort)."),
    ("apt", False, None, "Approximate Potential to Translate (iCite, 0-1)."),
    ("cite_par_cliniques", False, None, "Nombre de citations par des articles cliniques (iCite)."),
    ("citations_influentes", False, None, "Semantic Scholar."),
    ("cite_dans_recos", False, None, "Nombre de recos de la base qui la citent (calculé avec OpenAlex)."),
    ("inclus_dans_ma", False, None, "Nombre de méta-analyses de la base qui l'incluent (calculé)."),
    ("editorial", False, OUI_NON, "Éditorial associé dans le même numéro."),
    ("scite_pour", False, None, "Citations « supporting » (scite, payant)."),
    ("scite_contre", False, None, "Citations « contrasting » (scite, payant)."),
    ("cd_index", False, None, "Indice de disruption (-1 consolidation … +1 rupture) ; calcul ultérieur."),
    ("quartile_revue", False, ["Q1", "Q2", "Q3", "Q4"], "SJR de la revue (indicateur secondaire)."),
    ("revue_citedness_2ans", False, None, "Citedness moyenne 2 ans de la revue (OpenAlex, proxy IF) ; seul signal gratuit disponible pour un article trop jeune (< 2-3 ans) pour avoir ses propres citations."),
    ("retracte", False, OUI_NON, "Rétraction ou expression of concern (OpenAlex, Crossref)."),
]),
"questions": ("1 ligne = 1 question clinique (une décision, format PICO). L’état éditorial est indépendant du nombre de publications rattachées. La thématique est un CODE de config/taxonomie.yaml ; le domaine s'en déduit (jamais saisi). Les thématiques sans question (trous) sont calculées, pas saisies.", [
    ("question_id", True, None, "Identifiant immuable, indépendant du rangement (une question peut changer de thématique) : SOURCE-N° pour une question reprise d'une recommandation (SSC26-16a, ESICM23-3.1), PQ-… pour une question parent créée par regroupement."),
    ("etat_question", True, ["proposee", "active", "fusionnee", "abandonnee"], "Active = décision suivie, sans certification clinique ni statut de maturité implicite."),
    ("question_canonique", False, "@cle:questions", "Si fusionnée : identifiant conservé comme alias d’une question active."),
    ("question", True, None, "La décision, formulée comme une question (« SDRA P/F < 150 : curarisation 48 h ou sédation légère ? »)."),
    ("thematique", False, "@taxonomie:thematique", "Thématique de rangement (code de config/taxonomie.yaml, thématique active ou provisoire) : la thématique de la DÉCISION (règle D2). Trait plein sur la carte ; donne le domaine. Vide = « à ranger » : question tout juste ajoutée (scripts/ajouter_questions.py), rangée par le panel d'agents au passage suivant ; absente de la carte en attendant (compteur « à ranger »)."),
    ("thematiques_liees", False, "@taxonomie:thematiques", "Autres thématiques (tout type) que la question concerne, séparées par | (HEMO-CHOC|VENT-SDRA). Pointillés sur la carte : la question apparaît aussi quand on ouvre ces thématiques ; leurs domaines sont les domaines secondaires."),
    ("question_parent", False, "@cle:questions", "Question parent (D5) : regroupe les variantes d'une même décision (population ou recommandation différente). Un seul niveau : une question parent n'a pas elle-même de parent. Remplie par le panel d'agents (agent Décomposeur, vote tracé) ou depuis la carte."),
    ("hors_reanimation", False, OUI_NON, "oui = question gardée mais hors du champ strict de la réanimation (préhospitalier, programme hospitalier, suivi en ville) ; marquée « hors réa » sur la carte (D3)."),
    ("population", True, None, "P du PICO."),
    ("intervention", True, None, "I du PICO : l'objet de la décision (sert au typage et au regroupement)."),
    ("comparateur", True, None, "C du PICO."),
    ("critere_principal", False, None, "O du PICO, s'il est donné par la source (souvent absent des PICO de recommandations)."),
    ("source_question", True, None, "D'où vient la question, vérifiable : « SSC 2026 (PMID 41870560), énoncé 16a » ; « Regroupement automatique des variantes : … » pour une question parent."),
    ("origine_question", False, ["reco", "research_agenda", "james_lind", "cochrane", "essai_en_cours", "orpheline", "regroupement", "autre"], "Nature de la source (méthode § 5) ; regroupement = question parent créée pour réunir des variantes (panel d'agents)."),
    ("ajoutee_le", True, None, "AAAA-MM-JJ de l'ajout."),
    ("ajoutee_par", True, ["reco", "veille", "agent", "utilisateur", "automatique"], "Canal d'ajout : reco = import d'une recommandation, veille = veille hebdomadaire, agent, utilisateur (carte), automatique = question parent créée par regroupement. Déclenche le rangement des nouvelles questions (R2, R4)."),
    ("lot", False, None, "Identifiant d'un ajout massif (ex. SSC26, ESICM23) : la passe de regroupement attend la fin du lot (R4)."),
    ("score_preuve", False, ["0", "1", "2", "3"], "Grille de maturité A."),
    ("coherence", False, ["concordants", "discordants", "na"], ""),
    ("score_consensus", False, ["0", "1", "2", "3"], "Grille de maturité B."),
    ("activite", False, ["calme", "active", "brulante"], "Grille de maturité C."),
    ("divergence_fr_int", False, OUI_NON, "Drapeau."),
    ("reco_obsolete", False, OUI_NON, "Drapeau."),
    ("statut", False, ["5-etabli", "4-consensus", "3-debat", "2-ouvert", "1-signal", "renverse"], "Attribué par l'arbitre selon la grille."),
    ("sens", False, ["faire", "ne_pas_faire", "equivalent", "indetermine"], ""),
    ("verdict", False, None, "1 à 2 phrases compréhensibles en 5 secondes."),
    ("statut_precedent", False, None, "Dernier changement de statut (l'historique complet est dans git)."),
    ("date_statut", False, None, "AAAA-MM-JJ du dernier changement."),
    ("raison_statut", False, None, "Raison du dernier changement."),
    ("pubmed_requete", False, None, "Requête PubMed explicite, prioritaire sur config/recherches.yaml et sur l’héritage du parent. Vide ne signifie pas absence de stratégie effective."),
    ("date_recherche", False, None, "AAAA-MM-JJ de la dernière exécution."),
    ("rappel", False, None, "Rappel sur les études connues (x/y). Un rappel de 100 % ne démontre pas l’exhaustivité de la recherche."),
    ("ma_reference", False, None, "pub_id de la méta-analyse de référence contrôlée (exhaustivité)."),
    ("derniere_revue", False, None, "AAAA-MM-JJ."),
    ("prochaine_revue", False, None, "AAAA-MM-JJ (≤ 12 mois)."),
]),
"publication_question": ("1 ligne = 1 publication placée sur 1 question. Porte le JUGEMENT propre à ce couple ; les faits restent dans les tables publications.", [
    ("pub_id", True, "@cle:publications", "Clé (publications)."),
    ("question_id", True, "@cle:questions", "Clé (questions)."),
    ("etat_lien", True, ["a_evaluer", "interprete", "en_conflit"], "En conflit : placement provisoire soumis à arbitrage humain, sans valeur de preuve."),
    ("justification", False, None, "Pourquoi cette publication éclaire cette question."),
    ("sens", True, ["pour", "contre", "neutre", "indetermine"], "Vis-à-vis de l'intervention de la question."),
    ("role", True, ["a_evaluer", "fondateur", "pivot", "confirmatoire", "renversant", "signal", "consensus", "contexte"], "Place dans l'histoire de la question."),
    ("pertinence", True, ["directe", "indirecte", "a_confirmer"], "a_confirmer : conflit de rattachement ; directe : le PICO de la publication correspond à celui de la question."),
    ("poids", False, ["0", "1", "2", "3"], "Calculé (type, qualité, bibliométrie, pertinence) ; ne pas saisir."),
    ("enonce", False, None, "Reco : texte court de l'énoncé visant cette question."),
    ("force", False, ["forte", "faible", "avis_experts", "pas_de_reco"], "Reco : force de l'énoncé."),
    ("certitude_grade", False, ["elevee", "moderee", "faible", "tres_faible"], "Reco : certitude publiée (hors calcul du statut)."),
    ("date_lien", True, None, "AAAA-MM-JJ."),
    ("par", False, ["papers", "cartographe", "guidelines", "arbitre", "humain"], "Qui a créé le lien."),
    ("commentaire", False, None, ""),
]),
"decisions": ("1 ligne = 1 modification de l'organisation (rangement, liens, thématiques, questions parent), quelle qu'en soit l'origine : utilisateur (carte), regroupement automatique, réviseur, agent. Mémoire de toutes les modifications et moyen de revenir en arrière (avant / après). Écrite par les scripts (scripts/lib_liens.py), jamais à la main. Ex-liens_decisions.csv.", [
    ("id", True, None, "Numéro de la décision (1, 2, 3…), jamais réutilisé ; sert à désigner une décision en conflit ou à annuler."),
    ("date", True, None, "AAAA-MM-JJ."),
    ("objet", True, ["question", "thematique", "decision"], "Sur quoi porte la décision (decision : arbitrage d'une décision antérieure)."),
    ("objet_id", True, None, "question_id, code de thématique, ou id de la décision arbitrée."),
    ("action", True, ["relier", "denouer", "ranger", "creer_thematique", "renommer", "changer_type", "fusionner", "supprimer", "creer_parent", "rattacher_parent", "detacher_parent", "annuler", "arbitrer", "activer"], "relier / denouer : lien question → thématique (apres / avant = code) ; ranger : changement de thématique de rangement (avant → apres) ; creer_thematique ; renommer (avant → apres = noms) ; changer_type (avant → apres = types) ; fusionner (apres = thématique qui absorbe) ; supprimer ; creer_parent (apres = variantes, séparées par |) ; rattacher_parent / detacher_parent (apres / avant = question parent) ; annuler (objet_id = id annulé) ; arbitrer (décision du développeur sur une décision en conflit : apres = confirmee | annulee)."),
    ("avant", False, None, "Valeur avant la décision (code, nom, type, question parent selon l'action)."),
    ("apres", False, None, "Valeur après la décision."),
    ("par", True, ["utilisateur", "regroupement", "reviseur", "agent", "developpeur"], "Qui a décidé : utilisateur (carte), agent (panel de trois agents, scripts/panel_agents.py), regroupement (ancienne méthode par mots-clés, abandonnée le 17/12), reviseur (réservé), developpeur (arbitrage)."),
    ("vote", False, None, "Bulletins du panel : choix de chaque agent, ex. « A:HEMO-VASO B:HEMO-VASO C:statu_quo » (Rassembleur, Délimiteur, Décomposeur) ; la modification de l'utilisateur comptera pour la moitié des voix (R6)."),
    ("conflit", False, None, "Vide si accord. Sinon : vote_echoue (pas de majorité : choix du Délimiteur appliqué quand même, R5), et/ou id de la décision de l'utilisateur que celle-ci défait (plusieurs valeurs séparées par |). Une décision en conflit figure dans la liste « à arbitrer » tant qu'aucune décision arbitrer ne la vise."),
    ("statut", True, ["appliquee", "annulee"], "annulee : défaite par une décision annuler ou arbitrer (la ligne reste, pour l'historique)."),
    ("source", False, None, "Script et règle, fichier d'export, ou nom de l'agent."),
    ("commentaire", False, None, ""),
]),
}


SCHEMA.update({
    "liens_candidats": ("Pistes de rattachement, séparées des liens scientifiques acceptés. Refus mémorisés.", [
        ("pub_id", True, "@cle:publications", "Publication candidate."),
        ("question_id", True, "@cle:questions", "Question visée."),
        ("etat", True, ["propose", "accepte", "rejete", "a_reexaminer", "en_conflit"], "Un changement de source ne supprime pas un refus ; il déclenche un réexamen."),
        ("score", True, None, "Score de classement, jamais un niveau de preuve."),
        ("empreinte", True, None, "Version du moteur et contenu PICO/source à l’origine du jugement."),
        ("justification", True, None, "Motifs de rapprochement et limites."),
        ("evaluation_pico", True, None, "JSON : confirmé, compatible, différent ou non documenté, par axe."),
        ("preuves", True, None, "JSON : passages exacts et localisation dans le cache ou les sous-tables."),
        ("decision_motif", False, None, "Justification conservée d’une acceptation ou d’un refus."),
        ("date_decision", False, None, "Date de décision."),
        ("date_proposition", True, None, "Premier repérage de cette piste."),
    ]),
    "enonces": ("Énoncés distincts d’un document ; plusieurs énoncés peuvent concerner une même question.", [
        ("enonce_id", True, None, "Clé immuable de l’énoncé."),
        ("pub_id", True, "@cle:publications", "Document d’origine."),
        ("localisation", True, None, "Numéro d’énoncé ou emplacement source."),
        ("texte", True, None, "Texte conservé ; ne pas assimiler une reformulation locale à une citation littérale du document."),
        ("force", False, ["forte", "faible", "avis_experts", "pas_de_reco"], "Force publiée si renseignée."),
        ("certitude_grade", False, ["elevee", "moderee", "faible", "tres_faible"], "Certitude publiée si renseignée."),
        ("provenance", True, None, "Champ source exact, y compris pour les données historiques."),
    ]),
    "question_sources": ("Provenance des formulations : une question peut être issue de plusieurs documents/énoncés.", [
        ("source_id", True, None, "Clé de cette provenance."),
        ("question_id", True, "@cle:questions", "Question clinique indépendante de la source."),
        ("pub_id", True, "@cle:publications", "Publication d’origine."),
        ("enonce_id", False, "@cle:enonces", "Énoncé précis quand son texte est disponible."),
        ("localisation", True, None, "Référence donnée dans les données sources."),
        ("provenance", True, None, "Champ ou fichier d’origine."),
    ]),
    "bibliographie_question": ("Publications citées dans l’argumentaire d’une question. Relation documentaire conservée indépendamment du jugement clinique.", [
        ("question_id", True, "@cle:questions", "Question concernée."),
        ("pub_id", True, "@cle:publications", "Publication citée."),
        ("source_pub_id", True, "@cle:publications", "Document qui cite cette publication pour la question."),
        ("preuves", True, None, "JSON : liste des citations localisées, avec passage, section, référence et empreinte du texte source."),
        ("ajoute_le", True, None, "AAAA-MM-JJ du premier import de cette relation documentaire."),
    ]),
})

PRIMARY_KEYS = {"questions": ("question_id",), "decisions": ("id",),
                "publication_question": ("pub_id", "question_id"),
                "liens_candidats": ("pub_id", "question_id"),
                "enonces": ("enonce_id",), "question_sources": ("source_id",),
                "bibliographie_question": ("question_id", "pub_id", "source_pub_id")}


def entetes(table):
    return [c[0] for c in SCHEMA[table][1]]


def ecrire_csv_vides():
    os.makedirs(DATA, exist_ok=True)
    for t in SCHEMA:
        p = os.path.join(DATA, t + ".csv")
        if os.path.exists(p) and os.path.getsize(p) > 0:
            print("  existe déjà, non touché :", t + ".csv"); continue
        with open(p, "w", encoding="utf-8", newline="") as f:
            csv.writer(f, delimiter=SEP, lineterminator="\n").writerow(entetes(t))
        print("  créé :", t + ".csv")


def ecrire_colonnes_md():
    L = ["# Base ICU Atlas : description des colonnes", "",
         "> Généré par `scripts/schema_base.py` : **ne pas éditer à la main** (modifier `SCHEMA` puis relancer).", "",
         "- Fichiers CSV UTF-8, séparateur `;`, une ligne d'en-tête. Valeurs multiples dans une cellule : séparées par `|`.",
         "- Dates `AAAA-MM-JJ` ; nombres avec point décimal.",
         "- Domaines et thématiques : codes de `config/taxonomie.yaml` (seule source ; jamais recopiés dans les CSV).",
         "- Contrôle : `/usr/bin/python3 scripts/schema_base.py --check`.", "",
         "```", "publications ─┬─ physio | observationnel | essais | revues | recos   (selon type, même pub_id)",
         "              ├─ bibliometrie                                       (automatique)",
         "              └─ publication_question ── questions ──┬── config/taxonomie.yaml (thematique → domaine, thematiques_liees)",
         "                                                     ├── questions (question_parent : variantes → question parent)",
         "                                                     └── decisions (journal de toutes les modifications de l'organisation)",
         "```", "",
         "## Fichiers hors tables", "",
         "### `config/taxonomie.yaml` : domaines et thématiques (seule source)", "",
         "| Champ | Description |", "|---|---|",
         "| `version` | Version de la taxonomie (historique : note Obsidian `01_Architecture_carte.md`). |",
         "| `types[]` : `code`, `nom`, `description` | Types de thématiques, dans l'ordre d'affichage : `situation` (ce que le patient a), `diagnostic` (examens, biomarqueurs, scores, pronostic), `traitement` (ce que l'on fait, surveillance comprise), `organisation` (admission, fin de vie, familles, organisation des soins). |",
         "| `domaines[]` : `code`, `nom`, `court`, `description`, `couleur` | Domaine (porte d'entrée par organe) : code immuable, nom de 1 à 3 mots, `court` = 1 mot si la place manque, `description` = infobulle, couleur de la carte. |",
         "| `domaines[].problematiques[]` : `code`, `type`, `nom`, `court` | Thématique (clé technique historique : `problematiques`) : code immuable `DOMAINE-XXX`, jamais réutilisé ; `type` (liste `types` ; attribué et vérifié par l'agent Délimiteur du panel) ; `nom` complet (infobulle, fiche) ; `court` (libellé de la carte). |",
         "| `origine`, `creee_le` | `initiale` (taxonomie de départ, valeur par défaut si absent), `automatique` (regroupement) ou `utilisateur` (carte) ; date de création. |",
         "| `etat` | `active` (défaut si absent), `provisoire` (créée pour une question sans thématique pertinente, devient active à 3 questions), `supprimee`, `fusionnee:CODE`. Une thématique supprimée ou fusionnée reste dans le fichier (le journal y fait référence) mais n'est plus affichée ni utilisable pour ranger. |",
         "| `origine` : `automatique` | Créée par le panel d'agents ou l'ancien regroupement automatique. |",
         "",
         "### `data/propositions/`", "",
         "Travail du panel de trois agents (`scripts/panel_agents.py`) : `panel_AAAA-MM-JJ.json` (propositions du tour 1 et votes du tour 2, réponses brutes des agents) et `panel_AAAA-MM-JJ.md` (rapport : adoptés, à arbitrer, rejetés). `memoire_panel.csv` : mémoire du panel (1 ligne = 1 option d'un scrutin d'un passage appliqué : date, passage, scrutin, clé, option, libellé, résultat adopte / rejete, votes, raisons, objet) ; donnée aux agents dans la consigne et utilisée pour l'inertie (une proposition rejetée depuis moins de 90 jours exige l'unanimité dès le premier vote). `regroupements_2026-12-17.json` : export du premier regroupement automatique (méthode par mots-clés abandonnée le 17/12), cité par le journal. Les questions candidates du pilote, autrefois dans `questions_pilote.csv`, sont dans `questions.csv` depuis le 17/12 (R1).", ""]
    for t, (desc, cols) in SCHEMA.items():
        L += ["## `%s.csv`" % t, "", desc, "", "| Colonne | Oblig. | Valeurs autorisées | Description |", "|---|---|---|---|"]
        for nom, obl, val, d in cols:
            if val is None: v = "texte libre"
            elif isinstance(val, str): v = {"@taxonomie:domaine": "code de domaine (taxonomie.yaml)", "@taxonomie:thematique": "code de thématique (taxonomie.yaml)", "@taxonomie:thematiques": "codes de thématiques (taxonomie.yaml), séparés par \\|", "@taxonomie:code": "code de thématique (taxonomie.yaml), domaine quelconque", "@cle:publications": "pub_id existant", "@cle:questions": "question_id existant", "@cle:enonces": "enonce_id existant"}[val]
            else: v = " · ".join("`%s`" % x for x in val)
            L.append("| `%s` | %s | %s | %s |" % (nom, "✔" if obl else "", v, d.replace("|", "\\|")))
        L.append("")
    open(os.path.join(DATA, "colonnes.md"), "w", encoding="utf-8").write("\n".join(L))
    print("  régénéré : colonnes.md")


def lire(t):
    with open(os.path.join(DATA, t + ".csv"), encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, delimiter=SEP))


def check():
    import yaml
    with open(os.path.join(ROOT, "config", "taxonomie.yaml"), encoding="utf-8") as f:
        tax = yaml.safe_load(f)
    doms = {d["code"] for d in tax["domaines"]}
    them = {p["code"]: d["code"] for d in tax["domaines"] for p in d["problematiques"]}
    etat = {p["code"]: p.get("etat", "active") for d in tax["domaines"] for p in d["problematiques"]}
    err = []; rows = {}
    types = [x["code"] for x in tax.get("types", [])]
    vus = set()
    for d in tax["domaines"]:
        for p in d["problematiques"]:
            c = p["code"]
            if c in vus: err.append("taxonomie.yaml : code %s en double" % c)
            vus.add(c)
            if p.get("type") not in types: err.append("taxonomie.yaml : %s type %s inconnu" % (c, p.get("type")))
            if p.get("origine", "initiale") not in ("initiale", "automatique", "utilisateur"): err.append("taxonomie.yaml : %s origine %s inconnue" % (c, p.get("origine")))
            e = str(p.get("etat", "active"))
            if not (e in ("active", "provisoire", "supprimee") or (e.startswith("fusionnee:") and e[10:] in them)):
                err.append("taxonomie.yaml : %s etat %s non autorisé (active, provisoire, supprimee, fusionnee:CODE)" % (c, e))
    entete_ko = False
    for t in SCHEMA:
        r = lire(t)
        if not r or r[0] != entetes(t):
            err.append("%s.csv : en-tête différent du schéma" % t); entete_ko = True; continue
        for i, x in enumerate(r[1:], start=2):
            if len(x) != len(r[0]):
                err.append("%s.csv l.%d : %d cellules au lieu de %d" % (t, i, len(x), len(r[0])))
                entete_ko = True
        rows[t] = [dict(zip(r[0], x)) for x in r[1:]]
    if entete_ko: return fin(err, rows)
    # Enforce actual primary keys, including the many-to-many pair.
    for t, data in rows.items():
        keys = PRIMARY_KEYS.get(t, ("pub_id",))
        seen = set()
        for x in data:
            key = tuple(x.get(k, "") for k in keys)
            if key in seen:
                err.append("%s : clé %s en double (%s)" % (t, "/".join(keys), "/".join(key)))
            seen.add(key)
    pubs = {x["pub_id"]: x for x in rows["publications"]}
    ques = {x["question_id"] for x in rows["questions"]}
    if len(pubs) != len(rows["publications"]): err.append("publications : pub_id en double")
    dois = [x["doi"].lower() for x in rows["publications"] if x["doi"]]
    if len(dois) != len(set(dois)): err.append("publications : DOI en double")
    enonces = {x["enonce_id"]: x for x in rows["enonces"]}
    soustable = {"physio": "physio", "obs": "observationnel", "essai": "essais", "essai_en_cours": "essais", "revue": "revues", "reco": "recos"}
    for t, (_, cols) in SCHEMA.items():
        for i, x in enumerate(rows[t], start=2):
            for nom, obl, val, _d in cols:
                v = x.get(nom, "").strip()
                if not v:
                    if obl: err.append("%s.csv l.%d : %s vide" % (t, i, nom))
                    continue
                if isinstance(val, list):
                    single = t in ("liens_candidats","enonces") or nom in ("etat_question","etat_lien")
                    bad = ([v] if v not in val else []) if single else [y for y in v.split(MULTI) if y.strip() not in val]
                    if bad: err.append("%s.csv l.%d : %s = %s non autorisé" % (t, i, nom, bad))
                elif val == "@taxonomie:domaine" and v not in doms: err.append("%s.csv l.%d : domaine %s absent de taxonomie.yaml" % (t, i, v))
                elif val == "@taxonomie:thematique":
                    if v not in them: err.append("%s.csv l.%d : thématique %s absente de taxonomie.yaml" % (t, i, v))
                    elif etat.get(v, "active") not in ("active", "provisoire"): err.append("%s.csv l.%d : thématique %s %s (ranger ailleurs)" % (t, i, v, etat[v]))
                elif val == "@taxonomie:thematiques":
                    bad = [y for y in v.split(MULTI) if y.strip() not in them]
                    if bad: err.append("%s.csv l.%d : thématiques liées %s absentes de taxonomie.yaml" % (t, i, bad))
                    if x.get("thematique") in v.split(MULTI): err.append("%s.csv l.%d : la thématique de rangement est répétée dans %s" % (t, i, nom))
                elif val == "@cle:publications" and v not in pubs: err.append("%s.csv l.%d : pub_id %s inconnu" % (t, i, v))
                elif val == "@cle:enonces" and v not in enonces: err.append("%s.csv l.%d : énoncé inconnu %s" % (t,i,v))
                elif val == "@taxonomie:code" and v not in them: err.append("%s.csv l.%d : thématique %s absente de taxonomie.yaml" % (t, i, v))
                elif val == "@cle:questions" and v not in ques: err.append("%s.csv l.%d : question_id %s inconnu" % (t, i, v))
                if nom == "question_parent" and v:
                    par = next((y for y in rows["questions"] if y["question_id"] == v), {})
                    if par.get("question_parent"): err.append("questions.csv l.%d : %s a elle-même un parent (un seul niveau)" % (i, v))
                    if v == x.get("question_id"): err.append("questions.csv l.%d : une question ne peut pas être son propre parent" % i)
            if t in soustable.values() or t == "bibliometrie":
                p = pubs.get(x.get("pub_id"))
                if not p: err.append("%s.csv l.%d : pub_id %s absent de publications" % (t, i, x.get("pub_id")))
                elif t != "bibliometrie" and soustable.get(p["type"]) != t: err.append("%s.csv l.%d : %s est de type %s" % (t, i, p["pub_id"], p["type"]))
    import json
    qmap = {q["question_id"]: q for q in rows["questions"]}
    for q in rows["questions"]:
        target = q.get("question_canonique", "")
        if q["etat_question"] == "fusionnee":
            if not target or target == q["question_id"] or qmap.get(target, {}).get("etat_question") != "active":
                err.append("questions : alias %s sans cible active distincte" % q["question_id"])
        elif target:
            err.append("questions : question_canonique réservé aux questions fusionnées")
    for link in rows["publication_question"]:
        if link["etat_lien"] == "interprete" and pubs.get(link["pub_id"], {}).get("type") == "non_classe":
            err.append("publication_question : publication à classer avant interprétation")
        if link["etat_lien"] == "interprete" and (link["sens"] == "indetermine" or link["role"] == "a_evaluer"):
            err.append("publication_question : interprétation incomplète %s/%s" % (link["pub_id"],link["question_id"]))
        if link['etat_lien'] == 'en_conflit' and (link['pertinence'] != 'a_confirmer' or link['sens'] != 'indetermine' or link['role'] != 'a_evaluer'):
            err.append('publication_question : conflit interprété ou pertinence affirmée')
        if link['etat_lien'] != 'en_conflit' and link['pertinence'] == 'a_confirmer':
            err.append('publication_question : pertinence à confirmer hors conflit')
    for source in rows["question_sources"]:
        if source["enonce_id"] and enonces.get(source["enonce_id"], {}).get("pub_id") != source["pub_id"]:
            err.append("question_sources : énoncé d’un autre document")
    accepted = {(x["pub_id"],x["question_id"]) for x in rows["publication_question"]}
    for row in rows['bibliographie_question']:
        try:
            proofs=json.loads(row['preuves'])
            if not isinstance(proofs,list) or not proofs:raise ValueError()
            for proof in proofs:
                if not isinstance(proof,dict) or proof.get('document')!=row['source_pub_id']:raise ValueError()
                if not isinstance(proof.get('passage'),str) or not proof['passage']:raise ValueError()
                if type(proof.get('debut')) is not int or type(proof.get('fin')) is not int:raise ValueError()
                if proof['debut']<0 or proof['fin']-proof['debut']!=len(proof['passage']):raise ValueError()
        except (ValueError,TypeError,KeyError):
            err.append('bibliographie_question : citation documentaire invalide')
    for candidate in rows["liens_candidats"]:
        for col in ("evaluation_pico", "preuves"):
            try:
                parsed=json.loads(candidate[col])
                if not isinstance(parsed,dict): raise ValueError()
                if col=="evaluation_pico" and not {"population","intervention","comparateur"} <= parsed.keys(): raise ValueError()
            except (ValueError,TypeError): err.append("liens_candidats : JSON invalide ou incomplet %s" % col)
        if candidate["etat"] == "accepte" and (candidate["pub_id"],candidate["question_id"]) not in accepted:
            err.append("liens_candidats : accepté sans rattachement")
        if candidate["etat"] == "rejete" and not candidate["decision_motif"]:
            err.append("liens_candidats : refus sans justification")
    # References stored as plain text in the schema still need foreign-key checks.
    for t, col, expected_type in (("revues", "etudes_incluses", None), ("recos", "remplace", "reco"), ("questions", "ma_reference", "revue")):
        for x in rows[t]:
            for ref in filter(None, (v.strip() for v in x.get(col, "").split(MULTI))):
                if ref not in pubs:
                    err.append("%s : %s référence inconnue %s" % (t, col, ref))
                elif expected_type and pubs[ref]["type"] != expected_type:
                    err.append("%s : %s %s doit être de type %s" % (t, col, ref, expected_type))
    pmids = [x["pmid"].strip() for x in rows["publications"] if x["pmid"].strip()]
    if len(pmids) != len(set(pmids)):
        err.append("publications : PMID en double")
    for x in rows["publications"]:
        if x["type"] == "essai_en_cours" and not x["nct"].strip():
            err.append("publications : %s essai en cours sans registre" % x["pub_id"])
    ids = {x["id"] for x in rows["decisions"]}
    if len(ids) != len(rows["decisions"]): err.append("decisions : id en double")
    # questions supprimées (question parent dissoute) : restent citables dans le journal
    supprimees = {x["objet_id"] for x in rows["decisions"] if x["objet"] == "question" and x["action"] == "supprimer"}
    for i, x in enumerate(rows["decisions"], start=2):
        o, a = x["objet"], x["action"]
        if o == "question" and x["objet_id"] not in ques and x["objet_id"] not in supprimees: err.append("decisions.csv l.%d : question %s inconnue" % (i, x["objet_id"]))
        if o == "thematique" and x["objet_id"] not in them: err.append("decisions.csv l.%d : thématique %s absente de taxonomie.yaml" % (i, x["objet_id"]))
        if o == "decision" and x["objet_id"] not in ids: err.append("decisions.csv l.%d : décision %s inconnue" % (i, x["objet_id"]))
        if a in ("relier", "denouer", "ranger"):
            bad = [y for y in (x["avant"], x["apres"]) if y and y not in them]
            if bad: err.append("decisions.csv l.%d : thématique(s) %s absente(s) de taxonomie.yaml" % (i, bad))
        for c in [y for y in x["conflit"].split(MULTI) if y]:
            if c != "vote_echoue" and c not in ids: err.append("decisions.csv l.%d : conflit %s : ni vote_echoue ni id de décision" % (i, c))
    for p in rows["publications"]:
        if p["statut_tri"] == "exclu" and not p["motif_exclusion"]: err.append("publications : %s exclu sans motif" % p["pub_id"])
        if p["statut_tri"] == "retenu" and p["type"] not in soustable:
            err.append("publications : %s doit être classé avant d’être retenu" % p["pub_id"])
        elif p["statut_tri"] == "retenu" and p["pub_id"] not in {x["pub_id"] for x in rows[soustable[p["type"]]]}:
            err.append("publications : %s retenu mais absent de %s.csv" % (p["pub_id"], soustable[p["type"]]))
    return fin(err, rows)


def fin(err, rows):
    print("Tables :", ", ".join("%s %d" % (t, len(r)) for t, r in rows.items()))
    for e in err: print("  ✗", e)
    print("OK : aucune erreur." if not err else "%d erreur(s)." % len(err))
    return 1 if err else 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check())
    ecrire_csv_vides(); ecrire_colonnes_md()
