"""Test réseau du socle commun sur deux articles, tables et dossiers isolés.

Usage : /usr/bin/python3 -B tests/smoke_enrichissement.py
Ne lance aucun modèle et ne modifie pas les CSV ni le site de production.
"""
import contextlib
import copy
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import enrichir_publications as enrichment
import bibliometrie
import pico_textes
from lib_notes import read_table
from lib_pubmed import PubMedClient


def main():
    publications=[p for p in read_table('publications')[1] if p['pub_id'] in ('ARMA-2000','PROSEVA-2013')]
    assert len(publications)==2
    fields=read_table('bibliometrie')[0]
    tables={'publications':publications,'bibliometrie':[], 'questions':[], 'question_sources':[],
            'bibliographie_question':[], 'liens_candidats':[], 'publication_question':[]}
    def read(name):return (fields if name=='bibliometrie' else []),copy.deepcopy(tables[name])
    def write(name,headers,rows):tables[name]=copy.deepcopy(rows)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);pubmed=PubMedClient(root/'pubmed')
        with patch.object(enrichment,'read_table',side_effect=read),patch.object(enrichment,'write_table',side_effect=write), \
             patch.object(bibliometrie,'CACHE',root/'bibliometrie'),patch.object(pico_textes,'CACHE_DIR',root/'pubmed'),patch.object(pico_textes,'ROOT',root):
            summary=enrichment.enrich(root=root,pubmed=pubmed)
            sources={}
            for p in publications:
                dossier=enrichment.load_dossier(p['pub_id'],root)
                sources[p['pub_id']]={k:v['etat'] for k,v in dossier['sources'].items()}
                assert dossier['sources']['pubmed']['etat']=='disponible', sources
                assert dossier['sources']['openalex']['etat']=='disponible', sources
                assert dossier['references'], sources
            first=copy.deepcopy(tables)
            replay=enrichment.enrich(root=root,pubmed=pubmed)
            assert replay['traitees']==0 and tables==first
            print(json.dumps({'bilan':summary,'sources':sources,'rejeu_sans_modification':True},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
