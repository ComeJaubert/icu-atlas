#!/usr/bin/env python3
"""Collecte paginée et actualisation des NCT connus, sans jugement clinique.

Les nouveaux essais adultes actifs (≥300 patients) entrent dans publications à
trier. Les faits du registre sont conservés dans content/registre/latest.json,
indexés par NCT, et actualisent les sous-tables essais déjà renseignées.
Aucun PICO, résultat ni lien publication-question n'est inventé.
"""
import datetime as dt
import json
import os
import re
import time
import urllib.parse
import urllib.request

from lib_notes import ROOT, read_table, write_table, slug_id, write_json

API = 'https://clinicaltrials.gov/api/v2/studies'
MIN_N = 300
FIELDS = 'NCTId,BriefTitle,Acronym,EnrollmentCount,PrimaryCompletionDate,OverallStatus,StartDate'
CACHE = os.path.join(ROOT, 'content', 'registre', 'latest.json')
COND = ('sepsis OR septic shock OR acute respiratory distress syndrome OR ARDS OR '
        'cardiac arrest OR acute kidney injury OR critical illness OR mechanical ventilation OR '
        'cardiogenic shock OR status epilepticus')
STATUS = {'NOT_YET_RECRUITING': 'pas_commence', 'RECRUITING': 'recrutement',
          'ENROLLING_BY_INVITATION': 'recrutement', 'ACTIVE_NOT_RECRUITING': 'actif',
          'COMPLETED': 'termine', 'TERMINATED': 'arrete', 'WITHDRAWN': 'arrete',
          'SUSPENDED': 'suspendu', 'UNKNOWN': 'inconnu'}


def request(params):
    url = API + '?' + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=40) as response:
                return json.loads(response.read().decode())
        except (OSError, ValueError):
            if attempt == 2:
                raise RuntimeError('Échec ClinicalTrials.gov : aucune mise à jour appliquée.') from None
            time.sleep(2 * (attempt + 1))


def pages(params):
    """Ne renvoie aucun lot partiel si une page échoue."""
    out, seen = {}, set()
    params = dict(params, pageSize=100, fields=FIELDS, format='json')
    while True:
        result = request(params)
        for study in result['studies']:
            out[study['protocolSection']['identificationModule']['nctId']] = study
        token = result.get('nextPageToken')
        if not token:
            return list(out.values())
        if token in seen:
            raise RuntimeError('Pagination ClinicalTrials.gov bloquée : jeton répété.')
        seen.add(token)
        params['pageToken'] = token


def query(cond):
    return pages({'query.cond': cond,
                  'filter.overallStatus': 'RECRUITING,ACTIVE_NOT_RECRUITING,NOT_YET_RECRUITING,ENROLLING_BY_INVITATION',
                  'filter.advanced': 'AREA[StudyType]INTERVENTIONAL AND AREA[EnrollmentCount]RANGE[%d,MAX] AND AREA[StdAge]ADULT' % MIN_N})


def simplify(study):
    p = study['protocolSection']
    ident, status = p['identificationModule'], p['statusModule']
    start = status.get('startDateStruct', {}).get('date', '')
    return {'nct': ident['nctId'], 'acronyme': ident.get('acronym', ''), 'titre': ident['briefTitle'],
            'debut': start, 'annee': start[:4], 'statut_ct': status['overallStatus'],
            'statut_registre': STATUS.get(status['overallStatus'], 'inconnu'),
            'n_prevu': p.get('designModule', {}).get('enrollmentInfo', {}).get('count'),
            'fin_prevue': status.get('primaryCompletionDateStruct', {}).get('date', '')[:7]}


def main():
    today = dt.date.today().isoformat()
    fields, publications = read_table('publications')
    trialfields, trials = read_table('essais')
    known = {p['nct'].strip().upper() for p in publications if re.fullmatch(r'NCT\d{8}', p.get('nct', '').strip().upper())}
    found = {s['protocolSection']['identificationModule']['nctId']: s for s in query(COND)}
    # Refresh also trials no longer active or no longer meeting the discovery query.
    missing = sorted(known - set(found))
    for i in range(0, len(missing), 100):
        for s in pages({'filter.ids': ','.join(missing[i:i + 100])}):
            found[s['protocolSection']['identificationModule']['nctId']] = s
    records = {nct: dict(simplify(s), date_maj=today) for nct, s in found.items()}
    absent = known - records.keys()
    if absent:
        raise RuntimeError('NCT connus absents de la réponse : %s ; aucune mise à jour appliquée.' % ', '.join(sorted(absent)))
    ids = {p['pub_id'] for p in publications}
    added, updated = [], 0
    for nct, d in records.items():
        if nct in known:
            continue
        # A published article may carry the same NCT. Never create a duplicate trial entry.
        if not re.fullmatch(r'\d{4}', d['annee']):
            print('! %s : date de début absente, pas de publication ajoutée.' % nct)
            continue
        pub_id = slug_id(d['acronyme'] or nct, d['annee'], ids)
        ids.add(pub_id)
        row = dict(pub_id=pub_id, type='essai_en_cours', nct=nct, acronyme=d['acronyme'], annee=d['annee'],
                   titre=d['titre'], statut_tri='a_trier', source_entree='registre', date_entree=today, verifie='non')
        publications.append(row)
        added.append(pub_id)
    by_pub = {p['pub_id']: p for p in publications}
    for row in trials:
        pub = by_pub[row['pub_id']]
        d = records.get(pub.get('nct', '').strip().upper())
        if not d or pub['type'] != 'essai_en_cours':
            continue
        for key in ('n_prevu', 'fin_prevue', 'statut_registre'):
            value = d[key]
            if value is not None and value != '' and row[key] != str(value):
                row[key] = str(value)
                updated += 1
    # Keep a reusable source snapshot even for trials still awaiting clinical triage.
    write_json(CACHE, {'date': today, 'essais': records})
    if added:
        write_table('publications', fields, publications)
    if updated:
        write_table('essais', trialfields, trials)
    print('%d NCT collectés/actualisés ; %d nouveaux, %d champs actualisés.' % (len(records), len(added), updated))


if __name__ == '__main__':
    from lib_import_publications import run_publication_import
    import sys
    sys.exit(run_publication_import(main))
