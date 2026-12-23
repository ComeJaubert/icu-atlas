"""Sections méthodologiques Europe PMC : uniquement textes ouverts avec PMCID connu."""
import json
from pathlib import Path
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from lib_notes import ROOT,write_json
from lib_pubmed import CACHE_DIR

PARSER_VERSION=4
_FORCE=False


def _open_xml(pub):
    from lib_pubmed import fresh, stamp
    cached=Path(CACHE_DIR)/'records'/(pub.get('pmid','')+'.json')
    if not cached.exists():return None,'','Notice PubMed absente'
    record=json.loads(cached.read_text())['record']
    pmc=next((x['value'] for x in record.get('articleids',[]) if x['idtype']=='pmc'),'')
    if not re.fullmatch(r'PMC\d+',pmc):return None,'','PMCID inconnu'
    path=Path(ROOT)/'.cache/pico_textes'/(pmc+'_raw.json')
    saved=None if _FORCE else fresh(path,30)
    if saved and not saved.get('xml') and not fresh(path,1):saved=None
    if saved:
        if saved.get('xml'):return ET.fromstring(saved['xml']),saved['source'],'Texte ouvert acquis'
        return None,'',saved['statut']
    errors=[]
    endpoints=['https://www.ebi.ac.uk/europepmc/webservices/rest/'+pmc+'/fullTextXML',
               'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id='+pmc[3:]+'&retmode=xml']
    for url in endpoints:
        try:
            with urllib.request.urlopen(url,timeout=30) as response:xml=response.read().decode('utf-8')
            article=ET.fromstring(xml)
            if article.tag!='article':article=article.find('.//article')
            if article is None:raise ValueError('Article XML absent')
            ids={x.text for x in article.findall('./front/article-meta/article-id') if x.get('pub-id-type') in ('pmc','pmcid')}
            if not ids or not (pmc in ids or pmc[3:] in ids):raise ValueError('Identité PMCID différente')
            write_json(str(path),{'fetched_at':stamp(),'xml':ET.tostring(article,encoding='unicode'),'source':url})
            return article,url,'Texte ouvert acquis'
        except urllib.error.HTTPError as error:
            if error.code not in (403,404):errors.append('HTTP '+str(error.code))
        except (OSError,ValueError,ET.ParseError) as error:errors.append(type(error).__name__)
    if errors:raise RuntimeError('Texte ouvert temporairement inaccessible : '+', '.join(errors))
    status='Texte ouvert indisponible'
    write_json(str(path),{'fetched_at':stamp(),'xml':None,'statut':status})
    return None,'',status


def full_sections(pub):
    article,url,status=_open_xml(pub)
    if article is None:return [],status
    parts=[]
    for i,sec in enumerate(article.findall('.//body//sec')):
        title=' '.join(sec.find('title').itertext()) if sec.find('title') is not None else ''
        if sec.findall('sec') or re.search(r'references|bibliograph|supplement',title,re.I):continue
        text=' '.join(sec.itertext()).strip()
        if text:parts.append({'source':url,'champ':'texte_ouvert_'+str(i),'titre_section':title,'texte':text})
    return parts,'Sections du texte ouvert' if parts else 'Aucune section exploitable'


def methods(pub):
    article,url,status=_open_xml(pub)
    if article is None:return [],status
    parts=[]
    for i,sec in enumerate(article.findall('./body/sec')):
        title=' '.join(sec.find('title').itertext()) if sec.find('title') is not None else ''
        if sec.get('sec-type')=='methods' or re.match(r'^\s*(methods?\b|materials?\s+and\s+methods?\b|patients?\s+and\s+methods?\b|eligibility\b|inclusion\b)',title,re.I):
            text=' '.join(sec.itertext()).strip()
            if text:parts.append({'source':url,'champ':'methodes_section_'+str(i),'texte':text})
    return parts,'Méthodes du texte ouvert' if parts else 'Section méthodes non identifiée'
