"""Régressions cliniques de structure, sans attribution automatisée de résultat."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import lib_questions as lib
import gerer_questions as flow
import lib_notes
import schema_base as schema
import build


def question(qid='Q', **changes):
    row={k:'' for k in schema.entetes('questions')}
    row.update(question_id=qid,etat_question='active',question='Vasopressine ou noradrénaline ?',
               population='Adultes avec choc septique',intervention='Vasopressine',comparateur='Noradrénaline',
               source_question='source explicite',ajoutee_le='2026-12-18',ajoutee_par='utilisateur')
    row.update(changes)
    return row


def publication(pid='P',**changes):
    row={k:'' for k in schema.entetes('publications')}
    row.update(pub_id=pid,titre='Vasopressin versus norepinephrine in septic shock',type='essai',statut_tri='retenu',annee='2024')
    row.update(changes)
    return row


def document(pub=None, pico=None, text=None):
    pub=pub or publication()
    parts=[{'source':'data/publications.csv','champ':'titre','texte':pub['titre']}]
    for key,value in (pico or {}).items():
        parts.append({'source':'data/essais.csv','champ':key,'texte':value})
    if text:
        parts.append({'source':'.cache/pubmed/records/123.json','champ':'abstract','texte':text})
    return {'pub_id':pub['pub_id'],'pico':pico or {a:'' for a in lib.AXES},'parts':parts,
            'texte':'\n'.join(p['texte'] for p in parts),'empreinte':lib.digest(parts)}


class Questions(unittest.TestCase):
    def setUp(self):
        self.config=lib.load_config()

    def assessment(self,q,doc):
        return lib.assess(lib.prepare_question(q,self.config),lib.prepare_document(doc,self.config),self.config)

    def test_keywords_ne_confirment_pas_le_pico(self):
        result=self.assessment(question(),document())
        self.assertGreater(result['score'],40)
        self.assertFalse(result['direct_structurel'])
        self.assertNotIn('confirme',result['evaluation_pico'].values())

    def test_passage_est_exact_et_localise(self):
        doc=document(text='Background. Adults with septic shock were randomized to vasopressin or norepinephrine. Results follow.')
        result=self.assessment(question(),doc)
        for evidence in result['preuves'].values():
            part=next(x for x in doc['parts'] if x['source']==evidence['source'] and x['champ']==evidence['champ'])
            self.assertEqual(part['texte'][evidence['debut']:evidence['fin']],evidence['passage'])

    def test_rattachement_exact_sans_sens_de_resultat(self):
        q=question(); pico={a:q[a] for a in lib.AXES}
        result=self.assessment(q,document(pico=pico))
        self.assertTrue(result['direct_structurel'])
        candidate={'pub_id':'P','question_id':'Q'}; links=[]
        flow.accept_link(candidate,links,'directe','PICO structuré identique')
        self.assertEqual(links[0]['etat_lien'],'a_evaluer')
        self.assertEqual(links[0]['sens'],'indetermine')
        self.assertEqual(links[0]['role'],'a_evaluer')
        self.assertNotIn('poids',links[0])

    def test_critere_principal_different_empeche_rattachement_automatique(self):
        q=question(critere_principal='Mortalité')
        pico={a:q[a] for a in lib.AXES}; pico['critere_principal']='Durée de ventilation'
        self.assertFalse(self.assessment(q,document(pico=pico))['direct_structurel'])
        pico['critere_principal']='Mortalité'
        self.assertTrue(self.assessment(q,document(pico=pico))['direct_structurel'])

    def test_autre_population_et_modele_animal(self):
        wrong=document(pico={'population':'Adultes avec SDRA','intervention':'Vasopressine','comparateur':'Noradrénaline'})
        self.assertEqual(self.assessment(question(),wrong)['score'],0)
        animal=document(); animal['non_humain']=True
        result=self.assessment(question(),animal)
        self.assertEqual(result['evaluation_pico']['population'],'indirecte_non_humaine')
        self.assertFalse(result['direct_structurel'])

    def test_meme_pico_debuter_et_arreter_ne_fusionnent_pas(self):
        one=question('A',question='Débuter un traitement ?')
        two=question('B',question='Arrêter un traitement ?')
        report=lib.consolidation([one,two])
        self.assertEqual(report[0]['nature'],'decisions_distinctes')
        self.assertNotEqual(lib.novelty(one,[two],self.config)[0],'doublon')
        result=self.assessment(two,document(pico={a:two[a] for a in lib.AXES}))
        self.assertFalse(result['direct_structurel'])
        self.assertEqual(result['evaluation_pico']['phase_decision'],'non_documente')

    def test_provenance_observationnelle_garde_colonne_exposition(self):
        doc=lib.publication_document(publication(),{'P':('observationnel',{'population':'Adultes avec choc septique','exposition':'Vasopressine','comparateur':'Noradrénaline'})})
        result=self.assessment(question(),doc)
        self.assertEqual(result['preuves']['intervention']['colonne'],'exposition')
        self.assertEqual(result['preuves']['intervention']['source'],'data/observationnel.csv')

    def test_refus_memorise_et_source_modifiee_reexaminee(self):
        q=question(); p=publication()
        docs={'P':lib.prepare_document(document(),self.config)}
        rows,_=flow.candidates([q],[p],docs,[],[],self.config)
        rows[0].update(etat='rejete',decision_motif='Comparateur non pertinent',date_decision='2026-12-18')
        unchanged,_=flow.candidates([q],[p],docs,[],rows,self.config)
        self.assertEqual(unchanged[0]['etat'],'rejete')
        changed={'P':lib.prepare_document(document(text='New source text.'),self.config)}
        updated,_=flow.candidates([q],[p],changed,[],unchanged,self.config)
        self.assertEqual(updated[0]['etat'],'a_reexaminer')
        self.assertEqual(updated[0]['decision_motif'],'Comparateur non pertinent')

    def test_decision_rejet_ne_retire_pas_un_lien_accepte(self):
        link={'pub_id':'P','question_id':'Q'}; candidate=dict(link)
        with self.assertRaises(ValueError):
            flow.decisions([{'action':'rejeter',**link,'justification':'motif'}],[question()],[link],[candidate],[],[])
        links=[link]
        flow.decisions([{'action':'retirer',**link,'justification':'Retrait explicite'}],[question()],links,[candidate],[],[])
        self.assertEqual(links,[])
        self.assertEqual(candidate['etat'],'rejete')

    def test_question_source_plusieurs_enonces_meme_document(self):
        questions=[question()]; links=[]; sources=[]; enonces=[]
        actions=[{'action':'rattacher_enonce','pub_id':'P','question_id':'Q','texte':'Énoncé '+str(i),'localisation':'§ '+str(i),
                  'provenance':'Document fourni, page '+str(i),'pertinence':'directe','justification':'Traite cette décision'} for i in [1,2]]
        flow.decisions(actions,questions,links,[],[],sources,enonces)
        self.assertEqual(len(enonces),2)
        self.assertEqual(len(sources),2)
        self.assertEqual(len(links),1)
        flow.decisions(actions,questions,links,[],[],sources,enonces)
        self.assertEqual(len(enonces),2)
        self.assertEqual(len(sources),2)

    def test_nouvelle_question_verifie_doublon_et_variante(self):
        q=question()
        self.assertEqual(lib.novelty(q,[q],self.config)[0],'doublon')
        variant=dict(q,population='Enfants avec choc septique')
        self.assertEqual(lib.novelty(variant,[q],self.config)[0],'variante')
        unrelated=dict(q,population='Adultes cérébrolésés',intervention='Monitorage X',comparateur='Monitorage Y')
        self.assertEqual(lib.novelty(unrelated,[q],self.config)[0],'nouvelle')
        proposal={'candidat_id':'QC-X','pub_id':'P','question':'Nouvelle décision ?',**{a:unrelated[a] for a in lib.AXES},
                  'decision':'nouvelle','etat':'proposee','preuves':[]}
        questions=[q]; sources=[]
        action={'action':'integrer_question','candidat_id':'QC-X','justification':'Décision nouvelle, source structurée'}
        flow.decisions([action],questions,[],[],[proposal],sources)
        self.assertEqual(questions[-1]['etat_question'],'proposee')
        self.assertEqual(len(sources),1)
        with self.assertRaises(ValueError):
            flow.decisions([action],questions,[],[],[proposal],sources)

    def test_pas_de_question_inventee_depuis_un_titre(self):
        p=publication()
        candidates,incomplete=lib.propose_questions([p],{'P':document()},[question()],[],self.config)
        self.assertEqual(candidates,[])
        self.assertEqual(incomplete,['P'])

    def test_alias_et_etat_independant_des_publications(self):
        q=question('A'); alias=question('B',etat_question='fusionnee',question_canonique='A')
        self.assertEqual(lib.canonical_id('B',{'A':q,'B':alias}),'A')
        q['etat_question']='proposee'
        self.assertEqual(q['etat_question'],'proposee')

    def test_annulation_des_ecritures_si_schema_echoue(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(flow,'DATA_DIR',tmp), patch.object(lib_notes,'DATA_DIR',tmp), patch.object(flow,'check',return_value=1):
            path=Path(tmp)/'liens_candidats.csv'; path.write_text('original\n')
            with self.assertRaises(ValueError):
                flow.persist({'liens_candidats':[]})
            self.assertEqual(path.read_text(),'original\n')

    def test_rattachement_non_interprete_pas_dans_histoire_des_preuves(self):
        q=question(); p=publication(); p['pmid']='123'; p['acronyme']='EXAMPLE'
        link={'pub_id':'P','question_id':'Q','etat_lien':'a_evaluer','pertinence':'directe','justification':'PICO'}
        tables={'questions':[q],'publications':[p],'publication_question':[link]}
        with patch.object(build,'lire',side_effect=lambda t:tables.get(t,[])):
            row=build.questions_depuis_csv({},[q])[0]
        self.assertEqual(row['essais_cles'],[])
        self.assertEqual(row['recommandations'],[])
        self.assertEqual(row['publications_a_evaluer'][0]['pub_id'],'P')

    def test_regression_questions_presentes(self):
        config=self.config
        qs={q['question_id']:q for q in lib_notes.read_table('questions')[1]}
        pubs={p['pub_id']:p for p in lib_notes.read_table('publications')[1]}
        details={}
        for table in ('essais','observationnel','revues','recos','physio'):
            details.update({r['pub_id']:(table,r) for r in lib_notes.read_table(table)[1]})
        for qid,pid in [('SSC26-56','VASST-2008'),('ESICM23-8.1','ROSE-2019'),('ESICM23-8.1','ACURASYS-2010'),('ATS24-01','DEXA-ARDS-2020')]:
            with self.subTest(question=qid,pub=pid):
                result=self.assessment(qs[qid],lib.publication_document(pubs[pid],details))
                self.assertGreater(result['score'],40)
                self.assertTrue(result['preuves'])
        consolidation=lib.consolidation(list(qs.values()))
        self.assertTrue(any(x['nature']=='decisions_distinctes' and 'SSC26-32' in x['questions'] for x in consolidation))


if __name__=='__main__':
    unittest.main()
