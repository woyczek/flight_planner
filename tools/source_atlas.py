"""Local source/derived-data atlas, without fetching or interpreting any PDF.

Originals and generated inventories stay outside Git. Only registered files from
explicit roots can be served. Derived JSON is enriched in the response, never
installed or written over its original. No State-specific reader is dispatched.
"""
import argparse
from contextlib import contextmanager, ExitStack
import zip_guard
import zipfile
import aip_chart_index
import ast
import base64
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import struct
import threading
from urllib.parse import unquote, urljoin, urlsplit

import safe_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ASSETS = HERE / 'source-atlas'
MAX_FILES = 40000
MAX_JSON = 16 * 1024 * 1024
MAX_ENRICHED_CHARS = 16000000
MAX_FILE = 1024 * 1024 * 1024
MAX_PREVIEW_FILE = 32 * 1024 * 1024
SHA = re.compile(r'[a-f0-9]{64}\Z', re.A)
HASH_NAME = re.compile(r'(?:^|[-_])([a-f0-9]{64})(?:[-_.]|$)', re.A)
ENR = re.compile(r'ENR[ _.-]?([1-6])[ _.-]?([0-9])(?:[ _.-]([0-9]))?', re.I | re.A)
AD = re.compile(r'(?:AD[ _.-]?2[ _.-]?|ukpkg_)([A-Z]{4})(?:[_. -]|$)', re.A)
SKIP = frozenset(('native', 'rows', 'pdf-text', 'texts', 'images', 'previews', 'guard', '__pycache__', 'source-atlas'))


def load_json(path, limit=MAX_JSON):
    """Use the suite's bounded JSON reader and ignore unreadable input."""
    value, why = safe_json.read(str(path), limit, encoding='utf-8-sig')
    return None if why else value


def items(value, key, limit=5000):
    """Take a bounded list only; count fields in reports are not documents."""
    raw = value.get(key) if isinstance(value, dict) else None
    return raw[:limit] if isinstance(raw, list) else []


def obj(value, key):
    """Read an optional object without trusting arbitrary deposited JSON shapes."""
    raw = value.get(key) if isinstance(value, dict) else None
    return raw if isinstance(raw, dict) else {}


def https(value):
    """Keep a public HTTPS reference without credentials or a session query."""
    if not isinstance(value, str) or len(value) > 1600:
        return None
    if any(ord(c) < 32 for c in value):
        return None
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    if parsed.scheme != 'https' or not parsed.hostname or parsed.username or parsed.password or parsed.query:
        return None
    return value


def countries(repo=ROOT):
    """Read existing translated State names and prefix/zone registrations."""
    from build_sources_index import state_names
    from proc_readers import READERS
    from aip import sources
    names = state_names(str(repo / 'shared/carto/aero_zones_geo.js'))
    profiles = sources.load(str(repo / 'frame/aerodb/sources'))
    text = (repo / 'frame/aerodb/catalogue.js').read_text(encoding='utf-8')
    block = text.split('const EAD_STATES = {', 1)[1].split('\n  };', 1)[0]
    states = {}
    for code, values in re.findall(r'\b([A-Z]{2}):\s*\{\s*names:\s*(\[[^\n]{1,400}\])', block):
        try:
            labels = ast.literal_eval(values)
        except (ValueError, SyntaxError):
            continue
        if isinstance(labels, list) and len(labels) == 4 and all(isinstance(v, str) for v in labels):
            states[code] = {'names': labels, 'zone': None}
    for code, row in states.items():
        labels = {v.casefold() for v in row['names']}
        row['zone'] = next((z for z, ns in names.items() if labels & {v.casefold() for v in ns}), None)
        for entry in READERS:
            if code in entry.get('prefixes', ()) and entry.get('zones'):
                row['zone'] = entry['zones'][0]
        if row['zone'] is None:
            row['zone'] = next((p['zone'] for p in profiles.values() if p['country'].casefold() in labels), None)
    return states, names, profiles


def walk(root):
    """Walk a bounded, explicit source tree without following links or caches."""
    count = 0
    for folder, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = sorted(n for n in dirs if n not in SKIP and not n.startswith('.') and not (Path(folder) / n).is_symlink())
        for name in sorted(files):
            count += 1
            if count > MAX_FILES:
                raise ValueError('source atlas file bound exceeded')
            path = Path(folder) / name
            if path.suffix.lower() not in ('.pdf', '.html', '.htm', '.xml', '.zip', '.iso', '.aixm', '.csv', '.dat', '.xlsx', '.kml', '.gml', '.json', '.geojson', '.bin') or path.is_symlink():
                continue
            if not path.resolve().is_relative_to(root):
                continue
            yield path


def filename(value):
    """Read a basename from a URL, relative member or local provenance value."""
    return unquote(str(value).replace('\\', '/').rsplit('/', 1)[-1])


def canonical_name(value):
    """Drop an existing content-address prefix while retaining the source name."""
    return re.sub(r'^[a-f0-9]{64}[-_]', '', filename(value))


def section(name):
    """Describe a printed filename's section without asserting it was parsed."""
    found = ENR.search(name)
    if found:
        return 'ENR ' + '.'.join(v for v in found.groups() if v)
    if AD.search(name):return 'AD 2'
    if re.search(r'GEN[ _.-]?[0-9]',name,re.I):return 'GEN'
    return 'AIP'


PREVIEW_CODES = ('absent', 'old', 'new', 'unreadable', 'timeout', 'output', 'path', 'unknown')      # SOG-0843 : les raisons d'un aperçu impossible, en CODES fermés ; les phrases (quatre langues) sont celles de frame/lib/pdf_cause.js, jamais le texte d'un enfant
PREVIEW_REASONS = {'path': 'path', 'timeout': 'timeout', 'failed': 'unreadable', 'output': 'output'}


class PreviewRefused(ValueError):
    """Un aperçu impossible, avec le CODE fermé de sa raison (PREVIEW_CODES) : la page en écrit la phrase."""

    def __init__(self, code):
        super().__init__('preview refused')
        self.code = code if code in PREVIEW_CODES else 'unknown'


def preview_code(guard, error):
    """Le code fermé d'une lecture de PDF refusée (guard.PdfError) : une bibliothèque absente, trop ancienne ou trop récente (celle de l'aperçu : la lecture des tracés et pypdfium2, jugée sur l'état du lanceur) ;
    sinon le mot de la raison ; 'unknown' pour tout le reste."""
    reason = getattr(error, 'reason', '')
    if reason in ('missing', 'version'):
        try:
            return guard.cause_of(guard.status()['packages'], names=guard.PURPOSES['vectors'] + (guard.NATIVE_LIB,)) or 'unknown'
        except (OSError, ValueError, KeyError, TypeError):
            return 'unknown'
    return PREVIEW_REASONS.get(reason, 'unknown')


class Atlas:
    """Read-only private registry of originals, data documents and explicit links."""

    def __init__(self, roots, repo=ROOT, hash_cache=None):
        """Validate configured roots and initialise derived metadata registries."""
        self.roots = {label: Path(path).resolve(strict=True) for label, path in roots.items()}
        if not self.roots or len(self.roots) > 12 or any(not p.is_dir() for p in self.roots.values()):
            raise ValueError('one to twelve source directories required')
        self.states, self.zone_names, self.profiles = countries(repo)
        self.originals = {}; self.data = {}; self.aliases = defaultdict(set)
        self.hashes = {}; self.metadata = {}; self.replay_hashes = defaultdict(set); self.notes = []
        self.hash_cache = Path(hash_cache) if hash_cache else None
        self.content_hashes = load_json(self.hash_cache) if self.hash_cache else {}
        if not isinstance(self.content_hashes, dict):self.content_hashes = {}
        self.chart_refs = {}
        self.archive_contexts = {}
        self.chart_cost = 0
        self.preview_lock = threading.Lock()
        self.valid_cache_sets = {}

    def state(self, name, path=None):
        """Resolve display country from existing ICAO/zone tables and provenance."""
        base = canonical_name(name)
        match = re.match(r'([A-Z]{2})[-_ .](?:ENR|AD|GEN)', base)
        airport = AD.search(base)
        code = match[1] if match else airport[1][:2] if airport else None
        if code is None and path:
            code = next((p for p in reversed(path.parts) if p in self.states), None)
            if code is None:
                airport_dir = next((p for p in reversed(path.parts) if re.fullmatch(r'[A-Z]{4}', p, re.A) and p[:2] in self.states), None)
                code = airport_dir[:2] if airport_dir else None
        if code in self.states:
            row = self.states[code]
            return row['zone'] or code, row['names']
        if code and code.lower() in self.zone_names:
            return code.lower(), self.zone_names[code.lower()]
        if path:
            for sid, profile in self.profiles.items():
                if sid in path.parts or re.match(re.escape(sid) + r'[-_]', base):
                    return profile['zone'], self.zone_names.get(profile['zone'], [profile['country']] * 4)
        return None, None

    def meta(self, row, parent, relative=None):
        """Collect only source-file facts from a manifest entry, never log bodies."""
        if not isinstance(row, dict):
            return
        raw = row.get('file') or row.get('name') or relative
        if not isinstance(raw, str):
            return
        digest = row.get('sha256'); digest = digest if isinstance(digest, str) and SHA.fullmatch(digest) else None
        value = {'name': canonical_name(row.get('name') or raw), 'sha256': digest,
                 'publisherUrl': https(row.get('url') or row.get('source_url')), 'bytes': row.get('bytes'),
                 'country':row.get('country') if isinstance(row.get('country'),str) and row.get('country') in self.zone_names else None,
                 'cycle':row.get('cycle') if isinstance(row.get('cycle'),str) and re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',row['cycle']) else None,
                 'title':row.get('title') if isinstance(row.get('title'),str) and len(row['title'])<=400 else None,
                 'status':row.get('status') if row.get('status')=='superseded' else None, 'supersededBy':row.get('supersededBy') if isinstance(row.get('supersededBy'),str) and SHA.fullmatch(row['supersededBy']) else None,
                 'keywords':[v for v in row.get('keywords',[])[:16] if isinstance(v,str) and len(v)<=160] if isinstance(row.get('keywords'),list) else []}
        if row.get('archive_member'):
            value['archiveMember'] = str(row['archive_member'])[:400]
        self.metadata[(str(parent), filename(raw))] = value
        relative = Path(raw.replace('\\', '/'))
        if not relative.is_absolute() and '..' not in relative.parts:
            target = parent / relative
            self.metadata[(str(target.parent), target.name)] = value
        if digest:
            self.hashes[digest] = {**self.hashes.get(digest, {}), **{k: v for k, v in value.items() if v is not None}}

    def manifest(self, path, value):
        """Index acquisition/input manifests and explicit replay hash evidence."""
        if isinstance(value, list) and ('acquisition' in path.name or path.name == 'manifest.json'):
            for row in value[:MAX_FILES]:
                self.meta(row, path.parent)
        if not isinstance(value, dict):
            return
        if 'manifest' in path.name or 'acquisition' in path.name:
            entries = value.get('files', value.get('items', []))
            if isinstance(entries, dict):
                for relative, row in list(entries.items())[:MAX_FILES]:
                    self.meta(dict(row, file=relative) if isinstance(row, dict) else {}, path.parent, relative)
            elif isinstance(entries, list):
                for row in entries[:MAX_FILES]:
                    self.meta({**{k:value[k] for k in ('country','cycle') if k in value},**row} if isinstance(row,dict) else row, path.parent)
        source = value.get('source')
        if isinstance(source, str) and re.fullmatch(r'[a-z][a-z0-9_]{1,23}', source):
            for document in value.get('documents', [])[:2000] if isinstance(value.get('documents'), list) else []:
                if isinstance(document, dict) and SHA.fullmatch(str(document.get('sha256', ''))):
                    self.replay_hashes[source].add(document['sha256'])
            for digest in (value.get('member_sha256') or {}).values() if isinstance(value.get('member_sha256'), dict) else []:
                if SHA.fullmatch(str(digest)):
                    self.replay_hashes[source].add(digest)

    def valid_cache_object(self,path):
        """Only schema-2 validated objects, indexed once per bounded folder."""
        if path.parent not in self.valid_cache_sets:
            from aip.site_cache import META_BYTES,MAX_ENTRIES
            known=set()
            for i,candidate in enumerate(path.parent.glob('*.json')):
                if i>=MAX_ENTRIES:raise ValueError('cache metadata count bound')
                if candidate.name.endswith('-manifest.json'):continue
                v=load_json(candidate,META_BYTES)
                if isinstance(v,dict) and v.get('schema')==2 and v.get('original') is True and SHA.fullmatch(str(v.get('sha256',''))):known.add(v['sha256'])
            self.valid_cache_sets[path.parent]=known
        return path.stem in self.valid_cache_sets[path.parent]

    def chart_manifest(self,value):
        if not isinstance(value,dict) or value.get('kind')!='publisher-chart-index':return
        previous,cost,notes=self.chart_refs,self.chart_cost,self.notes
        self.chart_refs={};self.chart_cost=0;self.notes=[]
        try:
            self._chart_manifest(value);pending=self.chart_refs;charge=self.chart_cost;extra_notes=self.notes
        finally:self.chart_refs,self.chart_cost,self.notes=previous,cost,notes
        archive=(obj(value,'archive').get('sha256') or value.get('archiveSha256')) if isinstance(value,dict) else None
        if archive is not None and not SHA.fullmatch(str(archive)):raise ValueError('invalid archive identity')
        if len(previous)+len(pending)>20000 or cost+charge>MAX_JSON:raise ValueError('global chart link bound')
        for key,row in pending.items():
            if key not in previous:previous[key]=row
            else:
                old=previous[key];old['kinds']=sorted(set(old['kinds']+row['kinds']));old['unread']=sorted(set(old['unread']+row['unread']))
                if old['airport']!=row['airport']:old['airport']=None;old['unread']=sorted(set(old['unread']+['airport-association-conflict']))
        if archive is not None and pending:self.archive_contexts[archive]={'country':value.get('country'),'cycle':value.get('cycle')}
        self.chart_cost+=charge;self.notes.extend(extra_notes)

    def _chart_manifest(self, value):
        """Published links stay separate from hash-checked retained originals."""
        import aip_chart_index as index
        if type(value.get('schema')) is not int or value.get('schema') != 1:raise ValueError('invalid chart manifest schema')
        country, base = value.get('country'), value.get('base')
        if not isinstance(country, str) or country not in self.zone_names or not index.https(base):
            raise ValueError('unowned chart manifest')
        cycle = value.get('cycle')
        if cycle is not None and (not isinstance(cycle, str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', cycle)):
            raise ValueError('invalid chart edition')
        if cycle is not None:datetime.strptime(cycle, '%Y-%m-%d')
        entries = value.get('items')
        if not isinstance(entries, list) or len(entries) > 20000:
            raise ValueError('chart manifest count bound')
        debts = value.get('rejected', [])
        if not isinstance(debts, list) or len(debts) > 20000:raise ValueError('invalid chart index debts')
        if debts:self.notes.append('chart-index-unread:' + country + ':' + str(len(debts)))
        for item in entries:
            if not isinstance(item, dict):raise ValueError('invalid chart record')
            url = https(item.get('url')); source = obj(item, 'source'); page = https(source.get('url'))
            if not url or not page or urlsplit(url).hostname != urlsplit(base).hostname or urlsplit(page).hostname != urlsplit(base).hostname:
                raise ValueError('chart link outside its publisher')
            for field in ('pdfArchiveMember','archiveMember'):
                v=item.get(field)
                if v is not None and (not isinstance(v,str) or len(v)>1000 or any(ord(c)<32 for c in v) or v.startswith(('/',chr(92))) or '..' in Path(v).parts):raise ValueError('invalid chart member reference')
            if source.get('section') is not None and (not isinstance(source['section'],str) or len(source['section'])>160):raise ValueError('invalid chart section')
            if not index.https(url) or not index.https(page):raise ValueError('invalid chart address')
            title = item.get('label'); kinds = item.get('kinds'); airport = item.get('icao')
            if not isinstance(title, str) or len(title) > index.MAX_TEXT or not isinstance(kinds, list) or not 1 <= len(kinds) <= len(index.KINDS) or any(not isinstance(k, str) for k in kinds) or len(set(kinds)) != len(kinds) or any(k not in index.KINDS for k in kinds):
                raise ValueError('invalid chart label or family')
            if airport is not None and (not isinstance(airport, str) or not re.fullmatch(r'[A-Z]{4}', airport, re.A)):
                raise ValueError('invalid chart airport')
            unread = item.get('unread')
            if not isinstance(unread, list) or len(unread) > 8 or any(v not in ('current-status-unqualified','airport-association-conflict') for v in unread):
                raise ValueError('invalid chart review markers')
            ident = url
            row = {'name': title, 'country': country, 'countryNames': self.zone_names[country],
                   'section': source.get('section') or 'AD 2.24', 'kinds': kinds, 'airport': airport, 'url': url, 'publisherUrl': url,
                   'sourcePageUrl': page, 'source': ({'sha256':source['sha256']} if SHA.fullmatch(str(source.get('sha256',''))) else {}),
                   '_archive': obj(value,'archive').get('sha256') or value.get('archiveSha256'), '_member': item.get('pdfArchiveMember'), '_sourceMember':item.get('archiveMember'), 'stored': False, 'storedInArchive': item.get('storedInArchive') is True, 'format': 'link', 'unread': list(unread),
                   'bytes': None, 'data': [], 'pagesRead': [], 'cycle': value.get('cycle'), 'requiresReview': True}
            if ident in self.chart_refs:
                prior = self.chart_refs[ident]
                prior['kinds'] = sorted(set(prior['kinds'] + kinds))
                prior['unread'] = sorted(set(prior['unread'] + unread))
                if prior['airport'] != airport:
                    prior['airport'] = None
                    prior['unread'] = sorted(set(prior['unread'] + ['airport-association-conflict']))
                continue
            size = len(json.dumps(row, ensure_ascii=False).encode('utf-8'))
            if len(self.chart_refs) >= 20000 or self.chart_cost + size > MAX_JSON:
                raise ValueError('global chart link bound')
            self.chart_refs[ident] = row; self.chart_cost += size

    def original(self, path, label):
        """The public identity is always the SHA256 of the original bytes."""
        if not 0 < path.stat().st_size <= MAX_FILE:
            self.notes.append('original-unread:'+path.name+':byte-bound');return None
        meta=self.metadata.get((str(path.parent),path.name),{});actual=self.digest(path)
        meta={**self.archive_contexts.get(actual,{}),**meta}
        declared=meta.get('sha256')
        if declared and declared!=actual:
            self.notes.append('original-hash-mismatch:'+path.name);meta={}
        name=meta.get('name') or canonical_name(path.name)
        country,names=self.state(name,path)
        if meta.get('country'):country,names=meta['country'],self.zone_names[meta['country']]
        if not country:country,names='unknown',['Pays non identifié','Unidentified country','Unbekannter Staat','País sin identificar']
        location={'path':path,'root':label,'name':name,'publisherUrl':meta.get('publisherUrl')}
        suffix=Path(name).suffix.lower();fmt={'.pdf':'pdf','.html':'html','.htm':'html','.xml':'xml','.zip':'zip','.iso':'iso','.json':'json','.geojson':'json'}.get(suffix,'binary')
        if actual not in self.originals:
            self.originals[actual]={'id':actual,'sha256':actual,'name':name,'country':country,'countryNames':names,
                'section':section(name),'kinds':aip_chart_index.kinds(name),'bytes':path.stat().st_size,'publisherUrl':meta.get('publisherUrl'),
                'path':path,'root':label,'url':'/original/'+actual,'data':[],'pagesRead':set(),'copies':0,
                'format':fmt,'airport':(AD.search(name)[1] if AD.search(name) else None),'locations':[],'names':[], 'status':'unqualified'}
        row=self.originals[actual]
        if row.get('airport') is None and AD.search(name):row['airport']=AD.search(name)[1]
        if row['country']=='unknown' and country!='unknown':row['country'],row['countryNames']=country,names
        if row['section']=='AIP' and section(name)!='AIP':row['section']=section(name)
        row['kinds']=sorted(set(row['kinds']+aip_chart_index.kinds(name)))
        if re.fullmatch(r'[a-f0-9]{64}[.](?:pdf|html?)',row['name']) and not re.fullmatch(r'[a-f0-9]{64}[.](?:pdf|html?)',name):row['name']=name
        if not any(x['path']==path for x in row['locations']):row['locations'].append(location);row['copies']+=1
        if name not in row['names']:row['names'].append(name)
        if meta.get('status')=='superseded':row['status']='superseded';row['supersededBy']=[meta['supersededBy']] if meta.get('supersededBy') else []
        if meta.get('cycle'):row['editions']=sorted(set(row.get('editions',[])+[meta['cycle']]));row['cycle']=meta['cycle']
        if meta.get('title'):row['name']=meta['title'];row['names']=sorted(set(row['names']+[meta['title']]))
        row['names']=sorted(set(row['names']+meta.get('keywords',[])))
        if not row.get('publisherUrl') and meta.get('publisherUrl'):row['publisherUrl']=meta['publisherUrl']
        for alias in (path.name,name,canonical_name(path.name)):self.aliases[alias].add(actual)
        return actual

    def archive_members(self,path,label):
        """Hash source members in-place; never extract them or download charts."""
        archive=self.digest(path);directory=zip_guard.directory(path)
        if not directory or directory[0]>20000 or directory[1]>8*1024*1024:raise ValueError('atlas ZIP directory bound')
        if any(row.get('archiveIndexed') for row in [self.originals.get(archive,{})]):return
        mapped={r['_member']:r for r in self.chart_refs.values() if r.get('_archive')==archive and r.get('_member')}
        allowed={'.pdf','.html','.htm','.xml','.json','.geojson','.csv','.txt','.aixm'}
        with zip_guard.open_zip(path) as z:
            entries=[];seen=set();total=0
            for info in z.infolist():
                if info.is_dir():continue
                if info.filename in seen:raise ValueError('duplicate archive member')
                seen.add(info.filename);parts=Path(info.filename).parts
                if len(info.filename)>1000 or '..' in parts or info.filename.startswith(('/','\\')) or '\\' in info.filename or info.flag_bits&1:raise ValueError('unsafe archive member')
                if Path(info.filename).suffix.lower() not in allowed:continue
                if info.file_size>64*1024*1024:raise ValueError('atlas archive member byte bound')
                total+=info.file_size
                if total>1024*1024*1024:raise ValueError('atlas archive expanded byte bound')
                entries.append(info)
            for info in entries:
                if not info.file_size:continue
                key='archive:'+archive+'/'+info.filename;stamp=[archive,info.file_size,info.CRC];cached=self.content_hashes.get(key)
                if isinstance(cached,list) and len(cached)==2 and cached[0]==stamp and SHA.fullmatch(str(cached[1])):digest=cached[1]
                else:
                    h=hashlib.sha256();count=0
                    with z.open(info) as stream:
                        for block in iter(lambda:stream.read(1024*1024),b''):
                            count+=len(block)
                            if count>info.file_size or count>64*1024*1024:raise ValueError('archive member changed size')
                            h.update(block)
                    if count!=info.file_size:raise ValueError('short archive member')
                    digest=h.hexdigest();self.content_hashes[key]=[stamp,digest]
                chart=mapped.get(info.filename);name=Path(info.filename).name
                country,names=self.state(name,path)
                if chart:country,names=chart['country'],chart['countryNames']
                if not country:country,names=self.originals[archive]['country'],self.originals[archive]['countryNames']
                location={'path':path,'root':label,'member':info.filename,'archive':archive,'name':name,'publisherUrl':chart['url'] if chart else None}
                if digest not in self.originals:
                    fmt=Path(name).suffix.lower().lstrip('.');fmt='html' if fmt=='htm' else 'json' if fmt=='geojson' else fmt
                    self.originals[digest]={'id':digest,'sha256':digest,'name':chart['name'] if chart else name,'names':[name],
                        'country':country,'countryNames':names,'section':chart['section'] if chart else section(name),
                        'kinds':chart['kinds'] if chart else aip_chart_index.kinds(name),'bytes':info.file_size,'publisherUrl':chart['url'] if chart else None,
                        'path':path,'root':label,'member':info.filename,'archive':archive,'url':'/original/'+digest,'data':[],
                        'pagesRead':set(),'copies':0,'format':fmt,'airport':chart['airport'] if chart else (AD.search(name)[1] if AD.search(name) else None),'locations':[],'status':'unqualified','cycle':self.originals[archive].get('cycle')}
                row=self.originals[digest]
                if chart:
                    row['publisherUrl']=row.get('publisherUrl') or chart['url'];row['kinds']=sorted(set(row['kinds']+chart['kinds']));row['section']=chart['section'];row['names']=sorted(set(row['names']+[chart['name']]))
                    if row['country']=='unknown':row['country'],row['countryNames']=chart['country'],chart['countryNames']
                    row['airport']=row.get('airport') or chart['airport']
                editions=self.originals[archive].get('editions',[])
                if editions:row['editions']=sorted(set(row.get('editions',[])+editions));row['cycle']=row['editions'][-1]
                if not any(x['path']==path and x.get('member')==info.filename for x in row['locations']):row['locations'].append(location);row['copies']+=1
                for alias in (name,info.filename,canonical_name(name)):self.aliases[alias].add(digest)
        self.originals[archive]['archiveIndexed']=True

    @contextmanager
    def opened(self,ident):
        """Use any still-valid location of exactly the requested document."""
        row=self.originals[ident]
        for location in row['locations']:
            stack=ExitStack()
            try:
                path=location['path'];root=self.roots[location['root']]
                if path.is_symlink() or not path.resolve(strict=True).is_relative_to(root):raise ValueError('source outside root')
                if location.get('member'):
                    if self.digest(path)!=location['archive']:raise ValueError('archive changed')
                    z=stack.enter_context(zip_guard.open_zip(path));stream=stack.enter_context(z.open(location['member']))
                else:stream=stack.enter_context(path.open('rb'))
                h=hashlib.sha256();count=0
                for block in iter(lambda:stream.read(1024*1024),b''):
                    count+=len(block)
                    if count>row['bytes'] or count>MAX_FILE:raise ValueError('source exceeds bound')
                    h.update(block)
                if count!=row['bytes'] or h.hexdigest()!=ident:raise ValueError('source differs from identity')
                stream.seek(0)
            except (OSError,ValueError,KeyError,zipfile.BadZipFile,RuntimeError):stack.close();continue
            kind={'pdf':'application/pdf','html':'text/html; charset=utf-8','xml':'application/xml','json':'application/json','zip':'application/zip','csv':'text/plain; charset=utf-8','txt':'text/plain; charset=utf-8'}.get(row['format'],'application/octet-stream')
            try:yield stream,kind,count
            finally:stack.close()
            return
        raise ValueError('document has no unchanged retained location')

    def resolve(self, name, country=None, digest=None):
        """Resolve exact hashes or unambiguous same-country names; never pick a first match."""
        if digest is not None:
            return [digest] if isinstance(digest,str) and SHA.fullmatch(digest) and digest in self.originals else []
        found = self.aliases.get(filename(name), set()) | self.aliases.get(canonical_name(name), set())
        short = re.fullmatch(r'(.+)_([a-f0-9]{8})\.pdf', filename(name), re.A)
        if not found and short:
            candidates = self.aliases.get(short[1] + '.pdf', set())
            found = {key for key in candidates if self.digest(self.originals[key]['path']).startswith(short[2])}
        found = {k for k in found if country is None or self.originals[k]['country'] == country}
        if len(found) > 1:
            hashes = {self.originals[k]['sha256'] or self.digest(self.originals[k]['path']) for k in found}
            if len(hashes) != 1 or None in hashes:
                return []
        return sorted(found)[:1]


    def digest(self, path):
        """Private path/stat memoization; only a content digest is public."""
        stat=path.stat();stamp=[stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns,stat.st_ino]
        if not 0<stamp[0]<=MAX_FILE:raise ValueError('source hash input exceeds bound')
        cached=self.content_hashes.get(str(path))
        if isinstance(cached,list) and len(cached)==2 and cached[0]==stamp and SHA.fullmatch(str(cached[1])):return cached[1]
        h=hashlib.sha256();read=0
        with path.open('rb') as stream:
            for block in iter(lambda:stream.read(1024*1024),b''):
                read+=len(block)
                if read>MAX_FILE:raise ValueError('source grew beyond hash input bound')
                h.update(block)
        after=path.stat()
        if [after.st_size,after.st_mtime_ns,after.st_ctime_ns,after.st_ino]!=stamp or read!=stamp[0]:raise ValueError('source changed while hashing')
        digest=h.hexdigest();self.content_hashes[str(path)]=[stamp,digest];return digest

    def uk_aliases(self, paths):
        """Reuse the existing package index to connect numeric PDFs to chart labels."""
        import uk_package
        for path, label in paths:
            match = re.fullmatch(r'EG-AD-2\.([A-Z]{4})-en-GB.html', path.name, re.A)
            if not match or path.stat().st_size > 2 * 1024 * 1024:
                continue
            try:
                markup = path.read_text(encoding='utf-8-sig')
                index = uk_package.chart_index(markup, match[1])
            except (OSError, ValueError, UnicodeError):
                continue
            for chart in index[:2000]:
                target = path.parent.parent.parent / 'graphics' / (chart['pdf'] + '.pdf')
                if not target.is_file() or target.is_symlink():
                    continue
                self.metadata[(str(target.parent), target.name)] = {**self.metadata.get((str(target.parent), target.name), {}), 'name': uk_package.canonical(match[1], chart)}
                ident = self.original(target, label)
                if ident:
                    row = self.originals[ident]
                    row.update(name=chart['label'] + '.pdf', airport=match[1], kinds=[chart['kind']], section='AD 2')
                    self.aliases[uk_package.canonical(match[1], chart)].add(ident)
                    base = uk_package.online_base(uk_package.page_date(markup))
                    row['publisherUrl'] = https(urljoin(base, uk_package.chart_path(chart))) if base else None

    def document(self, path, value, label):
        """Connect a derived document using its declared originals and chart list."""
        if not isinstance(value, dict) or not (any(isinstance(value.get(k), list) for k in ('procedures', 'features', 'segments','records','points','accepted')) or obj(value, 'vac')):
            return
        ident = self.digest(path)
        source_name = value.get('name', '')
        match = re.fullmatch(r'([a-z0-9_]+)_([a-z]{2})_enr', source_name) if isinstance(source_name, str) else None
        icao = value.get('icao') or value.get('ad')
        country, _ = self.state('AD_2_' + icao + '.pdf') if isinstance(icao, str) and re.fullmatch('[A-Z]{4}', icao, re.A) else (None, None)
        if match:
            country = match[2]
        linked = set(); methods = set()

        def link(name='', digest=None, method='source-file'):
            """Record only resolved originals with a named relationship method."""
            got = self.resolve(name, country, digest)
            if got:
                linked.update(got); methods.add(method)
            return got

        digest = value.get('sha256') or value.get('sourceSha256') or value.get('pdfSha256') or value.get('packageSha256') or obj(value,'source').get('sha256')
        if isinstance(digest, str):
            link(digest=digest, method='pdfSha256')
        hashed = HASH_NAME.search(path.name)
        if hashed:
            link(digest=hashed[1], method='content-addressed-replay')
        if match and not linked:
            for digest in self.replay_hashes.get(match[1], ()):
                link(digest=digest, method='replay-manifest')
        charts = obj(value, 'charts')
        if isinstance(charts, dict):
            for item in items(charts, 'items', 3000):
                if isinstance(item, dict):
                    got = link(item.get('path', ''))
                    publisher = https(urljoin(charts.get('base') or '', item.get('path') or ''))
                    for key in got:
                        if publisher:
                            self.originals[key]['publisherUrl'] = publisher
        for chart in obj(obj(value, 'vac'), 'charts').values():
            if not isinstance(chart, dict):
                continue
            source = obj(chart, 'source')
            got = link(source.get('file', ''), source.get('sha256'), 'retained-review-sha256')
            for key in got:
                self.originals[key]['publisherUrl'] = https(obj(source, 'provenance').get('source_url'))
                self.originals[key]['section'] = chart.get('family') or source.get('family') or self.originals[key]['section']
        for record in items(value, 'procedures'):
            if isinstance(record, dict):
                link(obj(record, 'source').get('file', ''), obj(record,'source').get('sha256') or obj(record,'source').get('sourceSha256'))
        source_files = obj(obj(value, 'source_build'), 'files')
        if isinstance(source_files, dict):
            for name in list(source_files)[:3000]:
                link(name)
        for entry in items(value, 'formats'):
            if not isinstance(entry, dict):
                continue
            got = link(entry.get('file', ''))
            if entry.get('ok') and type(entry.get('page')) is int:
                for key in got:
                    if self.originals[key]['format']=='pdf' and 1<=entry['page']<=2000:self.originals[key]['pagesRead'].add(entry['page'])
        if not linked:
            return
        counts = {k: len(value[k]) for k in ('procedures', 'features', 'segments', 'points') if isinstance(value.get(k), list)}
        self.data[ident] = {'id': ident, 'name': path.name, 'country': country, 'path': path, 'root': label, 'originals': sorted(linked), 'sources': [{'sha256':key} for key in sorted(linked)],
                            'url': '/data/' + ident, 'counts': counts, 'methods': sorted(methods)}
        for key in linked:
            self.originals[key]['data'].append(ident)

    def build(self):
        """Build from manifests first, then originals/indexes, then derived records."""
        paths = [(p, label) for label, root in self.roots.items() for p in walk(root)]
        for path, _ in paths:
            if path.suffix.lower() in ('.json', '.geojson') and ('manifest' in path.name or 'acquisition' in path.name or 'replay' in path.name or 'audit' in path.name):
                value = load_json(path)
                try:self.manifest(path, value)
                except (ValueError,TypeError,KeyError):self.notes.append('source-manifest-unread: '+path.name)
                try:self.chart_manifest(value)
                except (ValueError,TypeError,KeyError):self.notes.append('chart-manifest-unread: '+path.name)
        for path, label in paths:
            meta = self.metadata.get((str(path.parent), path.name), {})
            cached = path.suffix.lower() == '.bin' and str(meta.get('name','')).lower().endswith(('.pdf','.html','.htm')) and self.valid_cache_object(path)
            if path.suffix.lower() in ('.pdf', '.html', '.htm', '.xml', '.zip', '.iso', '.aixm', '.csv', '.dat', '.xlsx', '.kml', '.gml') or cached:
                self.original(path, label)
        for path,label in paths:
            if path.suffix.lower()=='.zip':
                try:
                    if path.stat().st_size<=MAX_FILE and self.digest(path) in self.originals:self.archive_members(path,label)
                except (ValueError,OSError,zipfile.BadZipFile,RuntimeError) as error:self.notes.append('archive-unread:'+path.name+':'+str(error)[:80])
        self.uk_aliases(paths)
        import aip_chart_index as chart_index
        for path, _label in paths:
            meta = self.metadata.get((str(path.parent), path.name), {})
            logical = str(meta.get('name') or path.name)
            if not logical.lower().endswith(('.html', '.htm')) or path.stat().st_size > chart_index.MAX_HTML:
                continue
            page_url = https(meta.get('publisherUrl'))
            country, _names = self.state(meta.get('name') or path.name, path)
            if not page_url or not country:
                continue
            if chart_index.airport(page_url) is None and 'menu' not in logical.lower():
                continue
            try:
                with path.open('rb') as stream:body = stream.read(chart_index.MAX_HTML + 1)
                if len(body) > chart_index.MAX_HTML or meta.get('sha256') and hashlib.sha256(body).hexdigest() != meta['sha256']:
                    raise ValueError('chart index differs from retained provenance')
                result = chart_index.read_bytes(body,page_url)
                if result['charts'] or result['rejected']:
                    self.chart_manifest({'schema':1, 'kind':'publisher-chart-index', 'country':country, 'base':page_url, 'items':result['charts'], 'rejected':result['rejected']})
            except (ValueError, UnicodeError) as error:
                self.notes.append('chart-page-unread:' + path.name + ':' + str(error)[:80])
        for chart in self.chart_refs.values():
            matches=[row for row in self.originals.values() if row.get('publisherUrl')==chart['url']]
            if len(matches)==1:
                row=matches[0];row['kinds']=sorted(set(row['kinds']+chart['kinds']));row['section']=chart['section'];row['names']=sorted(set(row['names']+[chart['name']]))
                if row['country']=='unknown':row['country'],row['countryNames']=chart['country'],chart['countryNames']
        # A review original is named only by its hash; its name and country
        # come from the review record, never from a PDF parser in this process.
        for path, label in paths:
            if path.suffix.lower() not in ('.json', '.geojson'):
                continue
            value = load_json(path)
            if isinstance(value, dict):
                for chart in obj(obj(value, 'vac'), 'charts').values():
                    source = obj(chart, 'source'); raw = source.get('file'); name = source.get('name')
                    if not isinstance(raw, str) or not isinstance(name, str):
                        continue
                    try:      # a path written in a record that cannot exist (a NUL byte, too long) skips that chart, never the whole catalogue
                        original = Path(raw)
                        owner = next((tag for tag, root in self.roots.items() if original.resolve().is_relative_to(root)), None)
                        if owner and original.is_file() and not original.is_symlink():
                            digest = source.get('sha256')
                            self.metadata[(str(original.parent), original.name)] = {'name': name, 'sha256': digest}
                            self.original(original, owner)
                    except (ValueError, OSError):
                        continue
                try:self.document(path, value, label)
                except (ValueError,TypeError,KeyError,OSError):self.notes.append('linked-data-unread: '+path.name)
                # Generated reader JSON belongs to data, not a second source original.
                meta=self.metadata.get((str(path.parent),path.name),{})
                if meta.get('sha256') and meta.get('publisherUrl') and meta['sha256']==self.digest(path):
                    self.original(path,label)
        grouped=defaultdict(list);today=datetime.now(timezone.utc).date().isoformat()
        for row in self.originals.values():
            editions=row.get('editions',[]);published=[d for d in editions if d<=today]
            if editions:row['cycle']=max(published) if published else min(editions)
            cycle=row.get('cycle')
            if cycle:
                try:datetime.strptime(cycle,'%Y-%m-%d')
                except ValueError:row.pop('cycle',None);continue
                if row.get('status')!='superseded':row['status']='future' if cycle>today else 'unqualified'
                for name in row['names']:grouped[(row['country'],name)].append(row)
        for rows in grouped.values():
            dated=[row for row in rows if row['cycle']<=today]
            if not dated:continue
            latest=max(row['cycle'] for row in dated)
            for row in dated:
                if row['cycle']<latest:row['status']='superseded';row['supersededBy']=sorted({r['sha256'] for r in dated if r['cycle']==latest})
        return self

    def public(self):
        """Return page data with opaque local URLs and no absolute workstation path."""
        originals = []
        for row in self.originals.values():
            clean = {k: v for k, v in row.items() if k not in ('path', 'pagesRead','locations','member','archive','archiveIndexed')}
            clean['pagesRead'] = sorted(row['pagesRead']);clean['locations']=[{'name':x['name'],'root':x['root'],'url':row['url'],'publisherUrl':x.get('publisherUrl'), **({'archive':{'sha256':x['archive']},'member':x['member']} if x.get('member') else {})} for x in row['locations']]; originals.append(clean)
        data = [{k: v for k, v in row.items() if k != 'path'} for row in self.data.values()]
        kept_urls = {row.get('publisherUrl') for row in originals}
        charts = [{k:v for k,v in row.items() if not k.startswith('_')} for row in self.chart_refs.values() if row['url'] not in kept_urls]
        grouped = defaultdict(list)
        for row in originals + charts:
            grouped[row['country']].append(row)
        states = []
        for code, rows in sorted(grouped.items()):
            chosen = min(rows, key=lambda row: (0 if row['section'] == 'ENR 3.2' else 1 if row['section'].startswith('ENR ') else 2, row.get('format') == 'link', not bool(row['data']), row['name']))
            states.append({'id': code, 'names': chosen['countryNames'], 'documents': sum(row.get('format') != 'link' for row in rows), 'chartLinks': sum(row.get('format') == 'link' for row in rows),
                           'withData': sum(bool(row['data']) for row in rows), 'reference': chosen.get('id'), 'referenceUrl':chosen['url']})
        return {'schema': 1, 'generatedAt': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'countries': states, 'originals': sorted(originals, key=lambda row: (row['country'], row['section'], row['name'])),
                'data': data, 'charts': charts, 'notes': self.notes}

    def file(self, ident):
        """Read a registered original, confined again at request time and hash checked."""
        if self.originals[ident]['bytes']>MAX_PREVIEW_FILE:raise ValueError('large source requires streaming')
        with self.opened(ident) as (stream,kind,size):return stream.read(size+1),kind


    def enriched(self, ident, base=''):
        """Add visual provenance to a response copy, keeping every numeric fact intact."""
        row = self.data[ident]; path = row['path']
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(self.roots[row['root']]):
            raise ValueError('derived JSON outside its registered root')
        with path.open('rb') as stream:body=stream.read(MAX_JSON+1)
        if len(body)>MAX_JSON or hashlib.sha256(body).hexdigest()!=ident:raise ValueError('derived source changed')
        value=json.loads(body.decode('utf-8-sig'))
        if not isinstance(value, dict):
            raise ValueError('derived JSON unreadable')
        links = [{k: self.originals[key][k] for k in ('name', 'url', 'sha256', 'section', 'publisherUrl')} for key in row['originals']]
        for link in links:
            link['url'] = base + link['url'];link['atlasUrl']=base+'/?document='+link['sha256']
        value['sources']=[{'sha256':key} for key in row['originals']]
        value['chartLinks'] = {'schema': 1, 'dataUrl': base + row['url'], 'items': links, 'matchMethods': row['methods']}
        for record in items(value, 'procedures'):
            if not isinstance(record, dict):
                continue
            source = obj(record, 'source'); matching = self.resolve(source.get('file', ''), row['country'], source.get('sha256') or source.get('sourceSha256'))
            if len(matching) == 1 and matching[0] in row['originals']:
                source['sha256']=matching[0];source['atlasUrl']=base+'/?document='+matching[0]+('&page='+str(source['page']) if self.originals[matching[0]]['format']=='pdf' and type(source.get('page'))is int and 1<=source['page']<=2000 else '');source['chartUrl'] = base + self.originals[matching[0]]['url']; record['source'] = source
        if len(links) == 1:
            for feature in items(value, 'features', 50000):
                props = obj(feature, 'properties'); page = props.get('page')
                if props.get('sog') == 'airway':
                    props['source']={'sha256':links[0]['sha256']}
                    if self.originals[row['originals'][0]]['format']=='pdf' and type(page)is int and 1<=page<=2000:props['source']['page']=page
                if props.get('sog') == 'airway' and self.originals[row['originals'][0]]['format']=='pdf' and type(page) is int and 1 <= page <= 2000:
                    props['chartUrl'] = links[0]['url'] + '#page=' + str(page)
        return value


    def preview(self, ident, number, cache):
        """Render one verified original via the existing isolated PDF guard only."""
        if type(number) is not int or not 1 <= number <= 2000 or cache is None:
            raise ValueError('invalid preview page or cache')
        if self.originals[ident]['bytes']>MAX_PREVIEW_FILE:raise ValueError('preview input byte bound')
        body, kind = self.file(ident)
        if kind != 'application/pdf':
            raise ValueError('not a PDF preview')
        digest = hashlib.sha256(body).hexdigest(); cache = Path(cache)
        folder = cache / 'previews'; folder.mkdir(parents=True, exist_ok=True)
        if folder.is_symlink():
            raise ValueError('preview cache outside its root')
        target = folder / (digest + '-' + str(number) + '.json')
        with self.preview_lock:
            value = load_json(target, 4 * 1024 * 1024) if not target.is_symlink() else None
            if not valid_preview(value, number):
                import pdf_guard
                from aip_capture import staged_pdf
                try:
                    pdf_guard.require('vectors')
                    with staged_pdf(body, cache) as (root, path):
                        safe = pdf_guard.safe_pdf(str(root), str(path))
                        value = pdf_guard._run_child(lambda out: [safe, out, str(number), json.dumps(pdf_guard._dirs())],
                                                     30, pdf_guard.MEMORY_LIMIT, child=str(HERE / 'pdf_preview_child.py'))
                except pdf_guard.PdfError as error:
                    raise PreviewRefused(preview_code(pdf_guard, error)) from None
                if not valid_preview(value, number):
                    raise ValueError('invalid bounded preview output')
                if target.is_symlink():
                    raise ValueError('linked preview cache refused')
                target.write_text(json.dumps(value), encoding='utf-8')
            return value


    def export(self, out, base):
        """Keep enriched copies beside the catalogue, never over source JSON."""
        from aip.site_cache import confined
        root = Path(out).absolute()
        folder = confined(root, root / 'linked-json')
        folder.mkdir(parents=True, exist_ok=True)
        count = 0
        for ident in self.data:
            from aip_fact_encoding import measure,encoded
            value=self.enriched(ident,base);measure(value,MAX_ENRICHED_CHARS);body=encoded(value)
            target = folder / (ident + '.json'); temp = target.with_suffix('.json.part')
            if target.is_symlink() or temp.is_symlink():
                raise ValueError('linked JSON output cannot be a symbolic link')
            temp.write_text(body, encoding='utf-8'); temp.replace(target); count += 1
        return count


def valid_preview(value, number):
    """Reject non-PNG, malformed or oversized child/cache preview envelopes."""
    if not isinstance(value, dict) or set(value) != {'png', 'pages'} or type(value['pages']) is not int or not number <= value['pages'] <= 2000 or not isinstance(value['png'], str) or len(value['png']) > 2800000:
        return False
    try:
        body = base64.b64decode(value['png'], validate=True)
    except ValueError:
        return False
    if len(body) < 33 or not body.startswith(b'\x89PNG\r\n\x1a\n') or body[12:16] != b'IHDR':
        return False
    width, height = struct.unpack('>II', body[16:24])
    return 0 < width <= 1200 and 0 < height <= 1700


def handler(atlas, preview_root=None):
    """Build a read-only loopback handler with a closed route/file registry."""
    class Handler(BaseHTTPRequestHandler):
        """Serve the atlas and only registered source/data objects."""

        def log_message(self, *args):
            """Avoid request/path contents in logs."""

        def send(self, code, body, kind, html_original=False):
            """Send bounded objects with no caching or executable source HTML."""
            self.send_response(code)
            self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
            policy = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'self'" if html_original else "default-src 'self'; img-src 'self' data:; object-src 'self'; frame-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'"
            self.send_header('Content-Security-Policy', policy); self.end_headers()
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass

        def do_GET(self):
            """Refuse foreign Host/Origin and unknown or traversal-shaped object IDs."""
            allowed = {'127.0.0.1:' + str(self.server.server_port), 'localhost:' + str(self.server.server_port)}
            path = urlsplit(self.path).path
            navigation = (path == '/' or re.fullmatch(r'/original/[a-f0-9]{64}',path)) and self.headers.get('Sec-Fetch-Mode') == 'navigate' and self.headers.get('Sec-Fetch-Dest') == 'document' and self.headers.get('Sec-Fetch-User') == '?1'
            if self.headers.get('Host') not in allowed or self.headers.get('Origin') not in (None, *('http://' + host for host in allowed)) or self.headers.get('Sec-Fetch-Site') in ('cross-site', 'same-site') and not navigation:      # a page of another site can make the browser ask (an image tag has no Origin): the browser says so, and a preview is never rendered for it
                return self.send(403, b'Forbidden', 'text/plain')
            path = urlsplit(self.path).path
            try:
                if path == '/pdf_cause.js':      # la cause de la lecture des PDF et son geste : UNE fonction, celle du cadre (frame/lib/pdf_cause.js)
                    return self.send(200, (ROOT / 'frame' / 'lib' / 'pdf_cause.js').read_bytes(), 'text/javascript; charset=utf-8')
                if path in ('/', '/atlas.js', '/atlas.css'):
                    name = 'index.html' if path == '/' else path[1:]
                    return self.send(200, (ASSETS / name).read_bytes(), mimetypes.guess_type(name)[0] + '; charset=utf-8')
                if path == '/catalogue.json':
                    return self.send(200, json.dumps(atlas.public(), ensure_ascii=False, allow_nan=False).encode(), 'application/json; charset=utf-8')
                preview = re.fullmatch(r'/preview/([a-f0-9]{64})/([0-9]{1,4})', path, re.A)
                if preview:
                    value = atlas.preview(preview[1], int(preview[2]), preview_root)
                    return self.send(200, json.dumps(value).encode(), 'application/json; charset=utf-8')
                match = re.fullmatch(r'/(original|data)/([a-f0-9]{64})', path, re.A)
                if match and match[1] == 'original':
                    if match[2] not in atlas.originals:return self.send(404,b'Unknown document','text/plain')
                    with atlas.opened(match[2]) as (stream,kind,size):
                        self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(size));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"sandbox; default-src 'none'; style-src 'unsafe-inline'");self.end_headers()
                        for block in iter(lambda:stream.read(65536),b''):self.wfile.write(block)
                    return
                if match and match[1] == 'data':
                    base = 'http://127.0.0.1:' + str(self.server.server_port)
                    from aip_fact_encoding import measure,encoded
                    value=atlas.enriched(match[2],base);measure(value,MAX_ENRICHED_CHARS);body=encoded(value).encode()
                    return self.send(200, body, 'application/json; charset=utf-8')
            except PreviewRefused as refused:
                return self.send(422, json.dumps({'code': refused.code}).encode(), 'application/json; charset=utf-8')
            except (OSError, KeyError, ValueError, TypeError):
                return self.send(422, b'Source absent, ambiguous or changed', 'text/plain')
            return self.send(404, b'Not found', 'text/plain')

    return Handler


def private_output(path):
    """Allow an explicit private standalone output, never a tracked source tree."""
    out=Path(path).absolute()
    for node in (out,*out.parents):
        if node.is_symlink() or getattr(node,'is_junction',lambda:False)():
            raise ValueError('linked atlas output path')
    out=out.resolve()
    for node in (out,*out.parents):
        if (node/'.git').exists() and not out.is_relative_to(node/'data/local'):
            raise ValueError('atlas output must be private, outside a repository or under data/local')
    parent=out
    while not parent.exists():parent=parent.parent
    from aip.site_cache import confined
    confined(parent,out)
    for name in ('hash-cache.json','catalogue.json','server.json','linked-json'):
        confined(parent,out/name)
    return out


def main(argv=None):
    """Build and serve a local atlas from an explicit private root configuration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True); parser.add_argument('--out', required=True)
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--export-json', action='store_true')
    args = parser.parse_args(argv); config = load_json(args.config)
    if not isinstance(config, dict) or not isinstance(config.get('roots'), dict):
        parser.error('configuration must declare source roots')
    out = private_output(args.out)
    out.mkdir(parents=True,exist_ok=True)
    atlas = Atlas(config['roots'],hash_cache=out/'hash-cache.json').build()
    (out/'hash-cache.json').write_text(json.dumps(atlas.content_hashes),encoding='utf-8')
    public = atlas.public(); (out / 'catalogue.json').write_text(json.dumps(public, ensure_ascii=False, indent=2), encoding='utf-8')
    server = ThreadingHTTPServer(('127.0.0.1', args.port), handler(atlas, out))
    address = 'http://127.0.0.1:' + str(server.server_port) + '/'
    if args.export_json:
        atlas.export(out, address.rstrip('/'))
    (out / 'server.json').write_text(json.dumps({'url': address, 'pid': os.getpid()}), encoding='utf-8')
    print(json.dumps({'url': address, 'countries': len(public['countries']), 'originals': len(public['originals']), 'data': len(public['data'])}), flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
