#!/usr/bin/env python3
"""Extension v0.2 du pilote :
  1. type d'étude sur chaque étude clé (physio, obs, rct_pilote, rct, ma) ;
  2. requête PubMed reproductible par question (paysage + exhaustivité) ;
  3. études non-RCT ajoutées aux questions existantes (physiologie, observationnel, méta-analyse) ;
  4. fiches de démonstration pour les nouveaux domaines.
Idempotent : n'ajoute pas un essai déjà présent (même acronyme) et ne recrée pas une fiche existante.
Les études ajoutées sont ensuite vérifiées par verify_pubmed.py (PMID + revue + année).
"""
import os

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib_notes import QDIR, iter_notes, read_note, write_note
from seed_demo import BODY, R, TODAY, T

import yaml


def typ(t):
    if t.get("type"):
        return t["type"]
    return "rct" if (t.get("n") or 0) >= 300 else "rct_pilote"


def S(acr, an, n, res, journal, q, type_, note=""):
    t = T(acr, an, n, res, journal, q, note)
    t["type"] = type_
    return t


# ---------------------------------------------------------------- requêtes PubMed
REQ = {
 "HEMO-CHOC-01": '("shock, septic"[mh] OR "septic shock"[tiab]) AND (hydrocortisone[mh] OR hydrocortisone[tiab] OR fludrocortisone[tiab] OR corticosteroid*[tiab] OR glucocorticoid*[tiab])',
 "HEMO-CHOC-02": '("shock, septic"[mh] OR "septic shock"[tiab]) AND (vasopressins[mh] OR vasopressin[tiab] OR terlipressin[tiab] OR selepressin[tiab])',
 "HEMO-CHOC-03": '("shock, septic"[mh] OR "septic shock"[tiab] OR "vasoplegia"[tiab]) AND ("methylene blue"[mh] OR "methylene blue"[tiab])',
 "HEMO-PERF-01": '("shock, septic"[mh] OR "septic shock"[tiab] OR "vasodilatory shock"[tiab]) AND ("mean arterial pressure"[tiab] OR "blood pressure target*"[tiab] OR "permissive hypotension"[tiab])',
 "HEMO-PERF-02": '("sepsis"[mh] OR sepsis[tiab] OR "septic shock"[tiab]) AND ("early goal-directed"[tiab] OR "goal-directed therapy"[tiab] OR "protocol-based care"[tiab] OR EGDT[tiab])',
 "HEMO-REMP-01": '("critical illness"[mh] OR "intensive care units"[mh] OR sepsis[tiab] OR "critically ill"[tiab]) AND ("balanced crystalloid*"[tiab] OR "balanced solution*"[tiab] OR "plasma-lyte"[tiab] OR "ringer*"[tiab]) AND (saline[tiab] OR "sodium chloride"[tiab])',
 "HEMO-REMP-02": '("shock, septic"[mh] OR "septic shock"[tiab] OR "sepsis-induced hypotension"[tiab]) AND ("fluid restriction"[tiab] OR "restrictive fluid"[tiab] OR "fluid balance"[tiab] OR "liberal fluid"[tiab] OR "conservative fluid"[tiab])',
 "HEMO-REMP-03": '("sepsis"[mh] OR sepsis[tiab] OR "septic shock"[tiab] OR "critically ill"[tiab]) AND (albumins[mh] OR albumin[tiab]) AND (resuscitation[tiab] OR "fluid therapy"[mh] OR crystalloid*[tiab])',
 "HEMO-TRANSF-01": '("erythrocyte transfusion"[mh] OR "red blood cell transfusion"[tiab] OR "transfusion threshold*"[tiab] OR "transfusion strateg*"[tiab]) AND ("critical illness"[mh] OR "intensive care units"[mh] OR "critically ill"[tiab] OR "septic shock"[tiab])',
 "VENT-SDRA-01": '("respiratory distress syndrome"[mh] OR ARDS[tiab] OR "acute lung injury"[tiab] OR "ventilator-induced lung injury"[mh]) AND ("tidal volume"[mh] OR "tidal volume*"[tiab] OR "protective ventilation"[tiab] OR "driving pressure"[tiab])',
 "VENT-SDRA-02": '("respiratory distress syndrome"[mh] OR ARDS[tiab]) AND ("prone position"[mh] OR prone[tiab])',
 "VENT-SDRA-03": '("respiratory distress syndrome"[mh] OR ARDS[tiab]) AND ("neuromuscular blocking agents"[mh] OR "neuromuscular block*"[tiab] OR cisatracurium[tiab] OR paraly*[tiab])',
 "VENT-SDRA-04": '("respiratory distress syndrome"[mh] OR ARDS[tiab]) AND ("recruitment maneuver*"[tiab] OR "recruitment manoeuvre*"[tiab] OR "lung recruitment"[tiab] OR "high PEEP"[tiab] OR "PEEP titration"[tiab])',
 "VENT-ECMO-01": '("respiratory distress syndrome"[mh] OR ARDS[tiab] OR "respiratory failure"[tiab]) AND ("extracorporeal membrane oxygenation"[mh] OR ECMO[tiab] OR "extracorporeal"[tiab])',
 "VENT-O2-01": '("critical illness"[mh] OR "intensive care units"[mh] OR "critically ill"[tiab] OR "mechanically ventilated"[tiab]) AND ("oxygen target*"[tiab] OR "oxygenation target*"[tiab] OR "conservative oxygen"[tiab] OR "liberal oxygen"[tiab] OR hyperoxi*[tiab])',
 "VENT-IRA-01": '("respiratory insufficiency"[mh] OR "acute respiratory failure"[tiab] OR "hypoxemic respiratory failure"[tiab]) AND ("high-flow nasal"[tiab] OR "high flow nasal"[tiab] OR HFNO[tiab] OR HFNC[tiab])',
 "VENT-SEVR-01": '("airway extubation"[mh] OR extubation[tiab] OR "ventilator weaning"[mh]) AND ("noninvasive ventilation"[mh] OR "noninvasive ventilation"[tiab] OR "non-invasive ventilation"[tiab] OR "high-flow"[tiab])',
 "INF-PKPD-01": '("sepsis"[mh] OR sepsis[tiab] OR "critically ill"[tiab]) AND ("beta-lactams"[mh] OR "beta-lactam*"[tiab] OR meropenem[tiab] OR piperacillin[tiab]) AND ("continuous infusion"[tiab] OR "prolonged infusion"[tiab] OR "extended infusion"[tiab])',
 "INF-DUREE-01": '("pneumonia, ventilator-associated"[mh] OR "ventilator-associated pneumonia"[tiab]) AND (duration[tiab] OR "short-course"[tiab] OR "short course"[tiab] OR days[ti])',
 "INF-DUREE-02": '(bacteremia[mh] OR bacteremia[tiab] OR "bloodstream infection*"[tiab]) AND (duration[tiab] OR "7 days"[tiab] OR "seven days"[tiab] OR "short-course"[tiab])',
 "INF-DUREE-03": '(procalcitonin[mh] OR procalcitonin[tiab]) AND ("critical illness"[mh] OR "intensive care units"[mh] OR "critically ill"[tiab] OR sepsis[tiab]) AND (antibiotic*[tiab] OR antimicrobial*[tiab])',
 "INF-PREV-01": '("selective decontamination"[tiab] OR "selective digestive decontamination"[tiab] OR "selective oropharyngeal decontamination"[tiab])',
 "INF-PAC-01": '("community-acquired infections"[mh] OR "community-acquired pneumonia"[tiab]) AND (severe[tiab] OR "intensive care"[tiab] OR ICU[tiab]) AND (hydrocortisone[tiab] OR methylprednisolone[tiab] OR dexamethasone[tiab] OR corticosteroid*[tiab] OR "adrenal cortex hormones"[mh])',
 "INF-IMMUNO-01": '(sepsis[tiab] OR "septic shock"[tiab]) AND ("drotrecogin alfa"[tiab] OR "activated protein C"[tiab])',
 # nouveaux domaines
 "ACR-TEMP-01": '("heart arrest"[mh] OR "cardiac arrest"[tiab]) AND ("hypothermia, induced"[mh] OR "targeted temperature management"[tiab] OR hypotherm*[tiab] OR normotherm*[tiab] OR "fever prevention"[tiab])',
 "ACR-CORO-01": '("heart arrest"[mh] OR "cardiac arrest"[tiab]) AND ("coronary angiography"[mh] OR "coronary angiography"[tiab] OR angiograph*[tiab]) AND (immediate[tiab] OR early[tiab] OR delayed[tiab])',
 "ACR-RCP-01": '("out-of-hospital cardiac arrest"[mh] OR "cardiac arrest"[tiab]) AND (epinephrine[mh] OR epinephrine[tiab] OR adrenaline[tiab])',
 "ACR-ECPR-01": '("heart arrest"[mh] OR "cardiac arrest"[tiab]) AND (ECPR[tiab] OR "extracorporeal cardiopulmonary resuscitation"[tiab] OR ("extracorporeal membrane oxygenation"[mh] AND resuscitation[tiab]))',
 "REIN-EERT-01": '("acute kidney injury"[mh] OR "acute kidney injury"[tiab]) AND ("renal replacement therapy"[mh] OR "renal replacement therapy"[tiab] OR dialysis[tiab]) AND (timing[tiab] OR early[tiab] OR delayed[tiab] OR accelerated[tiab])',
 "REIN-ACID-01": '(acidosis[mh] OR "metabolic acidosis"[tiab] OR acidemia[tiab]) AND ("sodium bicarbonate"[mh] OR bicarbonate[tiab]) AND ("critical illness"[mh] OR "critically ill"[tiab] OR "intensive care"[tiab])',
 "NEURO-CIBLE-01": '("brain injuries"[mh] OR "brain injury"[tiab] OR "subarachnoid hemorrhage"[tiab] OR "intracerebral hemorrhage"[tiab]) AND ("erythrocyte transfusion"[mh] OR transfusion[tiab]) AND (threshold*[tiab] OR liberal[tiab] OR restrictive[tiab])',
 "NEURO-TC-01": '("brain injuries, traumatic"[mh] OR "traumatic brain injury"[tiab]) AND ("decompressive craniectomy"[mh] OR "decompressive craniectomy"[tiab])',
 "NEURO-EME-01": '("status epilepticus"[mh] OR "status epilepticus"[tiab]) AND (levetiracetam[tiab] OR fosphenytoin[tiab] OR valproate[tiab] OR "second-line"[tiab])',
 "SEDA-MOL-01": '("critical illness"[mh] OR "critically ill"[tiab] OR "mechanically ventilated"[tiab]) AND (dexmedetomidine[mh] OR dexmedetomidine[tiab]) AND (sedation[tiab] OR "hypnotics and sedatives"[mh])',
 "SEDA-DELIR-01": '(delirium[mh] OR delirium[tiab]) AND ("critical illness"[mh] OR "intensive care units"[mh] OR "critically ill"[tiab] OR ICU[tiab]) AND (haloperidol[mh] OR haloperidol[tiab] OR antipsychotic*[tiab])',
 "NUTRI-GLY-01": '("critical illness"[mh] OR "intensive care units"[mh] OR "critically ill"[tiab]) AND ("insulin"[mh] OR insulin[tiab]) AND ("glucose control"[tiab] OR "glycemic control"[tiab] OR "intensive insulin"[tiab] OR "tight glucose"[tiab])',
 "NUTRI-VOIE-01": '("critical illness"[mh] OR "critically ill"[tiab] OR "intensive care"[tiab]) AND ("enteral nutrition"[mh] OR enteral[tiab]) AND ("parenteral nutrition"[mh] OR parenteral[tiab])',
 "NUTRI-DOSE-01": '("critical illness"[mh] OR "critically ill"[tiab] OR "intensive care"[tiab]) AND ("dietary proteins"[mh] OR protein[ti] OR "calorie*"[ti] OR "energy delivery"[tiab] OR "low-calorie"[tiab])',
 "NUTRI-MICRO-01": '(sepsis[mh] OR sepsis[tiab] OR "septic shock"[tiab] OR "critically ill"[tiab]) AND ("ascorbic acid"[mh] OR "vitamin C"[tiab] OR ascorbate[tiab])',
 "DIG-SUP-01": '("peptic ulcer"[mh] OR "stress ulcer*"[tiab] OR "gastrointestinal bleeding"[tiab]) AND ("critical illness"[mh] OR "critically ill"[tiab] OR "intensive care"[tiab]) AND ("proton pump inhibitors"[mh] OR pantoprazole[tiab] OR prophylaxis[tiab])',
 "HEMATO-PROD-01": '("platelet transfusion"[mh] OR "platelet transfusion"[tiab]) AND (thrombocytopenia[tiab] OR "central venous catheter*"[tiab] OR procedure*[tiab]) AND ("critically ill"[tiab] OR "intensive care"[tiab] OR "central venous"[tiab])',
 "HEMATO-THROMB-01": '("venous thrombosis"[mh] OR "venous thromboembolism"[tiab] OR "deep-vein thrombosis"[tiab]) AND ("intermittent pneumatic compression devices"[mh] OR "pneumatic compression"[tiab]) AND ("critically ill"[tiab] OR "intensive care"[tiab])',
 "TRAUMA-HEMO-01": '("wounds and injuries"[mh] OR trauma[tiab] OR injur*[tiab]) AND ("tranexamic acid"[mh] OR "tranexamic acid"[tiab]) AND (bleeding[tiab] OR hemorrhag*[tiab] OR haemorrhag*[tiab])',
 "TRAUMA-HEMO-02": '("wounds and injuries"[mh] OR trauma[tiab]) AND ("massive transfusion"[tiab] OR "plasma to red"[tiab] OR "1:1:1"[tiab] OR "transfusion ratio*"[tiab])',
 "ORGA-ADM-01": '("intensive care units"[mh] OR "ICU admission"[tiab] OR "intensive care admission"[tiab]) AND (elderly[tiab] OR "aged, 80 and over"[mh] OR "older patients"[tiab]) AND (triage[tiab] OR admission[tiab])',
 "ORGA-MOB-01": '("early ambulation"[mh] OR "early mobili*"[tiab] OR "early rehabilitation"[tiab]) AND ("critical illness"[mh] OR "critically ill"[tiab] OR "intensive care"[tiab] OR "mechanical ventilation"[tiab])',
}

# ---------------------------------------------------------------- études ajoutées aux fiches existantes
EXTRA = {
 "HEMO-CHOC-01": [S("Annane 2002", 2002, 300, "positif", "JAMA", "effect of treatment with low doses of hydrocortisone and fludrocortisone on mortality in patients with septic shock", "rct"),
                  S("CORTICUS", 2008, 499, "neutre", "N Engl J Med", "hydrocortisone therapy for patients with septic shock Sprung 2008", "rct")],
 "HEMO-PERF-02": [S("PRISM", 2017, 3723, "neutre", "N Engl J Med", "early goal-directed therapy for septic shock a patient-level meta-analysis", "ma", "méta-analyse sur données individuelles")],
 "VENT-SDRA-01": [S("Dreyfuss 1988", 1988, None, "positif", "Am Rev Respir Dis", "high inflation pressure pulmonary edema respective effects of high airway pressure high tidal volume positive end-expiratory pressure", "physio", "modèle animal : le volume, plus que la pression, crée l'œdème lésionnel"),
                  S("Amato 2015", 2015, 3562, "positif", "N Engl J Med", "driving pressure and survival in the acute respiratory distress syndrome", "obs", "analyse secondaire de 9 RCT : la pression motrice prédit la survie")],
 "VENT-SDRA-02": [S("Prone-Supine I", 2001, 304, "neutre", "N Engl J Med", "effect of prone positioning on the survival of patients with acute respiratory failure Gattinoni 2001", "rct"),
                  S("Munshi 2017", 2017, None, "positif", "Ann Am Thorac Soc", "prone position for acute respiratory distress syndrome a systematic review and meta-analysis Munshi", "ma")],
 "VENT-ECMO-01": [S("Zapol 1979", 1979, 90, "neutre", "JAMA", "extracorporeal membrane oxygenation in severe acute respiratory failure a randomized prospective study Zapol", "rct_pilote")],
 "VENT-O2-01": [S("IOTA", 2018, 16037, "négatif", "Lancet", "mortality and morbidity in acutely ill adults treated with liberal versus conservative oxygen therapy IOTA", "ma", "l'oxygénothérapie libérale augmente la mortalité")],
 "INF-PKPD-01": [S("Abdul-Aziz 2024", 2024, 9108, "positif", "JAMA", "prolonged vs intermittent infusions of beta-lactam antibiotics in adults with sepsis or septic shock systematic review and meta-analysis", "ma")],
 "INF-PREV-01": [S("Hammond 2022", 2022, None, "positif", "JAMA", "association between selective decontamination of the digestive tract and in-hospital mortality systematic review and meta-analysis Hammond", "ma")],
}

# ---------------------------------------------------------------- nouvelles fiches
F = lambda ti, ph: dict(type_intervention=ti, phase=ph, contexte=["tout patient"])
NEW = [
 dict(id="HEMO-CHOC-03", titre="Bleu de méthylène dans le choc septique", domaine="HEMO", problematique="HEMO-CHOC", themes=["sepsis", "vasopresseurs"],
      pico=dict(population="Choc septique sous noradrénaline", intervention="Bleu de méthylène", comparateur="Placebo / soins usuels", critere_principal="Mortalité, durée des vasopresseurs"),
      facettes=F(["pharmacologique"], ["réanimation initiale"]), scores=dict(preuve=1, coherence="n/a", consensus=0, activite="active"),
      statut="2-ouvert", sens="indetermine",
      verdict="Signal d'épargne de vasopresseurs dans de petits essais monocentriques ; aucun grand RCT publié. Essai de phase 3 en cours.",
      essais_cles=[], recommandations=[], veille=dict(ct_cond="septic shock", ct_intr="methylene blue")),
 dict(id="ACR-TEMP-01", titre="Hypothermie thérapeutique (33 °C) vs prévention de la fièvre après ACR", domaine="ACR", problematique="ACR-TEMP", themes=["arret-cardiaque", "temperature"],
      pico=dict(population="Comateux après ACR", intervention="Hypothermie 32–34 °C", comparateur="Normothermie / prévention de la fièvre", critere_principal="Mortalité, pronostic neurologique"),
      facettes=F(["stratégie/protocole"], ["après la réanimation"]), scores=dict(preuve=3, coherence="discordants", consensus=2, activite="active"),
      statut="3-debat", sens="indetermine",
      verdict="L'hypothermie des années 2000 (HACA) n'a pas résisté à TTM puis TTM2 ; HYPERION reste positif en rythme non choquable. Le standard actuel est d'éviter la fièvre ; profondeur et durée restent débattues.",
      essais_cles=[S("HACA", 2002, 275, "positif", "N Engl J Med", "mild therapeutic hypothermia to improve the neurologic outcome after cardiac arrest", "rct_pilote"),
                   S("TTM", 2013, 950, "neutre", "N Engl J Med", "targeted temperature management at 33 versus 36 after cardiac arrest", "rct"),
                   S("HYPERION", 2019, 584, "positif", "N Engl J Med", "targeted temperature management for cardiac arrest with nonshockable rhythm", "rct"),
                   S("TTM2", 2021, 1900, "neutre", "N Engl J Med", "hypothermia versus normothermia after out-of-hospital cardiac arrest", "rct")],
      recommandations=[R("ERC/ESICM", 2021, "Surveiller la température et prévenir activement la fièvre ≥ 72 h", "faible")],
      veille=dict(ct_cond="cardiac arrest", ct_intr="hypothermia OR temperature OR fever")),
 dict(id="ACR-CORO-01", titre="Coronarographie immédiate après ACR sans sus-décalage ST", domaine="ACR", problematique="ACR-CORO", themes=["arret-cardiaque"],
      pico=dict(population="ACR récupéré, ECG sans sus-ST", intervention="Coronarographie immédiate", comparateur="Coronarographie différée / sélective", critere_principal="Survie à J90 / J30"),
      facettes=F(["procédure/dispositif"], ["après la réanimation"]), scores=dict(preuve=3, coherence="concordants", consensus=2, activite="calme"),
      statut="4-consensus", sens="ne_pas_faire",
      verdict="Pas de bénéfice de la coronarographie immédiate systématique sans sus-ST (COACT, TOMAHAWK) : stratégie sélective.",
      essais_cles=[S("COACT", 2019, 552, "neutre", "N Engl J Med", "coronary angiography after cardiac arrest without ST-segment elevation", "rct"),
                   S("TOMAHAWK", 2021, 554, "neutre", "N Engl J Med", "angiography after out-of-hospital cardiac arrest without ST-segment elevation", "rct")],
      recommandations=[], veille=dict(ct_cond="cardiac arrest", ct_intr="coronary angiography")),
 dict(id="ACR-RCP-01", titre="Adrénaline dans l'ACR extrahospitalier", domaine="ACR", problematique="ACR-RCP", themes=["arret-cardiaque"],
      pico=dict(population="ACR extrahospitalier", intervention="Adrénaline", comparateur="Placebo", critere_principal="Survie J30, pronostic neurologique"),
      facettes=F(["pharmacologique"], ["réanimation initiale"]), scores=dict(preuve=2, coherence="n/a", consensus=3, activite="calme"),
      statut="4-consensus", sens="faire",
      verdict="L'adrénaline améliore la survie à J30 sans amélioration nette de la survie avec bon pronostic neurologique (PARAMEDIC2). Recommandée.",
      essais_cles=[S("PARAMEDIC2", 2018, 8014, "positif", "N Engl J Med", "a randomized trial of epinephrine in out-of-hospital cardiac arrest", "rct", "survie ↑, pronostic neurologique favorable non significatif")],
      recommandations=[R("ERC", 2021, "Adrénaline 1 mg dès que possible (rythme non choquable)", "forte")],
      veille=dict(ct_cond="cardiac arrest", ct_intr="epinephrine OR adrenaline OR vasopressin")),
 dict(id="ACR-ECPR-01", titre="ECPR dans l'ACR réfractaire", domaine="ACR", problematique="ACR-ECPR", themes=["arret-cardiaque", "ecmo"],
      pico=dict(population="ACR réfractaire extrahospitalier", intervention="ECMO veino-artérielle de réanimation", comparateur="RCP conventionnelle", critere_principal="Survie avec bon pronostic neurologique"),
      facettes=F(["procédure/dispositif"], ["réanimation initiale"]), scores=dict(preuve=2, coherence="discordants", consensus=1, activite="active"),
      statut="3-debat", sens="indetermine",
      verdict="ARREST (monocentrique, FV) positif ; Prague OHCA et INCEPTION neutres. Bénéfice probablement limité à des filières très organisées et des patients sélectionnés.",
      essais_cles=[S("ARREST", 2020, 30, "positif", "Lancet", "advanced reperfusion strategies for patients with out-of-hospital cardiac arrest and refractory ventricular fibrillation ARREST", "rct_pilote"),
                   S("Prague OHCA", 2022, 264, "neutre", "JAMA", "effect of intra-arrest transport extracorporeal cardiopulmonary resuscitation refractory out-of-hospital cardiac arrest", "rct_pilote"),
                   S("INCEPTION", 2023, 134, "neutre", "N Engl J Med", "extracorporeal cardiopulmonary resuscitation in out-of-hospital cardiac arrest INCEPTION", "rct_pilote")],
      recommandations=[R("ERC", 2021, "ECPR à envisager chez des patients sélectionnés", "faible")],
      veille=dict(ct_cond="cardiac arrest", ct_intr="extracorporeal OR ECPR OR ECMO")),
 dict(id="REIN-EERT-01", titre="Initiation précoce vs différée de l'EER dans l'IRA sévère", domaine="REIN", problematique="REIN-EERT", themes=["eer"],
      pico=dict(population="IRA sévère sans indication urgente", intervention="EER précoce / accélérée", comparateur="Stratégie d'attente", critere_principal="Mortalité J60/J90"),
      facettes=F(["stratégie/protocole", "procédure/dispositif"], ["optimisation/stabilisation"]), scores=dict(preuve=3, coherence="concordants", consensus=None, activite="calme"),
      statut="4-consensus", sens="ne_pas_faire",
      verdict="L'EER précoce systématique n'apporte pas de bénéfice (AKIKI, STARRT-AKI) ; attendre une indication est sûr, mais une attente trop prolongée pourrait nuire (AKIKI2). ELAIN, monocentrique, est isolé.",
      essais_cles=[S("ELAIN", 2016, 231, "positif", "JAMA", "effect of early vs delayed initiation of renal replacement therapy on mortality ELAIN", "rct_pilote"),
                   S("AKIKI", 2016, 620, "neutre", "N Engl J Med", "initiation strategies for renal-replacement therapy in the intensive care unit", "rct"),
                   S("STARRT-AKI", 2020, 3019, "neutre", "N Engl J Med", "timing of initiation of renal-replacement therapy in acute kidney injury", "rct"),
                   S("AKIKI2", 2021, 767, "neutre", "Lancet", "comparison of two delayed strategies for renal replacement therapy initiation AKIKI2", "rct")],
      recommandations=[], veille=dict(ct_cond="acute kidney injury", ct_intr="renal replacement therapy OR dialysis OR hemofiltration")),
 dict(id="REIN-ACID-01", titre="Bicarbonate de sodium dans l'acidose métabolique sévère", domaine="REIN", problematique="REIN-ACID", themes=["acidose"],
      pico=dict(population="Acidémie métabolique sévère (pH ≤ 7,20)", intervention="Bicarbonate 4,2 %", comparateur="Pas de bicarbonate", critere_principal="Mortalité J28 + défaillance d'organe"),
      facettes=F(["pharmacologique"], ["réanimation initiale"]), scores=dict(preuve=2, coherence="n/a", consensus=None, activite="active"),
      statut="3-debat", sens="indetermine",
      verdict="BICAR-ICU neutre globalement mais bénéfique dans le sous-groupe IRA (AKIN 2–3) ; essai de confirmation en cours.",
      essais_cles=[S("BICAR-ICU", 2018, 389, "neutre", "Lancet", "sodium bicarbonate therapy for patients with severe metabolic acidaemia in the intensive care unit BICAR-ICU", "rct", "bénéfice dans le sous-groupe IRA")],
      recommandations=[], veille=dict(ct_cond="metabolic acidosis OR acidemia", ct_intr="bicarbonate")),
 dict(id="NEURO-CIBLE-01", titre="Seuil transfusionnel chez le cérébrolésé aigu", domaine="NEURO", problematique="NEURO-CIBLE", themes=["transfusion", "neuro"],
      domaines_secondaires=["HEMO"],
      pico=dict(population="TC, HSA, HIC en réanimation", intervention="Transfusion libérale (Hb < 9–10 g/dL)", comparateur="Restrictive (Hb < 7 g/dL)", critere_principal="Pronostic neurologique à 6 mois"),
      facettes=F(["liquide/transfusion"], ["optimisation/stabilisation"]), scores=dict(preuve=2, coherence="discordants", consensus=None, activite="brûlante"),
      statut="3-debat", sens="indetermine",
      verdict="TRAIN favorable à une stratégie libérale chez le cérébrolésé ; HEMOTION (TC) non significatif. L'exception neurologique au seuil de 7 g/dL est en train de se dessiner.",
      essais_cles=[S("HEMOTION", 2024, 742, "neutre", "N Engl J Med", "restrictive vs liberal transfusion strategy in patients with traumatic brain injury HEMOTION", "rct"),
                   S("TRAIN", 2024, 820, "positif", "JAMA", "transfusion strategies in patients with acute brain injury TRAIN", "rct")],
      recommandations=[], veille=dict(ct_cond="brain injury OR subarachnoid hemorrhage", ct_intr="transfusion")),
 dict(id="NEURO-TC-01", titre="Craniectomie décompressive dans l'HTIC réfractaire post-traumatique", domaine="NEURO", problematique="NEURO-TC", themes=["neuro", "trauma"],
      pico=dict(population="TC grave, HTIC réfractaire", intervention="Craniectomie décompressive", comparateur="Traitement médical", critere_principal="GOS-E à 6–12 mois"),
      facettes=F(["procédure/dispositif"], ["optimisation/stabilisation"]), scores=dict(preuve=2, coherence="discordants", consensus=None, activite="calme"),
      statut="3-debat", sens="indetermine",
      verdict="DECRA (précoce) défavorable ; RESCUEicp (secours) réduit la mortalité mais augmente les survies avec handicap sévère. Décision éthique au cas par cas.",
      essais_cles=[S("DECRA", 2011, 155, "négatif", "N Engl J Med", "decompressive craniectomy in diffuse traumatic brain injury", "rct_pilote"),
                   S("RESCUEicp", 2016, 408, "positif", "N Engl J Med", "trial of decompressive craniectomy for traumatic intracranial hypertension", "rct", "mortalité ↓, état végétatif/handicap sévère ↑")],
      recommandations=[], veille=dict(ct_cond="traumatic brain injury", ct_intr="craniectomy")),
 dict(id="NEURO-EME-01", titre="Antiépileptique de 2e ligne dans l'état de mal (lévétiracétam, fosphénytoïne, valproate)", domaine="NEURO", problematique="NEURO-EME", themes=["neuro"],
      pico=dict(population="État de mal résistant aux benzodiazépines", intervention="Lévétiracétam / valproate", comparateur="Fosphénytoïne", critere_principal="Arrêt des crises à 60 min"),
      facettes=F(["pharmacologique"], ["réanimation initiale"]), scores=dict(preuve=2, coherence="n/a", consensus=None, activite="calme"),
      statut="3-debat", sens="equivalent",
      verdict="Les trois molécules ont une efficacité équivalente (ESETT, ~50 % d'arrêt des crises) ; le choix se fait sur la tolérance.",
      essais_cles=[S("ESETT", 2019, 384, "neutre", "N Engl J Med", "randomized trial of three anticonvulsant medications for status epilepticus", "rct")],
      recommandations=[], veille=dict(ct_cond="status epilepticus", ct_intr="levetiracetam OR valproate OR phenytoin OR ketamine")),
 dict(id="SEDA-MOL-01", titre="Dexmédétomidine en sédation de première intention", domaine="SEDA", problematique="SEDA-MOL", themes=["sedation"],
      pico=dict(population="Patients ventilés", intervention="Dexmédétomidine", comparateur="Propofol / sédation usuelle", critere_principal="Mortalité J90, jours sans délirium"),
      facettes=F(["pharmacologique"], ["optimisation/stabilisation"]), scores=dict(preuve=3, coherence="concordants", consensus=None, activite="active"),
      statut="4-consensus", sens="equivalent",
      verdict="Pas de bénéfice de survie (SPICE III, MENDS2) ; la dexmédétomidine est une option de sédation légère, pas une stratégie supérieure.",
      essais_cles=[S("SPICE III", 2019, 4000, "neutre", "N Engl J Med", "early sedation with dexmedetomidine in critically ill patients", "rct"),
                   S("MENDS2", 2021, 438, "neutre", "N Engl J Med", "dexmedetomidine or propofol for sedation in mechanically ventilated adults with sepsis", "rct")],
      recommandations=[], veille=dict(ct_cond="critical illness OR mechanical ventilation", ct_intr="dexmedetomidine OR sedation")),
 dict(id="SEDA-DELIR-01", titre="Antipsychotiques (halopéridol) pour traiter le délirium", domaine="SEDA", problematique="SEDA-DELIR", themes=["delirium", "sedation"],
      pico=dict(population="Délirium en réanimation", intervention="Halopéridol", comparateur="Placebo", critere_principal="Jours vivants hors hôpital / sans délirium"),
      facettes=F(["pharmacologique"], ["optimisation/stabilisation"]), scores=dict(preuve=3, coherence="concordants", consensus=None, activite="calme"),
      statut="4-consensus", sens="ne_pas_faire",
      verdict="Les antipsychotiques ne raccourcissent pas le délirium et n'améliorent pas le pronostic (MIND-USA, AID-ICU) : pas d'usage systématique.",
      essais_cles=[S("MIND-USA", 2018, 1183, "neutre", "N Engl J Med", "haloperidol and ziprasidone for treatment of delirium in critical illness", "rct"),
                   S("AID-ICU", 2022, 1000, "neutre", "N Engl J Med", "haloperidol for the treatment of delirium in ICU patients", "rct")],
      recommandations=[], veille=dict(ct_cond="delirium", ct_intr="haloperidol OR antipsychotic OR dexmedetomidine OR melatonin")),
 dict(id="NUTRI-GLY-01", titre="Contrôle glycémique strict (insulinothérapie intensive)", domaine="NUTRI", problematique="NUTRI-GLY", themes=["glycemie"],
      pico=dict(population="Patients de réanimation", intervention="Glycémie cible 4,4–6,1 mmol/L", comparateur="Cible ≤ 10 mmol/L", critere_principal="Mortalité J90"),
      facettes=F(["pharmacologique", "stratégie/protocole"], ["optimisation/stabilisation"]), scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
      statut="renverse", sens="ne_pas_faire",
      verdict="Le bénéfice spectaculaire de Leuven (2001) a été contredit par NICE-SUGAR (surmortalité, hypoglycémies). TGC-fast confirme l'absence de bénéfice. Cible modérée.",
      essais_cles=[S("Leuven I", 2001, 1548, "positif", "N Engl J Med", "intensive insulin therapy in critically ill patients van den Berghe 2001", "rct"),
                   S("NICE-SUGAR", 2009, 6104, "négatif", "N Engl J Med", "intensive versus conventional glucose control in critically ill patients", "rct"),
                   S("TGC-fast", 2024, 9230, "neutre", "N Engl J Med", "tight blood-glucose control without early parenteral nutrition in the ICU", "rct")],
      recommandations=[], veille=dict(ct_cond="critical illness OR hyperglycemia", ct_intr="insulin OR glucose control")),
 dict(id="NUTRI-VOIE-01", titre="Nutrition entérale vs parentérale précoce", domaine="NUTRI", problematique="NUTRI-VOIE", themes=["nutrition"],
      pico=dict(population="Patients ventilés / en choc", intervention="Nutrition parentérale précoce", comparateur="Entérale précoce", critere_principal="Mortalité J28/J30"),
      facettes=F(["stratégie/protocole"], ["optimisation/stabilisation"]), scores=dict(preuve=3, coherence="concordants", consensus=None, activite="calme"),
      statut="4-consensus", sens="equivalent",
      verdict="Mortalité identique (CALORIES, NUTRIREA-2) ; plus de complications digestives en entéral chez les patients en choc. La voie compte moins que la dose.",
      essais_cles=[S("CALORIES", 2014, 2400, "neutre", "N Engl J Med", "trial of the route of early nutritional support in critically ill adults", "rct"),
                   S("NUTRIREA-2", 2018, 2410, "neutre", "Lancet", "enteral versus parenteral early nutrition in ventilated adults with shock NUTRIREA-2", "rct")],
      recommandations=[], veille=dict(ct_cond="critical illness", ct_intr="enteral nutrition OR parenteral nutrition")),
 dict(id="NUTRI-DOSE-01", titre="Apports protéiques et caloriques élevés en phase aiguë", domaine="NUTRI", problematique="NUTRI-DOSE", themes=["nutrition"],
      pico=dict(population="Patients ventilés", intervention="Apports élevés (protéines ≥ 2 g/kg/j)", comparateur="Apports usuels / bas", critere_principal="Mortalité, délai de sortie vivant"),
      facettes=F(["stratégie/protocole"], ["optimisation/stabilisation"]), scores=dict(preuve=2, coherence="concordants", consensus=None, activite="brûlante"),
      statut="3-debat", sens="ne_pas_faire",
      verdict="Les apports élevés précoces n'aident pas et pourraient nuire (EFFORT Protein, NUTRIREA-3) : la tendance actuelle est à la sous-alimentation modérée en phase aiguë. Les recommandations ESPEN sont débattues.",
      essais_cles=[S("EFFORT Protein", 2023, 1329, "neutre", "Lancet", "effect of higher protein dosing in critically ill patients with high nutritional risk EFFORT Protein", "rct", "signal délétère en cas d'IRA"),
                   S("NUTRIREA-3", 2023, 3044, "positif", "Lancet Respir Med", "low versus standard calorie and protein feeding in ventilated adults with shock NUTRIREA-3", "rct", "apports bas : récupération plus rapide")],
      recommandations=[], veille=dict(ct_cond="critical illness", ct_intr="protein OR calorie OR feeding")),
 dict(id="NUTRI-MICRO-01", titre="Vitamine C intraveineuse dans le sepsis", domaine="NUTRI", problematique="NUTRI-MICRO", themes=["sepsis", "nutrition"],
      pico=dict(population="Sepsis / choc septique", intervention="Vitamine C IV (± hydrocortisone + thiamine)", comparateur="Placebo", critere_principal="Décès ou dysfonction d'organe persistante"),
      facettes=F(["pharmacologique"], ["réanimation initiale"]), scores=dict(preuve=2, coherence="concordants", consensus=2, activite="calme"),
      statut="4-consensus", sens="ne_pas_faire",
      verdict="L'engouement post-Marik (2017, observationnel) a été invalidé : VITAMINS neutre, LOVIT délétère. Ne pas utiliser.",
      essais_cles=[S("VITAMINS", 2020, 216, "neutre", "JAMA", "effect of vitamin C hydrocortisone and thiamine vs hydrocortisone alone on time alive and free of vasopressor support VITAMINS", "rct_pilote"),
                   S("LOVIT", 2022, 872, "négatif", "N Engl J Med", "intravenous vitamin C in adults with sepsis in the intensive care unit", "rct")],
      recommandations=[R("SSC", 2021, "Suggère de ne pas utiliser la vitamine C IV", "faible")],
      veille=dict(ct_cond="sepsis OR septic shock", ct_intr="vitamin C OR ascorbic acid")),
 dict(id="DIG-SUP-01", titre="Prophylaxie de l'ulcère de stress par IPP chez le patient ventilé", domaine="DIG", problematique="DIG-SUP", themes=["prevention"],
      pico=dict(population="Patients ventilés", intervention="Pantoprazole", comparateur="Placebo", critere_principal="Hémorragie digestive cliniquement significative, mortalité"),
      facettes=F(["pharmacologique"], ["prévention"]), scores=dict(preuve=3, coherence="concordants", consensus=None, activite="calme"),
      statut="4-consensus", sens="faire",
      verdict="Les IPP réduisent les hémorragies digestives sans effet sur la mortalité (SUP-ICU, REVISE) ; pas d'excès de pneumonies dans REVISE.",
      essais_cles=[S("SUP-ICU", 2018, 3298, "neutre", "N Engl J Med", "pantoprazole in patients at risk for gastrointestinal bleeding in the ICU", "rct"),
                   S("REVISE", 2024, 4821, "positif", "N Engl J Med", "stress ulcer prophylaxis during invasive mechanical ventilation REVISE", "rct", "hémorragies ↓, mortalité =")],
      recommandations=[], veille=dict(ct_cond="critical illness OR gastrointestinal hemorrhage", ct_intr="pantoprazole OR proton pump inhibitor OR stress ulcer")),
 dict(id="HEMATO-PROD-01", titre="Transfusion plaquettaire prophylactique avant pose de cathéter veineux central", domaine="HEMATO", problematique="HEMATO-PROD", themes=["transfusion"],
      pico=dict(population="Thrombopénie 10–50 G/L", intervention="Pas de transfusion", comparateur="Transfusion prophylactique", critere_principal="Saignement lié au cathéter (grade 2–4)"),
      facettes=F(["liquide/transfusion"], ["prévention"]), scores=dict(preuve=2, coherence="n/a", consensus=None, activite="calme"),
      statut="3-debat", sens="faire",
      verdict="L'abstention n'est pas non inférieure (PACER) : plus de saignements, surtout entre 10 et 30 G/L. La transfusion prophylactique reste justifiée dans cette tranche.",
      essais_cles=[S("PACER", 2023, 338, "positif", "N Engl J Med", "platelet transfusion before CVC placement in patients with thrombocytopenia", "rct", "en faveur de la transfusion")],
      recommandations=[], veille=dict(ct_cond="thrombocytopenia", ct_intr="platelet transfusion")),
 dict(id="HEMATO-THROMB-01", titre="Compression pneumatique intermittente en plus de l'anticoagulation préventive", domaine="HEMATO", problematique="HEMATO-THROMB", themes=["thrombose", "prevention"],
      pico=dict(population="Patients de réanimation sous HBPM/HNF préventive", intervention="Compression pneumatique intermittente associée", comparateur="Anticoagulation seule", critere_principal="TVP proximale"),
      facettes=F(["procédure/dispositif"], ["prévention"]), scores=dict(preuve=2, coherence="n/a", consensus=None, activite="calme"),
      statut="3-debat", sens="ne_pas_faire",
      verdict="L'ajout de la compression pneumatique ne réduit pas les TVP (PREVENT).",
      essais_cles=[S("PREVENT", 2019, 2003, "neutre", "N Engl J Med", "adjunctive intermittent pneumatic compression for venous thromboprophylaxis", "rct")],
      recommandations=[], veille=dict(ct_cond="venous thromboembolism AND critical illness", ct_intr="thromboprophylaxis OR heparin OR compression")),
 dict(id="TRAUMA-HEMO-01", titre="Acide tranexamique précoce dans le traumatisme hémorragique", domaine="TRAUMA", problematique="TRAUMA-HEMO", themes=["trauma", "transfusion"],
      pico=dict(population="Traumatisés avec hémorragie (< 3 h)", intervention="Acide tranexamique", comparateur="Placebo", critere_principal="Mortalité J28"),
      facettes=F(["pharmacologique"], ["réanimation initiale"]), scores=dict(preuve=3, coherence="concordants", consensus=3, activite="calme"),
      statut="5-etabli", sens="faire",
      verdict="L'acide tranexamique dans les 3 premières heures réduit la mortalité par hémorragie (CRASH-2) ; PATCH-Trauma confirme le bénéfice de survie sans gain fonctionnel.",
      essais_cles=[S("CRASH-2", 2010, 20211, "positif", "Lancet", "effects of tranexamic acid on death vascular occlusive events and blood transfusion in trauma patients with significant haemorrhage CRASH-2", "rct"),
                   S("PATCH-Trauma", 2023, 1310, "neutre", "N Engl J Med", "prehospital tranexamic acid for severe trauma PATCH", "rct", "survie ↑, critère fonctionnel =")],
      recommandations=[R("Recommandations européennes trauma", 2023, "TXA dès que possible, dans les 3 h", "forte")],
      veille=dict(ct_cond="trauma OR hemorrhage", ct_intr="tranexamic acid")),
 dict(id="TRAUMA-HEMO-02", titre="Transfusion massive : ratio plasma:plaquettes:CGR 1:1:1 vs 1:1:2", domaine="TRAUMA", problematique="TRAUMA-HEMO", themes=["trauma", "transfusion"],
      pico=dict(population="Traumatisés graves avec transfusion massive", intervention="Ratio 1:1:1", comparateur="Ratio 1:1:2", critere_principal="Mortalité H24 / J30"),
      facettes=F(["liquide/transfusion"], ["réanimation initiale"]), scores=dict(preuve=2, coherence="n/a", consensus=None, activite="active"),
      statut="3-debat", sens="faire",
      verdict="PROPPR : pas de différence de mortalité globale, mais moins de décès par exsanguination en 1:1:1. Pratique largement adoptée ; place du sang total en évaluation.",
      essais_cles=[S("PROPPR", 2015, 680, "neutre", "JAMA", "transfusion of plasma platelets and red blood cells in a 1:1:1 vs a 1:1:2 ratio PROPPR", "rct", "exsanguination ↓")],
      recommandations=[], veille=dict(ct_cond="hemorrhagic shock OR trauma", ct_intr="whole blood OR plasma OR transfusion")),
 dict(id="ORGA-ADM-01", titre="Admission systématique en réanimation des patients très âgés", domaine="ORGA", problematique="ORGA-ADM", themes=["ethique", "admission"],
      pico=dict(population="Patients ≥ 75 ans graves aux urgences", intervention="Programme favorisant l'admission en réanimation", comparateur="Pratique usuelle", critere_principal="Mortalité à 6 mois"),
      facettes=dict(type_intervention=["organisation"], phase=["réanimation initiale"], contexte=["tout patient"]), scores=dict(preuve=2, coherence="n/a", consensus=None, activite="calme"),
      statut="3-debat", sens="ne_pas_faire",
      verdict="Favoriser l'admission ne réduit pas la mortalité à 6 mois (ICE-CUB 2) et augmente la mortalité hospitalière.",
      essais_cles=[S("ICE-CUB 2", 2017, 3037, "neutre", "JAMA", "effect of a recommendation for systematic ICU admission on 6-month mortality among critically ill elderly patients ICE-CUB 2", "rct", "essai en grappes")],
      recommandations=[], veille=dict(ct_cond="aged OR elderly", ct_intr="intensive care admission OR triage")),
 dict(id="ORGA-MOB-01", titre="Mobilisation précoce intensive sous ventilation mécanique", domaine="ORGA", problematique="ORGA-MOB", themes=["rehabilitation"],
      pico=dict(population="Patients ventilés", intervention="Mobilisation active précoce, intensive", comparateur="Mobilisation usuelle", critere_principal="Jours vivants hors hôpital à J180"),
      facettes=dict(type_intervention=["stratégie/protocole"], phase=["désescalade/sevrage"], contexte=["tout patient"]), scores=dict(preuve=2, coherence="n/a", consensus=None, activite="active"),
      statut="3-debat", sens="indetermine",
      verdict="TEAM : pas de bénéfice et davantage d'événements indésirables avec la mobilisation intensive ; la dose optimale de réhabilitation reste inconnue.",
      essais_cles=[S("TEAM", 2022, 750, "neutre", "N Engl J Med", "early active mobilization during mechanical ventilation in the ICU TEAM", "rct")],
      recommandations=[], veille=dict(ct_cond="critical illness OR mechanical ventilation", ct_intr="mobilization OR rehabilitation OR exercise")),
]


def main():
    added_s, made = 0, 0
    # 1-3 : fiches existantes
    for path in iter_notes():
        fm, body = read_note(path)
        for t in fm.get("essais_cles", []):
            t["type"] = typ(t)
        if fm["id"] in REQ:
            fm["pubmed"] = {**(fm.get("pubmed") or {}), "requete": REQ[fm["id"]]}
        have = {t["acronyme"] for t in fm.get("essais_cles", [])}
        for t in EXTRA.get(fm["id"], []):
            if t["acronyme"] not in have:
                fm["essais_cles"].append(t)
                added_s += 1
        write_note(path, fm, body)
    # 4 : nouvelles fiches
    for q in NEW:
        sub = os.path.join(QDIR, q["domaine"])
        os.makedirs(sub, exist_ok=True)
        path = os.path.join(sub, q["id"] + ".md")
        if os.path.exists(path):
            continue
        fm = {"type": "question", "id": q["id"], "titre": q["titre"], "domaine": q["domaine"],
              "domaines_secondaires": q.get("domaines_secondaires", []), "problematique": q["problematique"],
              "themes": q.get("themes", []), "pico": q["pico"], "facettes": q["facettes"], "scores": q["scores"],
              "drapeaux": q.get("drapeaux", {"divergence_FR_INT": False, "reco_obsolete": False}),
              "statut": q["statut"], "sens": q["sens"], "statut_valide": False, "verdict": q["verdict"],
              "essais_cles": q["essais_cles"], "essais_en_cours": [], "recommandations": q["recommandations"],
              "veille": q["veille"], "pubmed": {"requete": REQ.get(q["id"], "")},
              "historique": [{"date": TODAY, "ancien": None, "nouveau": q["statut"], "raison": "Création (fiche de démonstration)", "valide": False}],
              "source_donnees": "démo : saisie de mémoire, à vérifier par le bibliographe",
              "derniere_revue": TODAY, "prochaine_revue": "2027-12-14"}
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n" + yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=1000) + "---\n")
            f.write(BODY.format(titre=q["titre"], verdict=q["verdict"], date=TODAY, statut=q["statut"]))
        made += 1
    print(f"{added_s} études ajoutées aux fiches existantes, {made} nouvelles fiches")


if __name__ == "__main__":
    main()
