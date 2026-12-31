"""A chart that the Map opened becomes a chart of this workstation (SOG-0903, lot 2): ONE copy, in `data/local/eaip/<cycle>/` or `data/local/vac/<cycle>/`, where « Données » would have put it, so that
the same build reads and calibrates it, the same counters count it and « Superposer » is offered when the calage is found. The capped cache of the launcher keeps only what has no place there.

What the ergonomist and Sécurisation ask (14 Dec 2026):
- France (SIA) only; the path of the address has EXACTLY the form that the readers build (`Cartes/<ICAO>/<name>` of the eAIP, the atlas VAC); the name is the last segment decoded once and matches
  `EAIP_NAME` / `VAC_NAME`; the cycle is a real AIRAC date written in the address. Else: the cache, without a word. The workstation's own catalogue is NOT asked (SOG-0941, 17 Dec 2026):
  a chart the pilot opens is read although this workstation never built its base; the launcher keeps only what it downloaded itself, and nothing that the SIA redirected elsewhere (`chart_cache`);
- the copies made by a click are written down in `data/local/charts/opened.json` BEFORE the file is renamed into place, so that the listing takes them one by one: one chart never hides a package;
- the bytes are read once, `%PDF-` and 32 MiB checked on them, a temporary file that no listing reads, a rename, never an overwrite, real folders only, 1 GiB left free, and a ceiling of their own
  (CEILING): at the ceiling the click copy opened longest ago leaves (17 Dec 2026, the one decided exception to « nothing is removed from data/ »). Only a file that a click made and nobody else
  wanted since (opened.json AND copies.json, same fingerprint), never a chart of a package, a coding table or a chart the owner judged; anything unreadable: nothing is removed.
Standard library only."""
import datetime
import hashlib
import json
import os
import re
import shutil
import tempfile
import threading
import time
import urllib.parse

import aero_chart_local as L
import aero_charts as A
import aero_cycles
import chart_cache
import chart_commit
import chart_lock
import safe_json

HOST = 'www.sia.aviation-civile.gouv.fr'
DISC = r'/(?:media/)?dvd/eAIP_(\d{2})_([A-Z]{3})_(\d{4})/'
FORM_EAIP = re.compile(DISC + r'[A-Z0-9_-]{2,20}/AIRAC-(\d{4}-\d{2}-\d{2})/html/eAIP/Cartes/([A-Z0-9]{4})/([^/]+)', re.ASCII)
FORM_VAC = re.compile(DISC + r'Atlas-VAC/PDF_AIPparSSection/(VACH?)/AD/([^/]+)', re.ASCII)      # the VAC folder holds the AD-2 charts, the VACH folder the AD-3 charts (the heliports): each with its own name, never crossed
MONTHS = ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')
CEILING = 2048 * 1024 * 1024       # all the copies made by clicks, together (2 GiB since 17 Dec 2026)
BUILDS = 3          # builds tried for one burst of charts: a PDF that no reader takes is not read again and again
WAITS = 10 ** 6          # waits of RETRY seconds while another job holds the place: no limit (the ergonomist, 19 Dec 2026: a click is never given up behind a work of the launcher; the thread ends with the launcher or when nothing is left to read)
FAILS = ('local', 'charts', 'unread-failed.json')      # { schema, tool, failed: { sha256: n } }: the PDFs a reading could not take
STRIKES = 2          # a second reading absorbs a timeout or a cut; past that « Reprendre la lecture » would turn for ever on the same charts (the ergonomist, 17 Dec 2026)
MAX_FAILS = 5000          # as many as one reading takes (aero_chart_native.MAX_ORIGINALS)
MAX_FAILS_BYTES = 512 * 1024
MAX_TITLES = 200
COPIES = ('local', 'charts', 'copies.json')      # { schema, copies: { rel: [sha256, last opened] } }: the click copies that may ever leave
MAX_COPIES_BYTES = 4 * 1024 * 1024
NO_ROOM = 'no-room'
KEPT_WORDS = ('reading', NO_ROOM, 'no-place', 'no-copy', 'no-folder', 'exists', 'no-disk', 'not-pdf', 'too-large', 'list-unreadable', 'io')      # what a click says about its chart, ONE closed word (SOG-0999): `reading` (kept, a read is queued; a chart kept with nothing to read says NOTHING), or why it was not kept; the answer of the route and the page read this list, never a text
RETRY = 5
BUSY_MAX_S = 3600      # the longest cumulative wait of the thread behind a `busy` of the lock of the charts (another process holding it for good: two launchers on the same data): beyond, ONE failure, as for the other firm causes; a click asks again (Sécurisation, 20 Dec 2026)
SLOW = 30           # seconds between two asks once the place has been held for a minute (Sécurisation, 19 Dec 2026: a wait of several minutes does not read the manifest every 5 s)
PASSING = ('busy', 'too-soon', 'yielded')      # the refusals of the launcher that are only « not now »: the thread waits (as for a start held for the update of the suite: `no job starts now`); any other (`code-changed`, invalid arguments) does not pass by itself, the thread ends
_LOCK = threading.Lock()          # one copy at a time, and the list of the copies with it
_STATE = threading.Lock()
_QUEUE = {'thread': None, 'again': False}
_LAST = {}      # why the last read of the clicks did not read: { 'cause': 'no-library' }, kept in memory only (a restart forgets it: the charts then say `unread`, and opening one reads it)
REASONS = ('unreadable', 'timeout', 'output', 'path', 'unknown')      # frame/lib/pdf_cause.js REASONS
# The codes the readers count -> a closed reason of frame/lib/pdf_cause.js. NOT here, on purpose (the ergonomist, 20 Dec 2026): `original-mismatch` (the original is gone or changed between the listing and the reading: nothing is
# written down against the PDF, at the next listing the chart is not there any more) and `source-too-large` (the pass did not reach the PDF: it stays « not read yet », taken again), `source-unreadable` (a fault of the workstation, not of a chart).
REASON_OF = {'native-unreadable': 'unreadable', 'native-timeout': 'timeout', 'auto-unreadable': 'unreadable', 'auto-timeout': 'timeout', 'auto-invalid': 'output'}
# The order of the steps of a pass that can block a chart: when the readers say several codes, the reason is that of the FIRST in this order (a rule, not a choice; the ergonomist, 20 Dec 2026); a pass that fails a
# PDF and says NO code (the child was killed, the memory ran out) is `DEFAULT_REASON`: a failure always carries a closed word, never none.
ORDER = ('native-unreadable', 'native-timeout', 'auto-unreadable', 'auto-timeout', 'auto-invalid')
DEFAULT_REASON = 'unreadable'
AGAIN = ('timeout',)      # the reasons that pass: a reading too LONG is taken again, never written down against the PDF (a loaded workstation must not accuse a chart); a PDF unreadable is written down
_WANT = set()      # the charts opened since the launcher started, whose reads of older readers are to be read again: a click asks for ITS chart, never for the others (a chart read by older readers waits to be opened again)


def place(url):
    """(root, cycle, name, icao) of the place in data/local/ that the address of a chart of the SIA names, or None."""
    parts = chart_cache.split(url)
    if parts is None or parts[0] != HOST:
        return None
    path = parts[1]
    m = FORM_EAIP.fullmatch(path)
    if m:
        day, month, year, airac, folder, last = m.groups()
        root, pattern = 'eaip', L.EAIP_NAME
    else:
        m = FORM_VAC.fullmatch(path)
        if not m:
            return None
        day, month, year, atlas, last = m.groups()
        airac = folder = None
        root, pattern = 'vac', L.VACH_NAME if atlas == 'VACH' else L.VAC_NAME      # a heliport chart is kept like a VAC, in the same place (the package copies it there too)
    if month not in MONTHS:
        return None
    cycle = f'{year}-{MONTHS.index(month) + 1:02d}-{day}'
    try:
        if aero_cycles.airac_start(cycle) != cycle or (airac is not None and airac != cycle):
            return None
    except ValueError:
        return None
    name = urllib.parse.unquote(last)
    n = (pattern.fullmatch(name) or (L.DATA_NAME.fullmatch(name) if root == 'eaip' else None)) if len(name) <= L.NAME_MAX else None      # a coding table (DATA) is kept like a chart, never listed (aero_chart_local.DATA_NAME)
    if not n or (folder is not None and n.group(1) != folder) or not L.REL.fullmatch(f'{root}/{cycle}/{name}'):
        return None
    return root, cycle, name, n.group(1)


def locate(data, url):
    """The file in data/local/ that already holds the chart of this address (put there by « Données » or by a click), or None: a real file in real folders, at most 32 MiB."""
    at = place(url)
    if at is None:
        return None
    root, cycle, name, _icao = at
    chain = ('local', root, cycle)
    file = os.path.join(os.path.realpath(data), *chain, name)
    if not A._chain_ok(data, chain) or A._lstat_file(file, chart_cache.FILE_MAX) is None:
        return None
    return file


def _doc(data):
    """(files, failed) of the list of the clicks: the paths under data/local/, and { sha256: tool print } of the reads that failed. No list: empty. A list that cannot be read: (None, {})."""
    doc = L.read_list(data)
    if doc is None:
        return None, {}
    files, said = doc.get('files') or [], doc.get('failed')
    failed = {k: v for k, v in list(said.items())[:L.MAX_OPENED] if A.SHA.fullmatch(k) and isinstance(v, str) and len(v) <= 128} if isinstance(said, dict) else {}
    return {r for r in files[:L.MAX_OPENED] if isinstance(r, str) and L.REL.fullmatch(r)}, failed


def reason_in(counts):
    """The closed reason of a pass, from the codes that its readers counted [(source, code, n)]: the one of the FIRST code of ORDER that is there; DEFAULT_REASON when there is none (a failure always has a word)."""
    codes = {code for _source, code, _n in (counts or ())}
    return next((REASON_OF[code] for code in ORDER if code in codes), DEFAULT_REASON)


def marked(tool, reason):
    """What the list of the clicks keeps for a PDF that failed: the readers' print AND the closed reason, ONE value: the failure and its reason live and die together (the ergonomist, 20 Dec 2026)."""
    return f'{tool}/{reason}'


def failure_reason(failed, sha, tool):
    """The closed reason of the failure of `sha` in the list of the clicks, for THESE readers; None when it did not fail, failed for other readers, or was written down by a launcher that kept no reason (an old
    format is « not tried yet »: the chart is read once more, never « unknown reason »)."""
    value = failed.get(sha)
    if isinstance(value, str) and value.startswith(tool + '/') and value[len(tool) + 1:] in REASONS:
        return value[len(tool) + 1:]
    return None


def _write(data, parts, doc, bound):
    """A small JSON file of data/local/charts/, a temporary file then a rename. → False when it cannot be written, or would be too big to be read again."""
    base = os.path.realpath(data)
    body = json.dumps(doc, separators=(',', ':'), sort_keys=True).encode('utf-8')
    if len(body) > bound or not _folders(base, parts[:-1]):
        return False
    temp = None
    try:
        fd, temp = tempfile.mkstemp(prefix='.' + parts[-1] + '-', suffix='.tmp', dir=os.path.join(base, *parts[:-1]))
        with os.fdopen(fd, 'wb') as f:
            f.write(body)
        for attempt in range(5):      # Windows refuses the rename while another thread reads the file: tried again, as for the chart file
            try:
                os.replace(temp, os.path.join(base, *parts))
                break
            except PermissionError:
                if attempt == 4:
                    raise
                time.sleep(0.05 * (attempt + 1))
        temp = None
        return True
    except OSError:
        return False
    finally:
        _drop(temp)


def _save(data, files, failed):
    """Write the list of the clicks. → False when it cannot be written."""
    return _write(data, L.OPENED, {'schema': 1, 'files': sorted(files), 'failed': failed}, L.MAX_OPENED_BYTES)


def _small(data, parts, bound):
    """The object of a small JSON file of data/: {} when there is none, None when it is there and cannot be read whole."""
    path = os.path.join(os.path.realpath(data), *parts)
    if not os.path.lexists(path):
        return {}
    if not A._chain_ok(data, parts[:-1]) or A._lstat_file(path, bound) is None:
        return None
    try:
        doc, why = safe_json.loads(A._read_file(path, bound).decode('utf-8', 'replace'))
    except OSError:
        return None
    return None if why or not isinstance(doc, dict) else doc


def _copies(data):
    """{ rel: [sha256, last opened (seconds)] } of the click copies with a record; {} with no file; None when it cannot be read."""
    doc = _small(data, COPIES, MAX_COPIES_BYTES)
    if doc == {}:
        return {}
    if doc is None or doc.get('schema') != 1 or not isinstance(doc.get('copies'), dict):
        return None
    return {r: v for r, v in list(doc['copies'].items())[:L.MAX_OPENED] if L.REL.fullmatch(r) and isinstance(v, list) and len(v) == 2
            and isinstance(v[0], str) and A.SHA.fullmatch(v[0]) and type(v[1]) is int}


def _record(data, copies):
    return _write(data, COPIES, {'schema': 1, 'copies': copies}, MAX_COPIES_BYTES)


def _listed(data):
    """{ (root, name) } of the charts that the last complete taking of a package wrote down; None when that list is there and cannot be read."""
    import eaip_fr_package as P
    doc = _small(data, ('local', 'eaip', P.DONE_NAME), P.DONE_MAX)
    if doc is None:
        return None
    if not doc:
        return set()
    if not all(isinstance(doc.get(root), list) for root in ('eaip', 'vac')):
        return None
    return {(root, name) for root in ('eaip', 'vac') for name in doc[root] if isinstance(name, str)}


def claim(data, rels):
    """A writer other than a click wants these files (a package took them, or found them there): they are click copies no more, and an old record never makes them removable again."""
    rels = {r for r in rels if L.REL.fullmatch(r)}
    if not rels:
        return
    with _LOCK:
        copies = _copies(data)
        if copies and rels & set(copies):      # the record first: were the list not written, the file still could not leave
            _record(data, {r: v for r, v in copies.items() if r not in rels})
        opened, failed = _doc(data)
        if opened and rels & opened:
            _save(data, opened - rels, failed)


def _sha(path):
    h, size = hashlib.sha256(), 0
    try:
        with open(path, 'rb') as f:
            while block := f.read(1 << 20):
                size += len(block)
                if size > A.MAX_ORIGINAL:
                    return None
                h.update(block)
    except OSError:
        return None
    return h.hexdigest()


def judged(data):
    """The SHA-256 of the charts that carry a verdict or a hand calage of the owner (verdicts.json, and the export not delivered yet); None when one of them cannot be read whole."""
    import charts_delivery
    import charts_verdict
    own, out = charts_verdict.load(data), charts_delivery.read_export(data)
    if own['refused'] or own['dropped'] or out['refused'] or out.get('dropped'):
        return None
    return {k[0] for k in own['entries']} | {k[0] for k in out['entries']}


def protected(path, spared):
    """THE answer to « may a mass gesture remove this PDF? » (the eviction, base/purge, any gesture to come): True = it stays. `spared` = judged(data)."""
    if spared is None:
        return True
    if not spared:
        return False
    try:
        if os.path.getsize(path) > A.MAX_ORIGINAL:      # no verdict can bear on a file that no reader takes (Sécurisation, 17 Dec 2026)
            return False
    except OSError:
        return True
    sha = _sha(path)
    return sha is None or sha in spared


def _room(data, rel, size):
    """[rel] of the click copies to remove, the one opened longest ago first, so that `size` more bytes fit under CEILING and L.MAX_OPENED ([]: they fit already); None when they cannot:
    then nothing is removed, and the window of the launcher says the two counts."""
    base = os.path.realpath(data)
    have = {}
    for r in _doc(data)[0] or ():
        st = A._lstat_file(os.path.join(base, 'local', *r.split('/')), A.MAX_ORIGINAL)
        if st is not None and r != rel:
            have[r] = st.st_size
    total, count = sum(have.values()), len(have)
    fits = lambda: total + size <= CEILING and count < L.MAX_OPENED
    if fits():
        return []
    copies, listed, spared = _copies(data), _listed(data), judged(data)
    out, kept = [], 0
    if copies is not None and listed is not None and spared is not None and size <= CEILING:
        for r in sorted((r for r in have if r in copies), key=lambda r: (copies[r][1], r)):
            root, cycle, name = r.split('/')
            path = os.path.join(base, 'local', root, cycle, name)
            chart = L.EAIP_NAME.fullmatch(name) if root == 'eaip' else L.VAC_NAME.fullmatch(name) or L.VACH_NAME.fullmatch(name)
            if not chart or (root, name) in listed or not A._chain_ok(data, ('local', root, cycle)) or A._lstat_file(path, A.MAX_ORIGINAL) is None or _sha(path) != copies[r][0]:
                continue
            if protected(path, spared):
                kept += 1
                continue
            out.append(r)
            total -= have[r]
            count -= 1
            if fits():
                return out
    print(f'  cartes : plus de place pour les cartes ouvertes ({len(have)} gardées, {kept} protégées par un verdict, plafond {CEILING // (1024 * 1024)} Mio) ; rien n’est retiré.', flush=True)
    return None


def _evict(data, rels):
    """Remove these click copies, one file at a time, forget them, and say which in the window of the launcher."""
    base, gone = os.path.realpath(data), []
    for r in rels:
        try:
            os.remove(os.path.join(base, 'local', *r.split('/')))
            gone.append(r)
        except OSError:
            pass
    if not gone:
        return
    opened, failed = _doc(data)
    if opened is not None:
        _save(data, opened - set(gone), failed)
    _record(data, {r: v for r, v in (_copies(data) or {}).items() if r not in gone})
    print(f"  cartes : {len(gone)} carte(s) ouverte(s) il y a le plus longtemps retirée(s) pour faire de la place : {', '.join(r.rsplit('/', 1)[1] for r in gone)}.", flush=True)


def _mark(data, rel, sha):
    """Write `rel` down in the list of the copies made by clicks, with its record. → False when the list cannot be written."""
    opened, failed = _doc(data)
    if opened is None or not _save(data, opened | {rel}, failed):
        return False
    _record(data, {**(_copies(data) or {}), rel: [sha, int(time.time())]})
    return True


def _folders(base, parts):
    """Make the folders base/<parts> one by one, each a real folder (no link, no junction)."""
    folder = base
    for part in parts:
        folder = os.path.join(folder, part)
        try:
            if not os.path.lexists(folder):
                os.mkdir(folder)
        except OSError:
            return False
        if not A._real_dir(folder):
            return False
    return True


def _drop(path):
    if path:
        try:
            os.remove(path)
        except OSError:
            pass


def keep(data, url, copy, said=None):
    """Put the cached copy `copy` of the chart of `url` at its place in data/local/. → its path under data/local/ when the chart is there (now or already), or None (it stays in the cache;
    the closed word of why not is added to `said` (KEPT_WORDS: never a mute None when `said` is given)). A click on a chart already there renews the date of its record."""
    def no(why):
        if said is not None:
            said.append(why)
        return None
    at = place(url)
    if at is None:
        return no('no-place')
    root, cycle, name, _icao = at
    rel = f'{root}/{cycle}/{name}'
    base = os.path.realpath(data)
    with _LOCK:
        if locate(data, url) is not None:
            copies = _copies(data)
            if copies and rel in copies:
                _record(data, {**copies, rel: [copies[rel][0], int(time.time())]})
            return rel
        if copy is None:
            return no('no-copy')
        if not _folders(base, ('local', root, cycle)):
            return no('no-folder')
        folder = os.path.join(base, 'local', root, cycle)
        target = os.path.join(folder, name)
        temp = None
        try:
            if os.path.lexists(target):
                return no('exists')
            seen = A._lstat_file(copy, 1 << 62)      # a real file, whatever its size: its size is said apart (`too-large`)
            if seen is None:
                return no('no-copy')
            if seen.st_size > chart_cache.FILE_MAX:
                return no('too-large')
            if shutil.disk_usage(folder).free < chart_cache.FREE_MIN + chart_cache.FILE_MAX:
                return no('no-disk')
            with open(copy, 'rb') as f:
                body = f.read(chart_cache.FILE_MAX + 1)
            if len(body) > chart_cache.FILE_MAX:
                return no('too-large')
            if not body.startswith(b'%PDF-'):
                return no('not-pdf')
            fd, temp = tempfile.mkstemp(prefix='.opened-', suffix='.tmp', dir=folder)
            with os.fdopen(fd, 'wb') as f:
                f.write(body)
            if _doc(data)[0] is None:
                return no('list-unreadable')
            leaving = _room(data, rel, len(body))
            if leaving is None:
                return no(NO_ROOM)
            if not _mark(data, rel, hashlib.sha256(body).hexdigest()):
                return no('list-unreadable')
            if os.path.lexists(target):
                return no('exists')
            os.rename(temp, target)
            temp = None
            _evict(data, leaving)      # after the new copy passed every check and is in place
            return rel
        except OSError:
            return no('io')
        finally:
            _drop(temp)


def incomplete(kind, r):
    """A read that lacks what the Map and the page « Planches » need of its chart: the box of a page (without it a page « has not been measured » and cannot be calibrated by hand), the automatic calage and the circuits of a VAC
    (`auto`), the calage of the graticule or of the named points of a procedure chart (`iac`). Such a chart is read again when it is opened again, as a chart of older readers is."""
    return len(r['boxes']) < min(r['pages'], A.NATIVE_READ_PAGES) or kind in L.GRATICULE_KINDS and 'auto' not in r or kind in L.IAC_KINDS and 'iac' not in r


def unread(data, today=None):
    """The charts opened by a click that the current readers have not read yet, nor failed to read (their paths under data/local/)."""
    opened, failed = _doc(data)
    if opened is None or not (opened or _WANT):
        return []
    day = today or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    man = L.read_manifest(data)
    tool = L.tool_print()
    out, orphans = [], None
    for rel, _icao, kind, _title in L.listing(data, day, A.Counts()):
        if rel not in opened and rel not in _WANT:      # a chart that no click copied (put there by « Données » or the eAIP package) is wanted when the pilot opens it now (the user, 19 Dec 2026)
            continue
        f = man['files'].get(rel)
        r = man['read'].get(f['sha256']) if f else None
        good = r is not None and L.current(man, r, tool) and not (rel in _WANT and incomplete(kind, r))      # opened again: a read that lacks a box, a calage or its circuits is read again
        if good and rel in _WANT and f:      # opened now: a chart read whose plan sheet has lost its page in the chart file is put back (what the defect of 18 Dec 2026 left)
            orphans = unlisted(data, man, tool) if orphans is None else orphans
            good = f['sha256'] not in orphans
        if r is not None and not good and rel not in _WANT:      # read by older readers: served as it is, read again when it is opened again (`after`)
            continue
        if not (f and (failure_reason(failed, f['sha256'], tool) is not None or good)):
            out.append(rel)
    return out


def on_disk_unread(data, today, man):
    """The charts of this workstation that no reader has read, by any way they came (a click, « Données », the eAIP package), and those read by the CURRENT readers but without what the Map needs of them
    (`incomplete`: the box of a page, the automatic calage and the circuits of a VAC, the calage of a procedure chart: a build that was stopped leaves such reads, and a VAC without them has no hand and no
    track): their paths under data/local/. A chart read by OLDER readers stays for « Mettre à jour » and for its own opening."""
    root, out, tool = os.path.realpath(data), [], L.tool_print()
    orphans = unlisted(data, man, tool)
    for rel, _icao, kind, _title in L.listing(data, today, A.Counts()):
        f = man['files'].get(rel)
        st = A._lstat_file(L.path_of(data, rel, root), A.MAX_ORIGINAL) if f else None
        r = man['read'].get(f['sha256']) if f is not None and st is not None and f['size'] == st.st_size and f['mtime'] == st.st_mtime_ns else None
        if r is None or L.current(man, r, tool) and incomplete(kind, r) or f is not None and f['sha256'] in orphans:
            out.append(rel)
    return out


def unlisted(data, man, tool):
    """The PDFs that the file of local sources says READ (by the readers of today) and that the chart file does not list as it should: those whose chart file holds the plan sheet of a page and NOT the page (what the
    defect of 18 Dec 2026 left: the sheet wrote over its page), and those it lists NOT AT ALL (the pages were refused after a long reading, or the file was removed). Such a chart is not read again: its pages are derived again
    from the read the manifest keeps (`add`). Everything the manifest says read when the chart file is refused in its content (it is put aside at the next write); nothing when it cannot be read at all (a disk error: the check before the reading says it)."""
    try:
        target = os.path.join(os.path.realpath(data), *A.FOLDER, A.NAME)
        try:
            keys = {A.PLAN.key_of(e) for e in A.parse(A._read_file(target, A.MAX_FILE))['pages']} if A._lstat_file(target, A.MAX_FILE) is not None else set()
        except A.Refused:
            keys = set()      # a chart file whose content is refused lists nothing: the next write puts it aside and makes the pages again from the reads
    except OSError:
        return set()
    listed = {k[0] for k in keys}
    return {k[0] for k in keys if len(k) == 3 and k[:2] not in keys} | {s for s, r in man['read'].items() if s not in listed and L.current(man, r, tool)}


def chart_file_state(data):
    """'absent' | 'ok' | 'refused' (the CONTENT is refused: `parse`) | 'io' (not a plain file, over the bound, a read that fails: not a refusal of the content). Said before a long reading that could not be written."""
    target = os.path.join(os.path.realpath(data), *A.FOLDER, A.NAME)
    if not A._chain_ok(data, A.FOLDER):
        return 'io'
    if not os.path.lexists(target):
        return 'absent'
    try:
        if A._lstat_file(target, A.MAX_FILE) is None:
            return 'io'
        A.parse(A._read_file(target, A.MAX_FILE))
        return 'ok'
    except A.Refused:
        return 'refused'
    except OSError:
        return 'io'


def add(data, reader, auto, cancelled=None, now=None, iac=None, again=None, forgive=True):
    """The job `base/charts-build { kept: true }`: read the unread charts of the clicks and ADD their entries to the chart file; no other entry is erased or computed again (a read of the whole is
    « Lire les cartes »). A PDF that no reader takes is noted (its hash and the readers) and not asked again by a click. `forgive=False` (the automatic read of the opening of a card, `again` a sha256): the failures are NOT forgotten, and a chart that
    already failed STRIKES times is not read (`added: 0`), it waits for a gesture. → { ok, added, failed } | { ok: False, reason } | { ok: False, cancelled }."""
    counts = A.Counts()
    stamp = A._stamp(now)
    man, tool = L.read_manifest(data), L.tool_print()
    note = {'aside': [], 'why': None}      # what the writers say: the files put aside, the closed reason of a write that did not happen
    folder = os.path.join(os.path.realpath(data), *A.FOLDER)
    states = {'local-sources.json': L.manifest_state(data), A.NAME: chart_file_state(data)}      # said at once, before a long reading that could not be written (and would be lost)
    if 'io' in states.values():      # a disk error, a folder that is not a folder: nothing is put aside (only a refusal of the CONTENT is)
        return {'ok': False, 'reason': 'disk'}
    if any(v == 'refused' and not L.aside_room(folder, n) for n, v in states.items()):      # the third refusal of a file that this launcher wrote is a defect of the suite: nothing more is written, the pilot is told
        return {'ok': False, 'reason': 'aside-full', 'cause': 'aside-full', 'limit': L.ASIDE_LIMIT}
    force = set()
    if isinstance(again, str) and not forgive and fails(data).get(again, 0) >= STRIKES:      # an automatic read never gives a failed chart its chance again: a gesture does
        return {'ok': True, 'added': 0, 'failed': 0}
    if again is True:      # « read the charts opened again »: the failures of the clicks are forgotten first, so that they are asked again
        _forgive(data, set(fails(data)) | set(_doc(data)[1]))
    rels = set(unread(data, stamp[:10]))
    if again is True:      # « Lire ces cartes »: EVERY chart of the disk that no current reader has read, whoever put it there (the list of the page names them all; the user, 19 Dec 2026: « terminé — 0 »)
        rels |= set(on_disk_unread(data, stamp[:10], man))
    if isinstance(again, str):      # « read THIS chart again » (a page of « Planches » opened, « Réessayer »): what a click does, without the address (the ergonomist, 19 Dec 2026)
        if forgive:
            _forgive(data, {again})
        for rel, *_ in L.listing(data, stamp[:10], A.Counts()):
            f = man['files'].get(rel)
            if f and f['sha256'] == again:
                force.add(again)
                rels.add(rel)
    if states[A.NAME] in ('refused', 'absent'):      # a chart file put aside (or never made): the pages of EVERY chart the manifest says read are made again from its reads, nothing is read
        rels |= {rel for rel, f in man['files'].items() if f['sha256'] in unlisted(data, man, tool)}
    if not rels:
        folders = A.Counts()
        L.listing(data, stamp[:10], folders)
        if folders.rows.get(('local', 'source-unreadable')):      # a folder of the charts that cannot be listed (a fault of the workstation, not of a chart): nothing to read AND something unseen: the job FAILS with its word, no card is accused
            return {'ok': False, 'reason': 'source-unreadable'}
        return {'ok': True, 'added': 0, 'failed': 0}
    rows, files = L.scan(data, stamp[:10], man, counts)
    mine = {r: files[r] for r in rels if r in files}
    want_sha = {v['sha256'] for v in mine.values()}
    rows = [r for r in rows if r[0] in want_sha]
    paths = {r[0]: r[4] for r in rows}
    # The age of the readers is kept PER CHART: a chart read by older readers is read again, as if it were new (the user, 19 Dec 2026), and the others are not touched. A read made here carries the print of today when
    # the file's own is another one (`current`); the file's print stays until the next read of the whole.
    kinds = {r[0]: r[2] for r in rows}
    again = {s for s in paths if s in man['read'] and (s in force or not L.current(man, man['read'][s], tool) or incomplete(kinds[s], man['read'][s]))}      # the charts to read again: their pages are replaced in the chart file
    read = {s: r for s, r in man['read'].items() if s not in again and L.current(man, r, tool)}
    older = bool(man['read']) and man['tool'] != tool      # some reads of the file are of older readers: the new ones carry their own print, the file keeps its own
    own = {'tool': tool} if older else {}
    stopped, got, partial_auto, unable, no_library, dead = False, {}, {}, False, False, set()
    try:
        fresh = {s: p for s, p in paths.items() if s not in read}
        got = (reader(fresh, cancelled) or {}) if fresh else {}
        unable = any(code == 'native-unavailable' for _source, code, _n in got.get('counts', ()))
        for s in fresh:
            r = L.stored(s, got)
            if r is not None:
                read[s] = {**r, **own}
        vacs = {r[0]: r[4] for r in rows if r[2] in L.GRATICULE_KINDS and r[0] in read and 'auto' not in read[r[0]]}      # a VAC is a VAC: the VAC of the eAIP is calibrated and read for its hands like the one of the atlas
        if vacs:
            asked = auto(vacs, cancelled)
            partial_auto = asked[0] or {}
            codes = {code for _source, code, _n in (asked[1] if len(asked) > 1 else ())}
            no_library = 'auto-unavailable' in codes      # the PDF library of the VAC reader is missing: said, the chart stays to be read again
            if not no_library and not codes & {'auto-timeout', 'original-mismatch', 'source-too-large', 'source-unreadable'}:      # a PDF the native reader read and the automatic one did NOT (it failed, not « too long »: that one is taken again): `unreadable` page by page
                dead = {s for s in vacs if s not in partial_auto}
        todo = A.iac_todo(data, rows, read) if iac is not None else {}
        if todo:
            try:
                fitted = iac(todo, cancelled)[0] or {}
            except A.Cancelled as e:      # its own handler: the partial of the approach charts is never taken for the one of the VACs below
                stopped = True
                fitted = e.partial[0] if isinstance(e.partial, tuple) and len(e.partial) == 2 else {}
            for s, v in fitted.items():
                if s in todo:
                    read[s] = {**read[s], 'iac': v}
    except A.Cancelled as e:
        stopped = True
        got = e.partial if isinstance(e.partial, dict) else got
        partial_auto = e.partial[0] if isinstance(e.partial, tuple) and len(e.partial) == 2 else partial_auto
    for s, pages in partial_auto.items():
        if s in paths and s in read:
            read[s] = {**read[s], 'auto': pages, 'circuitReading': L.epoch_of(pages) or 0}
    final = set() if stopped else strike_auto(data, tool, dead, set(partial_auto) & set(paths))      # the PDFs whose automatic reading failed STRIKES times: their pages say `unreadable`
    done = {s: read[s] for s in paths if s in read}
    delta = {s: r for s, r in read.items() if man['read'].get(s) != r}      # what this pass READ or completed: the reads of older readers that it did not read again, and everything another writer wrote since the start, stay as they are in the file
    try:
        with chart_lock.hold(data):      # ONE lock for the chart file and the manifest (20 Dec 2026): both are written from the state of NOW, never from the copy taken at the start of a long reading
            appended = not done or _append(data, [r for r in rows if r[0] in done], done, got, counts, now, sum(1 for r in mine if r not in man['files']), again & set(done), note, final)      # False: the pages were refused, the reads stay (below)
            written = chart_commit.update_manifest(data, mine, delta, tool, note)
    except chart_lock.LockRefused as e:      # `busy`: another writer holds it for more than ten seconds; nothing is written, the next pass reads again
        return {'ok': False, 'reason': e.reason}
    if not written:      # the reads could not be kept: said (a disk error, or the third refusal of the file), never an « ok »
        return {'ok': False, 'reason': note['why'] or 'disk', **({'cause': 'aside-full', 'limit': L.ASIDE_LIMIT} if note['why'] == 'aside-full' else {})}
    if not appended:      # the reads are kept in the file of local sources (valid, read back); the chart file is left as it is; the next pass derives the pages again from them (`unlisted`)
        return {'ok': False, 'reason': note['why'] or 'chart-file-kept', 'kept': len(done), **({'cause': 'aside-full', 'limit': L.ASIDE_LIMIT} if note['why'] == 'aside-full' else {})}
    if stopped:
        return {'ok': False, 'cancelled': True}
    failed = [s for s in paths if s not in read and os.path.lexists(paths[s])]      # an original that is gone (removed during the pass) is no failure: the next listing has not the chart any more
    if unable and failed and not done:      # nothing could be read: said, never a mute « ok »; nothing is noted against the PDF
        _LAST['cause'] = 'no-library'
        return {'ok': False, 'reason': 'read-failed', 'cause': 'no-library'}
    _WANT.difference_update(rels)      # asked once: a chart still incomplete waits for the next click, it is not read again and again
    if no_library:
        _LAST['cause'] = 'no-library'
    elif done:
        _LAST.clear()
    reason = reason_in(got.get('counts'))      # ONE closed word for the pass (the first step that blocked, in the order of ORDER): every failure carries one, never none
    if {code for _source, code, _n in (got.get('counts') or ())} & {'source-too-large', 'source-unreadable'}:
        failed = []      # a pass that did not reach the PDF, or whose folder failed, accuses no chart and says nothing of any: the chart stays « not read yet » and the next pass takes it
    if failed and not unable:      # a missing library is not the fault of the PDF
        noted = failed if reason not in AGAIN else []      # written down against a PDF: not a reading too long (taken again)
        if noted:
            with _LOCK:
                opened, said = _doc(data)
                if opened is not None:
                    _save(data, opened, dict(list({**said, **{s: marked(tool, reason) for s in noted}}.items())[-MAX_FAILS:]))
    pages = sum(done[s]['pages'] for s in final if s in done and type(done[s].get('pages')) is int)      # the pages of a chart READ whose automatic reading failed STRIKES times: counted by the job, never by a subtraction (the end sentence of the job says them: « 2 pages non lues »)
    return {'ok': True, 'added': len(done), 'failed': len(failed), **({'reason': reason} if failed else {}), **({'unreadPages': pages} if pages else {}), **({'aside': note['aside']} if note['aside'] else {})}      # `aside`: the files put aside by this job (closed names), said once by the frame


def strike_auto(data, tool, dead, healthy):
    """The automatic reader failed on the PDFs `dead` (the native reader had read them): each failure is COUNTED, with the reason `unreadable`, and the ones that reached STRIKES are returned: their pages say `unreadable` and
    the chart is not asked again by an opening (the ergonomist, 21 Dec 2026). WHY a number and why STRIKES (two): the failure of a reader can be passing (a loaded workstation, a library that failed once), so the chart is
    tried a second time, never a third; past it the page is final until a gesture (`_forgive`) or other readers (the print of the readers is part of the file). `healthy`: the PDFs the reader took this time, their count ends."""
    if not dead and not healthy:
        return set()
    with _LOCK:
        known, why = _fails_doc(data)
        new, told = {s: n for s, n in known.items() if s not in healthy}, {s: r for s, r in why.items() if s not in healthy}
        for s in dead:
            new[s] = min(new.get(s, 0) + 1 if s in told else 1, STRIKES)
            told[s] = 'unreadable'
        if (new, told) != (known, why):
            _write_fails(data, new, told)
        final = {s for s in dead if new[s] >= STRIKES}
        opened, said = _doc(data)
        if final and opened is not None:
            _save(data, opened, dict(list({**said, **{s: marked(tool, 'unreadable') for s in final}}.items())[-MAX_FAILS:]))      # the list of the clicks does not offer it to the next pass
    return final


def _forgive(data, shas):
    """Forget the failures of these PDFs (the two lists that count them): a gesture of the pilot gives them their whole chance again, they do not stay off the count for ever after two failures."""
    shas = set(shas)
    if not shas:
        return
    with _LOCK:
        known, why = _fails_doc(data)
        if shas & set(known):
            _write_fails(data, {k: v for k, v in known.items() if k not in shas}, {k: v for k, v in why.items() if k not in shas})
        opened, said = _doc(data)
        if opened is not None and shas & set(said):
            _save(data, opened, {k: v for k, v in said.items() if k not in shas})


def _append(data, rows, read, got, counts, now, new_files, replace=frozenset(), note=None, dead=()):
    """Add the pages of `rows` to the chart file (made when there is none); a page already listed keeps what it says, only a missing calage is filled. False: the file there cannot be read, or the
    new one would be refused: it is left as it is. A file there whose CONTENT is refused is put aside (`L.aside`), never erased, and the pages are made again (`note['aside']`; `note['why']`: the closed reason)."""
    note = note if note is not None else {}
    folder = os.path.join(os.path.realpath(data), *A.FOLDER)
    target = os.path.join(folder, A.NAME)
    if not _folders(os.path.realpath(data), A.FOLDER):
        return False
    old, refused = None, False
    if os.path.lexists(target):
        try:
            if A._lstat_file(target, A.MAX_FILE) is None:
                note['why'] = 'disk'
                return False
            old = A.parse(A._read_file(target, A.MAX_FILE))
        except A.Refused:
            refused = True      # the content is refused: the pages are made again from the reads, the old file is put aside below
        except OSError:
            note['why'] = 'disk'
            return False
    frames, native, geometry = {}, dict(got.get('native') or {}), dict(got.get('geometry') or {})
    for s, r in read.items():
        kept = L.restored(s, r)
        native.update(kept['native'])
        geometry.update(kept['geometry'])
    local = A.framed(L.entries(rows, read, frames), frames, geometry)
    for e in local:
        if e['sha256'] in dead and e['georef'] is None and 'why' not in e and 'drawing' not in e:
            e['why'] = 'unreadable'      # the automatic reader failed on this PDF: each page says ITS cause (a closed word of the screen), and the chart is no more « incomplete » to be read again at every opening
    derived = A.merge([], [], native, counts, local)
    A.sized(data, list(derived.values()), None, {r[0]: r[4] for r in rows})
    pages = {A.PLAN.key_of(e): dict(e) for e in old['pages']} if old else {}      # a page and its plan sheet are two entries (key_of): by (sha, page) alone the sheet wrote over its page, then took the calage of the page (SOG-0947, 18 Dec 2026)
    added = 0
    for key, e in derived.items():
        if key in pages and key[0] in replace:      # a chart read AGAIN by today's readers: its pages are the new ones, but a calage that the new attempt does not find stays (the file never loses one)
            kept = pages[key]
            pages[key] = {**e, 'georef': kept['georef'], **({'confirmed': kept['confirmed']} if e['georef'] is None and 'confirmed' in kept else {})} if e['georef'] is None and kept['georef'] is not None else e
        elif key not in pages:
            pages[key] = e
            added += 1
        elif pages[key]['georef'] is None and e['georef'] is not None:
            pages[key]['georef'] = e['georef']
            pages[key].pop('why', None)
            if 'confirmed' in e:
                pages[key]['confirmed'] = e['confirmed']
            if 'bytes' in e:
                pages[key]['bytes'] = e['bytes']
    if old:
        inputs = dict(old['inputs'])
        had = inputs.get('local') or {'present': False, 'files': 0, 'entries': 0, 'listed': 0}
        inputs['local'] = {'present': True, 'files': had['files'] + new_files, 'entries': had['entries'] + added, **({'listed': had['listed'] + new_files} if 'listed' in had else {})}
    else:
        none = {'present': False, 'entries': 0, 'size': 0, 'mtime': 0}
        inputs = {'catalogue': dict(none), 'review': dict(none), 'native': {'present': bool(native), 'pdfs': len({k[0] for k in native}), 'pages': len(native)},
                  'local': {'present': True, 'files': new_files, 'entries': added, 'listed': new_files},
                  'previous': {'present': False, 'entries': 0, 'kept_stale': 0, 'retired': 0, 'refused': False}}
    doc = {'schema': A.SCHEMA, 'built': A._stamp(now), 'builder': A.BUILDER, 'nativeReadPages': A.NATIVE_READ_PAGES, 'inputs': inputs, 'refused': old['refused'] if old else counts.listing(),
           'pages': sorted(pages.values(), key=A.PLAN.order_of)}      # the order of the file (a page before its plan sheet): the one `parse` demands, not (aerodrome, sha, page) alone
    temp = None
    try:
        raw = A.serialise(doc)
        A.parse(raw)
        fd, temp = tempfile.mkstemp(prefix='.pages-', suffix='.tmp', dir=folder)
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
        dest = None
        if refused:      # the order: the new file is ready and read back (`parse` above); the old one is put aside; the new one takes its place; if that fails, the old one comes back
            dest, why = L.aside(folder, A.NAME)
            if why:
                note['why'] = why
                return False
        if A._replace(temp, target, None):
            temp = None
            if dest:
                note.setdefault('aside', []).append('pages')
            return True
        if dest:
            L.unaside(dest, folder, A.NAME)
        note['why'] = 'disk'
        return False
    except A.Refused:
        return False      # the NEW file would be refused: the old one is left as it is
    except OSError:
        note['why'] = 'disk'
        return False
    finally:
        _drop(temp)


def _fails_doc(data):
    """({ sha256: n }, { sha256: reason }) of the file of the failures, every key validated; ({}, {}) for another fingerprint of the readers or a file that is not exactly this one. A count with no reason beside it
    is kept here (so that it is rewritten), and left out by `fails`."""
    path = os.path.join(os.path.realpath(data), *FAILS)
    if not A._chain_ok(data, FAILS[:-1]) or A._lstat_file(path, MAX_FAILS_BYTES) is None:
        return {}, {}
    try:
        doc, why = safe_json.loads(A._read_file(path, MAX_FAILS_BYTES).decode('utf-8', 'replace'))
    except OSError:
        return {}, {}
    told = None if why or not isinstance(doc, dict) or doc.get('schema') != 1 or doc.get('tool') != L.tool_print() else doc.get('failed')
    if not isinstance(told, dict):
        return {}, {}
    counts = {s: n for s, n in list(told.items())[:MAX_FAILS] if A.SHA.fullmatch(s) and type(n) is int and 1 <= n <= STRIKES}
    why = doc.get('reasons') if isinstance(doc.get('reasons'), dict) else {}
    return counts, {s: r for s, r in why.items() if s in counts and r in REASONS}


def fails(data):
    """{ sha256: n } of the PDFs that the CURRENT readers could not take, each WITH its reason (the failure and its reason live and die together); {} for another fingerprint of the readers or a file that is not
    exactly this one. A failure written down without a reason (the old format) is « not tried yet »: it is not here, the chart is read once more (the ergonomist, 20 Dec 2026)."""
    counts, why = _fails_doc(data)
    return {s: n for s, n in counts.items() if s in why}


def fail_reasons(data):
    """{ sha256: reason } of the failures of `fails`: a closed word of frame/lib/pdf_cause.js, never a text of a reader."""
    return _fails_doc(data)[1]


def _write_fails(data, counts, why):
    """The file of the failures, from `counts` and `why` (the last MAX_FAILS; the reasons of those only: past the bound both are forgotten, the chart is tried again at its next request)."""
    kept = dict(list(counts.items())[-MAX_FAILS:])
    _write(data, FAILS, {'schema': 1, 'tool': L.tool_print(), 'failed': kept, 'reasons': {s: r for s, r in why.items() if s in kept}}, MAX_FAILS_BYTES)


def _witness(data, originals):
    """{ sha256: path } of ONE chart, not among `originals`, that the current readers have already read and that is still the same file: the largest, the closest to a real load. {} when none."""
    man, tool, root = L.read_manifest(data), L.tool_print(), os.path.realpath(data)
    known = []
    for rel, f in man['files'].items():
        if f['sha256'] in man['read'] and f['sha256'] not in originals and L.current(man, man['read'][f['sha256']], tool):
            st = A._lstat_file(L.path_of(data, rel, root), A.MAX_ORIGINAL)
            if st is not None and st.st_size == f['size']:
                known.append((f['size'], f['sha256'], L.path_of(data, rel, root)))
    return {max(known)[1]: max(known)[2]} if known else {}


def note(data, originals, got, again=None):
    """One pass of the reader over `originals` ({ sha256: path }): a PDF it gave nothing for is counted, one it read is forgotten. A fault is the PDF's only when the reader is SHOWN to work: a
    pass that reads none counts nothing unless `again(witness)` reads a chart already read before (a broken station must not write every chart off: the Mac of 17 Dec 2026, Sécurisation).
    Nothing is counted either when the reader could not run (no library); a stopped pass, a reader not started and a disk error raise before this. Never an exception towards the reading."""
    if any(code == 'native-unavailable' for _source, code, _n in got.get('counts', ())):
        return
    read = got.get('pages') or {}
    if originals and not any(s in read for s in originals):
        try:
            witness = _witness(data, originals)
            if not witness or again is None or not set(witness) <= set((again(witness) or {}).get('pages') or {}):
                return
        except Exception:  # noqa: BLE001  (no proof that the reader works: nothing is counted)
            return
    reason = reason_in(got.get('counts'))
    gone = {s for s in originals if not os.path.lexists(originals[s])}      # an original that is gone is no failure of its chart: nothing is written down, the next listing has not the chart any more
    skipped = {code for _source, code, _n in got.get('counts', ())} & {'source-too-large', 'source-unreadable'}      # the pass did not reach the PDF, or the folder is the fault: no chart is accused
    with _LOCK:
        known, why = _fails_doc(data)
        new, told = dict(known), dict(why)
        for sha in sorted(originals)[:MAX_FAILS]:
            if sha in read:
                new.pop(sha, None)
                told.pop(sha, None)
            elif sha in gone or skipped or reason in AGAIN:      # taken again: a reading too long, or a pass that did not reach the PDF, writes nothing down against it
                continue
            else:
                new[sha] = min(new.get(sha, 0) + 1 if sha in told else 1, STRIKES)      # a failure of an old format (no reason) starts again: « not tried yet »
                told[sha] = reason
        if (new, told) != (known, why):
            _write_fails(data, new, told)


def unread_files(data, today):
    """The charts of this workstation that no current reader has read, ONE list for the card of the Map, the page « Planches » and the line of « Données » (the ergonomist, 19 Dec 2026): ([{ icao, kind, cycle, why }], cut).
    `why`, a closed list: `reading` (a read of the clicks is queued or under way), `no-library` (the last read found no PDF library), `failed` (the same PDF failed STRIKES times), `unread` (a file that came another
    way than a click, or whose failure was forgotten at the restart). A chart read by older readers is NOT here: it is read and served, counted `stale`, and read again when it is opened again. No path, no file name."""
    man, root = L.read_manifest(data), os.path.realpath(data)
    told = fail_reasons(data)
    gone = {s for s, n in fails(data).items() if n >= STRIKES}
    waiting = _QUEUE['thread'] is not None
    wanted = set(unread(data, today)) if waiting else set()
    out, cut = [], 0
    for rel, icao, kind, _title in L.listing(data, today, A.Counts()):
        f = man['files'].get(rel)
        st = A._lstat_file(L.path_of(data, rel, root), A.MAX_ORIGINAL) if f else None
        r = man['read'].get(f['sha256']) if st is not None and f['size'] == st.st_size and f['mtime'] == st.st_mtime_ns else None
        if r is not None:
            continue
        why = 'failed' if f and f['sha256'] in gone else 'reading' if rel in wanted else 'no-library' if _LAST.get('cause') == 'no-library' else 'unread'
        if len(out) >= L.MAX_STATE_AERODROMES:
            cut += 1
            continue
        line = {'icao': icao, 'kind': kind, 'cycle': rel.split('/')[1], 'why': why}
        if why == 'failed' and told.get(f['sha256']) in REASONS:
            line['reason'] = told[f['sha256']]      # a closed word of frame/lib/pdf_cause.js, never a text of a reader, written with the failure
        out.append(line)
    return out, cut


def state(data, today):
    """`aero_chart_local.state` without the charts that no reading took: after STRIKES failed readings (same PDF, same readers) a chart leaves the count of the charts to read and is named in
    `unreadable` ({ ICAO: [title] }); `unreadAt` names, the same way, the charts still to be read, so that a card says WHICH one. Here and not in the module of the readers: a change there makes
    every workstation read all its charts again."""
    got = L.state(data, today)
    got['unreadable'], got['unreadAt'] = {}, {}
    got['unread'], got['unreadCut'] = unread_files(data, today) if got.get('ok') else ([], 0)
    gone = {s for s, n in fails(data).items() if n >= STRIKES}
    if not got.get('ok') or not gone and 'unread' not in got['aerodromes'].values():
        return got
    man = L.read_manifest(data)
    same, root = man['tool'] == L.tool_print(), os.path.realpath(data)
    by, out, todo, atlas = {}, {}, {}, 0
    for rel, icao, _kind, title in L.listing(data, today, A.Counts()):
        f = man['files'].get(rel)
        st = A._lstat_file(L.path_of(data, rel, root), A.MAX_ORIGINAL) if f else None
        mine = st is not None and f['size'] == st.st_size and f['mtime'] == st.st_mtime_ns
        read = man['read'].get(f['sha256']) if mine else None
        if mine and read is None and f['sha256'] in gone:
            out.setdefault(icao, []).append(title)
            atlas += _kind == 'VAC' and rel.startswith('vac/')
        else:
            by.setdefault(icao, []).append('unread' if read is None else 'read' if same else 'stale')
            if read is None:
                todo.setdefault(icao, []).append(title)
    got['onDisk'] -= sum(len(v) for v in out.values())
    got['vac'] = max(0, got['vac'] - atlas)
    got['complete'] = got['onDisk'] > 0 and got['read'] == got['onDisk']
    for icao in out:
        if icao in got['aerodromes']:
            v = by.get(icao, [])
            got['aerodromes'][icao] = 'unread' if 'unread' in v else 'stale' if 'stale' in v else 'read'
    got['unreadable'], got['unreadAt'] = ({k: v[:MAX_TITLES] for k, v in sorted(named.items())[:L.MAX_STATE_AERODROMES]} for named in (out, todo))
    return got


def queue(data, jobs, sleep=time.sleep):
    """Ask for the reading of the opened charts in the background: one thread and one launcher job whatever the number of clicks. `jobs()` gives the launcher's jobs; the job is the launcher's own
    (`auto`: it gives way to any gesture of the pilot), and it is asked again while an opened chart is unread, within BUILDS builds."""
    with _STATE:
        _QUEUE['again'] = True
        if _QUEUE['thread'] is None:
            _QUEUE['thread'] = threading.Thread(target=_run, args=(data, jobs, sleep), daemon=True)
            _QUEUE['thread'].start()


def _run(data, jobs, sleep):
    builds = waits = 0
    busy_s = 0
    try:
        while True:
            left = bool(unread(data))
            with _STATE:
                if _QUEUE['again']:      # a new click: its chart has its own tries
                    _QUEUE['again'], builds, waits, busy_s = False, 0, 0, 0
                if not left or builds >= BUILDS or waits >= WAITS:
                    _QUEUE['thread'] = None
                    return
            r = jobs().start('base', 'charts-build', {'kept': True}, auto=True)
            if not r.get('ok'):
                if r.get('reason') not in PASSING and not str(r.get('message')).startswith('no job starts now'):
                    builds = BUILDS      # nothing changes until the launcher is restarted or the arguments mended: ending, never asking for ever; a new click asks again
                    continue
                waits += 1
                sleep(RETRY if waits * RETRY <= 60 else SLOW)
                continue
            builds += 1
            while (seen := jobs().view(r['job'])).get('state') == 'running':
                sleep(2)
            if (seen.get('result') or {}).get('reason') == 'busy':      # the lock of the charts was held by another writer for ten seconds (`chart_lock`): only « not now », asked again with the same wait as any other, never at every step, and not counted as a try
                builds, waits = builds - 1, waits + 1
                nap = RETRY if waits * RETRY <= 60 else SLOW
                busy_s += nap
                if busy_s > BUSY_MAX_S:      # held for good by something else: one failure, not a job every 30 s for ever
                    builds = BUILDS
                else:
                    sleep(nap)
            elif (seen.get('result') or {}).get('reason') in ('read-failed', 'chart-file-kept', 'aside-full', 'disk'):
                builds = BUILDS      # asking again would fail the same way (a file the reader refuses stays so until it is mended): ONE failure, not one per try; a new click asks again
    except Exception:  # noqa: BLE001  (a background convenience: « Lire les cartes » of the Data screen remains)
        with _STATE:
            _QUEUE['thread'] = None


def after(data, jobs):
    """What chart_cache.post does with a chart it answers: give it its place in data/local/ (the entry of the cache is then removed) and have it read. → ONE closed word of KEPT_WORDS: 'reading' (a read is
    queued), None (in place, nothing to read: already read), or why it was not kept ('no-place': the address has none in data/local/, 'no-room', 'no-copy', …); never a text. Never `later`: a chart opened is read at once by the readers of today, whatever the age of the others (the user, 19 Dec 2026).
    Never an exception towards the answer."""
    def then(url, copy):
        try:
            said = []
            rel = keep(data, url, copy, said)
            if not rel:
                return said[0] if said else 'io'
            _drop(copy)
            _WANT.add(rel)      # opened (again): a read of older readers is read again, as if it were new
            if rel in unread(data):
                queue(data, jobs)
                return 'reading'
        except (OSError, ValueError):
            return 'io'
    return then
