"""Test réseau optionnel, sans modification des tables ; cache temporaire uniquement.

Usage : python3 tests/smoke_sources.py [--bibliometrie]
"""
import argparse
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from lib_pubmed import PubMedClient
from lib_recherches import discovery, groups, strategies
from lib_notes import read_table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bibliometrie', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        api = PubMedClient(Path(tmp)/'pubmed')
        terms = list(discovery().values())+list(groups(strategies(read_table('questions')[1])))
        for i, term in enumerate(terms, 1):
            assert api.count(term) > 0, 'Requête sans résultat : %d' % i
        assert api.search('10793162[uid]')['ids'] == ['10793162']
        record = api.records(['10793162'])['10793162']
        assert record['abstract'] and record['articleids']
        api.records(['10793162'])
        assert api.stats['notice_hits'] == 1
        print('PubMed : %d stratégies, recherche, EFetch et cache OK.' % len(terms))
        if args.bibliometrie:
            import bibliometrie as bib
            bib.CACHE = Path(tmp)/'biblio'
            pubs = [p for p in read_table('publications')[1] if p['pub_id'] in ('ARMA-2000','PROSEVA-2013')]
            assert len(pubs) == 2
            bib.prefetch(pubs)
            for source, results in bib._BATCH.items():
                assert sum(isinstance(v,dict) for v in results.values()) == 2, 'Source incomplète : '+source
            print('OpenAlex et iCite : deux notices par source, lots OK.')


if __name__ == '__main__':
    main()
