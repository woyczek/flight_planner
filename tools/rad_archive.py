"""The RAD of EUROCONTROL (Route Availability Document), read from the archive that the launcher took (the READING half of the take of the launcher, which asks the network and is the only one that does;
decision of the ergonomist, 23 Dec 2026: ONE archive `AIRAC.zip`, ONE compiled book per AIRAC cycle; security contract C5 of Sécurisation).

`read_archive(archive_path, cycle, data_root)` → a CLOSED dict { state: 'read' | 'unchanged' | 'failed', reason?: …, cycle: 'AAAA-MM-JJ' } and never an exception, never a path, never a text of the archive.
Reasons of a failure (the only ones): too-large (a bound of size, ratio, count or grid) | too-slow (the time of the child) | format (not a ZIP, a member that is not a workbook, XML refused) |
archive (ZIP structure invalid, a lying header, a name that leaves its folder) | no-book (no RAD workbook in the archive) | cycle (the cover of the workbook is not the cycle asked) |
shape (what the child gave does not pass the check here) | write (the file could not be put in place) | child (the child stopped).
  · the archive is opened by a bounded child (tools/rad_archive_child.py through `pdf_guard._run_child`: `python -I`, empty folder, cleaned environment, low priority, memory and time bounded), never here; the
    answer of the child is an untrusted input: `checked()` takes only the closed shape that the engine reads, with bounded counts and lengths;
  · the book is compiled where the engine of the route reads the RAD, but ONLY ON THE STATION: data/local/rad/rad_<AAAA-MM-JJ of the cycle start>.json.gz, a list of ONE entry (the format of
    tools/route_engine/import_books.py), one file per cycle, put in place by a temporary file and `os.replace`; nothing else is derived, data/local/rad/index.json is not written, data/route/ is not touched;
  · "already read" is judged on the file NAMES `rad_*.json.gz` and on the marker `.read.json`, which records the FAILURES too: the SHA-256 of the archive, the stamp of the reader (a hash of its files: a changed
    reader tries again) and the reason; the same archive read by the same reader is never parsed again.
Standard library only."""
import datetime
import gzip
import hashlib
import json
import os
import re
import time

import aero_cycles
import pdf_guard
import rad_archive_book as B
import safe_json

TOOLS = os.path.dirname(os.path.abspath(__file__))
CHILD = os.path.join(TOOLS, 'rad_archive_child.py')
TIMEOUT = 240                         # seconds: the time of the child (a workbook of some tens of Mo parsed by the standard library)
MEMORY = 2 * 1024 ** 3                # bytes: the memory of the child
MAX_OUT = 48 * 1024 * 1024            # bytes: the answer of the child, read back as JSON in the launcher (a real RAD is about 7 Mo decompressed per cycle)
FOLDER = os.path.join('local', 'rad')
MARK = '.read.json'
MAX_MARK = 256 * 1024
MAX_MARKED = 32                       # cycles that the marker remembers
BOOKS = ('local', 'rad')      # the folder of the books of the station: ONE file per cycle, `rad_<AAAA-MM-JJ of the cycle start>.json.gz`, judged on its NAME
BOOK_FILE = re.compile(r'rad_([0-9]{4}-[0-9]{2}-[0-9]{2})\.json\.gz')      # ASCII digits only (`\d` accepts the digits of other scripts)
MAX_BOOK_FILES = 256      # the folder is the one of a station: never scanned beyond this number of entries
SHA = re.compile(r'[0-9a-f]{64}\Z')
STAMP = re.compile(r'[0-9a-f]{16}\Z')
FAILURES = ('too-large', 'too-slow', 'format', 'archive', 'no-book', 'cycle', 'shape', 'write', 'child')
RECORDED = tuple(r for r in FAILURES if r != 'write')      # a write that failed is the station's, not the archive's: the next call tries again
READER_FILES = ('rad_archive.py', 'rad_archive_book.py', 'rad_archive_child.py', os.path.join('route_engine', 'xlsx.py'))
ENTRY_KEYS = {'file', 'title', 'start', 'end_exclusive', 'sha256', 'sheets', 'headers'}
RECORD_KEYS = {'row', 'v', 'strike_removed'}
SHEET_NAMES = frozenset(n for n in B.SHEETS.values() if n != 'Cover')


def reader_stamp():
    """A hash of the files of the reader (line ends ignored): a reader that changed is a reader that tries again what failed."""
    h = hashlib.sha256()
    for name in READER_FILES:
        try:
            with open(os.path.join(TOOLS, name), 'rb') as f:
                h.update(name.replace('\\', '/').encode('ascii') + b'\0' + f.read().replace(b'\r', b''))
        except OSError:
            h.update(b'?')
    return h.hexdigest()[:16]


def _day(value):
    try:
        return datetime.date.fromisoformat(value) if isinstance(value, str) and len(value) == 10 and re.fullmatch(r'\d{4}-\d{2}-\d{2}', value, re.A) else None
    except ValueError:
        return None


def _texts(v, count):
    return isinstance(v, list) and len(v) <= count and all(isinstance(t, str) and len(t) <= B.MAX_TEXT for t in v)


def entry_ok(e):
    """True when an entry has the shape that `import_books.rad_book` writes and the engine reads (closed keys, bounded counts and lengths, only the sheets that the engine reads), and nothing else."""
    if not isinstance(e, dict) or set(e) != ENTRY_KEYS or not isinstance(e['file'], str) or not B.RAD_NAME.fullmatch(e['file']) or not isinstance(e['title'], str) or len(e['title']) > B.MAX_TEXT:
        return False
    s, x = _day(e['start']), _day(e['end_exclusive'])
    if s is None or x is None or (x - s).days != 28 or not isinstance(e['sha256'], str) or not SHA.fullmatch(e['sha256']):
        return False
    sheets, headers = e['sheets'], e['headers']
    if not isinstance(sheets, dict) or not isinstance(headers, dict) or set(sheets) != set(headers) or not set(sheets) <= SHEET_NAMES or not set(B.REQUIRED) <= set(sheets):
        return False
    if not all(_texts(h, B.MAX_COLS) for h in headers.values()):
        return False
    total = 0
    for records in sheets.values():
        if not isinstance(records, list):
            return False
        total += len(records)
        if total > B.MAX_RECORDS:
            return False
        for r in records:
            if not isinstance(r, dict) or set(r) != RECORD_KEYS or type(r['row']) is not int or not 0 < r['row'] <= 1_048_576 or type(r['strike_removed']) is not bool or not _texts(r['v'], B.MAX_COLS):
                return False
    return True


def checked(got, cycle):
    """The answer of the child revalidated: (entry, None) for a book of `cycle`, (None, reason) otherwise. Exactly { book } or { refusal } ; a refusal is one of the closed words of the child; an entry has the
    shape of `entry_ok` and the cycle asked, else `shape` (or `cycle` when it is well formed and says another cycle)."""
    if isinstance(got, dict) and set(got) == {'refusal'}:
        return None, got['refusal'] if isinstance(got['refusal'], str) and got['refusal'] in B.REASONS else 'shape'
    if not isinstance(got, dict) or set(got) != {'book'} or not entry_ok(got['book']):
        return None, 'shape'
    return (got['book'], None) if got['book']['start'] == cycle else (None, 'cycle')


def _result(state, cycle, reason=None):
    out = {'state': state, 'cycle': cycle}
    if reason:
        out['reason'] = reason
    return out


def _cycle(value):
    d = _day(value)
    return str(d) if d is not None else None


def book_name(cycle):
    return f'rad_{cycle}.json.gz'


def _size(entry):
    """The size of a file of the folder (nothing is opened, a link is not followed); 0 when it cannot be read."""
    try:
        return entry.stat(follow_symlinks=False).st_size
    except OSError:
        return 0


def held_cycles(data_root):
    """The cycles whose book the station HOLDS, read from the NAMES of the files of data/local/rad/ (a scan bounded to MAX_BOOK_FILES entries; the same rule as the one of the launcher, the strictest): a regular file (neither a
    link nor a folder: `is_file` and `stat` do not follow links) named `rad_<AAAA-MM-JJ>.json.gz` whose date is really the START of an AIRAC cycle (`aero_cycles.airac_start`) and whose size is not zero (an interrupted
    write); a name that lies, another kind (`fra_…`), another suffix: ignored. No index is read, no file is opened. A sorted list; [] when the folder is not there."""
    out = set()
    try:
        with os.scandir(os.path.join(data_root, *BOOKS)) as it:
            for n, e in enumerate(it):
                if n >= MAX_BOOK_FILES:
                    break
                m = BOOK_FILE.fullmatch(e.name)
                if m and _day(m.group(1)) is not None and aero_cycles.airac_start(m.group(1)) == m.group(1) and e.is_file(follow_symlinks=False) and not e.is_symlink() and _size(e) > 0:
                    out.add(m.group(1))
    except OSError:
        pass
    return sorted(out)


def _marks(folder):
    """The marker of the station (hostile like any file there: bounded, never through a link, a closed shape) → { cycle: { sha256, reader, state, reason } } ; {} when absent or wrong."""
    path = os.path.join(folder, MARK)
    try:
        if os.path.islink(path) or not os.path.isfile(path):
            return {}
    except OSError:
        return {}
    v, _why = safe_json.read(path, MAX_MARK)      # the one bounded reader of the untrusted JSON files (size, nesting, NaN) : never raises
    cycles = v.get('cycles') if isinstance(v, dict) and set(v) == {'v', 'cycles'} and v['v'] == 1 else None
    if not isinstance(cycles, dict):
        return {}
    out = {}
    for k, m in cycles.items():
        if _cycle(k) == k and isinstance(m, dict) and set(m) == {'sha256', 'reader', 'state', 'reason'} and isinstance(m['sha256'], str) and SHA.fullmatch(m['sha256']) \
                and isinstance(m['reader'], str) and STAMP.fullmatch(m['reader']) and ((m['state'] == 'read' and m['reason'] is None) or (m['state'] == 'failed' and m['reason'] in RECORDED)):
            out[k] = m
    return out


def _put(path, data):
    """`data` written at `path`: a temporary name opened in exclusive mode (a stale one, or a link, is removed and never followed), then `os.replace` (tried again a little when Windows holds the target
    open, as the engine does while it reads); False when it cannot, the file in place then keeps its bytes and no temporary file is left."""
    tmp = f'{path}.{os.getpid()}.part'
    try:
        if os.path.lexists(tmp):
            os.remove(tmp)
        with open(tmp, 'xb') as f:
            f.write(data)
        for attempt in range(4):
            try:
                os.replace(tmp, path)
                return True
            except PermissionError:
                if attempt == 3:
                    raise
                time.sleep(0.15)
    except OSError:
        pass
    try:
        os.remove(tmp)
    except OSError:
        pass
    return False


def _remember(folder, cycle, sha, stamp, state, reason):
    marks = _marks(folder)
    marks[cycle] = {'sha256': sha, 'reader': stamp, 'state': state, 'reason': reason}
    keep = sorted(marks)[-MAX_MARKED:]
    _put(os.path.join(folder, MARK), json.dumps({'v': 1, 'cycles': {k: marks[k] for k in keep}}, separators=(',', ':')).encode('ascii'))      # without it the next call reads again: slower, never wrong


def _hash(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def _ask(path, cycle):
    """(entry, None) | (None, reason) from the child."""
    try:
        got = pdf_guard._run_child(lambda out: [out, path, cycle], TIMEOUT, MEMORY, child=CHILD, max_out=MAX_OUT)
    except pdf_guard.PdfError as e:
        return None, {'timeout': 'too-slow', 'output': 'shape'}.get(getattr(e, 'reason', ''), 'child')
    except Exception:      # noqa: BLE001 — whatever happens to the child, the caller gets a closed word
        return None, 'child'
    return checked(got, cycle)


def read_archive(archive_path, cycle, data_root):
    """Reads the archive at `archive_path` (a file that the launcher took; anywhere) and compiles data/local/rad/rad_<cycle>.json.gz under `data_root` (the `data` folder). Never an exception."""
    cyc = _cycle(cycle)
    if cyc is None:
        return _result('failed', '', 'cycle')
    if aero_cycles.airac_start(cyc) != cyc:
        return _result('failed', cyc, 'cycle')      # what is written is what held_cycles lists: the book of a cycle START
    try:
        if not isinstance(archive_path, (str, os.PathLike)) or os.path.islink(archive_path) or not os.path.isfile(archive_path):
            return _result('failed', cyc, 'archive')
        size = os.path.getsize(archive_path)
        if size > B.MAX_ARCHIVE:
            return _result('failed', cyc, 'too-large')
        if size == 0:
            return _result('failed', cyc, 'format')
        path = os.fspath(archive_path)
        sha, stamp = _hash(path), reader_stamp()
        base = os.path.realpath(data_root)
        folder = os.path.join(base, FOLDER)
        if os.path.islink(folder) or os.path.islink(os.path.join(base, 'local')):
            return _result('failed', cyc, 'write')
        marks = _marks(folder) if os.path.isdir(folder) else {}
    except (OSError, ValueError, TypeError):
        return _result('failed', cyc, 'archive')
    held = marks.get(cyc)
    if held and held['sha256'] == sha and held['reader'] == stamp:      # the same archive by the same reader: nothing is parsed again, a failure included
        if held['state'] == 'failed':
            return _result('failed', cyc, held['reason'])
        if cyc in held_cycles(base):
            return _result('unchanged', cyc)
    entry, reason = _ask(path, cyc)
    if reason:
        if reason in RECORDED:
            try:
                os.makedirs(folder, exist_ok=True)
                _remember(folder, cyc, sha, stamp, 'failed', reason)
            except OSError:
                pass
        return _result('failed', cyc, reason)
    try:
        os.makedirs(folder, exist_ok=True)
        data = gzip.compress(json.dumps([entry], ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8'), mtime=0)
        if os.path.islink(os.path.join(folder, book_name(cyc))) or not _put(os.path.join(folder, book_name(cyc)), data):
            return _result('failed', cyc, 'write')
    except (OSError, ValueError):
        return _result('failed', cyc, 'write')
    _remember(folder, cyc, sha, stamp, 'read', None)
    return _result('read', cyc)
