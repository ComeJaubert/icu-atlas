#!/usr/bin/env python3
"""Génère les fiches question de DÉMONSTRATION (pilote ICU-APP).

Les essais et recommandations ci-dessous sont saisis de mémoire pour le prototype.
`verify_pubmed.py` contrôle ensuite chaque essai sur PubMed (PMID) ; tout ce qui
n'est pas confirmé reste marqué « non vérifié ». Aucun statut n'est validé.
Usage : python3 seed_demo.py   (n'écrase pas une fiche existante)
"""
import os
import yaml

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib_notes import ROOT, QDIR  # noqa: E402
TODAY = "2026-12-14"


def T(acr, an, n, res, journal, q=None, note=""):
    return {"acronyme": acr, "annee": an, "n": n, "resultat": res,
            "journal": journal, "pubmed_query": q, "note": note,
            "pmid": None, "verifie": False}


def R(soc, an, txt, force, pays="INT"):
    return {"societe": soc, "annee": an, "texte_court": txt, "force": force,
            "origine": pays, "verifie": False}


Q = [
    # ------------------------------------------------------------ HEMO
    dict(id="HEMO-CHOC-01", titre="Hydrocortisone (± fludrocortisone) dans le choc septique",
         domaine="HEMO", problematique="HEMO-CHOC", themes=["sepsis", "corticoides"],
         pico=dict(population="Choc septique sous vasopresseurs", intervention="Hydrocortisone 200 mg/j ± fludrocortisone",
                   comparateur="Placebo", critere_principal="Mortalité J90"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="discordants", consensus=2, activite="active"),
         statut="3-debat", sens="indetermine",
         verdict="Accélère la résolution du choc ; bénéfice sur la mortalité discordant (ADRENAL neutre, APROCCHSS positif avec fludrocortisone). Rôle de la fludrocortisone à l'étude.",
         essais_cles=[T("ADRENAL", 2018, 3800, "neutre", "N Engl J Med", "ADRENAL[ti] hydrocortisone septic shock"),
                      T("APROCCHSS", 2018, 1241, "positif", "N Engl J Med", "hydrocortisone plus fludrocortisone septic shock Annane 2018")],
         recommandations=[R("SSC", 2021, "Suggère l'hydrocortisone si besoin persistant de vasopresseurs", "faible")],
         veille=dict(ct_cond="septic shock", ct_intr="hydrocortisone OR fludrocortisone")),
    dict(id="HEMO-CHOC-02", titre="Vasopressine en association précoce à la noradrénaline",
         domaine="HEMO", problematique="HEMO-CHOC", themes=["sepsis", "vasopresseurs"],
         pico=dict(population="Choc septique", intervention="Vasopressine associée", comparateur="Noradrénaline seule",
                   critere_principal="Mortalité J28"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=2, activite="active"),
         statut="3-debat", sens="indetermine",
         verdict="RCT neutres sur la mortalité mais recommandation faible favorable (épargne de noradrénaline) ; le moment d'introduction est l'objet d'essais en cours.",
         essais_cles=[T("VASST", 2008, 778, "neutre", "N Engl J Med", "vasopressin versus norepinephrine infusion septic shock Russell 2008"),
                      T("VANISH", 2016, 409, "neutre", "JAMA", "VANISH vasopressin septic shock kidney failure 2016")],
         recommandations=[R("SSC", 2021, "Suggère d'ajouter la vasopressine plutôt qu'augmenter la noradrénaline (0,25–0,5 µg/kg/min)", "faible")],
         veille=dict(ct_cond="septic shock", ct_intr="vasopressin")),
    dict(id="HEMO-PERF-01", titre="Cible de PAM 65 mmHg vs cible plus élevée",
         domaine="HEMO", problematique="HEMO-PERF", themes=["sepsis"],
         pico=dict(population="Choc vasoplégique / septique", intervention="PAM cible 80–85 mmHg", comparateur="PAM 65–70 mmHg",
                   critere_principal="Mortalité J28/J90"),
         facettes=dict(type_intervention=["stratégie/protocole"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
         statut="5-etabli", sens="ne_pas_faire",
         verdict="Viser plus haut que 65 mmHg n'améliore pas la survie (SEPSISPAM, 65 trial). Cible initiale : 65 mmHg.",
         essais_cles=[T("SEPSISPAM", 2014, 776, "neutre", "N Engl J Med", "high versus low blood-pressure target septic shock Asfar 2014"),
                      T("65 trial", 2020, 2600, "neutre", "JAMA", "permissive hypotension vasopressor older patients 65 trial Lamontagne 2020")],
         recommandations=[R("SSC", 2021, "Recommande une PAM cible initiale de 65 mmHg plutôt que plus élevée", "forte")],
         veille=dict(ct_cond="septic shock OR vasodilatory shock", ct_intr="mean arterial pressure target")),
    dict(id="HEMO-PERF-02", titre="Early goal-directed therapy (protocole de Rivers)",
         domaine="HEMO", problematique="HEMO-PERF", themes=["sepsis"],
         pico=dict(population="Sepsis sévère / choc septique aux urgences", intervention="EGDT protocolisée (ScvO2, PVC)",
                   comparateur="Soins usuels", critere_principal="Mortalité"),
         facettes=dict(type_intervention=["stratégie/protocole", "monitorage"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
         statut="renverse", sens="ne_pas_faire",
         verdict="Bénéfice initial (Rivers 2001) non reproduit par trois grands RCT multicentriques (ProCESS, ARISE, ProMISe). Abandonné.",
         essais_cles=[T("Rivers", 2001, 263, "positif", "N Engl J Med", "early goal-directed therapy severe sepsis septic shock Rivers 2001"),
                      T("ProCESS", 2014, 1341, "neutre", "N Engl J Med", "randomized trial of protocol-based care for early septic shock 2014"),
                      T("ARISE", 2014, 1600, "neutre", "N Engl J Med", "goal-directed resuscitation patients early septic shock ARISE 2014"),
                      T("ProMISe", 2015, 1260, "neutre", "N Engl J Med", "trial of early goal-directed resuscitation septic shock Mouncey 2015")],
         recommandations=[R("SSC", 2021, "N'est plus recommandée", "—")],
         veille=dict(ct_cond="septic shock", ct_intr="goal-directed")),
    dict(id="HEMO-REMP-01", titre="Cristalloïdes balancés vs NaCl 0,9 %",
         domaine="HEMO", problematique="HEMO-REMP", themes=["sepsis", "solutes"],
         pico=dict(population="Patients de réanimation", intervention="Cristalloïde balancé", comparateur="NaCl 0,9 %",
                   critere_principal="Mortalité / MAKE30"),
         facettes=dict(type_intervention=["liquide/transfusion"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="discordants", consensus=2, activite="calme"),
         statut="3-debat", sens="indetermine",
         verdict="Signal favorable aux balancés (SMART, critère rénal composite) non confirmé sur la mortalité (BaSICS, PLUS). Différence au mieux faible.",
         essais_cles=[T("SMART", 2018, 15802, "positif", "N Engl J Med", "balanced crystalloids versus saline critically ill adults Semler 2018"),
                      T("BaSICS", 2021, 11052, "neutre", "JAMA", "BaSICS balanced solution versus saline 2021"),
                      T("PLUS", 2022, 5037, "neutre", "N Engl J Med", "balanced multielectrolyte solution versus saline critically ill adults Finfer 2022")],
         recommandations=[R("SSC", 2021, "Suggère les cristalloïdes balancés plutôt que le NaCl 0,9 %", "faible")],
         veille=dict(ct_cond="critical illness OR sepsis", ct_intr="balanced crystalloid OR saline")),
    dict(id="HEMO-REMP-02", titre="Stratégie liquidienne restrictive après le remplissage initial du choc septique",
         domaine="HEMO", problematique="HEMO-REMP", themes=["sepsis", "solutes"],
         pico=dict(population="Choc septique / hypotension septique", intervention="Restriction liquidienne (vasopresseurs précoces)",
                   comparateur="Stratégie libérale / usuelle", critere_principal="Mortalité J90"),
         facettes=dict(type_intervention=["stratégie/protocole", "liquide/transfusion"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=1, activite="active"),
         statut="4-consensus", sens="equivalent",
         verdict="Restreindre ou non donne une mortalité identique (CLASSIC, CLOVERS). Les recommandations ne tranchent pas encore ; essais en cours sur les solutés hors réanimation et le vasopresseur précoce.",
         essais_cles=[T("CLASSIC", 2022, 1554, "neutre", "N Engl J Med", "restriction of intravenous fluid ICU septic shock Meyhoff 2022"),
                      T("CLOVERS", 2023, 1563, "neutre", "N Engl J Med", "early restrictive or liberal fluid management sepsis-induced hypotension 2023")],
         recommandations=[R("SSC", 2021, "Données insuffisantes pour recommander une stratégie restrictive ou libérale", "pas de reco")],
         veille=dict(ct_cond="septic shock", ct_intr="fluid restriction OR restrictive fluid OR fluid OR norepinephrine early")),
    dict(id="HEMO-REMP-03", titre="Albumine en complément des cristalloïdes dans le choc septique",
         domaine="HEMO", problematique="HEMO-REMP", themes=["sepsis", "solutes"],
         pico=dict(population="Sepsis / choc septique", intervention="Albumine", comparateur="Cristalloïdes seuls",
                   critere_principal="Mortalité J28/J90"),
         facettes=dict(type_intervention=["liquide/transfusion"], phase=["réanimation initiale", "optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=2, activite="active"),
         statut="4-consensus", sens="equivalent",
         verdict="Pas de bénéfice de survie démontré (SAFE, ALBIOS) ; option si gros volumes de cristalloïdes. De grands essais sont en cours (ALCAMIST).",
         essais_cles=[T("SAFE", 2004, 6997, "neutre", "N Engl J Med", "comparison of albumin and saline fluid resuscitation intensive care unit 2004"),
                      T("ALBIOS", 2014, 1818, "neutre", "N Engl J Med", "albumin replacement patients severe sepsis septic shock Caironi 2014")],
         recommandations=[R("SSC", 2021, "Suggère l'albumine si gros volumes de cristalloïdes", "faible")],
         veille=dict(ct_cond="septic shock OR sepsis", ct_intr="albumin")),
    dict(id="HEMO-TRANSF-01", titre="Seuil transfusionnel restrictif (Hb 7 g/dL)",
         domaine="HEMO", problematique="HEMO-TRANSF", themes=["transfusion"],
         pico=dict(population="Réanimation générale, y compris choc septique", intervention="Transfusion si Hb < 7 g/dL",
                   comparateur="Seuil 9–10 g/dL", critere_principal="Mortalité"),
         facettes=dict(type_intervention=["liquide/transfusion"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
         statut="5-etabli", sens="faire",
         verdict="Seuil de 7 g/dL sûr en réanimation générale et dans le choc septique (TRICC, TRISS). Exceptions débattues : SCA, neuro-réanimation.",
         essais_cles=[T("TRICC", 1999, 838, "neutre", "N Engl J Med", "multicenter randomized controlled clinical trial transfusion requirements critical care Hebert 1999", "non-infériorité"),
                      T("TRISS", 2014, 1005, "neutre", "N Engl J Med", "lower versus higher hemoglobin threshold transfusion septic shock Holst 2014")],
         recommandations=[R("SSC", 2021, "Recommande une stratégie transfusionnelle restrictive", "forte")],
         veille=dict(ct_cond="anemia AND critical illness", ct_intr="transfusion threshold")),
    # ------------------------------------------------------------ VENT
    dict(id="VENT-SDRA-01", titre="Volume courant 6 mL/kg de poids idéal dans le SDRA",
         domaine="VENT", problematique="VENT-SDRA", themes=["sdra"],
         pico=dict(population="SDRA", intervention="Vt 6 mL/kg PIT, Pplat ≤ 30", comparateur="Vt 12 mL/kg",
                   critere_principal="Mortalité hospitalière"),
         facettes=dict(type_intervention=["ventilatoire"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
         statut="5-etabli", sens="faire",
         verdict="Pilier de la ventilation protectrice depuis ARMA (2000) : Vt 6 mL/kg PIT, Pplat ≤ 30 cmH2O.",
         essais_cles=[T("ARMA", 2000, 861, "positif", "N Engl J Med", "ventilation with lower tidal volumes acute lung injury ARDS 2000")],
         recommandations=[R("ESICM", 2023, "Recommande une ventilation à petit volume courant", "forte"),
                          R("SFAR/SRLF", 2019, "Vt ~6 mL/kg PIT", "forte", "FR")],
         veille=dict(ct_cond="ARDS", ct_intr="tidal volume")),
    dict(id="VENT-SDRA-02", titre="Décubitus ventral dans le SDRA modéré-sévère",
         domaine="VENT", problematique="VENT-SDRA", themes=["sdra"],
         pico=dict(population="SDRA, PaO2/FiO2 < 150", intervention="Décubitus ventral ≥ 16 h/j", comparateur="Décubitus dorsal",
                   critere_principal="Mortalité J28"),
         facettes=dict(type_intervention=["procédure/dispositif"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
         statut="5-etabli", sens="faire",
         verdict="Réduction majeure de la mortalité (PROSEVA) confirmée par méta-analyse : décubitus ventral précoce et prolongé si P/F < 150.",
         essais_cles=[T("PROSEVA", 2013, 466, "positif", "N Engl J Med", "prone positioning severe acute respiratory distress syndrome Guerin 2013")],
         recommandations=[R("ESICM", 2023, "Recommande le décubitus ventral si P/F < 150", "forte"),
                          R("SFAR/SRLF", 2019, "Décubitus ventral si P/F < 150", "forte", "FR")],
         veille=dict(ct_cond="ARDS", ct_intr="prone position")),
    dict(id="VENT-SDRA-03", titre="Curarisation précoce en perfusion continue dans le SDRA",
         domaine="VENT", problematique="VENT-SDRA", themes=["sdra", "curares"],
         pico=dict(population="SDRA modéré-sévère précoce", intervention="Cisatracurium 48 h", comparateur="Sédation légère, sans curare systématique",
                   critere_principal="Mortalité J90"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="discordants", consensus=2, activite="calme"),
         drapeaux=dict(divergence_FR_INT=True, reco_obsolete=True),
         statut="3-debat", sens="ne_pas_faire",
         verdict="ACURASYS positif, ROSE neutre : la curarisation systématique n'est plus soutenue (ESICM 2023), alors que les RFE 2019 la suggéraient. Usage au cas par cas.",
         essais_cles=[T("ACURASYS", 2010, 340, "positif", "N Engl J Med", "neuromuscular blockers early acute respiratory distress syndrome Papazian 2010"),
                      T("ROSE", 2019, 1006, "neutre", "N Engl J Med", "early neuromuscular blockade acute respiratory distress syndrome 2019")],
         recommandations=[R("ESICM", 2023, "Recommande de ne pas utiliser en routine les curares en perfusion continue", "forte"),
                          R("SFAR/SRLF", 2019, "Curares probablement à envisager précocement si P/F < 150", "faible", "FR")],
         veille=dict(ct_cond="ARDS", ct_intr="neuromuscular blockade OR cisatracurium")),
    dict(id="VENT-SDRA-04", titre="Manœuvres de recrutement prolongées à haute pression",
         domaine="VENT", problematique="VENT-SDRA", themes=["sdra"],
         pico=dict(population="SDRA modéré-sévère", intervention="Recrutement + PEP titrée sur la compliance", comparateur="Stratégie ARDSNet",
                   critere_principal="Mortalité J28"),
         facettes=dict(type_intervention=["ventilatoire"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=3, activite="calme"),
         statut="4-consensus", sens="ne_pas_faire",
         verdict="Délétère dans ART (surmortalité) : pas de recrutement prolongé à haute pression en routine.",
         essais_cles=[T("ART", 2017, 1010, "négatif", "JAMA", "lung recruitment maneuver PEEP titration ARDS Cavalcanti 2017", "surmortalité")],
         recommandations=[R("ESICM", 2023, "Recommande de ne pas faire de recrutement prolongé à haute pression", "forte")],
         veille=dict(ct_cond="ARDS", ct_intr="PEEP OR recruitment")),
    dict(id="VENT-ECMO-01", titre="ECMO veino-veineuse dans le SDRA très sévère",
         domaine="VENT", problematique="VENT-ECMO", themes=["sdra", "ecmo"],
         pico=dict(population="SDRA très sévère malgré optimisation", intervention="ECMO-VV précoce", comparateur="Ventilation conventionnelle (ECMO de sauvetage)",
                   critere_principal="Mortalité J60"),
         facettes=dict(type_intervention=["procédure/dispositif"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="discordants", consensus=2, activite="active"),
         statut="3-debat", sens="faire",
         verdict="EOLIA non significatif mais avec une forte tendance (35 % vs 46 %) et un cross-over important ; CESAR positif (transfert vers un centre). Indiquée chez des patients sélectionnés, en centre expert.",
         essais_cles=[T("CESAR", 2009, 180, "positif", "Lancet", "CESAR conventional ventilatory support versus extracorporeal membrane oxygenation 2009"),
                      T("EOLIA", 2018, 249, "neutre", "N Engl J Med", "extracorporeal membrane oxygenation severe acute respiratory distress syndrome Combes 2018")],
         recommandations=[R("ESICM", 2023, "Recommande l'ECMO-VV chez des patients sélectionnés en centre expert", "forte")],
         veille=dict(ct_cond="ARDS", ct_intr="ECMO OR extracorporeal")),
    dict(id="VENT-O2-01", titre="Oxygénation conservatrice vs libérale chez le patient ventilé",
         domaine="VENT", problematique="VENT-O2", themes=["oxygene"],
         pico=dict(population="Patients ventilés en réanimation", intervention="Cible de SpO2/PaO2 basse", comparateur="Cible haute / usuelle",
                   critere_principal="Mortalité J90"),
         facettes=dict(type_intervention=["ventilatoire"], phase=["optimisation/stabilisation"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=1, activite="brûlante"),
         statut="3-debat", sens="indetermine",
         verdict="ICU-ROX et HOT-ICU sont neutres ; la bonne cible et les sous-groupes (cérébrolésés, sepsis) sont débattus. Méga-essais en cours.",
         essais_cles=[T("ICU-ROX", 2020, 1000, "neutre", "N Engl J Med", "conservative oxygen therapy mechanically ventilated adults ICU-ROX 2020"),
                      T("HOT-ICU", 2021, 2928, "neutre", "N Engl J Med", "lower or higher oxygenation targets acute hypoxemic respiratory failure Schjorring 2021")],
         recommandations=[],
         veille=dict(ct_cond="respiratory failure OR critical illness OR mechanical ventilation", ct_intr="oxygen target OR oxygen therapy OR conservative oxygen")),
    dict(id="VENT-IRA-01", titre="Oxygénothérapie à haut débit dans l'IRA hypoxémique",
         domaine="VENT", problematique="VENT-IRA", themes=["oxygene"],
         pico=dict(population="IRA hypoxémique non hypercapnique", intervention="OHD", comparateur="Oxygène standard ou VNI",
                   critere_principal="Intubation / mortalité"),
         facettes=dict(type_intervention=["ventilatoire"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=2, activite="active"),
         statut="4-consensus", sens="faire",
         verdict="L'OHD est le support de première ligne (FLORALI) ; la place du casque de VNI et du décubitus ventral vigile reste débattue.",
         essais_cles=[T("FLORALI", 2015, 310, "positif", "N Engl J Med", "high-flow oxygen through nasal cannula acute hypoxemic respiratory failure Frat 2015", "critère principal NS ; mortalité J90 réduite")],
         recommandations=[R("ERS", 2022, "Suggère l'OHD plutôt que l'oxygène conventionnel", "faible")],
         veille=dict(ct_cond="hypoxemic respiratory failure", ct_intr="high flow OR helmet OR noninvasive")),
    dict(id="VENT-SEVR-01", titre="VNI prophylactique post-extubation chez les patients à haut risque",
         domaine="VENT", problematique="VENT-SEVR", themes=["sevrage"],
         pico=dict(population="Extubés à haut risque d'échec", intervention="VNI alternée avec OHD", comparateur="OHD seule",
                   critere_principal="Réintubation J7"),
         facettes=dict(type_intervention=["ventilatoire"], phase=["désescalade/sevrage"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=2, activite="active"),
         statut="4-consensus", sens="faire",
         verdict="La VNI prophylactique réduit la réintubation chez les patients à haut risque (HIGH-WEAN).",
         essais_cles=[T("HIGH-WEAN", 2019, 641, "positif", "JAMA", "high-flow nasal oxygen with noninvasive ventilation extubation high risk Thille 2019")],
         recommandations=[R("ERS/ATS", 2017, "Suggère la VNI post-extubation chez les patients à haut risque", "faible")],
         veille=dict(ct_cond="extubation OR weaning", ct_intr="noninvasive ventilation OR high flow")),
    # ------------------------------------------------------------ INFECTIO
    dict(id="INF-PKPD-01", titre="Bêta-lactamines en perfusion prolongée ou continue",
         domaine="INFECTIO", problematique="INF-PKPD", themes=["sepsis", "antibiotiques"],
         pico=dict(population="Sepsis en réanimation", intervention="Perfusion continue/prolongée", comparateur="Perfusion intermittente",
                   critere_principal="Mortalité J90"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=2, activite="active"),
         statut="4-consensus", sens="faire",
         verdict="BLING III non significatif, mais la méta-analyse associée suggère un bénéfice de survie : la perfusion prolongée est raisonnable. Essais en cours sur le suivi thérapeutique pharmacologique (STP).",
         essais_cles=[T("BLING III", 2024, 7031, "neutre", "JAMA", "continuous vs intermittent beta-lactam antibiotic infusions sepsis BLING III 2024")],
         recommandations=[R("SSC", 2021, "Suggère une perfusion prolongée des bêta-lactamines", "faible")],
         veille=dict(ct_cond="sepsis OR septic shock OR critical illness", ct_intr="beta-lactam OR meropenem OR piperacillin")),
    dict(id="INF-DUREE-01", titre="PAVM : 8 jours vs 15 jours d'antibiotiques",
         domaine="INFECTIO", problematique="INF-DUREE", themes=["antibiotiques", "pavm"],
         pico=dict(population="PAVM", intervention="8 jours", comparateur="15 jours", critere_principal="Mortalité, récidive"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["désescalade/sevrage"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=3, activite="calme"),
         statut="4-consensus", sens="faire",
         verdict="8 jours sont non inférieurs à 15 (PneumA) ; les recommandations retiennent 7–8 jours. Prudence pour les BGN non fermentants.",
         essais_cles=[T("PneumA", 2003, 401, "neutre", "JAMA", "comparison of 8 vs 15 days of antibiotic therapy ventilator-associated pneumonia Chastre 2003", "non-infériorité")],
         recommandations=[R("IDSA/ATS", 2016, "Recommande 7 jours", "forte"),
                          R("ERS/ESICM/ESCMID/ALAT", 2017, "Suggère 7–8 jours", "faible")],
         veille=dict(ct_cond="ventilator-associated pneumonia", ct_intr="duration OR short course")),
    dict(id="INF-DUREE-02", titre="Bactériémie à BGN : 7 jours vs 14 jours",
         domaine="INFECTIO", problematique="INF-DUREE", themes=["antibiotiques", "bacteriemie"],
         pico=dict(population="Bactériémie à BGN (dont réanimation)", intervention="7 jours", comparateur="14 jours",
                   critere_principal="Mortalité J90"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["désescalade/sevrage"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=None, activite="active"),
         statut="4-consensus", sens="faire",
         verdict="7 jours sont non inférieurs à 14 (Yahav, BALANCE avec une large part de patients de réanimation). Recommandations à actualiser.",
         essais_cles=[T("Yahav", 2019, 604, "neutre", "Clin Infect Dis", "seven versus 14 days antibiotic gram-negative bacteremia Yahav 2019", "non-infériorité"),
                      T("BALANCE", 2025, 3608, "neutre", "N Engl J Med", "antibiotic treatment for 7 versus 14 days bloodstream infections BALANCE", "non-infériorité")],
         recommandations=[],
         veille=dict(ct_cond="bacteremia OR bloodstream infection", ct_intr="duration OR days")),
    dict(id="INF-DUREE-03", titre="Arrêt de l'antibiothérapie guidé par la procalcitonine",
         domaine="INFECTIO", problematique="INF-DUREE", themes=["antibiotiques", "biomarqueurs", "sepsis"],
         pico=dict(population="Infection en réanimation", intervention="Algorithme d'arrêt guidé par la PCT", comparateur="Durée usuelle",
                   critere_principal="Jours d'antibiotiques, mortalité"),
         facettes=dict(type_intervention=["diagnostic/biomarqueur", "stratégie/protocole"], phase=["désescalade/sevrage"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="concordants", consensus=2, activite="active"),
         statut="4-consensus", sens="faire",
         verdict="La PCT réduit l'exposition antibiotique sans surmortalité (PRORATA, SAPS) ; elle s'utilise en complément de l'évaluation clinique.",
         essais_cles=[T("PRORATA", 2010, 630, "neutre", "Lancet", "use of procalcitonin to reduce patients exposure to antibiotics intensive care PRORATA", "non-infériorité ; moins d'antibiotiques"),
                      T("SAPS", 2016, 1575, "positif", "Lancet Infect Dis", "efficacy and safety of procalcitonin guidance reducing duration antibiotic treatment critically ill de Jong 2016")],
         recommandations=[R("SSC", 2021, "Suggère la PCT associée à la clinique pour décider de l'arrêt", "faible")],
         veille=dict(ct_cond="sepsis OR infection", ct_intr="procalcitonin")),
    dict(id="INF-PREV-01", titre="Décontamination digestive sélective (DDS)",
         domaine="INFECTIO", problematique="INF-PREV", themes=["prevention"],
         pico=dict(population="Patients ventilés", intervention="DDS", comparateur="Soins usuels", critere_principal="Mortalité hospitalière"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["prévention"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="discordants", consensus=None, activite="calme"),
         statut="3-debat", sens="indetermine",
         verdict="Bénéfice dans un contexte de faible résistance (de Smet) non confirmé par SuDDICU ; la crainte d'une sélection de résistances persiste.",
         essais_cles=[T("de Smet", 2009, 5939, "positif", "N Engl J Med", "decontamination of the digestive tract and oropharynx ICU patients de Smet 2009"),
                      T("SuDDICU", 2022, 5982, "neutre", "JAMA", "SuDDICU selective decontamination digestive tract mechanically ventilated 2022")],
         recommandations=[],
         veille=dict(ct_cond="critical illness OR mechanical ventilation", ct_intr="selective decontamination")),
    dict(id="INF-PAC-01", titre="Corticoïdes dans la pneumonie communautaire grave",
         domaine="INFECTIO", problematique="INF-PAC", themes=["corticoides", "pneumonie"],
         domaines_secondaires=["VENT"],
         pico=dict(population="PAC grave en réanimation", intervention="Hydrocortisone / méthylprednisolone", comparateur="Placebo",
                   critere_principal="Mortalité J28/J60"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=2, coherence="discordants", consensus=None, activite="active"),
         statut="3-debat", sens="indetermine",
         verdict="CAPE COD positif (hydrocortisone), ESCAPe neutre (méthylprednisolone) : la molécule, la population (sans grippe ni aspergillose) et la place des recommandations sont débattues.",
         essais_cles=[T("CAPE COD", 2023, 800, "positif", "N Engl J Med", "hydrocortisone severe community-acquired pneumonia Dequin 2023"),
                      T("ESCAPe", 2023, 586, "neutre", "Intensive Care Med", "methylprednisolone severe community acquired pneumonia Meduri 2022 ESCAPe")],
         recommandations=[],
         veille=dict(ct_cond="community-acquired pneumonia", ct_intr="hydrocortisone OR corticosteroid OR dexamethasone OR methylprednisolone")),
    dict(id="INF-IMMUNO-01", titre="Protéine C activée (drotrécogine alfa) dans le sepsis grave",
         domaine="INFECTIO", problematique="INF-IMMUNO", themes=["sepsis", "immunomodulation"],
         pico=dict(population="Sepsis grave / choc septique", intervention="Drotrécogine alfa activée", comparateur="Placebo",
                   critere_principal="Mortalité J28"),
         facettes=dict(type_intervention=["pharmacologique"], phase=["réanimation initiale"], contexte=["tout patient"]),
         scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
         statut="renverse", sens="ne_pas_faire",
         verdict="Bénéfice de PROWESS non retrouvé dans PROWESS-SHOCK : retrait du marché. Exemple type de paradigme renversé.",
         essais_cles=[T("PROWESS", 2001, 1690, "positif", "N Engl J Med", "efficacy and safety recombinant human activated protein C severe sepsis Bernard 2001"),
                      T("PROWESS-SHOCK", 2012, 1697, "neutre", "N Engl J Med", "drotrecogin alfa activated adults septic shock Ranieri 2012")],
         recommandations=[],
         veille=dict(ct_cond="septic shock", ct_intr="activated protein C")),
]

BODY = """
# {titre}

## Verdict
> {verdict}

## Histoire de la question
*(Généré à partir de `essais_cles` ; le bibliographe complète.)*

## Recommandations
*(Voir `recommandations` dans le YAML.)*

## Essais en cours
*(Alimenté automatiquement chaque semaine depuis ClinicalTrials.gov ; à valider.)*

## Pourquoi ce statut
*(À rédiger par l'arbitre, avec références.)*

## Historique des statuts
| Date | Ancien | Nouveau | Raison | Validé |
|---|---|---|---|---|
| {date} | — | {statut} | Création (fiche de démonstration) | non |

## Notes personnelles
"""


def main():
    os.makedirs(QDIR, exist_ok=True)
    made = 0
    for q in Q:
        fm = {"type": "question", "id": q["id"], "titre": q["titre"], "domaine": q["domaine"],
              "domaines_secondaires": q.get("domaines_secondaires", []),
              "problematique": q["problematique"], "themes": q.get("themes", []),
              "pico": q["pico"], "facettes": q["facettes"], "scores": q["scores"],
              "drapeaux": q.get("drapeaux", {"divergence_FR_INT": False, "reco_obsolete": False}),
              "statut": q["statut"], "sens": q["sens"], "statut_valide": False,
              "verdict": q["verdict"], "essais_cles": q["essais_cles"],
              "essais_en_cours": [], "recommandations": q["recommandations"],
              "veille": q["veille"],
              "historique": [{"date": TODAY, "ancien": None, "nouveau": q["statut"],
                              "raison": "Création (fiche de démonstration)", "valide": False}],
              "source_donnees": "démo — saisie de mémoire, à vérifier par le bibliographe",
              "derniere_revue": TODAY, "prochaine_revue": "2027-12-14"}
        sub = os.path.join(QDIR, q["domaine"])
        os.makedirs(sub, exist_ok=True)
        path = os.path.join(sub, q["id"] + ".md")
        if os.path.exists(path):
            continue
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n" + yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000) + "---\n")
            f.write(BODY.format(titre=q["titre"], verdict=q["verdict"], date=TODAY, statut=q["statut"]))
        made += 1
    print(f"{made} fiches créées dans {QDIR}")


if __name__ == "__main__":
    main()
