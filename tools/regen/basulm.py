"""The launcher's « basulm » set: the seaplane water areas of BASULM (SOG-0846, lot 1), read from the export the pilot downloaded — loaded by regen_jobs.load_verbs().

One verb, `basulm/import` { dry?: true (the default), file?: { name, size } }, on the model of pelican/import:
  · the file is the most recent of Downloads named basulm*.gpx, basulm*.kml or basulm*.csv (the pattern comes from here, never a path from the page). A .csv is refused ON ITS NAME and
    never opened: BASULM's CSV carries personal data (contacts of the managers of the fields). The size is bounded before anything is read;
  · a GPX or a KML is read in a bounded child process (tools/basulm_child.py through pdf_guard._run_child: `python -I`, empty folder, cleaned environment, memory and time bounded): the type
    is judged by the CONTENT (a `gpx` or `kml` root), a DOCTYPE or an ENTITY refuses the file;
  · a point is of the seaplane genre when its folded status starts with « hydro »; the CLOSED table decides what is drawn (STATUS: the status in OUR words, never BASULM's label).
    « Hydrosurface fermée. » is dropped and counted nowhere; any other « hydro… » status out of the table is dropped and counted in `unknown` (k). The fold is fixed (Sécurisation, 8 Dec):
    the text bounded at 200 signs, NFKD, combining marks removed, casefold, white space folded to one space, stripped;
  · the plan (dry) shows the file and its counts without writing; the take refuses a file that is no longer the one the plan showed (name and size), writes data/hydro/basulm.json and
    commits it in the data repository (ONE commit by the job, in the author's name; « Publier » pushes it, as every compiled file).
Result { ok, dry, file: { name, size, sha256 } | null, sites, unknown, closed, invalid (a known status without a position or a name), exportDate, written, commit, reason? }; reason: 'no-file', 'type' (not a BASULM export: KML or GPX expected),
'too-large' (size, cap in bytes), 'too-many' (n, cap: points of the file), 'too-many-hydro' (n, cap), 'unreadable' (the child stopped), 'not-shown', 'changed', 'failed'.
The compiled file: { schema: 'basulm-hydro', version: 1, source: { name, copyright, url }, exportDate, readAt, file, count, unknown, closed, invalid, sites: [{ code, name, lat, lon, ele?, status }] }
(`status`: a key of STATUS; `ele`: metres, an integer, the key missing when the export has none). Texts carry neither control characters nor « < » « > »: set by textContent, never as HTML.
Standard library only."""
import datetime
import fnmatch
import hashlib
import json
import os
import re
import sys
import unicodedata

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import pdf_guard  # noqa: E402  (the bounded child process: _run_child)
import regen_jobs  # noqa: E402  (commit_outputs, merge_pending, inside)

PATTERNS = ('basulm*.gpx', 'basulm*.kml', 'basulm*.csv')
MAX_BYTES = 20 * 1024 * 1024          # SOG-0846: provisional caps (the ergonomist, 8 Dec), Sécurisation may lower them
MAX_POINTS = 5000
MAX_HYDRO = 500
TEXT = 200
CHILD = os.path.join(TOOLS, 'basulm_child.py')
CHILD_TIMEOUT = 60
CHILD_MEMORY = 512 * 1024 ** 2
CHILD_OUT = 4 * 1024 * 1024
DATA_REL = 'hydro'
OUT_NAME = 'basulm.json'
NAME = re.compile(r'^[\w .()+-]{1,150}\Z', re.A)
CODE = re.compile(r'^[A-Z0-9]{2,8}$')
SPLIT = re.compile(r'^\s*(\S{2,8})\s+-\s+(.+)$', re.S)
DATE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
SOURCE = {'name': 'BASULM', 'copyright': '© BASULM', 'url': 'https://basulm.ffplum.fr/fichiers-kml-gpx.html'}


def fold(text):
    """The fixed fold of a status (Sécurisation, 8 Dec 2026): bounded at TEXT signs FIRST, then NFKD, combining marks removed, casefold, white space folded, stripped."""
    t = unicodedata.normalize('NFKD', str(text)[:TEXT])
    t = ''.join(ch for ch in t if not unicodedata.combining(ch)).casefold()
    return re.sub(r'\s+', ' ', t).strip()


# The closed table of the seaplane genre: BASULM's label (as the export writes it) → our key. The screen says the key's words (aerodb), never the label.
LABELS = {
    'HydroSurface Restreinte Autorisation OBLIGATOIRE': 'HROO',
    'HydroSurface privée. Autorisation OBLIGATOIRE': 'HPOO',
    'HydroSurface Libre Ouvert aux ULM Autorisation OBLIGATOIRE': 'HOOO',
    'HydroSurface Réglementé Ouvert aux ULM  Utilisation EPISODIQUE': 'HAOV',
    'Hydrobase C.A.P. Ouvert aux ULM': 'HCOF',
}
STATUS = {fold(k): v for k, v in LABELS.items()}
CLOSED = fold('Hydrosurface fermée.')
GENRE = 'hydro'


class Refused(ValueError):
    """A file that is not a readable BASULM export: `reason` is one of the closed reasons, `extra` its numbers."""

    def __init__(self, reason, **extra):
        super().__init__(reason)
        self.reason, self.extra = reason, extra


def clean(value, n=TEXT):
    """A text of the export: no control character, no « < » nor « > », white space folded, at most `n` signs; '' if not a text."""
    if not isinstance(value, str):
        return ''
    t = ''.join(ch for ch in value[:n + 1] if ch.isprintable() and ch not in '<>')
    return re.sub(r'\s+', ' ', t).strip()[:n]


def bounded(v, lo, hi):
    """A finite number within its bounds (never a boolean), or None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
        return None
    return float(v)


def split_name(name):
    """« LF1234 - Lac du Nord » → ('LF1234', 'Lac du Nord'); a name without a code keeps its whole text and code ''."""
    m = SPLIT.match(name)
    if m and CODE.match(m.group(1)):
        return m.group(1), clean(m.group(2), 120)
    return '', clean(name, 120)


def child_output(res):
    """The child's answer (UNTRUSTED) → (kind, date, rows), or Refused. A shape out of the closed forms is 'unreadable'."""
    if not isinstance(res, dict):
        raise Refused('unreadable')
    if set(res) == {'error'} and res['error'] == 'type':
        raise Refused('type')
    if set(res) == {'error', 'n'} and res['error'] == 'too-many' and isinstance(res['n'], int) and not isinstance(res['n'], bool) and MAX_POINTS < res['n'] < 10 ** 9:
        raise Refused('too-many', n=res['n'], cap=MAX_POINTS)
    if set(res) != {'kind', 'date', 'points', 'rows'} or res['kind'] not in ('gpx', 'kml') or not isinstance(res['rows'], list) or len(res['rows']) > MAX_POINTS \
            or not (res['date'] is None or (isinstance(res['date'], str) and DATE.match(res['date']))):
        raise Refused('unreadable')
    rows = []
    for r in res['rows']:
        if not (isinstance(r, list) and len(r) == 5 and isinstance(r[0], str) and isinstance(r[1], str)):
            raise Refused('unreadable')
        rows.append(r)
    return res['kind'], res['date'], rows


def select(rows):
    """The rows of the export → (sites, unknown, closed, invalid): only the seaplane genre, the closed table deciding (see the docstring of the module)."""
    sites, unknown, closed, invalid = [], 0, 0, 0
    for name, desc, lat, lon, ele in rows:
        f = fold(desc)
        if not f.startswith(GENRE):
            continue
        if f == CLOSED:
            closed += 1
            continue
        status = STATUS.get(f)
        la, lo = bounded(lat, -90, 90), bounded(lon, -180, 180)
        code, label = split_name(name)
        if status is None:
            unknown += 1
            continue
        if la is None or lo is None or not label:      # a known status without a position or a name: dropped, counted apart (never « unknown status »)
            invalid += 1
            continue
        site = {'code': code, 'name': label, 'lat': round(la, 7), 'lon': round(lo, 7), 'status': status}
        e = bounded(ele, -500, 9000)
        if e is not None:
            site['ele'] = int(round(e))
        sites.append(site)
    sites.sort(key=lambda s: (s['code'] or '~', s['name']))
    return sites, unknown, closed, invalid


def read_export(path):
    """The export at `path` (already chosen and bounded by size) → (kind, date, rows) through the bounded child; Refused otherwise."""
    try:
        res = pdf_guard._run_child(lambda out: [path, out], CHILD_TIMEOUT, CHILD_MEMORY, child=CHILD, max_out=CHILD_OUT)
    except pdf_guard.PdfError:
        raise Refused('unreadable') from None
    return child_output(res)


# ----------------------------------------------------------------------------------------------------------------------- basulm/import
def check(a):
    """Argument check (→ 400 if None): { dry?: boolean (true by default), file?: { name, size } } and nothing else."""
    if not isinstance(a, dict) or not set(a) <= {'dry', 'file'}:
        return None
    dry, f = a.get('dry', True), a.get('file')
    if not isinstance(dry, bool):
        return None
    if f is not None and (not isinstance(f, dict) or set(f) != {'name', 'size'} or not isinstance(f['name'], str) or not NAME.match(f['name']) or not isinstance(f['size'], int) or isinstance(f['size'], bool) or f['size'] < 0):
        return None
    return {'dry': dry, **({'file': {'name': f['name'], 'size': f['size']}} if f is not None else {})}


def _latest(dirs):
    """The most recent file of Downloads that follows one of the patterns (case ignored; no link, no folder), or ''; on the same second, the GPX before the KML before the CSV, then the name (_rank)."""
    found = []
    for d in dirs:
        try:
            with os.scandir(d) as it:
                found += [e.path for e in it if any(fnmatch.fnmatch(e.name.lower(), p) for p in PATTERNS) and NAME.match(e.name) and e.is_file(follow_symlinks=False) and not e.is_symlink()]
        except OSError:
            continue
    return max(found, key=_rank) if found else ''


def _rank(path):
    """The order of the files of Downloads, the greatest wins: the date (whole seconds: the browser writes the two exports a few tenths of a second apart), then the type (GPX, KML, CSV: the
    order of PATTERNS, so a CSV never hides an export of the same second), then the name: the same file whatever the order of the listing (the same second, two exports: no chance)."""
    name = os.path.basename(path).lower()
    kind = next((i for i, p in enumerate(PATTERNS) if fnmatch.fnmatch(name, p)), len(PATTERNS))
    return (int(os.path.getmtime(path)), -kind, name, path)


def _digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def run(job, args, ctx):
    data, dry = ctx['data'], args['dry']
    empty = {'dry': dry, 'file': None, 'sites': 0, 'unknown': 0, 'closed': 0, 'invalid': 0, 'exportDate': None, 'written': False, 'commit': None}
    if not dry and regen_jobs.merge_pending(ctx):
        return {**empty, 'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it'}
    path = _latest(list((ctx.get('downloads') or (lambda: []))()))
    if not path:
        return {**empty, 'ok': False, 'reason': 'no-file', 'expected': list(PATTERNS)}
    name, size = os.path.basename(path), os.path.getsize(path)
    shown = {'name': name, 'size': size}
    job.step(name, 0, 1, 'fichier')
    if name.lower().endswith('.csv'):      # never opened: BASULM's CSV carries personal data
        return {**empty, 'ok': False, 'reason': 'type', 'file': shown}
    if size > MAX_BYTES:
        return {**empty, 'ok': False, 'reason': 'too-large', 'file': shown, 'size': size, 'cap': MAX_BYTES}
    try:
        kind, date, rows = read_export(path)
        sites, unknown, closed, invalid = select(rows)
        if len(sites) > MAX_HYDRO:
            raise Refused('too-many-hydro', n=len(sites), cap=MAX_HYDRO)
        meta = {**shown, 'sha256': _digest(path)}
    except Refused as e:
        return {**empty, 'ok': False, 'reason': e.reason, 'file': shown, **e.extra}
    except OSError:
        return {**empty, 'ok': False, 'reason': 'unreadable', 'file': shown}
    res = {**empty, 'ok': True, 'file': meta, 'kind': kind, 'sites': len(sites), 'unknown': unknown, 'closed': closed, 'invalid': invalid, 'exportDate': date}
    if dry:
        return res
    want = args.get('file')
    if want is None:
        return {**res, 'ok': False, 'reason': 'not-shown', 'message': 'no file chosen: ask for the plan (dry) first, then pass the file to take'}
    if (want['name'], want['size']) != (meta['name'], meta['size']):
        return {**res, 'ok': False, 'reason': 'changed', 'message': 'the file is not the one the plan showed: ask for the plan again'}
    out = os.path.join(data, DATA_REL, OUT_NAME)
    if not regen_jobs.inside(os.path.dirname(out), os.path.realpath(data)):
        return {**res, 'ok': False, 'reason': 'failed', 'message': 'unsafe path'}
    today = (ctx.get('today') or datetime.date.today()).isoformat()      # ctx['today']: a date, fixed by the test benches
    doc = {'schema': 'basulm-hydro', 'version': 1, 'source': SOURCE, 'exportDate': date, 'readAt': today, 'file': meta, 'count': len(sites), 'unknown': unknown, 'closed': closed, 'invalid': invalid, 'sites': sites}
    body = (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')
    try:      # the file already there comes from the data repository, so untrusted (Sécurisation, 8 Dec): bytes, bounded, never decoded
        with open(out, 'rb') as f:
            old = f.read(len(body) + 1)
    except (OSError, ValueError):
        old = None
    if old != body:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out + '.tmp', 'wb') as f:
            f.write(body)
        os.replace(out + '.tmp', out)
        res['written'] = True
        done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), [f'{DATA_REL}/{OUT_NAME}'], f':card_file_box: Hydrosurfaces BASULM lues ({len(sites)} sites)')
        res['commit'] = done.get('commit')
        if done.get('warning'):
            job.log('git: ' + done['warning'])
    return res


VERBS = {('basulm', 'import'): (run, check)}
