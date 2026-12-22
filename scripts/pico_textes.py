"""Sections méthodologiques Europe PMC : uniquement textes ouverts avec PMCID connu."""
import json
from pathlib import Path
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from lib_notes import ROOT,write_json
from lib_pubmed import CACHE_DIR

PARSER_VERSION=3

def methods(pub):
    cached=Path(CACHE_DIR)/'records'/(pub.get('pmid','')+'.json')
    if not cached.exists(): return [],'PMCID inconnu'
    record=json.loads(cached.read_text())['record']
    pmc=next((x['value'] for x in record.get('articleids',[]) if x['idtype']=='pmc'),'')
    if not re.fullmatch(r'PMC\d+',pmc): return [],'PMCID inconnu'
    url='https://www.ebi.ac.uk/europepmc/webservices/rest/'+pmc+'/fullTextXML'
    path=Path(ROOT)/'.cache/pico_textes'/(pmc+'.json')
    if path.exists():
        data=json.loads(path.read_text())
        if data.get('version')==PARSER_VERSION:
            return data['parties'],data['statut']
    endpoints=[url,'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id='+pmc[3:]+'&retmode=xml']
    xml=None; errors=[]
    for endpoint in endpoints:
        try:
            with urllib.request.urlopen(endpoint,timeout=45) as response:
                xml=response.read().decode('utf-8')
            url=endpoint
            break
        except urllib.error.HTTPError as error:
            if error.code not in (403,404): errors.append('HTTP '+str(error.code))
        except OSError:
            errors.append('réseau indisponible')
    if xml is None:
        if errors: raise RuntimeError('Texte ouvert temporairement inaccessible : '+', '.join(errors))
        return [],'Texte ouvert indisponible'
    root=ET.fromstring(xml)
    if root.tag!='article':
        root=root.find('.//article')
    if root is None:
        raise RuntimeError('Réponse de texte intégral sans article exploitable.')
    observed={x.text for x in root.findall('.//front/article-meta/article-id') if x.get('pub-id-type') in ('pmc','pmcid')}
    if observed and pmc not in observed and pmc[3:] not in observed:
        raise ValueError('PMCID du texte différent de la source.')
    parts=[]
    # Top-level sections only: no duplication of nested subsections, no references.
    for i,sec in enumerate(root.findall('./body/sec')):
        title=''.join(sec.find('title').itertext()) if sec.find('title') is not None else ''
        if re.search(r'supplement|references|bibliograph',title,re.I): continue
        if sec.get('sec-type')=='methods' or re.match(r'^\s*(methods?\b|materials?\s+and\s+methods?\b|patients?\s+and\s+methods?\b|eligibility\b|inclusion\b)',title,re.I):
            text=' '.join(sec.itertext())
            if text.strip(): parts.append({'source':url,'champ':'methodes_section_'+str(i),'texte':text})
    status='Méthodes du texte ouvert' if parts else 'Section méthodes non identifiée'
    write_json(str(path),{'version':PARSER_VERSION,'parties':parts,'statut':status,'source':url})
    return parts,status
