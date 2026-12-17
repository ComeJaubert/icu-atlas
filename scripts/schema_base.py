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
    ("type", True, ["physio", "obs", "essai", "essai_en_cours", "revue", "reco"], "Détermine la sous-table qui décrit la publication. Un essai en cours garde son pub_id : à sa publication, type passe à essai et on ajoute DOI/PMID."),
    ("doi", False, None, "DOI sans préfixe https://doi.org/. Obligatoire s'il existe ; unique."),
    ("pmid", False, None, "PMID PubMed."),
    ("nct", False, None, "Numéro de registre (NCT, ISRCTN, ACTRN…). Obligatoire pour essai_en_cours."),
    ("acronyme", False, None, "Acronyme de l'étude (ARMA, ROSE…)."),
    ("premier_auteur", False, None, "Nom du premier auteur, ou groupe (ARDSNet)."),
    ("annee", True, None, "Année de publication (ou de début pour un essai en cours)."),
    ("revue", False, None, "Abréviation PubMed de la revue (N Engl J Med)."),
    ("titre", True, None, "Titre original."),
    ("statut_tri", True, ["a_trier", "retenu", "exclu"], "a_trier : pas encore examinée ; retenu : décrite dans sa sous-table ; exclu : hors sujet (motif obligatoire)."),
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
    ("statut_registre", False, ["pas_commence", "recrutement", "actif", "termine", "arrete"], "Essai en cours : statut dans le registre."),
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
    ("date_maj", True, None, "AAAA-MM-JJ de l'interrogation."),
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
    ("retracte", False, OUI_NON, "Rétraction ou expression of concern (OpenAlex, Crossref)."),
]),
"questions": ("1 ligne = 1 question clinique (une décision, format PICO). Domaine et thématique sont des CODES de config/taxonomie.yaml (non recopiés ici). Les thématiques sans question (trous) sont calculées, pas saisies.", [
    ("question_id", True, None, "DOMAINE-THEMATIQUE-NN (ex. VENT-SDRA-01). Immuable."),
    ("question", True, None, "La décision, formulée comme une question (« SDRA P/F < 150 : curarisation 48 h ou sédation légère ? »)."),
    ("domaine", True, "@taxonomie:domaine", "Code du domaine principal (config/taxonomie.yaml)."),
    ("thematique", True, "@taxonomie:thematique", "Code de la thématique (config/taxonomie.yaml), qui doit appartenir au domaine."),
    ("domaines_secondaires", False, None, "Codes de domaine, séparés par |."),
    ("thematiques_liees", False, "@taxonomie:thematiques", "Autres thématiques (tout type) que la question concerne, séparées par | (HEMO-CHOC|VENT-SDRA). Crée les liens de la carte : la question apparaît aussi quand on ouvre ces thématiques."),
    ("population", True, None, "PICO."),
    ("intervention", True, None, "PICO."),
    ("comparateur", True, None, "PICO."),
    ("critere_principal", True, None, "PICO."),
    ("origine_question", False, ["reco", "research_agenda", "james_lind", "cochrane", "essai_en_cours", "orpheline", "autre"], "D'où vient la question (méthode § 5)."),
    ("type_intervention", False, ["pharmacologique", "ventilatoire", "liquide_transfusion", "strategie_protocole", "monitorage", "diagnostic_biomarqueur", "organisation", "procedure_dispositif"], "Facette ; plusieurs valeurs séparées par |."),
    ("phase", False, ["prevention", "diagnostic", "reanimation_initiale", "optimisation_stabilisation", "desescalade_sevrage", "apres_reanimation"], "Facette ; plusieurs valeurs séparées par |."),
    ("hors_reanimation", False, OUI_NON, "oui = question gardée mais hors du champ strict de la réanimation (préhospitalier, programme hospitalier, suivi en ville) ; marquée « hors réa » sur la carte (D3)."),
    ("contexte", False, ["medecine", "chirurgie_postop", "cardio", "traumatologie", "immunodeprime", "tout_patient"], "Facette ; plusieurs valeurs séparées par |."),
    ("themes", False, None, "Étiquettes transversales libres (sepsis|corticoides)."),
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
    ("pubmed_requete", False, None, "Requête PubMed reproductible."),
    ("date_recherche", False, None, "AAAA-MM-JJ de la dernière exécution."),
    ("rappel", False, None, "Rappel sur les études clés (x/y) ; doit être 100 %."),
    ("ma_reference", False, None, "pub_id de la méta-analyse de référence contrôlée (exhaustivité)."),
    ("derniere_revue", False, None, "AAAA-MM-JJ."),
    ("prochaine_revue", False, None, "AAAA-MM-JJ (≤ 12 mois)."),
]),
"publication_question": ("1 ligne = 1 publication placée sur 1 question. Porte le JUGEMENT propre à ce couple ; les faits restent dans les tables publications.", [
    ("pub_id", True, "@cle:publications", "Clé (publications)."),
    ("question_id", True, "@cle:questions", "Clé (questions)."),
    ("sens", True, ["pour", "contre", "neutre"], "Vis-à-vis de l'intervention de la question."),
    ("role", True, ["fondateur", "pivot", "confirmatoire", "renversant", "signal", "consensus", "contexte"], "Place dans l'histoire de la question."),
    ("pertinence", True, ["directe", "indirecte"], "directe : le PICO de la publication correspond à celui de la question."),
    ("poids", False, ["0", "1", "2", "3"], "Calculé (type, qualité, bibliométrie, pertinence) ; ne pas saisir."),
    ("enonce", False, None, "Reco : texte court de l'énoncé visant cette question."),
    ("force", False, ["forte", "faible", "avis_experts", "pas_de_reco"], "Reco : force de l'énoncé."),
    ("certitude_grade", False, ["elevee", "moderee", "faible", "tres_faible"], "Reco : certitude publiée (hors calcul du statut)."),
    ("date_lien", True, None, "AAAA-MM-JJ."),
    ("par", False, ["papers", "cartographe", "guidelines", "arbitre", "humain"], "Qui a créé le lien."),
    ("commentaire", False, None, ""),
]),
"liens_decisions": ("1 ligne = 1 décision sur le rangement ou les liens d'une question (modification faite dans la carte, regroupement automatique). Mémoire et garde-fou : un traitement automatique ne défait jamais une décision de l'utilisateur (la dernière décision sur un couple question × thématique fait foi). Écrite par appliquer_modifications.py et regrouper_questions.py, jamais à la main.", [
    ("date", True, None, "AAAA-MM-JJ."),
    ("question_id", False, None, "Question (questions.csv ou propositions) ; vide pour creer_thematique."),
    ("action", True, ["relier", "denouer", "ranger", "creer_thematique", "renommer_thematique"], "relier / denouer : lien vers une autre thématique ; ranger : nouvelle thématique de rangement ; creer_thematique : ajout à taxonomie.yaml ; renommer_thematique : nom raccourci parce qu'un sujet a désormais sa propre thématique (commentaire = ancien → nouveau)."),
    ("thematique", True, "@taxonomie:code", "Thématique concernée."),
    ("ancienne_thematique", False, "@taxonomie:code", "ranger : rangement précédent (qui devient une thématique liée)."),
    ("par", True, ["utilisateur", "automatique"], "utilisateur = décision verrouillée pour les traitements automatiques."),
    ("source", False, None, "Fichier d'export, ou script et règle de regroupement."),
    ("commentaire", False, None, ""),
]),
}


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
         "              └─ publication_question ── questions ── config/taxonomie.yaml", "```", ""]
    for t, (desc, cols) in SCHEMA.items():
        L += ["## `%s.csv`" % t, "", desc, "", "| Colonne | Oblig. | Valeurs autorisées | Description |", "|---|---|---|---|"]
        for nom, obl, val, d in cols:
            if val is None: v = "texte libre"
            elif isinstance(val, str): v = {"@taxonomie:domaine": "code de domaine (taxonomie.yaml)", "@taxonomie:thematique": "code de thématique (taxonomie.yaml)", "@taxonomie:thematiques": "codes de thématiques (taxonomie.yaml), séparés par \\|", "@taxonomie:code": "code de thématique (taxonomie.yaml), domaine quelconque", "@cle:publications": "pub_id existant", "@cle:questions": "question_id existant"}[val]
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
    tax = yaml.safe_load(open(os.path.join(ROOT, "config", "taxonomie.yaml"), encoding="utf-8"))
    doms = {d["code"] for d in tax["domaines"]}
    them = {p["code"]: d["code"] for d in tax["domaines"] for p in d["problematiques"]}
    err = []; rows = {}
    for t in SCHEMA:
        r = lire(t)
        if not r or r[0] != entetes(t):
            err.append("%s.csv : en-tête différent du schéma" % t); continue
        rows[t] = [dict(zip(r[0], x)) for x in r[1:]]
    if err: return fin(err, rows)
    pubs = {x["pub_id"]: x for x in rows["publications"]}
    ques = {x["question_id"] for x in rows["questions"]}
    if len(pubs) != len(rows["publications"]): err.append("publications : pub_id en double")
    dois = [x["doi"].lower() for x in rows["publications"] if x["doi"]]
    if len(dois) != len(set(dois)): err.append("publications : DOI en double")
    soustable = {"physio": "physio", "obs": "observationnel", "essai": "essais", "essai_en_cours": "essais", "revue": "revues", "reco": "recos"}
    for t, (_, cols) in SCHEMA.items():
        for i, x in enumerate(rows[t], start=2):
            for nom, obl, val, _d in cols:
                v = x.get(nom, "").strip()
                if not v:
                    if obl: err.append("%s.csv l.%d : %s vide" % (t, i, nom))
                    continue
                if isinstance(val, list):
                    bad = [y for y in v.split(MULTI) if y.strip() not in val]
                    if bad: err.append("%s.csv l.%d : %s = %s non autorisé" % (t, i, nom, bad))
                elif val == "@taxonomie:domaine" and v not in doms: err.append("%s.csv l.%d : domaine %s absent de taxonomie.yaml" % (t, i, v))
                elif val == "@taxonomie:thematique":
                    if v not in them: err.append("%s.csv l.%d : thématique %s absente de taxonomie.yaml" % (t, i, v))
                    elif them[v] != x.get("domaine"): err.append("%s.csv l.%d : %s n'appartient pas au domaine %s" % (t, i, v, x.get("domaine")))
                elif val == "@taxonomie:thematiques":
                    bad = [y for y in v.split(MULTI) if y.strip() not in them]
                    if bad: err.append("%s.csv l.%d : thématiques liées %s absentes de taxonomie.yaml" % (t, i, bad))
                    if x.get("thematique") in v.split(MULTI): err.append("%s.csv l.%d : la thématique de rangement est répétée dans %s" % (t, i, nom))
                elif val == "@cle:publications" and v not in pubs: err.append("%s.csv l.%d : pub_id %s inconnu" % (t, i, v))
                elif val == "@taxonomie:code" and v not in them: err.append("%s.csv l.%d : thématique %s absente de taxonomie.yaml" % (t, i, v))
                elif val == "@cle:questions" and v not in ques: err.append("%s.csv l.%d : question_id %s inconnu" % (t, i, v))
            if t in soustable.values() or t == "bibliometrie":
                p = pubs.get(x.get("pub_id"))
                if not p: err.append("%s.csv l.%d : pub_id %s absent de publications" % (t, i, x.get("pub_id")))
                elif t != "bibliometrie" and soustable[p["type"]] != t: err.append("%s.csv l.%d : %s est de type %s" % (t, i, p["pub_id"], p["type"]))
    for p in rows["publications"]:
        if p["statut_tri"] == "exclu" and not p["motif_exclusion"]: err.append("publications : %s exclu sans motif" % p["pub_id"])
        if p["statut_tri"] == "retenu" and p["pub_id"] not in {x["pub_id"] for x in rows[soustable[p["type"]]]}:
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
