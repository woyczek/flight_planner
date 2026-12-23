"""The RAD of EUROCONTROL read from ONE archive held IN MEMORY (decision of the ergonomist, 23 Dec 2026: one archive `AIRAC.zip`, one compiled book per AIRAC cycle; the security contract C5 of
Sécurisation): the part that opens an archive that came from the network. It is run by the isolated child `tools/rad_archive_child.py` (the caller is `tools/rad_archive.py`); never in the launcher.

`read_archive(data, cycle)` → the entry of the book, in the shape that `route_engine/import_books.rad_book` writes (file, title, start, end_exclusive, sha256, headers, sheets), or `Refused(reason)`
with a CLOSED reason: too-large | format | archive | no-book | cycle.
  · the archive and the workbook inside it are ZIP files read in memory (`io.BytesIO`): NOTHING is extracted to the disk, a member is addressed by its ZipInfo, never by a path;
  · every member NAME is checked first (zip-slip: `..`, absolute path, drive letter, backslash, control character, a name twice): one bad name refuses the whole archive (`archive`);
  · the bounds are taken from the central directory BEFORE any inflation (members, sum of the declared sizes, size of a member, compression ratio), and every member is then read in blocks by a
    COUNTING reader that stops at the bound (a header that lies about the size gives `archive`, never an inflation without end); the workbook inside is bounded the same way (parts, sizes, ratio);
  · ONLY the sheets that the engine reads (SHEETS) are opened: a sheet that is not in the list is never inflated nor parsed; the rows and the cells of a sheet are counted (a huge declared grid gives `too-large`);
  · the XML of a part is read by the reader of the workbooks (tools/route_engine/xlsx.py: DOCTYPE and ENTITY refused, UTF-8 only), whose helpers are reused here.
Nothing that comes from the archive is ever put into an exception text: the reasons are the closed words above. Standard library only."""
import datetime as dt
import hashlib
import io
import re
import zipfile

from route_engine import import_books as IB
from route_engine import xlsx as X

MAX_ARCHIVE = 64 * 1024 * 1024        # the archive itself (the launcher checks it before it starts the child, the child again)
MAX_MEMBERS = 500                     # members of the archive
MAX_TOTAL = 512 * 1024 * 1024         # the sizes that all its members DECLARE together (an overlapping-members bomb adds up here)
MAX_MEMBER = 64 * 1024 * 1024         # one member: the workbook (the bound of xlsx.MAX_BYTES)
MAX_RATIO = 200                       # decompressed size / compressed size of a member, applied above RATIO_FLOOR
RATIO_FLOOR = 1024 * 1024
MAX_CANDIDATES = 6                    # workbooks named RAD_AAAA_v….xlsx that one archive may hold
MAX_PARTS = 200                       # parts of the workbook
MAX_INNER = 256 * 1024 * 1024         # what the parts of the workbook declare together
MAX_PART = 64 * 1024 * 1024           # one XML part
MAX_SHEET_ROWS = 100_000
MAX_COLS = 200                        # columns that are kept (the bound of xlsx.MAX_COLS)
MAX_CELLS = 3_000_000                 # cells of the kept sheets together, the empty ones that complete a row included
MAX_TEXT = 32767                      # the length of a cell of Excel
MAX_RECORDS = 300_000
RAD_NAME = re.compile(r'RAD_\d{4}_v[\d_]+\.xlsx', re.I | re.A)
SHEETS = {' '.join(n.split()).casefold(): n for n in ('Cover', 'Annex 1', 'Annex 2A', 'Annex 2B', 'Annex 2C', 'Annex 3A Conditions', 'Annex 3A ARR', 'Annex 3A DEP', 'Annex 3B DCT', 'Annex 3B FRA LIM')}
REQUIRED = ('Annex 1', 'Annex 2B', 'Annex 3B DCT')      # the sheets that the engine indexes without a default
REASONS = ('too-large', 'format', 'archive', 'no-book', 'cycle')
_ZIP_HEADS = (b'PK\x03\x04', b'PK\x05\x06')
PLAIN_METHODS = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)      # the only compression methods that are inflated, for a member of the archive and for a part of the workbook


class Refused(Exception):
    """A closed reason (REASONS), nothing else: no text of the archive."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def safe_name(name):
    """False for a member name that could leave a folder if anything ever used it as a path (nothing does: names are only compared)."""
    if not isinstance(name, str) or not name or len(name) > 255 or '\\' in name or name.startswith('/') or re.match(r'[A-Za-z]:', name) or any(ord(ch) < 32 for ch in name):
        return False
    return '..' not in name.split('/')


def check_directory(infos, count, total, member, what):
    """The bounds read from the central directory, before any inflation: names, count, sum of the declared sizes, size and ratio of a member. `what`: 'archive' | 'format' (the word for a structure that is wrong)."""
    if len(infos) > count:
        raise Refused('too-large')
    names = [i.filename for i in infos]
    if what == 'archive' and (len(set(names)) != len(names) or not all(safe_name(n) for n in names)):
        raise Refused('archive')
    if sum(i.file_size for i in infos) > total:
        raise Refused('too-large')
    for i in infos:
        if i.file_size > member or (i.file_size > RATIO_FLOOR and i.file_size > MAX_RATIO * max(i.compress_size, 1)):
            raise Refused('too-large')


def read_member(zf, info, cap):
    """The bytes of a member, read in blocks and counted: never more than the member declares, never more than `cap` (the declared size is a header, a lie is possible)."""
    if info.flag_bits & 0x1:
        raise Refused('format')      # encrypted: not a book that anyone can read here
    if info.compress_type not in PLAIN_METHODS:
        raise Refused('format')      # bzip2, lzma, any other method: their decompressors have their own bombs, and a RAD is deflated (Sécurisation R1)
    if info.file_size > cap:
        raise Refused('too-large')
    out = bytearray()
    try:
        with zf.open(info) as src:
            while True:
                block = src.read(min(1 << 20, info.file_size + 1 - len(out)))
                if not block:
                    break
                out += block
                if len(out) > info.file_size:
                    raise Refused('archive')      # more bytes than declared: the header lies
    except Refused:
        raise
    except MemoryError:
        raise Refused('too-large') from None
    except Exception:      # noqa: BLE001 — a damaged stream (CRC, deflate, an unsupported method): one closed word, never the text
        raise Refused('archive') from None
    if len(out) != info.file_size:
        raise Refused('archive')
    return bytes(out)


class Package:
    """A workbook (a ZIP in bytes) with the three calls that the helpers of xlsx.py make (namelist, getinfo, read), every read counted and bounded."""

    def __init__(self, data):
        if data[:4] not in _ZIP_HEADS:
            raise Refused('format')
        try:
            self.zf = zipfile.ZipFile(io.BytesIO(data))
            infos = self.zf.infolist()
        except Exception:      # noqa: BLE001
            raise Refused('format') from None
        check_directory(infos, MAX_PARTS, MAX_INNER, MAX_PART, 'format')
        self.by = {i.filename: i for i in infos}
        self.left = MAX_INNER      # the bytes that the parts may still give, together

    def namelist(self):
        return list(self.by)

    def getinfo(self, name):
        return self.by[name]

    def read(self, name):
        data = read_member(self.zf, self.by[name], min(MAX_PART, self.left))
        self.left -= len(data)
        return data


def _wanted(name):
    return SHEETS.get(' '.join(str(name).split()).casefold())


def sheets_of(pkg):
    """([every sheet name of the workbook], [(canonical name, [(row number, [(text, struck)…])…])…] of the sheets of SHEETS only), the rows completed to the last column as xlsx.sheets does.
    The reading of a cell is that of xlsx.sheets (same rules for text, dates, numbers, strikes); the difference is what is bounded and what is not opened."""
    names = pkg.namelist()
    if 'xl/workbook.xml' not in names:
        raise Refused('format')
    rels = {r.get('Id'): r.get('Target') for r in X._parse(pkg, 'xl/_rels/workbook.xml.rels').findall(X.PKG_REL + 'Relationship')}
    listed = X._parse(pkg, 'xl/workbook.xml').find(X.NS + 'sheets')
    listed = list(listed if listed is not None else [])[:X.MAX_SHEETS]
    todo = []
    for sh in listed:
        canon = _wanted(sh.get('name'))
        target = rels.get(sh.get(X.REL + 'id'), '')
        part = target.lstrip('/') if target.startswith('/') else 'xl/' + target
        if canon and part in names:
            todo.append((canon, part))
    if not todo:
        return [str(s.get('name')) for s in listed], []
    shared, styles = X._shared(pkg), X._styles(pkg)
    out, cells_left = [], MAX_CELLS
    for canon, part in todo:
        rows, width, used, before = [], 0, 0, cells_left
        root = X._parse(pkg, part)
        for row in root.iter(X.NS + 'row'):
            if len(rows) >= MAX_SHEET_ROWS:
                raise Refused('too-large')
            cells = {}
            for c in row.findall(X.NS + 'c'):
                n = X._col(c.get('r'))
                t, v = c.get('t'), c.find(X.NS + 'v')
                text = ''
                struck = False
                sid = int(c.get('s') or 0)
                style_struck, is_date = styles[sid] if styles and sid < len(styles) else (False, False)
                struck = style_struck
                if t == 's' and v is not None:
                    full, kept, any_strike = shared[int(v.text)]
                    text = kept if any_strike else full
                    struck = struck or any_strike
                elif t == 'inlineStr':
                    text = ''.join(x.text or '' for x in c.iter(X.NS + 't'))
                elif t == 'b' and v is not None:
                    text = 'True' if v.text == '1' else 'False'
                elif t in ('str', 'e') and v is not None:
                    text = v.text or ''
                elif v is not None and v.text not in (None, ''):
                    num = X._number(v.text)
                    text = str(X.EPOCH + dt.timedelta(days=num)) if is_date else str(num)
                if style_struck:
                    text = ''
                if n > MAX_COLS:
                    if text:
                        raise Refused('too-large')      # a value beyond the last column that is kept: a grid that is not the one of a RAD
                    continue
                if len(text) > MAX_TEXT:
                    raise Refused('too-large')
                cells[n] = (text, struck)
                width = max(width, n)
            used += len(cells)
            number = int(row.get('r'))
            if used > before or not 0 < number <= 1_048_576:
                raise Refused('too-large')
            rows.append((number, cells))
        del root
        if len(rows) * width > before:      # the empty cells that complete the rows count too
            raise Refused('too-large')
        cells_left = before - len(rows) * width
        out.append((canon, [(r, [cells.get(i, ('', False)) for i in range(1, width + 1)]) for r, cells in rows]))
    return [str(s.get('name')) for s in listed], out


def compile_book(name, sha, book):
    """The entry of the RAD of a workbook already read (the very rules of import_books.rad_book: the same title, date, headers, records and strikes); Refused('format') when it has no cover or no date."""
    by = dict(book)
    cover = by.get('Cover')
    if cover is None:
        raise Refused('format')
    flat = [t for _, cells in cover for t, _s in cells if t]
    m = re.search(r'Valid From\s+(\d{2}/\d{2}/\d{4})', ' '.join(flat))
    if not m:
        raise Refused('format')
    try:
        start = dt.datetime.strptime(m.group(1), '%d/%m/%Y').date()
    except ValueError:
        raise Refused('format') from None
    out = {'file': name, 'title': flat[0] if flat else '', 'start': str(start), 'end_exclusive': str(start + dt.timedelta(days=28)), 'sha256': sha, 'sheets': {}, 'headers': {}}
    records_total = 0
    for sheet, rows in book:
        if sheet == 'Cover':
            continue
        header = next((cells for r, cells in rows if r == 1), [])
        out['headers'][sheet] = [t.replace('\n', ' ') for t, _s in header]
        records = []
        for r, cells in rows:
            if r < 2:
                continue
            values = IB._texts(cells)
            if any(values):
                records.append({'row': r, 'v': values, 'strike_removed': any(s for _t, s in cells)})
        records_total += len(records)
        if records_total > MAX_RECORDS:
            raise Refused('too-large')
        out['sheets'][sheet] = records
    return out


def _version(name):
    """RAD_2701_v1_10.xlsx → (1, 10): the higher version of a cycle wins."""
    return tuple(int(x) for x in re.findall(r'\d+', name.split('_', 2)[2]))


def read_archive(data, cycle):
    """The entry of the book of `cycle` ('AAAA-MM-JJ') held by the archive `data` (bytes). Refused(reason) otherwise. When the archive holds several workbooks of the RAD, the ones whose cover says `cycle` are
    kept and the highest version wins; none that says it: `cycle` (the archive is of another cycle than the one asked); none readable: `format`; none at all: `no-book`."""
    if not isinstance(data, (bytes, bytearray)) or len(data) > MAX_ARCHIVE:
        raise Refused('too-large')
    if bytes(data[:4]) not in _ZIP_HEADS:
        raise Refused('format')
    try:
        zf = zipfile.ZipFile(io.BytesIO(bytes(data)))
        infos = zf.infolist()
    except Exception:      # noqa: BLE001 — a damaged or lying central directory
        raise Refused('archive') from None
    check_directory(infos, MAX_MEMBERS, MAX_TOTAL, MAX_MEMBER, 'archive')
    chosen = [i for i in infos if not i.is_dir() and RAD_NAME.fullmatch(i.filename.rsplit('/', 1)[-1])]
    if not chosen:
        raise Refused('no-book')
    if len(chosen) > MAX_CANDIDATES:
        raise Refused('too-large')
    seen = set()
    for info in sorted(chosen, key=lambda i: _version(i.filename.rsplit('/', 1)[-1]), reverse=True):
        member = info.filename.rsplit('/', 1)[-1]
        try:
            raw = read_member(zf, info, MAX_MEMBER)
            pkg = Package(raw)
            try:
                names, book = sheets_of(pkg)
            except Refused:
                raise
            except MemoryError:
                raise Refused('too-large') from None
            except Exception:      # noqa: BLE001 — malformed XML, a refused DOCTYPE, a cell that is not one: `format`
                raise Refused('format') from None
            if IB.kind_of(names) != 'rad':
                seen.add('no-book')
                continue
            entry = compile_book(member, hashlib.sha256(raw).hexdigest(), book)
        except Refused as e:
            if e.reason in ('too-large', 'archive'):
                raise
            seen.add(e.reason)
            continue
        if entry['start'] == cycle:
            return entry
        seen.add('cycle')
    for reason in ('cycle', 'format', 'no-book'):
        if reason in seen:
            raise Refused(reason)
    raise Refused('no-book')
