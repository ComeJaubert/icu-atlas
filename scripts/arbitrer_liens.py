#!/usr/bin/env python3
"""Rattachement : règle structurée, lecture PICO, panel, conflit humain."""
import argparse
import datetime as dt
from pathlib import Path

from gerer_questions import TABLES, accept_link, persist
from lib_notes import ROOT, read_table, write_json
from lib_questions import load_config, prepare_question, prepare_document, publication_document, assess, digest
from panel_agents import ROLES, PROFIL
from pico_semantique import analyse, call_reader, validate, disposition, INSTRUCTION

VERSION = 'panel-liens-1'


def panel(question, doc, reading, reader=call_reader):
    """Même rôles que le panel thématique ; bulletins sourcés et contrôlés."""
    data = {'question': question, 'publication': doc['pub_id'], 'parties': doc['parts'],
            'lecture_semantique': reading}
    fingerprint = digest({'version': VERSION, 'profil': PROFIL, 'roles': ROLES, 'donnees': data})
    path = Path(ROOT)/'.cache/panel_liens'/(fingerprint+'.json')
    import json
    if path.exists():
        cached = json.loads(path.read_text())
        # Revalidate cached ballots against the actual source text.
        for turn in cached['tours']:
            for ballot in turn.values():
                validate(ballot, doc['parts'], question)
        return cached
    turns = []
    for number in range(2):
        votes = {}
        for role, (name, instructions) in ROLES.items():
            prompt = (INSTRUCTION + '\nTu es '+name+'. '+instructions+
                      '\nTa tâche ici est uniquement le rattachement publication–question. '
                      'Ne modifie aucune question ni thématique. La proximité thématique ne suffit pas. '
                      'Un manque documentaire peut rester ambigu ; le vote ne crée pas une preuve.')
            payload = dict(data)
            if number:
                payload['votes_precedents'] = turns[0]
                prompt += '\nConciliation : examine les désaccords puis vote à nouveau.'
            votes[role] = validate(reader(payload, prompt)['resultat'], doc['parts'], question)
        turns.append(votes)
        states = [disposition(v) for v in votes.values()]
        if len(set(states)) == 1 and states[0] != 'ambigu':
            decision = states[0]
            break
        decision = next((s for s in ('directe', 'indirecte', 'hors_sujet') if states.count(s) >= 2), 'ambigu') if number else 'ambigu'
    result = {'empreinte': fingerprint, 'decision': decision, 'tours': turns}
    write_json(str(path), result)
    return result


def resolve(candidate, question, doc, links, config, reader=call_reader, semantic=analyse):
    key = candidate['pub_id'], candidate['question_id']
    existing = next((l for l in links if (l['pub_id'], l['question_id']) == key), None)
    if existing and existing['etat_lien'] != 'en_conflit':
        return {'etape': 'conserve', 'decision': 'existant'}
    if candidate['etat'] not in ('propose', 'a_reexaminer'):
        return {'etape': 'conserve', 'decision': candidate['etat']}
    result = assess(prepare_question(question, config), prepare_document(doc, config), config)
    details = {}
    if result['direct_structurel']:
        stage, decision = 'deterministe', 'directe'
    else:
        reading = semantic(question, doc, reader=reader)
        details['lecture'] = reading
        stage, decision = 'semantique', reading['decision']
        if decision == 'ambigu':
            ballot = panel(question, doc, reading, reader)
            details['panel'] = ballot
            stage, decision = 'panel', ballot['decision']
    reason = stage + ' : ' + decision + '.'
    if 'panel' in details:
        reason += ' ' + ' ; '.join(ROLES[role][0]+': '+disposition(v)+' — '+
            '; '.join(v['motifs_ambiguite'] or v['restrictions'] or [v['axes']['comparateur']['raison']])
            for role,v in details['panel']['tours'][-1].items())
    elif 'lecture' in details:
        reason += ' ' + '; '.join(details['lecture']['premiere_lecture']['restrictions'] or
                                  [details['lecture']['premiere_lecture']['axes']['comparateur']['raison']])
    if decision in ('directe', 'indirecte'):
        accept_link(candidate, links, decision, reason)
    elif decision == 'hors_sujet':
        if existing:
            links.remove(existing)
        candidate.update(etat='rejete', decision_motif=reason, date_decision=str(dt.date.today()))
    else:
        if existing is None:
            existing = {'pub_id': key[0], 'question_id': key[1], 'date_lien': str(dt.date.today()), 'par': 'cartographe'}
            links.append(existing)
        existing.update(etat_lien='en_conflit', pertinence='a_confirmer', sens='indetermine', role='a_evaluer', justification=reason)
        # Human review only; the deterministic refresh preserves this state until inputs change.
        candidate.update(etat='en_conflit', decision_motif=reason, date_decision=str(dt.date.today()))
    return {'etape': stage, 'decision': decision, **details}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--questions', help='Identifiants séparés par des virgules ; défaut : toutes.')
    parser.add_argument('--publications', help='pub_id du lot, séparés par des virgules ; défaut : toutes.')
    parser.add_argument('--limite', type=int, help='Limiter explicitement le nombre de couples ; défaut : tous.')
    parser.add_argument('--appliquer', action='store_true')
    args = parser.parse_args(argv)
    if args.limite is not None and args.limite < 1:
        parser.error('Limite positive requise.')
    tables = {t: read_table(t)[1] for t in TABLES}
    questions = {q['question_id']: q for q in tables['questions']}
    selected = set(args.questions.split(',')) if args.questions else set(questions)
    if selected - questions.keys():
        parser.error('Question inconnue.')
    pubs = {p['pub_id']: p for p in read_table('publications')[1]}
    pub_selection = set(args.publications.split(',')) if args.publications else set(pubs)
    if pub_selection - pubs.keys():
        parser.error('Publication inconnue.')
    details = {}
    for table in ('physio', 'observationnel', 'essais', 'revues', 'recos'):
        details.update({r['pub_id']: (table, r) for r in read_table(table)[1]})
    config = load_config()
    report = {'version': VERSION, 'date': str(dt.date.today()), 'applique': False, 'publications': sorted(pub_selection), 'analyses': [], 'erreurs': []}
    candidates = sorted((c for c in tables['liens_candidats'] if c['question_id'] in selected and c['pub_id'] in pub_selection and
                         c['etat'] in ('propose', 'a_reexaminer') and pubs[c['pub_id']]['statut_tri'] != 'exclu' and
                         questions[c['question_id']]['etat_question'] not in ('fusionnee', 'abandonnee') and
                         not any(l['pub_id']==c['pub_id'] and l['question_id']==c['question_id'] and l['etat_lien']!='en_conflit'
                                 for l in tables['publication_question'])), key=lambda c: -float(c['score']))
    for c in candidates[:args.limite]:
        print(c['pub_id']+' → '+c['question_id'], flush=True)
        try:
            outcome = resolve(c, questions[c['question_id']], publication_document(pubs[c['pub_id']], details),
                              tables['publication_question'], config)
            report['analyses'].append({'pub_id': c['pub_id'], 'question_id': c['question_id'], **outcome})
        except Exception as error:
            # Technical failures must not fabricate a clinical conflict or rejection.
            report['erreurs'].append({'pub_id': c['pub_id'], 'question_id': c['question_id'], 'erreur': str(error)})
    path = Path(ROOT)/'content/rattachements'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%f.json')
    write_json(str(path), report)
    if args.appliquer:
        persist(tables)
        report['applique'] = True
    write_json(str(path), report)
    write_json(str(path.parent/'latest.json'), report)
    print(path)
    return 1 if report['erreurs'] else 0


if __name__ == '__main__':
    from lib_execution import database_lock
    with database_lock():
        raise SystemExit(main())
