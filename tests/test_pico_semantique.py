import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import pico_semantique as pico


def result():
    return {'pico_publication':{a:'valeur' for a in pico.AXES},
            'axes':{a:{'etat':'equivalent' if i<3 else 'non_applicable','raison':'documenté' if i<3 else 'pas demandé',
                        'citations':[{'partie':0,'extrait':'Patients received A or B.'}] if i<3 else []} for i,a in enumerate(pico.AXES)},
            'restrictions':[],'motifs_ambiguite':[],'decision':'directe'}


class Semantique(unittest.TestCase):
    def test_citation_inventee_refusee(self):
        data=result(); data['axes']['comparateur']['citations'][0]['extrait']='Invented control'
        with self.assertRaises(ValueError):
            pico.validate(data,[{'texte':'Patients received A or B.'}])

    def test_json_malforme_refuse(self):
        for data in ([],dict(result(),axes=[]),dict(result(),pico_publication={})):
            with self.assertRaises(ValueError):
                pico.validate(data,[{'texte':'Patients received A or B.'}])

    def test_dose_ou_moment_different_bloquent_meme_avec_decision_directe(self):
        for axis in ['comparateur','dose','moment','critere_principal']:
            data=result(); data['axes'][axis]['etat']='different'
            self.assertNotEqual(pico.disposition(data),'directe')

    def test_partiel_population_restriction_explicite(self):
        data=result(); data['axes']['population']['etat']='couverture_partielle'; data['decision']='indirecte'
        self.assertEqual(pico.disposition(data),'ambigu')
        data['restrictions']=['Seulement les adultes intubés.']
        self.assertEqual(pico.disposition(data),'indirecte')
        data['axes']['comparateur']['etat']='couverture_partielle'
        self.assertEqual(pico.disposition(data),'ambigu')

    def test_critere_demande_ne_peut_pas_etre_ignore(self):
        with self.assertRaises(ValueError):
            pico.validate(result(),[{'texte':'Patients received A or B.'}],{'critere_principal':'Mortality'})

    def test_double_lecture_desaccord_pas_acceptation(self):
        q={'question_id':'Q','question':'A ou B ?'}
        doc={'pub_id':'P','parts':[{'source':'example','champ':'abstract','texte':'Patients received A or B.'}]}
        second=result(); second['decision']='ambigu'; second['motifs_ambiguite']=['Dose manquante']
        calls=[]
        def reader(data,instruction):
            calls.append(data)
            return {'modele':'test','resultat':result() if len(calls)==1 else second}
        with tempfile.TemporaryDirectory() as tmp, patch.object(pico,'CACHE',Path(tmp)), patch.object(pico,'DATA_DIR',tmp):
            output=pico.analyse(q,doc,reader)
            self.assertEqual(output['decision'],'ambigu')
            self.assertEqual(len(calls),2)
            self.assertNotIn('premiere_lecture',calls[1])
            again=pico.analyse(q,doc,lambda *a: (_ for _ in ()).throw(AssertionError('cache ignoré')))
            self.assertEqual(again['decision'],'ambigu')

    def test_vrai_pico_et_deux_lectures_concordantes(self):
        q={'question_id':'Q','question':'A ou B ?'}
        doc={'pub_id':'P','parts':[{'source':'example','champ':'abstract','texte':'Patients received A or B.'}]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(pico,'CACHE',Path(tmp)), patch.object(pico,'DATA_DIR',tmp):
            out=pico.analyse(q,doc,lambda *a:{'modele':'test','resultat':result()})
            self.assertEqual(out['decision'],'directe')
            self.assertEqual(out['premiere_lecture']['pico_publication']['intervention'],'valeur')

class Textes(unittest.TestCase):
    def test_pmc_wrapper_et_methods_seulement(self):
        import pico_textes
        from unittest.mock import MagicMock
        xml=b'<pmc-articleset><article><front><article-meta><article-id pub-id-type="pmc">123</article-id></article-meta></front><body><sec sec-type="methods"><title>Methods</title><p>A compared to B.</p></sec><sec><title>Results</title><p>Not protocol.</p></sec><sec><title>Supplementary Material</title><p>References to other papers.</p></sec></body></article></pmc-articleset>'
        response=MagicMock(); response.__enter__.return_value.read.return_value=xml
        with tempfile.TemporaryDirectory() as tmp:
            record=Path(tmp)/'pubmed/records/1.json'; record.parent.mkdir(parents=True)
            record.write_text(json.dumps({'record':{'articleids':[{'idtype':'pmc','value':'PMC123'}]}}))
            with patch.object(pico_textes,'ROOT',tmp),patch.object(pico_textes,'CACHE_DIR',Path(tmp)/'pubmed'),patch.object(pico_textes.urllib.request,'urlopen',return_value=response) as download:
                parts,status=pico_textes.methods({'pmid':'1'})
                self.assertEqual(len(parts),1)
                self.assertIn('A compared to B.',parts[0]['texte'])
                self.assertNotIn('Not protocol',parts[0]['texte'])
                sections,_=pico_textes.full_sections({'pmid':'1'})
                self.assertTrue(any('Not protocol' in p['texte'] for p in sections))
                self.assertEqual(download.call_count,1)

    def test_echec_reseau_ne_devient_pas_absence_de_texte(self):
        import pico_textes
        with tempfile.TemporaryDirectory() as tmp:
            record=Path(tmp)/'pubmed/records/1.json'; record.parent.mkdir(parents=True)
            record.write_text(json.dumps({'record':{'articleids':[{'idtype':'pmc','value':'PMC123'}]}}))
            with patch.object(pico_textes,'ROOT',tmp),patch.object(pico_textes,'CACHE_DIR',Path(tmp)/'pubmed'),patch.object(pico_textes.urllib.request,'urlopen',side_effect=OSError('offline')):
                with self.assertRaises(RuntimeError): pico_textes.methods({'pmid':'1'})
                self.assertFalse((Path(tmp)/'.cache/pico_textes/PMC123.json').exists())

if __name__=='__main__': unittest.main()
