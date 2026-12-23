"""Profils CSV et couverture documentaire, calculés au build sans acquisition."""
from collections import Counter
from pathlib import Path
import csv
import json
import math

from schema_base import SCHEMA
from lib_notes import ROOT


def missing(value):
    return str(value if value is not None else '').strip() in ('', '{}', '[]', 'null')


def cell(value):
    """Les objets JSON documentaires restent résumés, sans exporter leurs extraits bruts."""
    if missing(value):
        return ''
    text = str(value).strip()
    if text.startswith(('{', '[')):
        try:
            obj = json.loads(text)
            if isinstance(obj, (dict, list)):
                return '[JSON : %d élément(s)]' % len(obj)
        except ValueError:
            pass
    return text


def profile(columns, rows, schema=()):
    descriptions = {c[0]: c for c in schema}
    fields = []
    for name in columns:
        values = [r.get(name, '') for r in rows]
        present = [v for v in values if not missing(v)]
        numbers = []
        for value in present:
            try:
                number = float(str(value).replace(',', '.'))
                if math.isfinite(number):
                    numbers.append(number)
            except (ValueError, TypeError):
                pass
        spec = descriptions.get(name, (name, False, None, ''))
        fields.append({'nom': name, 'presents': len(present), 'manquants': len(rows)-len(present),
                       'distincts': len(set(present)), 'obligatoire': spec[1], 'description': spec[3],
                       'numerique': bool(present) and len(numbers) == len(present),
                       'minimum': min(numbers) if numbers else None,
                       'maximum': max(numbers) if numbers else None,
                       'principales_valeurs': Counter(present).most_common(12)})
    return {'lignes': len(rows), 'colonnes': fields}


def datasets(root=ROOT):
    tables = {}
    for path in sorted((Path(root)/'data').glob('*.csv')):
        with path.open(encoding='utf-8-sig', newline='') as handle:
            reader = csv.DictReader(handle, delimiter=';')
            columns = reader.fieldnames or []
            rows = [{c: cell(r.get(c, '')) for c in columns} for r in reader]
        description, schema = SCHEMA.get(path.stem, ('Table CSV', ()))
        tables[path.stem] = {'description': description, 'champs': columns, 'lignes': rows,
                            'profil': profile(columns, rows, schema)}
    pubs = tables.get('publications', {}).get('lignes', [])
    ids = lambda name: {r.get('pub_id') for r in tables.get(name, {}).get('lignes', [])}
    facts = {'physio': 'physio', 'obs': 'observationnel', 'essai': 'essais',
             'essai_en_cours': 'essais', 'revue': 'revues', 'reco': 'recos'}
    present_ids = {name: ids(name) for name in set(facts.values()) | {'bibliometrie', 'publication_question', 'liens_candidats'}}
    rows = []
    for pub in pubs:
        pid = pub['pub_id']; fact_table = facts.get(pub.get('type'))
        rows.append({**{key: pub.get(key, '') for key in ('pub_id', 'titre', 'type', 'statut_tri', 'annee', 'verifie')},
                     'DOI': 'présent' if pub.get('doi') else 'absent',
                     'PMID': 'présent' if pub.get('pmid') else 'absent',
                     'registre': 'présent' if pub.get('nct') else 'absent',
                     'fiche_structuree': ('présente' if pid in present_ids[fact_table] else 'absente') if fact_table else 'type à classer',
                     'bibliometrie': 'présente' if pid in present_ids['bibliometrie'] else 'absente',
                     'rattachement': 'présent' if pid in present_ids['publication_question'] else 'absent',
                     'candidature': 'présente' if pid in present_ids['liens_candidats'] else 'absente'})
    columns = list(rows[0]) if rows else ['pub_id']
    tables['couverture_publications'] = {'description': 'Vue croisée des publications et des CSV associés. Présence dans une table ≠ complétude de la fiche. Les textes et résumés acquis hors CSV ne sont pas mesurés ici.',
                                        'champs': columns, 'lignes': rows, 'profil': profile(columns, rows)}
    return tables


def export(folder, root=ROOT):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    tables = datasets(root)
    summary = {name: {'description': data['description'], **data['profil']} for name, data in tables.items()}
    def js(value):
        return json.dumps(value, ensure_ascii=False).replace('</', '<\\/')
    (folder/'profils.js').write_text('window.ATLAS_PROFILES = '+js(summary)+';\n', encoding='utf-8')
    for name, data in tables.items():
        (folder/(name+'.js')).write_text('window.ATLAS_TABLES = window.ATLAS_TABLES || {}; window.ATLAS_TABLES['+json.dumps(name)+'] = '+js(data)+';\n', encoding='utf-8')
