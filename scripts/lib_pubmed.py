"""Client PubMed commun : lots, quotas, reprises HTTP et cache des notices brutes.

Cache technique local, sans changement des jugements de publications.csv.
"""
import datetime as dt
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

from lib_notes import ROOT, write_json

API = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
CACHE_DIR = Path(ROOT) / '.cache' / 'pubmed'


class IncompletePubMedRecords(RuntimeError):
    pass


def normalize_doi(value):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', (value or '').strip(), flags=re.I).lower()


def fresh(path, max_age):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        age = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(data['fetched_at'])).total_seconds()
        return data if 0 <= age < max_age * 86400 else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def parse_records(xml):
    def text(node):
        return ''.join(node.itertext()).strip() if node is not None else ''
    root = ET.fromstring(xml)
    records = {}
    for article in list(root):
        if article.tag not in ('PubmedArticle', 'PubmedBookArticle'):
            continue
        pid = text(article.find('.//MedlineCitation/PMID')) or text(article.find('.//BookDocument/PMID'))
        if not pid.isdigit():
            raise RuntimeError('Notice PubMed sans PMID valide.')
        title = text(article.find('.//ArticleTitle')) or text(article.find('.//BookDocument/Book/BookTitle'))
        if not title:
            raise IncompletePubMedRecords('Notice PubMed %s sans titre.' % pid)
        date_node = article.find('.//Journal/JournalIssue/PubDate')
        if date_node is None:
            date_node = article.find('.//ArticleDate')
        if date_node is None:
            date_node = article.find('.//BookDocument/Book/PubDate')
        date_text = ' '.join(text(x) for x in date_node) if date_node is not None else ''
        year = re.search(r'\b(?:19|20)\d{2}\b', date_text)
        author = article.find('.//AuthorList/Author')
        name = ''
        if author is not None:
            name = text(author.find('CollectiveName')) or ' '.join(filter(None, (text(author.find('LastName')), text(author.find('Initials')))))
        abstract = []
        for part in article.findall('.//Abstract/AbstractText'):
            abstract.append((part.get('Label', '') + ': ' if part.get('Label') else '') + text(part))
        records[pid] = {
            'pmid': pid, 'title': title, 'source': text(article.find('.//MedlineJournalInfo/MedlineTA')) or text(article.find('.//Journal/Title')),
            'pubdate': year.group() if year else '', 'sortfirstauthor': name,
            'abstract': '\n'.join(abstract), 'mesh': [text(x) for x in article.findall('.//MeshHeading/DescriptorName')],
            'pubtype': [text(x) for x in article.findall('.//PublicationTypeList/PublicationType')],
            'articleids': [{'idtype': x.get('IdType'), 'value': normalize_doi(text(x)) if x.get('IdType') == 'doi' else text(x)} for x in (article.findall('./PubmedData/ArticleIdList/ArticleId') + article.findall('./PubmedBookData/ArticleIdList/ArticleId'))],
            'corrections': [{'type': x.get('RefType'), 'pmid': text(x.find('PMID'))} for x in article.findall('.//CommentsCorrectionsList/CommentsCorrections')],
            'references': [
                {'texte': text(ref.find('Citation')),
                 'identifiants': [{'type': x.get('IdType'),
                                  'valeur': normalize_doi(text(x)) if x.get('IdType') == 'doi' else text(x)}
                                 for x in ref.findall('./ArticleIdList/ArticleId')]}
                for ref in article.findall('./PubmedData/ReferenceList//Reference')],
            'xml': ET.tostring(article, encoding='unicode'),
        }
    return records


class PubMedClient:
    def __init__(self, cache_dir=None, batch_size=200):
        self.cache_dir = Path(cache_dir) if cache_dir is not None else CACHE_DIR
        self.batch_size = batch_size
        self.force = False
        self.last_request = 0
        self.stats = {'requests': 0, 'notice_hits': 0, 'query_hits': 0}

    def request(self, endpoint, params, xml=False):
        params = dict(params, db='pubmed', tool='icu_atlas', retmode='xml' if xml else 'json')
        key = os.environ.get('NCBI_API_KEY')
        if key:
            params['api_key'] = key
        if os.environ.get('NCBI_EMAIL'):
            params['email'] = os.environ['NCBI_EMAIL']
        interval = .11 if key else .35
        for attempt in range(4):
            time.sleep(max(0, interval - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            self.stats['requests'] += 1
            try:
                request = urllib.request.Request(API + endpoint, data=urllib.parse.urlencode(params).encode(), headers={'User-Agent': 'icu-atlas/2'})
                with urllib.request.urlopen(request, timeout=60) as response:
                    body = response.read().decode('utf-8')
                if xml:
                    return body
                data = json.loads(body)
                result = data.get('esearchresult', {})
                if data.get('error') or result.get('errorlist'):
                    raise RuntimeError('Requête PubMed rejetée ; vérifier les termes et champs.')
                return data
            except urllib.error.HTTPError as error:
                if error.code not in (429, 500, 502, 503, 504):
                    raise RuntimeError('PubMed HTTP %d (%s).' % (error.code, endpoint)) from None
                try:
                    retry = float(error.headers.get('Retry-After', '0'))
                except (ValueError, TypeError):
                    retry = 0
            except (OSError, ValueError):
                retry = 0
            if attempt < 3:
                time.sleep(max(retry, 2 ** attempt))
        raise RuntimeError('PubMed indisponible après quatre tentatives (%s).' % endpoint)

    def search(self, term, start=None, end=None, date_type='edat', max_age=1, force=False):
        params = {'term': term}
        if start is not None or end is not None:
            if start is None or end is None:
                raise ValueError('Les deux bornes de recherche sont obligatoires.')
            params.update(mindate=str(start), maxdate=str(end), datetype=date_type)
        fingerprint = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()
        path = self.cache_dir / 'queries' / (fingerprint + '.json')
        cached = None if force or self.force else fresh(path, max_age)
        if cached:
            self.stats['query_hits'] += 1
            return cached['result']
        result = self.request('esearch.fcgi', dict(params, retmax=2000, usehistory='y'))['esearchresult']
        count = int(result['count'])
        if count > 10000:
            if start is None or end is None or str(start) == str(end):
                raise RuntimeError('PubMed : plus de 10 000 résultats sur cette plage ; cibler davantage.')
            first_day, last_day = dt.date.fromisoformat(str(start)), dt.date.fromisoformat(str(end))
            middle = first_day + (last_day-first_day)//2
            left = self.search(term, first_day, middle, date_type, max_age, force)
            right = self.search(term, middle+dt.timedelta(days=1), last_day, date_type, max_age, force)
            ids = sorted(set(left['ids'])|set(right['ids']), key=int)
            out = {'ids':ids, 'count':len(ids), 'translation':result.get('querytranslation',term),
                   'warnings':result.get('warninglist',{}), 'partitioned':True}
            write_json(str(path), {'fetched_at':stamp(), 'params':params, 'result':out})
            return out
        ids = list(result['idlist'])
        while len(ids) < count:
            page_params = dict(params, retstart=len(ids), retmax=min(2000, 10000-len(ids)))
            if result.get('webenv') and result.get('querykey'):
                page_params.update(WebEnv=result['webenv'], query_key=result['querykey'])
                page_params.pop('term', None)
            page = self.request('esearch.fcgi', page_params)['esearchresult']['idlist']
            if not page or set(page) & set(ids):
                raise RuntimeError('Pagination PubMed incomplète ou instable.')
            ids.extend(page)
        if len(set(ids)) != count:
            raise RuntimeError('Nombre de PMID incohérent.')
        out = {'ids': ids, 'count': count, 'translation': result.get('querytranslation', term), 'warnings': result.get('warninglist', {})}
        write_json(str(path), {'fetched_at': stamp(), 'params': params, 'result': out})
        return out

    def count(self, term):
        # Count-only searches can legitimately exceed the ESearch retrieval limit.
        params = {'term': term, 'retmax': 0}
        path = self.cache_dir / 'counts' / (hashlib.sha256(term.encode()).hexdigest() + '.json')
        cached = None if self.force else fresh(path, 1)
        if cached:
            self.stats['query_hits'] += 1
            return cached['count']
        count = int(self.request('esearch.fcgi', params)['esearchresult']['count'])
        write_json(str(path), {'fetched_at': stamp(), 'count': count})
        return count

    def match(self, term, ids):
        ids = list(dict.fromkeys(str(x) for x in ids))
        found = set()
        for i in range(0, len(ids), self.batch_size):
            batch = ids[i:i+self.batch_size]
            req = '(%s) AND (%s)' % (term, ' OR '.join(x + '[uid]' for x in batch))
            found.update(self.search(req)['ids'])
        return found & set(ids)

    def records(self, ids, max_age=30, force=False):
        ids = list(dict.fromkeys(str(x) for x in ids))
        if any(not x.isdigit() for x in ids):
            raise ValueError('PMID invalide.')
        out, missing = {}, []
        for pid in ids:
            path = self.cache_dir / 'records' / (pid + '.json')
            cached = None if force or self.force else fresh(path, max_age)
            if cached and cached.get('version') == 1:
                out[pid] = cached['record']
                self.stats['notice_hits'] += 1
            else:
                missing.append(pid)
        for i in range(0, len(missing), self.batch_size):
            batch = missing[i:i+self.batch_size]
            try:
                records = parse_records(self.request('efetch.fcgi', {'id': ','.join(batch)}, xml=True))
                if set(records) != set(batch):
                    raise IncompletePubMedRecords('PubMed : notices manquantes ou inattendues.')
            except Exception:
                for pid in batch:
                    write_json(str(self.cache_dir / 'attempts' / (pid + '.json')), {'attempted_at': stamp(), 'status': 'error'})
                raise
            for pid, record in records.items():
                write_json(str(self.cache_dir / 'records' / (pid + '.json')), {'version': 1, 'fetched_at': stamp(), 'source': 'PubMed EFetch', 'record': record})
                write_json(str(self.cache_dir / 'attempts' / (pid + '.json')), {'attempted_at': stamp(), 'status': 'ok'})
                out[pid] = record
        return out


_CLIENT = None


def client():
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = PubMedClient()
    return _CLIENT
