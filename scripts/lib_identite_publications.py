"""Une œuvre, plusieurs éditions : identité commune avant tout traitement coûteux.

Le rapprochement automatique est volontairement limité aux recommandations au
même titre complet, auteur et millésime, publiées dans des revues différentes.
Les éditions et les lignes remplacées sont conservées dans le registre.
"""
import copy
import json
from functools import lru_cache
import re
import unicodedata
from pathlib import Path

from lib_notes import ROOT, read_table, write_json
from schema_base import SCHEMA, PRIMARY_KEYS


def normalize(value):
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFKC', value or '').casefold()))


def work_key(p):
    title = normalize(p.get('titre'))
    author = normalize(p.get('premier_auteur'))
    year = p.get('annee', '')
    if (p.get('type') != 'reco' or len(title) < 80 or not author or
            not re.fullmatch(r'\d{4}', year) or not p.get('revue') or
            not (p.get('doi') or p.get('pmid'))):
        return None
    return title, author, year


def registry_path(root=None):
    return Path(root or ROOT) / 'content/publications/editions.json'


@lru_cache(maxsize=8)
def _load_registry(path, modified, size):
    return json.loads(Path(path).read_text())


def registry(root=None):
    path = registry_path(root)
    if not path.exists():
        return {'aliases': {}, 'editions': {}, 'lignes_archivees': {}}
    stat = path.stat()
    return _load_registry(str(path), stat.st_mtime_ns, stat.st_size)


def canonical(pub_id, root=None):
    aliases = registry(root)['aliases']
    seen = set()
    while pub_id in aliases:
        if pub_id in seen:
            raise ValueError('Cycle dans les éditions : ' + pub_id)
        seen.add(pub_id)
        pub_id = aliases[pub_id]
    return pub_id


def editions(pub_id, root=None):
    return registry(root)['editions'].get(pub_id, [])


def reconcile(root=None):
    """Réunir les tables avant analyse ; archive durable avant toute réécriture."""
    from lib_notes import write_table
    root = Path(root or ROOT)
    # read_table follows the application's configured DATA_DIR (also used by tests).
    fields, pubs = read_table('publications')
    state = copy.deepcopy(registry(root))
    aliases = state['aliases']
    groups = {}
    rank = {'retenu': 0, 'indetermine': 1, 'a_trier': 2, 'exclu': 3}
    ordered = sorted(enumerate(pubs), key=lambda pair: (pair[1]['pub_id'] not in state['editions'], rank.get(pair[1].get('statut_tri'), 2), pair[0]))
    for _, p in ordered:
        key = work_key(p)
        if not key:
            continue
        if key in groups and normalize(groups[key]['revue']) != normalize(p['revue']):
            primary = groups[key]
            aliases[p['pub_id']] = primary['pub_id']
            saved = state['editions'].setdefault(primary['pub_id'], [dict(primary)])
            if not any(e.get('doi') == p.get('doi') and e.get('pmid') == p.get('pmid') for e in saved):
                saved.append(dict(p))
        else:
            groups.setdefault(key, p)
    if not aliases:
        return {}
    # Re-imported identifiers can reuse an old alias, but must still match its work.
    by_id = {p['pub_id']: p for p in pubs}
    for alias, target in aliases.items():
        if alias in by_id and (target not in by_id or work_key(by_id[alias]) != work_key(by_id[target])):
            raise ValueError('Alias de publication contradictoire : ' + alias)
    changes = {}
    before_tables = {}
    for name in SCHEMA:
        columns, rows = read_table(name)
        before_tables[name] = rows
        transformed = []
        for row in rows:
            out = dict(row)
            for col in ('pub_id', 'source_pub_id', 'ma_reference', 'remplace', 'etudes_incluses'):
                if out.get(col):
                    out[col] = '|'.join(aliases.get(v, v) for v in out[col].split('|'))
            # Structured provenance is retained but its publication references follow the alias.
            for col, value in out.items():
                if value and value[:1] in ('{', '['):
                    try:
                        obj = json.loads(value)
                    except (ValueError, TypeError):
                        continue
                    def remap(v):
                        if isinstance(v, dict): return {k: remap(x) for k, x in v.items()}
                        if isinstance(v, list): return [remap(x) for x in v]
                        return aliases.get(v, v) if isinstance(v, str) else v
                    mapped = remap(obj)
                    if mapped != obj: out[col] = json.dumps(mapped, ensure_ascii=False)
            transformed.append((row, out))
        # Prefer the existing canonical interpretation over a secondary edition's row.
        transformed.sort(key=lambda pair: pair[0].get('pub_id') in aliases)
        keys = PRIMARY_KEYS.get(name, ('pub_id',))
        unique = {}
        for before, after in transformed:
            key = tuple(after.get(k, '') for k in keys)
            if before != after or key in unique:
                archive = state['lignes_archivees'].setdefault(name, [])
                if before not in archive: archive.append(before)
            if key not in unique: unique[key] = after
        result = list(unique.values())
        if result != rows: changes[name] = (columns, result)
    write_json(str(registry_path(root)), state)
    snapshots = {name: (root/'data'/f'{name}.csv').read_bytes() for name in changes}
    try:
        for name, (columns, rows) in changes.items():
            write_table(name, columns, rows)
    except BaseException:
        for name, content in snapshots.items(): (root/'data'/f'{name}.csv').write_bytes(content)
        raise
    if changes:
        after_tables = dict(before_tables)
        after_tables.update({name: rows for name, (_, rows) in changes.items()})
        preserve_syntheses(before_tables, after_tables, root)
    queue = root/'content/rattachements/lots_en_attente.json'
    if queue.exists():
        work = json.loads(queue.read_text())
        work['publications'] = sorted({aliases.get(p, p) for p in work.get('publications', [])})
        write_json(str(queue), work)
    return dict(aliases)


def identity_indexes(publications, root=None):
    """Index des DOI/PMID de toutes les éditions vers la notice commune."""
    from lib_pubmed import normalize_doi
    by_id = {p['pub_id']: p for p in publications}
    by_pmid = {p['pmid']: p for p in publications if p.get('pmid')}
    by_doi = {normalize_doi(p['doi']): p for p in publications if p.get('doi')}
    for target, variants in registry(root)['editions'].items():
        if target not in by_id: continue
        for variant in variants:
            if variant.get('pmid'): by_pmid[variant['pmid']] = by_id[target]
            if variant.get('doi'): by_doi[normalize_doi(variant['doi'])] = by_id[target]
    return by_pmid, by_doi


def known_edition(publication, pmid, doi, root=None):
    from lib_pubmed import normalize_doi
    return any((not pmid or p.get('pmid') == pmid) and
               (not doi or normalize_doi(p.get('doi')) == normalize_doi(doi))
               for p in editions(publication['pub_id'], root))


def preserve_syntheses(before, after, root=None):
    """Une suppression de doublons candidats ne périme pas les preuves inchangées.

    Aucune réutilisation si le texte, les sources, les études, les décisions
    retenues ou la question ont changé. Une synthèse déjà périmée reste périmée.
    """
    from dossiers_questions import evidence, path_for
    root = Path(root or ROOT)
    for q in before['questions']:
        qid = q['question_id']
        path = path_for(qid, root)
        if not path.exists(): continue
        saved = json.loads(path.read_text())
        old, old_fingerprint = evidence(qid, before, root)
        if saved.get('empreinte') != old_fingerprint: continue
        new, new_fingerprint = evidence(qid, after, root)
        def grounding(data):
            return {k: v for k, v in data.items() if k not in ('candidats', 'rattachements')} | {
                'rattachements': [r for r in data['rattachements'] if r['etat_lien'] != 'en_conflit']}
        if old_fingerprint != new_fingerprint and grounding(old) == grounding(new):
            archive = path.with_suffix('.avant_regroupement.json')
            if not archive.exists(): write_json(str(archive), saved)
            saved['empreinte'] = new_fingerprint
            saved['regroupement_editions'] = {'empreinte_precedente': old_fingerprint,
                                             'preuves_inchangees': True}
            write_json(str(path), saved)


def canonical_graph(graph, root=None):
    """Réunir les arêtes des éditions, conserver toutes leurs preuves, sans auto-citation."""
    aliases = registry(root)['aliases']
    result = dict(graph)
    edges = {}
    for edge in graph.get('liens', []):
        a, b = (aliases.get(edge[k], edge[k]) for k in ('citant', 'cite'))
        if a == b: continue
        row = edges.setdefault((a,b), dict(edge, citant=a, cite=b, preuves=[]))
        for proof in edge.get('preuves', []):
            if proof not in row['preuves']: row['preuves'].append(proof)
    result['liens'] = list(edges.values())
    return result
