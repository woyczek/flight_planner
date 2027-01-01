"""The launcher's « scoop » set: the water bodies for scooping (« zones d'écopage ») of the national forest-fire operations order (ONO FDF), read from the PDF the pilot deposited
(SOG-0849, lot 1) — loaded by regen_jobs.load_verbs().

Two verbs:
  · `scoop/import` { dry?: true (the default), file?: { name, size, sha256 } }: the file is the most recent PDF of data/local/upload/ whose name is `ONO*.pdf` (the folder of the files the pilot CHOSE; never a path
    from the page). Only the TEXT of the pages is read, by pypdf in the isolated and bounded child of tools/pdf_guard.py (never imported here, never installed by the launcher). The annex is found by the
    header of its table (`Zone Département Nom Latitude Longitude`, the typo « Lattitude » of the first one included), never by a page number: it starts at the first page that has the header and runs
    over the pages that follow while they hold a header or a row. The plan (dry) shows the file and its counts without writing; the take refuses a file that is no longer the one the plan showed
    (name, size and sha256), writes data/local/scoop/ono.json (the workstation file) and PUBLISHES data/scoop/ono.json in the data repository (Q-0348: the zones are on the phone too), the same list without
    `file`: the PDF and its name stay at the workstation.
  · `scoop/zones` (read only): { ok, present, doc } — the file as it is on disk, bounded; the page cleans it again (frame/aerodb/scoop.js: an input that is not trusted).
A row: `ZONE NN - Département NAME N dd°mm' E ddd°mm'` (dash or en dash, the apostrophe straight or curly, sometimes missing). The WHITE LIST of the fields: zone (a closed list), département (its number; its
name comes from OUR table, never from the file), the name of the site, a position to the minute, the mark. Marks: « INDISPONIBLE »: not drawn, counted (`unavailable`); « (à tester) »: drawn, `toTest`;
any other mark: not drawn, counted (`other`). A row-looking line that does not read: counted (`unreadable`); a position out of its bounds: counted (`invalid`).
Result { ok, dry, file: { name, size, sha256 } | null, read, sites, unavailable, other, unreadable, invalid, unsplit, duplicate, conflict, unread, edition, written, published?, commit?, reason?, message? }; reason: 'no-file', 'too-large' (size, cap),
'pdf' (the reader of PDF is missing, too old or stopped: the message is the FIXED phrase of pdf_guard), 'no-annex', 'too-many' (n, cap), 'not-shown', 'changed', 'failed'.
`unread` (SOG-1031): the rows counted as `unreadable` or `invalid`, each NAMED BY ITS PLACE, never by a word of the PDF: [{ rank (among the lines of the annex that look like a row, 1…), page (1… of the annex), line (among the lines of ITS page that look like a row, 1…), dept (a number of OUR table, or ''), deptName (OUR table), why: 'unreadable' | 'invalid' }], 40 at most (the counts stay complete).
The file: { schema: 'scoop-ono', version: 1, source: { name, short }, edition, readAt, file, read, unavailable, other, unreadable, invalid, unsplit, duplicate, conflict, unread, sites: [{ zone, dept, listedDept, deptName, name, lat, lon, toTest }] }.
Standard library only (the PDF is read by the child of pdf_guard)."""
import datetime
import hashlib
import json
import os
import re
import sys
import unicodedata

TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import safe_json  # noqa: E402  (the bounded read of an untrusted JSON)
import pdf_guard  # noqa: E402  (the isolated child that reads the text: read_text)
import regen_jobs  # noqa: E402  (merge_pending, inside)

FOLDER = ('local', 'upload')
SHA = re.compile(r'[0-9a-f]{64}')
PATTERN = re.compile(r'^ONO[A-Za-z0-9._ -]{0,100}\.pdf\Z', re.I | re.A)
MAX_BYTES = 30 * 1024 * 1024        # the order is about 5 MB; beyond this the file is not read
MAX_ROWS = 400                      # a few hundred lines at most
MAX_RUN = 12                        # the pages of the annex that are read at most
MAX_UNREAD = 40                     # the rows not read that are NAMED by their place (the counts stay complete beyond it)
DEPT_HEAD = re.compile(r'^[A-Z]+(?:-[A-Z]+)?\s+(\d{2,3}|2[AB])(?!\w)')      # the department that a line which does not read begins with (a number of OUR table or nothing)
OUT_REL = ('local', 'scoop')
DATA_REL = 'scoop'                  # the published copy, data/scoop/ono.json (Q-0348): in the data repository, so a device without the launcher reads the zones
OUT_NAME = 'ono.json'
READ_MAX = 262144                   # scoop/zones: the file is bounded (a few tens of kB in practice)
NAME = re.compile(r'^[\w .()+-]{1,150}\Z', re.A)
SOURCE = {'name': "Ordre d'opérations national feux de forêt et d'espaces naturels", 'short': 'ONO FDF'}
ZONES = ('NORD', 'OUEST', 'PARIS', 'EST', 'SUD-EST', 'SUD-OUEST', 'SUD')      # the zones of defence the list uses (closed: any other zone makes the row unreadable)

DEPTS = ("01 Ain|02 Aisne|03 Allier|04 Alpes-de-Haute-Provence|05 Hautes-Alpes|06 Alpes-Maritimes|07 Ardèche|08 Ardennes|09 Ariège|10 Aube|11 Aude|12 Aveyron|13 Bouches-du-Rhône|14 Calvados|15 Cantal|"
         "16 Charente|17 Charente-Maritime|18 Cher|19 Corrèze|21 Côte-d'Or|22 Côtes-d'Armor|23 Creuse|24 Dordogne|25 Doubs|26 Drôme|27 Eure|28 Eure-et-Loir|29 Finistère|2A Corse-du-Sud|2B Haute-Corse|"
         "30 Gard|31 Haute-Garonne|32 Gers|33 Gironde|34 Hérault|35 Ille-et-Vilaine|36 Indre|37 Indre-et-Loire|38 Isère|39 Jura|40 Landes|41 Loir-et-Cher|42 Loire|43 Haute-Loire|44 Loire-Atlantique|"
         "45 Loiret|46 Lot|47 Lot-et-Garonne|48 Lozère|49 Maine-et-Loire|50 Manche|51 Marne|52 Haute-Marne|53 Mayenne|54 Meurthe-et-Moselle|55 Meuse|56 Morbihan|57 Moselle|58 Nièvre|59 Nord|60 Oise|"
         "61 Orne|62 Pas-de-Calais|63 Puy-de-Dôme|64 Pyrénées-Atlantiques|65 Hautes-Pyrénées|66 Pyrénées-Orientales|67 Bas-Rhin|68 Haut-Rhin|69 Rhône|70 Haute-Saône|71 Saône-et-Loire|72 Sarthe|73 Savoie|"
         "74 Haute-Savoie|75 Paris|76 Seine-Maritime|77 Seine-et-Marne|78 Yvelines|79 Deux-Sèvres|80 Somme|81 Tarn|82 Tarn-et-Garonne|83 Var|84 Vaucluse|85 Vendée|86 Vienne|87 Haute-Vienne|88 Vosges|"
         "89 Yonne|90 Territoire de Belfort|91 Essonne|92 Hauts-de-Seine|93 Seine-Saint-Denis|94 Val-de-Marne|95 Val-d'Oise|971 Guadeloupe|972 Martinique|973 Guyane|974 La Réunion|976 Mayotte")
DEPT = dict(x.split(' ', 1) for x in DEPTS.split('|'))
SINGULAR = {'22': "Côte-d'Armor"}      # the list writes « Côte d’Armor »: a spelling of the same department, accepted
HEADER = re.compile(r'^zone departement nom latt?itude longitude$')
ROWISH = re.compile(r'[NS]\s*\d{1,2}\s*°')
ROW = re.compile(r"^(?P<zone>[A-Z]+(?:-[A-Z]+)?)\s+(?P<dept>\d{2,3}|2[AB])\s*[-–]\s*(?P<rest>.+?)\s+(?P<ns>[NS])\s*(?P<la>\d{1,2})\s*°\s*(?P<lm>\d{1,2})\s*['’′]*\s+"
                 r"(?P<ew>[EW])\s*(?P<lo>\d{1,3})\s*°\s*(?P<om>\d{1,2})\s*['’′]*\s*$", re.A)
YEAR = re.compile(r"^Ordre d.op.rations national.*?\b(20\d\d)\s*$", re.I)


def fold(text):
    """NFKD, combining marks removed, casefold, every run of signs that are not letters or digits folded to one space, stripped."""
    t = unicodedata.normalize('NFKD', str(text)[:300])
    t = ''.join(ch for ch in t if not unicodedata.combining(ch)).casefold()
    return re.sub(r'[^0-9a-z]+', ' ', t).strip()


BY_NAME = {fold(name): code for code, name in DEPT.items()}      # the department of a name of the table


def clean(text, n=60):
    """A text of the file: no control character, no « < » nor « > », white space folded, at most `n` signs."""
    t = ''.join(ch for ch in str(text)[:n * 3] if ch.isprintable() and ch not in '<>')
    return re.sub(r'\s+', ' ', t).strip()[:n]


class Refused(ValueError):
    """A file that cannot be read: `reason` is one of the closed reasons, `extra` its numbers."""

    def __init__(self, reason, **extra):
        super().__init__(reason)
        self.reason, self.extra = reason, extra


def _split(rest, dept):
    """« Côte d’Armor SAINT-BRIEUC » → (code, OUR name of the department, 'SAINT-BRIEUC', conflict). The code of the row is the one that rules; when the department written in the row is another one of the table
    (the list writes « Haute Marne » under 51), the NAME rules and `conflict` is True; (None, '', the whole text, False) when no department of the table opens the text."""
    tokens = rest.split()
    for k in range(1, min(6, len(tokens)) + 1):
        f = fold(' '.join(tokens[:k]))
        if f in (fold(DEPT.get(dept, '')), fold(SINGULAR.get(dept, ''))) and f:
            return dept, DEPT[dept], ' '.join(tokens[k:]), False
    for k in range(min(6, len(tokens)), 0, -1):
        code = BY_NAME.get(fold(' '.join(tokens[:k])))
        if code:
            return code, DEPT[code], ' '.join(tokens[k:]), True
    return None, '', rest, False


def _mark(name):
    """The name without its mark, and the mark: '' | 'unavailable' | 'to-test' | 'other'. A mark is a trailing « (…) » or « – … » (a dash with white space on both sides)."""
    m = re.search(r'\s*\(([^()]*)\)\s*$', name) or re.search(r'\s+[-–]\s+([^-–]+)$', name)
    if not m:
        return name, ''
    f = fold(m.group(1))
    return name[:m.start()].strip(), 'unavailable' if f == 'indisponible' else 'to-test' if f == 'a tester' else 'other'


def _degrees(sign, deg, minutes, cap):
    """Degrees and minutes → a signed decimal degree, to the minute; None when the minutes are 60 or more, or the degrees are over their cap."""
    d, m = int(deg), int(minutes)
    if m >= 60 or d > cap:
        return None
    return round(sign * (d + m / 60), 5)


def parse(texts):
    """The texts of the pages (UNTRUSTED, bounded) → { sites, read, unavailable, other, unreadable, invalid, unsplit, duplicate, edition }; Refused('no-annex') without the header, Refused('too-many')."""
    pages = [[ln.strip() for ln in str(t).split('\n')] for t in texts]
    start = next((i for i, p in enumerate(pages) if any(HEADER.match(fold(ln)) for ln in p)), None)
    if start is None:
        raise Refused('no-annex', message='scooping-water annex not found in this file')      # said, never a fallback on a page number
    run, i = [], start
    while i < len(pages) and len(run) < MAX_RUN and any(HEADER.match(fold(ln)) or ROWISH.search(ln) for ln in pages[i]):
        run.append(pages[i])
        i += 1
    years = {}
    for p in run:
        for ln in p:
            m = YEAR.match(ln)
            if m:
                years[m.group(1)] = years.get(m.group(1), 0) + 1
    out = {'sites': [], 'read': 0, 'unavailable': 0, 'other': 0, 'unreadable': 0, 'invalid': 0, 'unsplit': 0, 'duplicate': 0, 'conflict': 0,
           'edition': int(max(years, key=lambda y: (years[y], y))) if years else None}
    seen = set()
    out['unread'] = []
    rank = 0      # the place of the line in the annex, among the lines that look like a row (1, 2, 3…): what lets the pilot find it, never a word of the file

    def miss(why, page, dept):
        if len(out['unread']) < MAX_UNREAD:
            out['unread'].append({'rank': rank, 'page': page, 'line': line, 'dept': dept if dept in DEPT else '', 'deptName': DEPT.get(dept, ''), 'why': why})
    for page, p in enumerate(run, 1):
        line = 0      # the place of the line in ITS page, among the lines that look like a row (1, 2, 3…): what the pilot counts by eye on one page
        for ln in p:
            if not ROWISH.search(ln):
                continue
            rank += 1
            line += 1
            m = ROW.match(ln)
            if not m or m.group('zone') not in ZONES:
                out['unreadable'] += 1
                head = DEPT_HEAD.match(ln)
                miss('unreadable', page, m.group('dept') if m else head.group(1) if head else '')
                continue
            out['read'] += 1
            if out['read'] > MAX_ROWS:
                raise Refused('too-many', n=out['read'], cap=MAX_ROWS)
            lat = _degrees(1 if m.group('ns') == 'N' else -1, m.group('la'), m.group('lm'), 90)
            lon = _degrees(1 if m.group('ew') == 'E' else -1, m.group('lo'), m.group('om'), 180)
            if lat is None or lon is None or not -25 <= lat <= 52 or not -65 <= lon <= 60:
                out['invalid'] += 1
                miss('invalid', page, m.group('dept'))
                continue
            code, deptName, name, conflict = _split(m.group('rest'), m.group('dept'))
            if code is None:
                out['unsplit'] += 1
                code = m.group('dept')
            out['conflict'] += conflict
            listed = m.group('dept') if conflict else ''      # a finding, not a correction: the code the list wrote stays in the row
            name, mark = _mark(name)
            name = clean(name)
            if not name:
                out['unreadable'] += 1
                miss('unreadable', page, code)
                continue
            if mark in ('unavailable', 'other'):
                out[mark] += 1
                continue
            key = (code, fold(name))
            if key in seen:
                out['duplicate'] += 1
                continue
            seen.add(key)
            out['sites'].append({'zone': m.group('zone'), 'dept': code, 'listedDept': listed, 'deptName': deptName, 'name': name, 'lat': lat, 'lon': lon, 'toTest': mark == 'to-test'})
    out['sites'].sort(key=lambda s: (ZONES.index(s['zone']), s['dept'], s['name']))
    return out


def check(a):
    """Argument check (→ 400 if None): { dry?: boolean (true by default), file?: { name, size, sha256 } (the file of the plan) } and nothing else."""
    if not isinstance(a, dict) or not set(a) <= {'dry', 'file'}:
        return None
    dry, f = a.get('dry', True), a.get('file')
    if not isinstance(dry, bool):
        return None
    if f is not None and (not isinstance(f, dict) or set(f) != {'name', 'size', 'sha256'} or not isinstance(f['sha256'], str) or not SHA.fullmatch(f['sha256']) or not isinstance(f['name'], str) or not NAME.match(f['name']) or not isinstance(f['size'], int)
                          or isinstance(f['size'], bool) or f['size'] < 0 or f['size'] > MAX_BYTES):
        return None
    return {'dry': dry, **({'file': {'name': f['name'], 'size': f['size'], 'sha256': f['sha256']}} if f is not None else {})}


def _latest(folder, more=()):
    """The most recent file of the folder (and of `more`, the Downloads folders) that follows the pattern (no link, no folder), or ''; on the same second, the name."""
    found = _candidates(folder, more)
    return found[0] if found else ''


def _candidates(folder, more=()):
    """The files of the folder (and of `more`) that follow the pattern (no link, no folder), the most recent first; on the same second, the name."""
    found = []
    for d in (folder, *more):
        try:
            with os.scandir(d) as it:
                found += [e.path for e in it if PATTERN.match(e.name) and e.is_file(follow_symlinks=False) and not e.is_symlink()]
        except OSError:
            continue
    return sorted(found, key=lambda p: (-int(os.path.getmtime(p)), os.path.basename(p).lower(), p))


def _usable(path):
    """A file of Downloads that can be taken: a PDF (its first bytes) of the right size. Reads five bytes."""
    try:
        size = os.path.getsize(path)
        with open(path, 'rb') as f:
            return 0 < size <= MAX_BYTES and f.read(5) == b'%PDF-'
    except OSError:
        return False


def _pick(folder, downloads):
    """(the path, True when it is in Downloads): the most recent file of the folder of the files the pilot CHOSE and of Downloads that can be read; a file of Downloads that is not a PDF of the right size is passed over. ('', False) when none."""
    for cand in _candidates(folder, downloads):
        if os.path.dirname(os.path.abspath(cand)) == os.path.abspath(folder):
            return cand, False
        if _usable(cand):
            return cand, True
    return '', False


def _stage(path, folder):
    """A file of Downloads → the folder of the files the pilot CHOSE (the PDF reader of pdf_guard reads only there), under its own name, through a new file; the path of the copy, or '' when it is not a PDF of the right size or
    cannot be copied. The copy is skipped when the file there is the same (size and content), and it never takes more than MAX_BYTES (a file that grows meanwhile is refused, the half copy removed). Only the take calls it:
    a plan writes nothing."""
    name = os.path.basename(path)
    try:
        size = os.path.getsize(path)
        if not _usable(path):
            return ''
        dest = os.path.join(folder, name)
        if os.path.islink(dest) or os.path.isdir(dest):
            return ''
        if os.path.isfile(dest) and os.path.getsize(dest) == size and _digest(dest) == _digest(path):
            return dest
        os.makedirs(folder, exist_ok=True)
        tmp = os.path.join(folder, f'.recv-{os.urandom(6).hex()}.part')
        got = 0
        try:
            with open(path, 'rb') as src, open(tmp, 'xb') as out:
                for block in iter(lambda: src.read(1 << 20), b''):
                    got += len(block)
                    if got > MAX_BYTES:      # the file grew since it was looked at: not copied
                        break
                    out.write(block)
            if got > MAX_BYTES:
                os.remove(tmp)
                return ''
            os.replace(tmp, dest)
        except OSError:
            if os.path.lexists(tmp):
                os.remove(tmp)
            raise
        return dest
    except OSError:
        return ''


def _digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read_pdf(data, path):
    """The texts of the pages of the PDF, by the isolated child of pdf_guard; Refused('pdf', message) when the reader is missing, too old, or stops."""
    try:
        return pdf_guard.read_text(data, path)['texts']
    except pdf_guard.PdfError as e:
        raise Refused('pdf', message=str(e)[:300]) from None


def run(job, args, ctx):
    data, dry = ctx['data'], args['dry']
    empty = {'dry': dry, 'file': None, 'read': 0, 'sites': 0, 'unavailable': 0, 'other': 0, 'unreadable': 0, 'invalid': 0, 'unsplit': 0, 'duplicate': 0, 'conflict': 0, 'unread': [], 'edition': None, 'written': False}
    if not dry and regen_jobs.merge_pending(ctx):
        return {**empty, 'ok': False, 'reason': 'failed', 'message': 'a merge is pending in data/ (interrupted synchronisation): nothing written; "Synchronise" settles it'}
    folder = os.path.join(data, *FOLDER)
    downloads = list((ctx.get('downloads') or (lambda: []))())
    path, remote = _pick(folder, downloads)      # the most recent of the folder of the files the pilot CHOSE and of Downloads that can be read
    if not path:
        return {**empty, 'ok': False, 'reason': 'no-file', 'expected': 'ONO*.pdf'}
    if remote:
        if dry:      # a plan writes nothing: the file of Downloads is shown (name, size, hash), its counts come with the take (the PDF reader reads only the folder of the files chosen)
            try:
                return {**empty, 'ok': True, 'counted': False, 'file': {'name': os.path.basename(path), 'size': os.path.getsize(path), 'sha256': _digest(path)}}
            except OSError:
                return {**empty, 'ok': False, 'reason': 'failed'}
        path = _stage(path, folder)      # the take reads it where the reader of PDF can: a copy in the folder of the files chosen (the pilot's own folder, never published)
        if not path:
            return {**empty, 'ok': False, 'reason': 'failed', 'message': 'the file of Downloads could not be copied'}
    name, size = os.path.basename(path), os.path.getsize(path)
    shown = {'name': name, 'size': size}
    job.step(name, 0, 1, 'fichier')
    if size > MAX_BYTES:
        return {**empty, 'ok': False, 'reason': 'too-large', 'file': shown, 'size': size, 'cap': MAX_BYTES}
    try:
        got = parse(read_pdf(data, path))
        meta = {**shown, 'sha256': _digest(path)}
    except Refused as e:
        return {**empty, 'ok': False, 'reason': e.reason, 'file': shown, **e.extra}
    except OSError:
        return {**empty, 'ok': False, 'reason': 'failed', 'file': shown}
    res = {**empty, 'ok': True, 'file': meta, 'read': got['read'], 'sites': len(got['sites']), **{k: got[k] for k in ('unavailable', 'other', 'unreadable', 'invalid', 'unsplit', 'duplicate', 'conflict', 'edition', 'unread')}}
    if dry:
        return res
    want = args.get('file')
    if want is None:
        return {**res, 'ok': False, 'reason': 'not-shown', 'message': 'no file chosen: ask for the plan (dry) first, then pass the file to take'}
    if (want['name'], want['size'], want['sha256']) != (meta['name'], meta['size'], meta['sha256']):
        return {**res, 'ok': False, 'reason': 'changed', 'message': 'the file is not the one the plan showed: ask for the plan again'}
    out = os.path.join(data, *OUT_REL, OUT_NAME)
    root, folder = os.path.realpath(data), os.path.dirname(out)
    for n in range(1, len(OUT_REL) + 1):      # every folder that already exists on the way is checked BEFORE one is created (a link at data/local would be followed)
        step = os.path.join(data, *OUT_REL[:n])
        if os.path.lexists(step) and not regen_jobs.inside(step, root):
            return {**res, 'ok': False, 'reason': 'failed', 'message': 'unsafe path'}
    os.makedirs(folder, exist_ok=True)
    if not regen_jobs.inside(folder, root):
        return {**res, 'ok': False, 'reason': 'failed', 'message': 'unsafe path'}
    today = (ctx.get('today') or datetime.date.today()).isoformat()      # ctx['today']: a date, fixed by the test benches
    doc = {'schema': 'scoop-ono', 'version': 1, 'source': SOURCE, 'edition': got['edition'], 'readAt': today, 'file': meta,
           **{k: got[k] for k in ('read', 'unavailable', 'other', 'unreadable', 'invalid', 'unsplit', 'duplicate', 'conflict')}, 'unread': got['unread'], 'sites': got['sites']}
    if not _put(out, _body(doc)):
        return {**res, 'ok': False, 'reason': 'failed', 'message': 'the file could not be written'}
    return {**res, 'written': True, **publish(job, ctx, doc)}


def _body(doc):
    return (json.dumps(doc, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


def _put(path, body):
    """`body` written at `path` through a new file; False when it could not be. A left-over, or a link put at the .tmp name, is removed, never followed."""
    tmp = path + '.tmp'
    try:
        if os.path.lexists(tmp):
            os.remove(tmp)
        with open(tmp, 'xb') as f:      # exclusive: never opens what exists
            f.write(body)
        os.replace(tmp, path)
    except OSError:
        return False
    return True


def publish(job, ctx, doc):
    """The copy for the data repository, data/scoop/ono.json, and its commit: the list without `file` (the name, size and hash of the pilot's PDF stay at the
    workstation, as the PDF does). data/scoop/ is shared: the file already there is untrusted (bytes, bounded, never decoded). { published, commit }."""
    data = ctx['data']
    out = os.path.join(data, DATA_REL, OUT_NAME)
    root, folder = os.path.realpath(data), os.path.dirname(out)
    not_done = {'published': False, 'commit': None}
    if os.path.lexists(folder) and not regen_jobs.inside(folder, root):
        return not_done
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        return not_done
    if not regen_jobs.inside(folder, root):
        return not_done
    body = _body({k: v for k, v in doc.items() if k != 'file'})
    old = None
    if not os.path.islink(out):      # a link is never read through (a pipe behind it would hang the job); _put replaces the link itself
        try:
            with open(out, 'rb') as f:
                old = f.read(len(body) + 1)
        except (OSError, ValueError):
            pass
    if old == body:
        return {'published': True, 'commit': None}
    if not _put(out, body):
        return not_done
    done = regen_jobs.commit_outputs(ctx, getattr(job, 'author', ''), [f'{DATA_REL}/{OUT_NAME}'], f":droplet: Zones d'écopage de l'ordre d'opérations {doc['edition'] or ''} lues ({len(doc['sites'])})".replace('  ', ' '))
    if done.get('warning'):
        job.log('git: ' + done['warning'])
    return {'published': True, 'commit': done.get('commit')}


def zones(job, args, ctx):
    """Verb scoop/zones (read only): the file of the workstation as it is, bounded; { ok: true, present: false } without it. The page cleans it again."""
    out = os.path.join(ctx['data'], *OUT_REL, OUT_NAME)
    doc, why = safe_json.read(out, READ_MAX)      # the file is a file of the workstation, read as untrusted: bounded, strict, never an exception
    if why == 'missing':
        return {'ok': True, 'present': False}
    if why == 'size':
        return {'ok': True, 'present': True, 'tooLarge': True}
    if why:
        return {'ok': True, 'present': True, 'invalid': True}
    return {'ok': True, 'present': True, 'doc': doc}


VERBS = {('scoop', 'import'): (run, check), ('scoop', 'zones'): (zones, lambda a: {} if not a else None)}
