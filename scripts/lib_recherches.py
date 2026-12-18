"""Stratégies composables : thématiques de découverte et questions ciblées."""
import os
import re
import yaml
from lib_notes import CONFIG_DIR


def canonical(term):
    return re.sub(r'\s+', ' ', term.strip())


def load_config():
    with open(os.path.join(CONFIG_DIR, 'recherches.yaml'), encoding='utf-8') as f:
        config = yaml.safe_load(f)
    blocks = config['blocs']
    for group in ('thematiques', 'questions'):
        for key, spec in config[group].items():
            if not spec.get('blocs') or any(b not in blocks for b in spec['blocs']):
                raise ValueError('Blocs de recherche inconnus ou absents : ' + key)
            if not isinstance(spec.get('validee'), bool):
                raise ValueError('Validation de stratégie non précisée : ' + key)
    return config


def compile_spec(config, spec):
    return ' AND '.join('(%s)' % config['blocs'][key] for key in spec['blocs'])


def strategies(questions, config=None, strict=False):
    config = config or load_config()
    known = {q['question_id']: q for q in questions}
    unknown = set(config['questions']) - set(known)
    if unknown and strict:
        raise ValueError('Stratégies pour questions inconnues : ' + ', '.join(sorted(unknown)))
    out = {}
    def resolve(q, seen=None):
        seen = set() if seen is None else seen
        if q['question_id'] in seen:
            raise ValueError('Cycle dans les questions parent.')
        seen.add(q['question_id'])
        explicit = q.get('pubmed_requete', '').strip()
        if explicit:
            return {'requete': explicit, 'origine': 'csv', 'validee': False}
        spec = config['questions'].get(q['question_id'])
        if spec:
            return {'requete': compile_spec(config, spec), 'origine': 'config', 'validee': spec['validee']}
        parent = q.get('question_parent')
        if parent and parent in known:
            inherited = resolve(known[parent], seen)
            if inherited:
                return dict(inherited, origine='parent:' + parent)
        return None
    for q in questions:
        spec = resolve(q)
        if spec:
            out[q['question_id']] = spec
    return out


def discovery(config=None):
    config = config or load_config()
    return {key: compile_spec(config, spec) for key, spec in config['thematiques'].items()}


def groups(specs):
    out = {}
    for qid, spec in specs.items():
        out.setdefault(canonical(spec['requete']), []).append(qid)
    return out
