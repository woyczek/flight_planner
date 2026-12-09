"""The MEASURE of the native calage in a real eAIP package (SOG-0852, the ergonomist's measure of 9 Dec 2026): how many of the charts of a package already carry a geographic viewport (a GeoPDF),
by kind (ADC APDC GMC SID STAR IAC VAC)? If the SIA already georeferences its approach charts, the graticule calage of SOG-0852 is useless. A TOOL, run by whoever owns the package; it reads and counts, it
writes nothing a person would keep.

    python tools/chart_native_measure.py <the package: a .zip or a folder>

ONE package, at the path given on the command line (nothing is searched, no other file of the disk is looked at). Only the charts whose PUBLISHED name says a kind of the closed list are read (the same
names as tools/aero_chart_local.py: `AD_2_<ICAO>_<KIND>_….pdf`, `AD-2.<ICAO>.pdf` for a VAC), one PDF at a time through the native reader of the build (tools/aero_chart_native.py: a hashed owned copy, one
bounded child through pdf_guard, the answer revalidated field by field), the copy removed at once. The package is an UNTRUSTED input: a zip is never extracted by the names it holds (a member is read into memory, at most
32 MB, and its name is only used to find its kind), a name with `..`, a backslash or a drive is not read, an encrypted member is counted and not read, the number of members, the size of the central directory (checked before the zip is opened), the bytes read and the time (tested at every member and every folder, not only at a chart) are bounded; a chart goes to the disk at once, a batch holds paths and never the bodies; a folder
is walked without following any link or junction, at most MAX_DEPTH deep. The temporary folder is owned (an unpredictable name) and removed at the end, whatever happens.

The answer (standard output, one JSON object) holds COUNTS ONLY, by kind: no name, no aerodrome, no hash, no page title:
  { schema: 1, package: { kind: 'zip' | 'folder', members, charts }, kinds: { <KIND>: { pdfs, read, georeferenced, georefPages, invalidPages, unreadable } }, skipped: { <code>: n }, done: true | false }
`pdfs` the files of that kind, `read` those the reader could read, `georeferenced` those with at least one page whose native calage is usable, `georefPages` those pages (the first three of each PDF are read),
`invalidPages` the pages with a viewport that cannot be calibrated, `unreadable` the PDFs not read. `skipped`: closed codes (`not-a-chart`, `bad-name`, `encrypted`, `too-large`, `too-many`, `deadline`, `unavailable`). Exit code 0
when the whole package was read, 1 when a bound stopped it (`done: false`), 2 when the PDF library is not usable (nothing can be measured), 3 for a path that is not a package. Standard library only."""
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import sys
import tempfile
import time
import zipfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_chart_local as L  # noqa: E402  (the names of the charts: one definition)
import aero_chart_native as N  # noqa: E402
import aero_charts as A  # noqa: E402

MAX_MEMBERS = 200_000                  # entries of a zip, files of a folder looked at
MAX_BYTES = 40 * 1024 ** 3             # bytes of PDF read in one run
MAX_ZIP = 64 * 1024 ** 3               # a zip over this size is not opened
MAX_DIRECTORY = 64 * 1024 ** 2         # bytes of the central directory of a zip (read whole by zipfile: checked BEFORE it is opened)
MAX_DEPTH = 12                         # folders under the root
DEADLINE = 6 * 3600                    # seconds for the whole run
BATCH = 40                             # PDFs held on the disk at once
BATCH_BYTES = 256 * 1024 ** 2          # and at most this many bytes (the bodies go to the disk at once, never held in memory)
KINDS = L.KINDS
BAD_NAME = re.compile(r'(?:^|[/\\])\.\.(?:[/\\]|$)|^[A-Za-z]:|^[/\\]|\\|[\x00-\x1f]')


def _kind_of(path):
    """The kind that the PUBLISHED name of a chart says (its last component), or ''."""
    base = path.rsplit('/', 1)[-1]
    m = L.EAIP_NAME.fullmatch(base)
    if m:
        return m.group(2)
    return 'VAC' if L.VAC_NAME.fullmatch(base) else ''


class _Stop(Exception):
    """The deadline passed (raised by the `tick` of the iterators and of the loop)."""


class _Tally:
    def __init__(self):
        self.kinds = {k: {'pdfs': 0, 'read': 0, 'georeferenced': 0, 'georefPages': 0, 'invalidPages': 0, 'unreadable': 0} for k in KINDS}
        self.skipped = {}
        self.members = 0
        self.charts = 0

    def skip(self, code, n=1):
        self.skipped[code] = self.skipped.get(code, 0) + n

    def result(self, kind, done):
        return {'schema': 1, 'package': {'kind': kind, 'members': self.members, 'charts': self.charts}, 'kinds': {k: v for k, v in self.kinds.items() if v['pdfs']},
                'skipped': dict(sorted(self.skipped.items())), 'done': done}


def _directory_ok(path):
    """The central directory of a zip, bounded BEFORE zipfile reads it whole: its size and its number of entries, from the end record (and the zip64 one when the first is saturated)."""
    size = os.path.getsize(path)
    with open(path, 'rb') as f:
        f.seek(max(0, size - 65_557))
        tail = f.read()
        at = tail.rfind(b'PK\x05\x06')
        if at < 0 or len(tail) - at < 22:
            return False
        entries, length = struct.unpack('<HI', tail[at + 10:at + 16])
        if at >= 20 and tail[at - 20:at - 16] == b'PK\x06\x07':      # zipfile takes the zip64 record EVERY time its locator is there, saturated end record or not: so do we
            (offset,) = struct.unpack('<Q', tail[at - 12:at - 4])
            if not 0 <= offset <= size - 56:
                return False
            f.seek(offset)
            rec = f.read(56)
            if len(rec) < 56 or rec[:4] != b'PK\x06\x06':
                return False
            entries, length = struct.unpack('<QQ', rec[32:48])
        elif entries == 0xFFFF or length == 0xFFFFFFFF:      # saturated and no locator right before it: zipfile cannot read it either
            return False
    return length <= MAX_DIRECTORY and entries <= MAX_MEMBERS * 4


def _members(path, tally, tick):
    """(kind of package, an iterator of (published name, a function that gives its bytes or None)) for a zip or a folder; never follows a link."""
    st = os.lstat(path)
    reparse = getattr(st, 'st_file_attributes', 0) & A.REPARSE
    if stat.S_ISLNK(st.st_mode) or reparse:
        raise NotADirectoryError('link')
    if stat.S_ISREG(st.st_mode):
        if st.st_size > MAX_ZIP or not zipfile.is_zipfile(path) or not _directory_ok(path):
            raise NotADirectoryError('not-a-zip')
        return 'zip', _zip_members(path, tally, tick)
    if stat.S_ISDIR(st.st_mode):
        return 'folder', _folder_members(path, tally, tick)
    raise NotADirectoryError('not-a-package')


def _zip_members(path, tally, tick):
    with zipfile.ZipFile(path) as z:
        for info in z.infolist()[:MAX_MEMBERS]:
            tick()
            tally.members += 1
            if info.is_dir():
                continue
            name = info.filename
            if BAD_NAME.search(name):
                tally.skip('bad-name')
                continue
            kind = _kind_of(name)
            if not kind:
                tally.skip('not-a-chart')
                continue
            if info.flag_bits & 0x1:
                tally.skip('encrypted')
                continue
            if info.file_size > A.MAX_ORIGINAL:
                tally.skip('too-large')
                continue
            yield kind, (lambda i=info: _zip_read(z, i))
        if len(z.infolist()) > MAX_MEMBERS:
            tally.skip('too-many', len(z.infolist()) - MAX_MEMBERS)


def _zip_read(z, info):
    try:
        with z.open(info) as f:
            body = f.read(A.MAX_ORIGINAL + 1)
    except (OSError, RuntimeError, zipfile.BadZipFile, NotImplementedError, EOFError, ValueError):
        return None
    return body if len(body) <= A.MAX_ORIGINAL else None


def _folder_members(root, tally, tick):
    stack = [(root, 0)]
    while stack:
        folder, depth = stack.pop()
        tick()
        try:
            entries = sorted(os.scandir(folder), key=lambda e: e.name)
        except OSError:
            continue
        for e in entries:
            tick()
            if tally.members >= MAX_MEMBERS:
                tally.skip('too-many')
                return
            try:
                st = e.stat(follow_symlinks=False)
            except OSError:
                continue
            if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & A.REPARSE:
                continue
            if stat.S_ISDIR(st.st_mode):
                if depth < MAX_DEPTH:
                    stack.append((e.path, depth + 1))
                continue
            tally.members += 1
            if not stat.S_ISREG(st.st_mode):
                continue
            kind = _kind_of(e.name)
            if not kind:
                tally.skip('not-a-chart')
                continue
            if st.st_size > A.MAX_ORIGINAL:
                tally.skip('too-large')
                continue
            yield kind, (lambda p=e.path: _file_read(p))


def _file_read(path):
    try:
        with open(path, 'rb') as f:
            body = f.read(A.MAX_ORIGINAL + 1)
    except OSError:
        return None
    return body if len(body) <= A.MAX_ORIGINAL else None


def _measure_batch(batch, originals, work, tally):
    """Reads one batch ([(kind, sha)], the bodies already on the disk: `originals` { sha: path }) through the native reader and adds it to the tally; returns False when the PDF library is unusable."""
    got = N.read(os.path.join(work, 'data'), originals)
    for _src, code, _n in got['counts']:
        if code == 'native-unavailable':
            return False
    for path in originals.values():
        os.unlink(path)
    for kind, sha in batch:
        k = tally.kinds[kind]
        k['pdfs'] += 1
        if sha not in got['pages']:
            k['unreadable'] += 1
            continue
        k['read'] += 1
        pages = [v for (s, _p), v in got['native'].items() if s == sha]
        good = sum(1 for v in pages if v is not None)
        k['georefPages'] += good
        k['invalidPages'] += len(pages) - good
        k['georeferenced'] += 1 if good else 0
    return True


def measure(path, clock=time.monotonic, deadline=DEADLINE):
    """(result, exit code) of the package at `path` (see the header)."""
    tally = _Tally()
    limit = clock() + deadline

    def tick():
        if clock() > limit:
            raise _Stop()
    try:
        kind, members = _members(path, tally, tick)
    except (OSError, zipfile.BadZipFile):
        return {'schema': 1, 'error': 'not-a-package'}, 3
    work = tempfile.mkdtemp(prefix='chart-measure-')
    try:
        os.makedirs(os.path.join(work, 'originals'))
        os.makedirs(os.path.join(work, 'data'))
        state = {'batch': [], 'originals': {}, 'bytes': 0, 'usable': True}
        read_bytes, done = 0, True

        def flush():
            if state['batch'] and state['usable']:
                state['usable'] = _measure_batch(state['batch'], state['originals'], work, tally)
            state.update(batch=[], originals={}, bytes=0)
        try:
            for chart_kind, get in members:
                body = get()
                tally.charts += 1
                if body is None or not body.startswith(b'%PDF-'):
                    tally.kinds[chart_kind]['pdfs'] += 1
                    tally.kinds[chart_kind]['unreadable'] += 1
                    continue
                read_bytes += len(body)
                if read_bytes > MAX_BYTES:
                    tally.skip('too-large')
                    done = False
                    break
                sha = hashlib.sha256(body).hexdigest()
                if sha not in state['originals']:      # the body goes to the disk at once: a batch holds paths, never 40 x 32 MB in memory
                    dest = os.path.join(work, 'originals', sha + '.pdf')
                    with open(dest, 'xb') as f:
                        f.write(body)
                    state['originals'][sha] = dest
                    state['bytes'] += len(body)
                state['batch'].append((chart_kind, sha))
                body = None
                if len(state['batch']) >= BATCH or state['bytes'] >= BATCH_BYTES:
                    flush()
                if not state['usable']:
                    break
        except _Stop:
            tally.skip('deadline')
            done = False
        except (OSError, zipfile.BadZipFile):      # a zip whose directory or members cannot be read: what was counted stays, the run is not complete
            tally.skip('bad-zip')
            done = False
        flush()
        if not state['usable']:
            tally.skip('unavailable')
            return tally.result(kind, False), 2
        return tally.result(kind, done), 0 if done else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or argv[0].startswith('-'):
        print(__doc__.split('\n')[0] + '\nusage: python tools/chart_native_measure.py <the package: a .zip or a folder>', file=sys.stderr)
        return 3
    result, code = measure(argv[0])
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return code


if __name__ == '__main__':
    sys.exit(main())
