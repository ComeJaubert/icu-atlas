#!/usr/bin/env python3
"""Prototype : extraction de questions candidates depuis des sources SANS PICO explicite (note Obsidian DEV/06,
« Questions à partir de sources implicites », proposition du 17/12/2026 — PAS encore validé par l'utilisateur).

Catégories de sources visées (aucune ne pose un PICO comparatif explicite, contrairement aux recommandations GRADE
déjà traitées par l'étape A du pilote) :
  1. reco_declarative   : recommandation hors GRADE strict (avis d'experts, conférence de consensus, RFE
                          « pas de recommandation ») qui énonce une pratique sans comparateur explicite.
  2. primaire_physio / primaire_obs / primaire_essai : publication primaire dont l'objectif/l'hypothèse est
                          énoncé en prose dans le titre ou l'abstract, pas sous forme P/I/C.
  3. cochrane_gap       : section « Implications for research » d'une revue Cochrane, ou phrase « further
                          studies are needed to... » d'une discussion d'article.

Principe (réutilise panel_agents.py, ne le remplace pas) :
  a. Un 4e rôle, FORMULATEUR, lit le texte source et propose UNE formulation PICO candidate (JSON), en
     signalant explicitement quand le comparateur est reconstruit (`comparateur_implicite`) plutôt que
     repris tel quel de la source — c'est le point commun aux trois catégories : aucune ne fournit de C
     prêt à l'emploi.
  b. Le Formulateur NE VOTE PAS sur la taxonomie (rôle différent des agents A/B/C de panel_agents.py) : son
     seul produit est une question candidate, structurée comme une ligne « à ranger » de questions.csv.
  c. Cette candidate est soumise à un scrutin d'un NOUVEAU type (« formuler »), voté par les 3 MÊMES agents
     A/B/C de panel_agents.py, sur 3 critères qui correspondent à leur biais déjà établi (pas de 4e grille à
     apprendre) :
       A. Rassembleur  → PERTINENCE CLINIQUE  (un réanimateur se poserait-il vraiment cette question ?)
       B. Délimiteur   → CLARTÉ DE LA FORMULATION PICO (P/I/C bien délimités, comparateur reconstruit plausible
                         et clairement signalé comme tel, critère principal exploitable)
       C. Décomposeur  → NOUVEAUTÉ (doublon ou variante d'une question déjà dans questions.csv, y compris une
                         question elle-même candidate dans le même lot : cf. l'exemple physio/RFE du prototype)
     Le MÊME mécanisme de vote est réutilisé tel quel (import direct) : tour 2 (unanimité requise, sinon
     conciliation tours 3/4, majorité à défaut, rien si 3 avis différents) ; mémoire et inertie identiques
     (data/propositions/memoire_panel.csv) ; seule différence : pas de « statu_quo », mais un vrai « rejeter »
     (une candidature peut être refusée, une opération de taxonomie ne l'est jamais : cf. R4).
  d. Une candidate ADOPTÉE devient une ligne questions.csv avec thematique VIDE (« à ranger ») — elle entre
     ENSUITE, SANS MODIFICATION, dans le pipeline déjà codé de panel_agents.py (R2/R4, § 11 de la note DEV/05) :
     ce script ne range jamais lui-même une question, il ne fait que décider si elle doit exister.

État de ce prototype (17/12/2026) : l'étape (a) a été exécutée pour de vrai sur 5 exemples (hermes -p cartographe
chat, données dans data/propositions/formulateur_test_2026-12-17.json). L'étape (c) — le dépouillement du
scrutin par 3 vrais appels agents — n'a PAS été rejouée ici (budget du prototype) : le vote est SIMULÉ à la main
dans data/propositions/test_questions_implicites.csv, avec le raisonnement de chaque rôle expliqué colonne
`raison_panel`. La fonction main() ci-dessous est néanmoins écrite pour tourner de bout en bout (comme
panel_agents.py --appercu / --appliquer) ; --appliquer-test n'écrit QUE dans data/propositions/, jamais dans
data/questions.csv.

    /usr/bin/python3 scripts/extracteur_questions.py --source fichier.txt --categorie reco_declarative \\
        --reference "RFE SRLF 2019 (PMID 31197492), R2.3"
    /usr/bin/python3 scripts/extracteur_questions.py --source fichier.txt --categorie cochrane_gap --appliquer-test

Ne touche jamais data/questions.csv ni config/taxonomie.yaml (contrairement à panel_agents.py --appliquer) :
ce prototype écrit uniquement dans data/propositions/.
"""
import csv
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from panel_agents import (  # noqa: E402  — réutilisation directe, pas de réécriture
    appel, ROLES, COMMUN, depouiller, bloc_votes, norm, lire_csv, QCSV, PROP,
)

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAMP = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
SORTIE_TEST = os.path.join(RACINE, "data", "propositions", "test_questions_implicites.csv")
ENTETES = ["question_id", "question", "thematique", "thematiques_liees", "question_parent", "hors_reanimation",
           "population", "intervention", "comparateur", "critere_principal", "source_question", "origine_question",
           "ajoutee_le", "ajoutee_par", "lot", "comparateur_implicite", "confiance_extraction", "decision_panel",
           "vote_panel", "redirige_vers", "raison_panel"]

CATEGORIES = {
    "reco_declarative": "une recommandation hors GRADE strict (avis d'experts, conférence de consensus, ou une "
                         "RFE qui conclut « pas de recommandation possible »), qui énonce une pratique sans jamais "
                         "formuler un comparateur PICO explicite",
    "primaire_physio": "une étude physiologique ou expérimentale, dont l'objectif est énoncé en prose dans "
                        "l'abstract (modèle animal ou in vitro : la transposabilité au patient est à juger)",
    "primaire_obs": "une étude observationnelle, dont l'objectif est énoncé en prose dans l'abstract",
    "primaire_essai": "un essai randomisé, dont l'objectif/l'hypothèse est énoncé en prose dans l'abstract",
    "cochrane_gap": "la section « Implications for research » d'une revue Cochrane, ou une phrase « further "
                    "studies are needed to... » d'une discussion d'article, qui pointe un manque sans toujours "
                    "formuler un PICO complet",
}

FORMULATEUR_CONSIGNE = """Tu es l'agent FORMULATEUR d'ICU Atlas (carte des preuves en réanimation adulte). Tu lis {categorie_desc}.
Contrairement aux recommandations GRADE (déjà traitées), cette source NE POSE PAS explicitement une question PICO
(Population, Intervention, Comparateur). Ta tâche : proposer UNE SEULE formulation PICO candidate, la plus
actionnable, sans inventer de contenu absent de la source — mais en signalant clairement ce qui est reconstruit.

Texte source ({reference}) :
\"\"\"
{texte}
\"\"\"

Réponds UNIQUEMENT par un objet JSON avec les clés : question (énoncé interrogatif), population, intervention,
comparateur (si tu le reconstruis car absent de la source, dis-le explicitement et indique sur quelle base),
critere_principal, comparateur_implicite (oui/non), confiance_extraction (haute/moyenne/faible), raison (1 phrase).
"""

ROLES_FORMULER = {
    "A": "Pour CE scrutin, ton critère est la PERTINENCE CLINIQUE : un réanimateur se poserait-il vraiment cette "
         "question au lit du malade (pas seulement un physiologiste ou un méthodologiste) ? Vote « rejeter » si "
         "la question, même bien formulée, ne correspond à aucune décision clinique réelle.",
    "B": "Pour CE scrutin, ton critère est la CLARTÉ DE LA FORMULATION PICO : P, I et C sont-ils bien délimités ?\n"
         "Le comparateur reconstruit est-il plausible et correctement signalé comme tel (pas présenté comme s'il "
         "venait de la source) ? Le critère principal est-il exploitable ? Propose une reformulation (option "
         "« retenir_modifie ») plutôt qu'un rejet si le fond est bon mais la forme imprécise.",
    "C": "Pour CE scrutin, ton critère est la NOUVEAUTÉ : cette question est-elle un doublon, ou la variante "
         "(même décision clinique, preuve de niveau différent) d'une question déjà dans questions.csv — ou d'une "
         "AUTRE candidate du même lot ? Vote « rejeter_doublon:ID » si oui (ID = question existante ou candidate "
         "visée) ; dans ce cas, propose de relier (thematiques_liees) ou de rattacher en preuve plutôt que de "
         "créer une 2e question pour la même décision.",
}

FORMAT_VOTE_FORMULER = """Scrutin de type « formuler » (pas de statu_quo : le choix est retenir / retenir_modifie / rejeter).
Options : retenir (la candidate telle quelle) ; retenir_modifie (reformule population/intervention/comparateur/
critere_principal dans ta réponse) ; rejeter_hors_sujet ; rejeter_trop_speculatif ; rejeter_doublon:ID.
Réponds UNIQUEMENT par un objet JSON : {"choix": "...", "population": "...", "intervention": "...",
"comparateur": "...", "critere_principal": "...", "raison": "<15 mots max>"} (les champs PICO ne sont utiles
qu'avec retenir_modifie).
"""


def lire_source(chemin):
    return open(chemin, encoding="utf-8").read().strip()


def formuler(categorie, texte, reference):
    """Étape (a) : un seul appel Formulateur. Renvoie le JSON candidat (ou {} après échec)."""
    consigne = FORMULATEUR_CONSIGNE.format(categorie_desc=CATEGORIES[categorie], reference=reference, texte=texte)
    return appel("FORMULATEUR_%s" % STAMP, consigne)


def voter_candidate(candidate, categorie, reference, questions_existantes):
    """Étape (c) : soumet la candidate aux 3 agents A/B/C (tour 2 ; conciliation 3/4 si besoin, réutilisés tels
    quels depuis panel_agents.py). Contexte minimal : la candidate + un extrait de questions.csv pour que le
    Décomposeur puisse juger la nouveauté sans relire toute la base (cf. piste M5 de la note DEV/05 § 9)."""
    ctx = "## Candidate proposée par le Formulateur\n%s\n\n## Questions existantes proches (pour juger la nouveauté)\n%s" % (
        json.dumps(candidate, ensure_ascii=False, indent=1),
        "\n".join("%s | %s | I: %s | C: %s" % (q["question_id"], q["question"], q["intervention"], q["comparateur"])
                   for q in questions_existantes),
    )
    bulletins = {}
    for a in "ABC":
        consigne = COMMUN + "\n" + ROLES[a][1] + "\n\n" + ROLES_FORMULER[a] + "\n\n" + ctx + "\n\n" + FORMAT_VOTE_FORMULER
        bulletins[a] = appel("VOTEFORM_%s_%s" % (a, STAMP), consigne)
    # Adapté de depouiller() : un seul scrutin ici, pas de statu_quo, « rejeter_doublon:X » compte comme une
    # famille d'options distincte de « rejeter » simple pour ne pas diluer la majorité entre deux refus différents.
    choix = {a: (bulletins[a] or {}).get("choix", "") for a in "ABC"}
    return choix, bulletins


def main():
    args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    if "--source" not in args or "--categorie" not in args:
        print(__doc__)
        return 1
    categorie = args["--categorie"]
    if categorie not in CATEGORIES:
        print("Catégorie inconnue. Choisir parmi : %s" % ", ".join(CATEGORIES))
        return 1
    texte = lire_source(args["--source"])
    reference = args.get("--reference", os.path.basename(args["--source"]))

    _, questions = lire_csv(QCSV)
    print("Formulateur : lecture de « %s » (%s)…" % (reference, categorie))
    candidate = formuler(categorie, texte, reference)
    if not candidate:
        print("  ! le Formulateur n'a produit aucune réponse exploitable.")
        return 1
    print("  candidate : %s" % candidate.get("question", "?"))

    print("Vote (A/B/C, réutilise panel_agents.py)…")
    choix, bulletins = voter_candidate(candidate, categorie, reference, questions)
    print("  A:%s B:%s C:%s" % (choix.get("A"), choix.get("B"), choix.get("C")))

    if "--appliquer-test" in args or "--appliquer-test" in sys.argv:
        os.makedirs(os.path.dirname(SORTIE_TEST), exist_ok=True)
        neuf = not os.path.exists(SORTIE_TEST)
        with open(SORTIE_TEST, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=ENTETES, delimiter=";", lineterminator="\n")
            if neuf:
                w.writeheader()
            w.writerow({
                "question_id": "FORM-%s" % STAMP, "question": candidate.get("question", ""), "thematique": "",
                "thematiques_liees": "", "question_parent": "", "hors_reanimation": "non",
                "population": candidate.get("population", ""), "intervention": candidate.get("intervention", ""),
                "comparateur": candidate.get("comparateur", ""), "critere_principal": candidate.get("critere_principal", ""),
                "source_question": "%s — PICO reconstruit par l'agent Formulateur" % reference,
                "origine_question": categorie, "ajoutee_le": datetime.date.today().isoformat(), "ajoutee_par": "agent",
                "lot": "TEST-FORMULATEUR", "comparateur_implicite": candidate.get("comparateur_implicite", ""),
                "confiance_extraction": candidate.get("confiance_extraction", ""),
                "decision_panel": "A:%s B:%s C:%s (brut, tour 2 seul — pas de conciliation rejouée par ce script)" % (
                    choix.get("A"), choix.get("B"), choix.get("C")),
                "vote_panel": json.dumps(bulletins, ensure_ascii=False), "redirige_vers": "",
                "raison_panel": " · ".join("%s: %s" % (a, (bulletins[a] or {}).get("raison", "")) for a in "ABC"),
            })
        print("Écrit dans %s (jamais data/questions.csv)." % os.path.relpath(SORTIE_TEST, RACINE))
    else:
        print("Aperçu seulement (--appliquer-test pour écrire dans data/propositions/).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
