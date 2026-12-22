#!/usr/bin/env python3
"""Actualise le cache des notices retenues, y compris les corrections d'articles anciens."""
import argparse
from lib_notes import read_table
from lib_pubmed import client


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all', action='store_true', help='Inclure aussi les publications à trier.')
    parser.add_argument('--force', action='store_true')
    parser.add_argument('--max-age', type=int, default=30)
    args = parser.parse_args(argv)
    if args.max_age < 0:
        parser.error('--max-age doit être positif ou nul')
    rows = read_table('publications')[1]
    ids = sorted({p['pmid'] for p in rows if p.get('pmid') and p['statut_tri']!='exclu' and (args.all or p['statut_tri']=='retenu')})
    result = client().records(ids, max_age=args.max_age, force=args.force)
    print('%d notices disponibles ; %s' % (len(result), client().stats))
    return 0


if __name__ == '__main__':
    from lib_execution import database_lock
    with database_lock():
        main()
