"""Local source/derived-data atlas, without fetching or interpreting any PDF.

Originals and generated inventories stay outside Git. Only registered files from
explicit roots can be served. Derived JSON is enriched in the response, never
installed or written over its original. No State-specific reader is dispatched.
"""
import argparse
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
MAX_FILE = 32 * 1024 * 1024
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
            if path.suffix.lower() not in ('.pdf', '.html', '.htm', '.json', '.geojson') or path.is_symlink():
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
    upper = name.upper().replace('_', ' ').replace('-', ' ')
    for kind in ('VACH', 'VAC', 'SID', 'STAR', 'IAC', 'ADC', 'APDC', 'GMC', 'DATA'):
        if re.search(r'\b' + kind + r'\b', upper):
            return kind
    return 'AD' if AD.search(name) else 'AIP'


class Atlas:
    """Read-only private registry of originals, data documents and explicit links."""

    def __init__(self, roots, repo=ROOT):
        """Validate configured roots and initialise derived metadata registries."""
        self.roots = {label: Path(path).resolve(strict=True) for label, path in roots.items()}
        if not self.roots or len(self.roots) > 12 or any(not p.is_dir() for p in self.roots.values()):
            raise ValueError('one to twelve source directories required')
        self.states, self.zone_names, self.profiles = countries(repo)
        self.originals = {}; self.data = {}; self.aliases = defaultdict(set)
        self.hashes = {}; self.metadata = {}; self.replay_hashes = defaultdict(set); self.notes = []
        self.content_hashes = {}
        self.preview_lock = threading.Lock()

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
                 'publisherUrl': https(row.get('url') or row.get('source_url')), 'bytes': row.get('bytes')}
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
                    self.meta(row, path.parent)
        source = value.get('source')
        if isinstance(source, str) and re.fullmatch(r'[a-z][a-z0-9_]{1,23}', source):
            for document in value.get('documents', [])[:2000] if isinstance(value.get('documents'), list) else []:
                if isinstance(document, dict) and SHA.fullmatch(str(document.get('sha256', ''))):
                    self.replay_hashes[source].add(document['sha256'])
            for digest in (value.get('member_sha256') or {}).values() if isinstance(value.get('member_sha256'), dict) else []:
                if SHA.fullmatch(str(digest)):
                    self.replay_hashes[source].add(digest)

    def original(self, path, label):
        """Register a confined original with an opaque URL and available provenance."""
        if not 0 < path.stat().st_size <= MAX_FILE:
            return None
        match = HASH_NAME.search(path.name); digest = match[1] if match else None
        meta = self.metadata.get((str(path.parent), path.name), {})
        if not digest:
            digest = meta.get('sha256')
        if digest:
            meta = {**self.hashes.get(digest, {}), **meta}
        name = meta.get('name') or canonical_name(path.name)
        if path.suffix.lower() == '.pdf' and section(name).startswith('ENR '):
            actual = self.digest(path)
            if digest and digest != actual:
                self.notes.append('original-hash-mismatch:' + name)
                return None
            digest = actual
        country, names = self.state(name, path)
        if not country:
            return None
        ident = digest or hashlib.sha256((label + '/' + path.relative_to(self.roots[label]).as_posix()).encode()).hexdigest()
        if ident not in self.originals:
            self.originals[ident] = {'id': ident, 'name': name, 'country': country, 'countryNames': names,
                                    'section': section(name), 'sha256': digest, 'bytes': path.stat().st_size,
                                    'publisherUrl': meta.get('publisherUrl'), 'path': path, 'root': label,
                                    'url': '/original/' + ident, 'data': [], 'pagesRead': set(), 'copies': 0,
                                    'format': 'pdf' if path.suffix.lower() == '.pdf' else 'html',
                                    'airport': (AD.search(name)[1] if AD.search(name) else None)}
        row = self.originals[ident]; row['copies'] += 1
        if re.fullmatch(r'[a-f0-9]{64}\.pdf', row['name']) and not re.fullmatch(r'[a-f0-9]{64}\.pdf', name):
            row.update(name=name, section=section(name), path=path, root=label)
        for alias in (path.name, name, canonical_name(path.name)):
            self.aliases[alias].add(ident)
        return ident

    def resolve(self, name, country=None, digest=None):
        """Resolve exact hashes or unambiguous same-country names; never pick a first match."""
        if digest and digest in self.originals:
            return [digest]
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
        """Hash a bounded source once when a name collision needs content proof."""
        key = str(path)
        cached = self.content_hashes.get(key)
        if cached:
            return cached[1]
        stamp = (path.stat().st_size, path.stat().st_mtime_ns)
        if not 0 < stamp[0] <= MAX_FILE:
            raise ValueError('source hash input exceeds bound')
        h = hashlib.sha256()
        read = 0
        with path.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                read += len(block)
                if read > MAX_FILE:
                    raise ValueError('source grew beyond its hash input bound')
                h.update(block)
        value = h.hexdigest(); self.content_hashes[key] = (stamp, value)
        return value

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
                    row.update(name=chart['label'] + '.pdf', airport=match[1], section=chart['kind'])
                    self.aliases[uk_package.canonical(match[1], chart)].add(ident)
                    base = uk_package.online_base(uk_package.page_date(markup))
                    row['publisherUrl'] = https(urljoin(base, uk_package.chart_path(chart))) if base else None

    def document(self, path, value, label):
        """Connect a derived document using its declared originals and chart list."""
        if not isinstance(value, dict) or not (any(isinstance(value.get(k), list) for k in ('procedures', 'features', 'segments')) or obj(value, 'vac')):
            return
        ident = hashlib.sha256((label + '/' + path.relative_to(self.roots[label]).as_posix()).encode()).hexdigest()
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

        digest = value.get('pdfSha256')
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
                link(obj(record, 'source').get('file', ''))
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
                    self.originals[key]['pagesRead'].add(entry['page'])
        if not linked:
            return
        counts = {k: len(value[k]) for k in ('procedures', 'features', 'segments', 'points') if isinstance(value.get(k), list)}
        self.data[ident] = {'id': ident, 'name': path.name, 'country': country, 'path': path, 'root': label, 'originals': sorted(linked),
                            'url': '/data/' + ident, 'counts': counts, 'methods': sorted(methods)}
        for key in linked:
            self.originals[key]['data'].append(ident)

    def build(self):
        """Build from manifests first, then originals/indexes, then derived records."""
        paths = [(p, label) for label, root in self.roots.items() for p in walk(root)]
        for path, _ in paths:
            if path.suffix.lower() in ('.json', '.geojson') and ('manifest' in path.name or 'acquisition' in path.name or 'replay' in path.name or 'audit' in path.name):
                self.manifest(path, load_json(path))
        for path, label in paths:
            if path.suffix.lower() in ('.pdf', '.html', '.htm'):
                self.original(path, label)
        self.uk_aliases(paths)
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
                self.document(path, value, label)
        return self

    def public(self):
        """Return page data with opaque local URLs and no absolute workstation path."""
        originals = []
        for row in self.originals.values():
            clean = {k: v for k, v in row.items() if k not in ('path', 'pagesRead')}
            clean['pagesRead'] = sorted(row['pagesRead']); originals.append(clean)
        data = [{k: v for k, v in row.items() if k != 'path'} for row in self.data.values()]
        grouped = defaultdict(list)
        for row in originals:
            grouped[row['country']].append(row)
        states = []
        for code, rows in sorted(grouped.items()):
            chosen = min(rows, key=lambda row: (0 if row['section'] == 'ENR 3.2' else 1 if row['section'].startswith('ENR ') else 2, not bool(row['data']), row['name']))
            states.append({'id': code, 'names': chosen['countryNames'], 'documents': len(rows),
                           'withData': sum(bool(row['data']) for row in rows), 'reference': chosen['id']})
        return {'schema': 1, 'generatedAt': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'countries': states, 'originals': sorted(originals, key=lambda row: (row['country'], row['section'], row['name'])),
                'data': data, 'notes': self.notes}

    def file(self, ident):
        """Read a registered original, confined again at request time and hash checked."""
        row = self.originals[ident]; path = row['path']; root = self.roots[row['root']]
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(root) or not 0 < path.stat().st_size <= MAX_FILE:
            raise ValueError('original outside its registered root or size bound')
        with path.open('rb') as stream:
            body = stream.read(MAX_FILE + 1)
        if len(body) > MAX_FILE or row['sha256'] and hashlib.sha256(body).hexdigest() != row['sha256']:
            raise ValueError('original differs from retained provenance')
        return body, 'application/pdf' if path.suffix.lower() == '.pdf' else 'text/html; charset=utf-8'

    def enriched(self, ident, base=''):
        """Add visual provenance to a response copy, keeping every numeric fact intact."""
        row = self.data[ident]; path = row['path']
        if path.is_symlink() or not path.resolve(strict=True).is_relative_to(self.roots[row['root']]):
            raise ValueError('derived JSON outside its registered root')
        value = load_json(path)
        if not isinstance(value, dict):
            raise ValueError('derived JSON unreadable')
        links = [{k: self.originals[key][k] for k in ('id', 'name', 'url', 'sha256', 'section', 'publisherUrl')} for key in row['originals']]
        for link in links:
            link['url'] = base + link['url']
        value['chartLinks'] = {'schema': 1, 'dataUrl': base + row['url'], 'items': links, 'matchMethods': row['methods']}
        for record in items(value, 'procedures'):
            if not isinstance(record, dict):
                continue
            source = obj(record, 'source'); matching = self.resolve(source.get('file', ''), row['country'])
            if len(matching) == 1 and matching[0] in row['originals']:
                source['chartUrl'] = base + self.originals[matching[0]]['url']; record['source'] = source
        if len(links) == 1:
            for feature in items(value, 'features', 50000):
                props = obj(feature, 'properties'); page = props.get('page')
                if props.get('sog') == 'airway' and type(page) is int and 1 <= page <= 2000:
                    props['chartUrl'] = links[0]['url'] + '#page=' + str(page)
        return value


    def preview(self, ident, number, cache):
        """Render one verified original via the existing isolated PDF guard only."""
        if type(number) is not int or not 1 <= number <= 2000 or cache is None:
            raise ValueError('invalid preview page or cache')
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
                except pdf_guard.PdfError:
                    raise ValueError('PDF preview unavailable') from None
                if not valid_preview(value, number):
                    raise ValueError('invalid bounded preview output')
                if target.is_symlink():
                    raise ValueError('linked preview cache refused')
                target.write_text(json.dumps(value), encoding='utf-8')
            return value


    def export(self, out, base):
        """Keep enriched copies beside the catalogue, never over source JSON."""
        folder = Path(out) / 'linked-json'; folder.mkdir(parents=True, exist_ok=True)
        if folder.is_symlink():
            raise ValueError('linked JSON output cannot be a symbolic link')
        count = 0
        for ident in self.data:
            body = json.dumps(self.enriched(ident, base), ensure_ascii=False, allow_nan=False, indent=2)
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
            if self.headers.get('Host') not in allowed or self.headers.get('Origin') not in (None, *('http://' + host for host in allowed)) or self.headers.get('Sec-Fetch-Site') in ('cross-site', 'same-site'):      # a page of another site can make the browser ask (an image tag has no Origin): the browser says so, and a preview is never rendered for it
                return self.send(403, b'Forbidden', 'text/plain')
            path = urlsplit(self.path).path
            try:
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
                    body, kind = atlas.file(match[2])
                    return self.send(200, body, kind, kind.startswith('text/html'))
                if match and match[1] == 'data':
                    base = 'http://127.0.0.1:' + str(self.server.server_port)
                    body = json.dumps(atlas.enriched(match[2], base), ensure_ascii=False, allow_nan=False, indent=2).encode()
                    return self.send(200, body, 'application/json; charset=utf-8')
            except (OSError, KeyError, ValueError, TypeError):
                return self.send(422, b'Source absent, ambiguous or changed', 'text/plain')
            return self.send(404, b'Not found', 'text/plain')

    return Handler


def main(argv=None):
    """Build and serve a local atlas from an explicit private root configuration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True); parser.add_argument('--out', required=True)
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--export-json', action='store_true')
    args = parser.parse_args(argv); config = load_json(args.config)
    if not isinstance(config, dict) or not isinstance(config.get('roots'), dict):
        parser.error('configuration must declare source roots')
    atlas = Atlas(config['roots']).build(); out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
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
