"""Exploration sortante bornée : profondeur, cycles, typage prudent et provenance."""
import contextlib
import copy
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import collecter_references as refs
import schema_base as schema


def work(i, type_='review'):
    return {'id':'https://openalex.org/W'+str(i),'doi':'https://doi.org/10.1000/'+str(i),
            'title':'Publication '+str(i),'publication_year':2020,'type':type_}


def publication(i, type_='reco', status='retenu'):
    return {'pub_id':'P'+str(i),'doi':'10.1000/'+str(i),'pmid':'','type':type_,'statut_tri':status}


class Provider:
    def __init__(self, edges, works=None):
        self.edges=edges
        self.data=works or {str(i):work(i) for i in range(1,10)}
        self.expanded=[]
    def seed(self,p):
        return self.data[p['pub_id'][1:]]
    def works(self,ids):
        return {wid:self.data[wid[1:]] for wid in ids if wid[1:] in self.data}
    def references(self,w, full=True):
        key=refs.work_id(w['id'])[1:]
        self.expanded.append(key)
        return [{'work_id':'https://openalex.org/W'+x} for x in self.edges.get(key,[])], 'test'


class References(unittest.TestCase):
    def test_trois_niveaux_pas_quatre(self):
        provider=Provider({'1':['2'],'2':['3'],'3':['4'],'4':['5']})
        result=refs.explore([publication(1)],[publication(1)],provider,MagicMock())
        self.assertEqual(set(result['noeuds']),{'W1','W2','W3','W4'})
        self.assertEqual(provider.expanded,['1','2','3'])
        self.assertEqual(len(result['ajouts']),3)
        self.assertEqual(result['noeuds']['W4']['niveau'],3)
        self.assertTrue(all(x['statut_tri']=='a_trier' and x['source_entree']=='citations' for x in result['ajouts']))

    def test_physio_connue_arrete_branche_mais_etude_conservee(self):
        pubs=[publication(1),publication(2,'physio')]
        provider=Provider({'1':['2','3'],'2':['4'],'3':['5']})
        result=refs.explore(pubs,[pubs[0]],provider,MagicMock())
        self.assertNotIn('2',provider.expanded)
        self.assertNotIn('W4',result['noeuds'])
        self.assertEqual(result['noeuds']['W2']['pub_id'],'P2')
        self.assertEqual(len([r for r in result['ajouts'] if r['doi']=='10.1000/2']),0)

    def test_etudes_primaires_budget_un(self):
        p=publication(1,'essai')
        provider=Provider({'1':['2'],'2':['3']})
        result=refs.explore([p],[p],provider,MagicMock())
        self.assertEqual(set(result['noeuds']),{'W1','W2'})

    def test_cycles_et_chemins_multiples(self):
        provider=Provider({'1':['2','3'],'2':['1','4'],'3':['4'],'4':['1']})
        result=refs.explore([publication(1)],[publication(1)],provider,MagicMock())
        self.assertEqual(len(result['ajouts']),3)
        self.assertEqual(len(provider.expanded),len(set(provider.expanded)))
        self.assertEqual(len([x for x in result['liens'] if x['cite']=='W4']),2)

    def test_limite_explicite_et_references_non_resolues(self):
        provider=Provider({'1':['2','3','4']})
        result=refs.explore([publication(1)],[publication(1)],provider,MagicMock(),max_nodes=2)
        self.assertTrue(result['limite_atteinte'])
        self.assertEqual(len(result['noeuds']),2)
        self.assertEqual(sum(x['raison']=='limite_noeuds' for x in result['arrets']),2)

    def test_type_inconnu_pas_invente(self):
        p=Provider({'1':['2']},{'1':work(1),'2':work(2,'article')})
        result=refs.explore([publication(1)],[publication(1)],p,MagicMock())
        self.assertEqual(result['ajouts'][0]['type'],'non_classe')
        self.assertEqual(result['ajouts'][0]['verifie'],'non')

    def test_contradiction_doi_isolee_sans_import_errone(self):
        bad=work(2); bad['ids']={'pmid':'123'}
        provider=Provider({'1':['2','3']},{'1':work(1),'2':bad,'3':work(3)})
        api=MagicMock(); api.records.return_value={'123':{'articleids':[{'idtype':'doi','value':'10.9999/autre'}]}}
        result=refs.explore([publication(1)],[publication(1)],provider,api)
        self.assertNotIn('W2',result['noeuds'])
        self.assertIn('W3',result['noeuds'])
        self.assertEqual(len(result['ajouts']),1)
        self.assertEqual(result['non_resolues'][0]['raison'],'conflit_identifiants')

    def test_notice_pubmed_incomplete_isolee_sans_bloquer_les_autres(self):
        bad=work(2); bad['ids']={'pmid':'123'}
        provider=Provider({'1':['2','3']},{'1':work(1),'2':bad,'3':work(3)})
        api=MagicMock(); api.records.side_effect=refs.IncompletePubMedRecords('notice sans titre')
        result=refs.explore([publication(1)],[publication(1)],provider,api)
        self.assertNotIn('W2',result['noeuds'])
        self.assertIn('W3',result['noeuds'])
        self.assertEqual(result['non_resolues'][0]['raison'],'notice_pubmed_incomplete')

    def test_sans_identifiant_reste_dans_rapport(self):
        w=work(2); w['doi']=None
        p=Provider({'1':['2']},{'1':work(1),'2':w})
        result=refs.explore([publication(1)],[publication(1)],p,MagicMock())
        self.assertEqual(result['ajouts'],[])
        self.assertEqual(len(result['non_resolues']),1)

    def test_non_classe_ne_peut_pas_etre_retenu(self):
        tables={t:schema.lire(t) for t in schema.SCHEMA}
        cols=tables['publications'][0]
        tables['publications'][1][cols.index('type')]='non_classe'
        tables['publications'][1][cols.index('statut_tri')]='retenu'
        with patch.object(schema,'lire',side_effect=lambda t:tables[t]), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(schema.check(),1)

    def test_erreur_reseau_aucune_ecriture_csv(self):
        with patch.object(refs,'read_table',return_value=([],[publication(1)])), patch.object(refs.OpenAlex,'seed',side_effect=RuntimeError('réseau')), patch.object(refs,'write_table') as write:
            with self.assertRaises(RuntimeError):
                refs.main(['--appliquer'])
            write.assert_not_called()

    def test_etude_reutilise_references_sans_appel_supplementaire(self):
        source=work(1,'article'); source['referenced_works']=['https://openalex.org/W2']
        with patch.object(refs,'_get_json') as download:
            references, mode=refs.OpenAlex().references(source,full=False)
            self.assertEqual(references[0]['work_id'],'https://openalex.org/W2')
            self.assertEqual(mode,'referenced_works_reutilises')
            download.assert_not_called()

    def test_doi_brut_complexe_utilise_chemin_exact(self):
        doi='10.1000/ABC<test>;2'
        responses=[{'references':[{'raw_doi':doi,'work_id':None}]},None]
        with patch.object(refs,'_get_json',side_effect=responses) as fetch:
            references,_=refs.OpenAlex().references(work(1))
            self.assertIsNone(references[0]['work_id'])
            self.assertIn('/doi:',fetch.call_args.args[0])
            self.assertNotIn('?filter',fetch.call_args.args[0])

    def test_reference_brute_doi_resolue(self):
        responses=[{'references':[{'raw_doi':'10.1000/2','work_id':None,'raw_reference_string':'Ref'}]}, {'results':[work(2)]}]
        with patch.object(refs,'_get_json',side_effect=responses):
            references,source=refs.OpenAlex().references(work(1))
            self.assertEqual(references[0]['work_id'],'https://openalex.org/W2')


if __name__=='__main__':
    unittest.main()
