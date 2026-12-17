"""A chart that the Map opened becomes a chart of this workstation (SOG-0903, lot 2): ONE copy, in `data/local/eaip/<cycle>/` or `data/local/vac/<cycle>/`, where « Données » would have put it, so that
the same build reads and calibrates it, the same counters count it and « Superposer » is offered when the calage is found. The capped cache of the launcher keeps only what has no place there.

What the ergonomist and Sécurisation ask (14 Dec 2026):
- France (SIA) only; the path of the address has EXACTLY the form that the readers build (`Cartes/<ICAO>/<name>` of the eAIP, the atlas VAC); the name is the last segment decoded once and matches
  `EAIP_NAME` / `VAC_NAME`; the cycle is a real AIRAC date written in the address. Else: the cache, without a word. The workstation's own catalogue is NOT asked (SOG-0941, 17 Dec 2026):
  a chart the pilot opens is read although this workstation never built its base; the launcher keeps only what it downloaded itself, and nothing that the SIA redirected elsewhere (`chart_cache`);
- the copies made by a click are written down in `data/local/charts/opened.json` BEFORE the file is renamed into place, so that the listing takes them one by one: one chart never hides a package;
- the bytes are read once, `%PDF-` and 32 MiB checked on them, a temporary file that no listing reads, a rename, never an overwrite, real folders only, 1 GiB left free, and a ceiling of their own
  (CEILING): at the ceiling nothing more is copied, nothing is ever removed from data/.
Standard library only."""
import datetime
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
import safe_json

HOST = 'www.sia.aviation-civile.gouv.fr'
DISC = r'/(?:media/)?dvd/eAIP_(\d{2})_([A-Z]{3})_(\d{4})/'
FORM_EAIP = re.compile(DISC + r'[A-Z0-9_-]{2,20}/AIRAC-(\d{4}-\d{2}-\d{2})/html/eAIP/Cartes/([A-Z0-9]{4})/([^/]+)', re.ASCII)
FORM_VAC = re.compile(DISC + r'Atlas-VAC/PDF_AIPparSSection/VAC/AD/([^/]+)', re.ASCII)
MONTHS = ('JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC')
CEILING = 2048 * 1024 * 1024       # all the copies made by clicks, together (2 GiB since 17 Dec 2026)
BUILDS = 3          # builds tried for one burst of charts: a PDF that no reader takes is not read again and again
WAITS = 60          # waits of RETRY seconds while another job holds the place
FAILS = ('local', 'charts', 'unread-failed.json')      # { schema, tool, failed: { sha256: n } }: the PDFs a reading could not take
STRIKES = 2          # a second reading absorbs a timeout or a cut; past that « Reprendre la lecture » would turn for ever on the same charts (the ergonomist, 17 Dec 2026)
MAX_FAILS = 5000          # as many as one reading takes (aero_chart_native.MAX_ORIGINALS)
MAX_FAILS_BYTES = 512 * 1024
MAX_TITLES = 200
RETRY = 15
_LOCK = threading.Lock()          # one copy at a time, and the list of the copies with it
_STATE = threading.Lock()
_QUEUE = {'thread': None, 'again': False}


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
        day, month, year, last = m.groups()
        airac = folder = None
        root, pattern = 'vac', L.VAC_NAME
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


def _save(data, files, failed):
    """Write the list of the clicks, a temporary file then a rename. → False when it cannot be written, or would be too big to be read again."""
    base = os.path.realpath(data)
    body = json.dumps({'schema': 1, 'files': sorted(files), 'failed': failed}, separators=(',', ':'), sort_keys=True).encode('utf-8')
    if len(body) > L.MAX_OPENED_BYTES:
        return False
    if not _folders(base, L.OPENED[:-1]):
        return False
    temp = None
    try:
        fd, temp = tempfile.mkstemp(prefix='.opened-', suffix='.tmp', dir=os.path.join(base, *L.OPENED[:-1]))
        with os.fdopen(fd, 'wb') as f:
            f.write(body)
        for attempt in range(5):      # Windows refuses the rename while another thread reads the list: tried again, as for the chart file
            try:
                os.replace(temp, os.path.join(base, *L.OPENED))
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


def _mark(data, rel):
    """Write `rel` down in the list of the copies made by clicks (the others that still exist are kept). → False when the ceiling would be passed or the list cannot be written."""
    base = os.path.realpath(data)
    opened, failed = _doc(data)
    if opened is None:
        return False
    have, total = [], 0
    for r in sorted(opened):
        st = A._lstat_file(os.path.join(base, 'local', *r.split('/')), A.MAX_ORIGINAL)
        if st is not None and r != rel:
            have.append(r)
            total += st.st_size
    if total >= CEILING or len(have) >= L.MAX_OPENED:
        return False
    return _save(data, have + [rel], failed)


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


def keep(data, url, copy):
    """Put the cached copy `copy` of the chart of `url` at its place in data/local/. → its path under data/local/ when the chart is there (now or already), or None (it stays in the cache)."""
    at = place(url)
    if at is None:
        return None
    root, cycle, name, _icao = at
    rel = f'{root}/{cycle}/{name}'
    base = os.path.realpath(data)
    with _LOCK:
        if locate(data, url) is not None:
            return rel
        if copy is None or not _folders(base, ('local', root, cycle)):
            return None
        folder = os.path.join(base, 'local', root, cycle)
        target = os.path.join(folder, name)
        temp = None
        try:
            if os.path.lexists(target) or A._lstat_file(copy, chart_cache.FILE_MAX) is None or shutil.disk_usage(folder).free < chart_cache.FREE_MIN + chart_cache.FILE_MAX:
                return None
            with open(copy, 'rb') as f:
                body = f.read(chart_cache.FILE_MAX + 1)
            if len(body) > chart_cache.FILE_MAX or not body.startswith(b'%PDF-'):
                return None
            fd, temp = tempfile.mkstemp(prefix='.opened-', suffix='.tmp', dir=folder)
            with os.fdopen(fd, 'wb') as f:
                f.write(body)
            if not _mark(data, rel) or os.path.lexists(target):
                return None
            os.rename(temp, target)
            temp = None
            return rel
        except OSError:
            return None
        finally:
            _drop(temp)


def unread(data, today=None):
    """The charts opened by a click that the current readers have not read yet, nor failed to read (their paths under data/local/)."""
    opened, failed = _doc(data)
    if not opened:
        return []
    day = today or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')
    man = L.read_manifest(data)
    tool = L.tool_print()
    same = man['tool'] == tool
    out = []
    for rel, *_ in L.listing(data, day, A.Counts()):
        if rel not in opened:
            continue
        f = man['files'].get(rel)
        if not (f and (failed.get(f['sha256']) == tool or (same and man['read'].get(f['sha256']) is not None))):
            out.append(rel)
    return out


def add(data, reader, auto, cancelled=None, now=None, iac=None):
    """The job `base/charts-build { kept: true }`: read the unread charts of the clicks and ADD their entries to the chart file; no other entry is erased or computed again (a read of the whole is
    « Lire les cartes »). A PDF that no reader takes is noted (its hash and the readers) and not asked again by a click. → { ok, added, failed } | { ok: False, reason } | { ok: False, cancelled }."""
    counts = A.Counts()
    stamp = A._stamp(now)
    rels = set(unread(data, stamp[:10]))
    if not rels:
        return {'ok': True, 'added': 0, 'failed': 0}
    man, tool = L.read_manifest(data), L.tool_print()
    if man['tool'] != tool and man['read']:
        return {'ok': False, 'reason': 'readers-changed'}      # the reads on the disk are of other readers: a read of the whole is due, « Lire les cartes » does it
    rows, files = L.scan(data, stamp[:10], man, counts)
    mine = {r: files[r] for r in rels if r in files}
    want_sha = {v['sha256'] for v in mine.values()}
    rows = [r for r in rows if r[0] in want_sha]
    paths = {r[0]: r[4] for r in rows}
    read = dict(man['read']) if man['tool'] == tool else {}
    stopped, got, partial_auto, unable = False, {}, {}, False
    try:
        fresh = {s: p for s, p in paths.items() if s not in read}
        got = (reader(fresh, cancelled) or {}) if fresh else {}
        unable = any(code == 'native-unavailable' for _source, code, _n in got.get('counts', ()))
        for s in fresh:
            r = L.stored(s, got)
            if r is not None:
                read[s] = r
        vacs = {r[0]: r[4] for r in rows if r[2] in L.GRATICULE_KINDS and r[0] in read and 'auto' not in read[r[0]]}
        if vacs:
            partial_auto = auto(vacs, cancelled)[0] or {}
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
    done = {s: read[s] for s in paths if s in read}
    if done and not _append(data, [r for r in rows if r[0] in done], done, got, counts, now, sum(1 for r in mine if r not in man['files'])):
        return {'ok': False, 'reason': 'chart-file-kept'}
    L.write_manifest(data, {'schema': 1, 'tool': tool, 'files': {**man['files'], **mine}, 'read': {s: read[s] for s in sorted(read)}, **({'stopped': True} if man.get('stopped') else {})})
    if stopped:
        return {'ok': False, 'cancelled': True}
    failed = [s for s in paths if s not in read]
    if unable and failed and not done:      # nothing could be read: said, never a mute « ok »; nothing is noted against the PDF
        return {'ok': False, 'reason': 'read-failed', 'cause': 'no-library'}
    if failed and not unable:      # a missing library is not the fault of the PDF
        with _LOCK:
            opened, said = _doc(data)
            if opened is not None:
                _save(data, opened, {**said, **{s: tool for s in failed}})
    return {'ok': True, 'added': len(done), 'failed': len(failed)}


def _append(data, rows, read, got, counts, now, new_files):
    """Add the pages of `rows` to the chart file (made when there is none); a page already listed keeps what it says, only a missing calage is filled. False: the file there cannot be read, or the
    new one would be refused: it is left as it is."""
    folder = os.path.join(os.path.realpath(data), *A.FOLDER)
    target = os.path.join(folder, A.NAME)
    if not _folders(os.path.realpath(data), A.FOLDER):
        return False
    old = None
    if os.path.lexists(target):
        try:
            if A._lstat_file(target, A.MAX_FILE) is None:
                return False
            old = A.parse(A._read_file(target, A.MAX_FILE))
        except (A.Refused, OSError):
            return False
    frames, native, geometry = {}, dict(got.get('native') or {}), dict(got.get('geometry') or {})
    for s, r in read.items():
        kept = L.restored(s, r)
        native.update(kept['native'])
        geometry.update(kept['geometry'])
    local = A.framed(L.entries(rows, read, frames), frames, geometry)
    derived = A.merge([], [], native, counts, local)
    A.sized(data, list(derived.values()), None, {r[0]: r[4] for r in rows})
    pages = {(e['sha256'], e['page']): dict(e) for e in old['pages']} if old else {}
    added = 0
    for key, e in derived.items():
        if key not in pages:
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
           'pages': sorted(pages.values(), key=lambda e: (e['aerodrome'], e['sha256'], e['page']))}
    temp = None
    try:
        raw = A.serialise(doc)
        A.parse(raw)
        fd, temp = tempfile.mkstemp(prefix='.pages-', suffix='.tmp', dir=folder)
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
        if A._replace(temp, target, None):
            temp = None
            return True
        return False
    except (A.Refused, OSError):
        return False
    finally:
        _drop(temp)


def fails(data):
    """{ sha256: n } of the PDFs that the CURRENT readers could not take; {} for another fingerprint of the readers or a file that is not exactly this one."""
    path = os.path.join(os.path.realpath(data), *FAILS)
    if not A._chain_ok(data, FAILS[:-1]) or A._lstat_file(path, MAX_FAILS_BYTES) is None:
        return {}
    try:
        doc, why = safe_json.loads(A._read_file(path, MAX_FAILS_BYTES).decode('utf-8', 'replace'))
    except OSError:
        return {}
    said = None if why or not isinstance(doc, dict) or doc.get('schema') != 1 or doc.get('tool') != L.tool_print() else doc.get('failed')
    if not isinstance(said, dict):
        return {}
    return {s: n for s, n in list(said.items())[:MAX_FAILS] if A.SHA.fullmatch(s) and type(n) is int and 1 <= n <= STRIKES}


def _witness(data, originals):
    """{ sha256: path } of ONE chart, not among `originals`, that the current readers have already read and that is still the same file: the largest, the closest to a real load. {} when none."""
    man = L.read_manifest(data)
    if man['tool'] != L.tool_print():
        return {}
    known = []
    for rel, f in man['files'].items():
        if f['sha256'] in man['read'] and f['sha256'] not in originals:
            st = A._lstat_file(L.path_of(data, rel), A.MAX_ORIGINAL)
            if st is not None and st.st_size == f['size']:
                known.append((f['size'], f['sha256'], L.path_of(data, rel)))
    return {max(known)[1]: max(known)[2]} if known else {}


def note(data, originals, got, again=None):
    """One pass of the reader over `originals` ({ sha256: path }): a PDF it gave nothing for is counted, one it read is forgotten. A fault is the PDF's only when the reader is SHOWN to work: a
    pass that reads none counts nothing unless `again(witness)` reads a chart already read before (a broken station must not write every chart off: the Mac of 17 Dec 2026, Sécurisation).
    Nothing is counted either when the reader could not run (no library); a stopped pass, a reader not started and a disk error raise before this. Never an exception towards the reading."""
    if any(code == 'native-unavailable' for _source, code, _n in got.get('counts', ())):
        return
    read, base, temp = got.get('pages') or {}, os.path.realpath(data), None
    if originals and not any(s in read for s in originals):
        try:
            witness = _witness(data, originals)
            if not witness or again is None or not set(witness) <= set((again(witness) or {}).get('pages') or {}):
                return
        except Exception:  # noqa: BLE001  (no proof that the reader works: nothing is counted)
            return
    with _LOCK:
        known = fails(data)
        new = dict(known)
        for sha in sorted(originals)[:MAX_FAILS]:
            if sha in read:
                new.pop(sha, None)
            else:
                new[sha] = min(new.get(sha, 0) + 1, STRIKES)
        if new == known or not _folders(base, FAILS[:-1]):
            return
        try:
            fd, temp = tempfile.mkstemp(prefix='.unread-', suffix='.tmp', dir=os.path.join(base, *FAILS[:-1]))
            with os.fdopen(fd, 'wb') as f:
                f.write(json.dumps({'schema': 1, 'tool': L.tool_print(), 'failed': dict(list(new.items())[-MAX_FAILS:])}, separators=(',', ':')).encode('utf-8'))
            os.replace(temp, os.path.join(base, *FAILS))
            temp = None
        except OSError:
            pass
        finally:
            _drop(temp)


def state(data, today):
    """`aero_chart_local.state` without the charts that no reading took: after STRIKES failed readings (same PDF, same readers) a chart leaves the count of the charts to read and is named in
    `unreadable` ({ ICAO: [title] }); `unreadAt` names, the same way, the charts still to be read, so that a card says WHICH one. Here and not in the module of the readers: a change there makes
    every workstation read all its charts again."""
    got = L.state(data, today)
    got['unreadable'], got['unreadAt'] = {}, {}
    gone = {s for s, n in fails(data).items() if n >= STRIKES}
    if not got.get('ok') or not gone and 'unread' not in got['aerodromes'].values():
        return got
    man = L.read_manifest(data)
    same = man['tool'] == L.tool_print()
    by, out, todo, atlas = {}, {}, {}, 0
    for rel, icao, _kind, title in L.listing(data, today, A.Counts()):
        f = man['files'].get(rel)
        st = A._lstat_file(L.path_of(data, rel), A.MAX_ORIGINAL) if f else None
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
    try:
        while True:
            left = bool(unread(data))
            with _STATE:
                if _QUEUE['again']:      # a new click: its chart has its own tries
                    _QUEUE['again'], builds, waits = False, 0, 0
                if not left or builds >= BUILDS or waits >= WAITS:
                    _QUEUE['thread'] = None
                    return
            r = jobs().start('base', 'charts-build', {'kept': True}, auto=True)
            if not r.get('ok'):
                waits += 1
                sleep(RETRY)
                continue
            builds += 1
            while (seen := jobs().view(r['job'])).get('state') == 'running':
                sleep(2)
            if (seen.get('result') or {}).get('reason') == 'read-failed':
                builds = BUILDS      # asking again would fail the same way; a new click asks again
    except Exception:  # noqa: BLE001  (a background convenience: « Lire les cartes » of the Data screen remains)
        with _STATE:
            _QUEUE['thread'] = None


def after(data, jobs):
    """What chart_cache.post does with a chart it answers: give it its place in data/local/ (the entry of the cache is then removed) and have it read. → 'reading' (a read is queued), or None
    or 'later' (kept, to be read by the next « Lire les cartes »), None (nothing to say: already read, or no place in data/local/). Never an exception towards the answer."""
    def then(url, copy):
        try:
            rel = keep(data, url, copy)
            if not rel:
                return None
            _drop(copy)
            if rel in unread(data):
                man = L.read_manifest(data)
                if man['tool'] != L.tool_print() and man['read']:
                    return 'later'      # the reads on the disk are of other readers: « Données » reads the whole
                queue(data, jobs)
                return 'reading'
        except (OSError, ValueError):
            pass
        return None
    return then
