"""The SIA eAIP package (France) the user left in a folder the launcher knows (Downloads, data/local/upload/: ctx['downloads'], never a path from the page), taken into the workstation's cycle cache
(data/local/eaip/<cycle>/) so that the procedure readers ask nothing on the network (frame/aerodb/DECISIONS.md, 9 Dec 2026: a local source comes before the network).

Recognised by its FORM, as the Portugal eAIP is (aero_fetch.eaip_candidates): an extracted folder or a zip holding `…/AIRAC-<YYYY-MM-DD>/html/eAIP/FR-menu-fr-FR.html` at most three folders deep. The cycle is the
date of that AIRAC folder; the package taken is the most recent one that is not later than the cycle in force (never a future cycle). An ISO image is not read.
What is copied: the menu, the AD 2 page of each aerodrome of the menu (or of the aerodromes asked), and only the PDFs proc_sia reads (procedure_files) — never every chart. A file already in the cache is not
copied again. When the disc holds the VAC atlas (`<disc>/Atlas-VAC/PDF_AIPparSSection/VAC/AD/AD-2.<ICAO>.pdf`), the aerodromes it covers are written to vac-index.json in the cycle cache (the VAC itself is not copied).
The coding tables (`AD_2_<ICAO>_DATA_*.pdf`, DATA_NAME = aero_chart_local.DATA_NAME) are copied beside the charts, with a bound of their own (MAX_DATA); they are never listed as charts.
The CHARTS of the package (`take_charts`, SOG-0843, the relay's GO of 9 Dec 2026: the user's Downloads may lose the package) are copied by the per-page chart file (base/charts-build), never by the
procedure readers: the AD 2 charts each AD 2 page cites whose published name says a kind of the closed list (CHART_NAME, the same as aero_chart_local.EAIP_NAME: ADC APDC GMC SID STAR IAC VAC) into
data/local/eaip/<cycle>/, and the VAC of the atlas (AD-2.<ICAO>.pdf) into data/local/vac/<cycle>/. Same filters, same bounds; a file already there is not copied again; every file is written under a
temporary name and renamed when complete (an interrupted copy never leaves a half file under a final name).
The package is an UNTRUSTED input: aerodrome and PDF names come from its pages and go through the same filters as those of the site (icao_list, pdf_names, safe_path); every file read is bounded (PAGE_MAX,
PDF_MAX, and TOTAL_MAX for all that one taking copies, pages included); in a folder, a link or a file outside the package folder is not read; in a zip, only members whose names are built here are read, after zip_guard. Standard library only."""
import json
import os
import re
import stat
import threading
import zipfile
import zlib
from pathlib import Path

import proc_sia
import safe_json
import zip_guard
from proc_pdf import safe_path

MENU = re.compile(r'((?:[^/]+/){0,3})AIRAC-(\d{4}-\d{2}-\d{2})/html/eAIP/FR-menu-fr-FR\.html', re.A)
AIRAC_DIR = re.compile(r'AIRAC-(\d{4}-\d{2}-\d{2})', re.A)
VAC_DIR = 'Atlas-VAC/PDF_AIPparSSection/VAC/AD/'
VAC_NAME = re.compile(r'AD-2\.([A-Z0-9]{4})\.pdf', re.A)
VACH_DIR = 'Atlas-VAC/PDF_AIPparSSection/VACH/AD/'
VACH_NAME = re.compile(r'AD-3\.(LF\d{3}|[A-Z0-9]{4})\.pdf', re.A)      # the heliport charts of the same atlas: copied into the same folder as the VACs
ATLAS_NAME = re.compile(f'(?:{VAC_NAME.pattern}|{VACH_NAME.pattern})', re.A)
PAGE_MAX = 8 * 1024 * 1024          # a menu or an AD 2 page
PDF_MAX = 64 * 1024 * 1024          # a coding table, a DATA page or an IAC
TOTAL_MAX = 4 * 1024 ** 3           # all that one taking copies
MAX_AERODROMES = 1000
MAX_ENTRIES = 400                   # entries looked at in one folder (raising it is Sécurisation's choice, never the look's)
SORT = lambda n: (n.casefold(), n)  # the order of every listing: without regard to case (a package named in lower case is not sent past the bound by the capitals), then the name itself
_LOCAL = threading.local()          # per THREAD (Sécurisation, 10 Dec 2026: two reads at once must not take each other's folder): the SHORT names of the launcher's folders the last look of the thread cut at MAX_ENTRIES (SOG-0895), said on screen by the caller (`crowded`), never in silence


def _cut():
    return _LOCAL.__dict__.setdefault('cut', [])
CUT_MAX = 10                        # folders named at most
LABEL_MAX = 60
VISIT_MAX = 2000                    # folders listed in one look at the launcher's folders, all levels and all folders together (Sécurisation, 8 Dec 2026)
REPARSE = 0x400                     # FILE_ATTRIBUTE_REPARSE_POINT: a link or a junction (Windows)
LISTDIR = os.listdir                # every listing of this module goes through it (the cases count them)
_SEEN = {}                          # the last look: { signature of the launcher's folders: candidates } — one look while nothing changes at their top
MAX_VAC = 2000
CHART_NAME = re.compile(r'(?!.*\.\.)AD_2_([A-Z0-9]{4})_(ADC|APDC|GMC|SID|STAR|IAC|VAC)(?:_ ?[A-Za-z0-9.-]+(?: [A-Za-z0-9.-]+)*)*\.pdf', re.A)      # = aero_chart_local.EAIP_NAME (K1546)
DATA_NAME = re.compile(r'(?!.*\.\.)AD_2_([A-Z0-9]{4})_DATA(?:_ ?[A-Za-z0-9.-]+(?: [A-Za-z0-9.-]+)*)*\.pdf', re.A)      # = aero_chart_local.DATA_NAME: the coding tables, copied beside the charts, never listed as charts
MAX_CHARTS = 200                    # charts of one aerodrome copied by take_charts
MAX_DATA = 200                      # coding tables (DATA) of one aerodrome copied by take_charts, a bound of their own (98 on the busiest aerodrome of a cycle): they never push a chart out of MAX_CHARTS
DONE_NAME = 'package-charts.json'   # in data/local/eaip/ (beside the cycle folders, never in them): what one complete take_charts copied from which package (Sécurisation's remark: no re-read when all is there)
DONE_MAX = 2 * 1024 * 1024
DEPTH = 3
SCAN_MAX = 20000                    # names of one folder of the launcher looked at to find those that can be a package (the rest is said cut, as the bound is)


class _FolderSource:
    """An extracted package: files read under its folder only (a link that leads elsewhere is not followed)."""

    def __init__(self, path):
        self.root = os.path.realpath(path)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def _path(self, rel):
        real = os.path.realpath(os.path.join(self.root, *rel.split('/')))
        return real if os.path.normcase(real).startswith(os.path.normcase(self.root) + os.sep) else None

    def read(self, rel, cap):
        p = self._path(rel)
        if not p or not os.path.isfile(p):
            return None
        if os.path.getsize(p) > cap:
            raise ValueError('too-large')
        with open(p, 'rb') as f:
            body = f.read(cap + 1)
        if len(body) > cap:
            raise ValueError('too-large')
        return body

    def names(self, rel_dir):
        p = self._path(rel_dir.rstrip('/'))
        try:
            return sorted(LISTDIR(p))[:MAX_VAC] if p and os.path.isdir(p) else []
        except OSError:
            return []


class _ZipSource:
    """A zipped package: only members whose names are built here are read, each bounded."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.zf = zip_guard.open_zip(self.path)
        self.members = {i.filename.replace('\\', '/'): i for i in self.zf.infolist()}
        return self

    def __exit__(self, *a):
        self.zf.close()
        return False

    def read(self, rel, cap):
        info = self.members.get(rel)
        if info is None or info.is_dir():
            return None
        if info.file_size > cap:
            raise ValueError('too-large')
        with self.zf.open(info) as f:
            body = f.read(cap + 1)
        if len(body) > cap:
            raise ValueError('too-large')
        return body

    def names(self, rel_dir):
        return sorted(n[len(rel_dir):] for n in self.members if n.startswith(rel_dir) and '/' not in n[len(rel_dir):])[:MAX_VAC]


def _shape(folder, name):
    """The lstat of an entry of a launcher folder that CAN BE a package (a folder, or a file named « *.zip »), else None: a PDF, a flight plan, a link are not counted against MAX_ENTRIES (Q-0370: a Downloads of 752 entries holds 118 of them)."""
    try:
        st = os.lstat(os.path.join(folder, name))
    except OSError:
        return None
    return st if stat.S_ISDIR(st.st_mode) or (stat.S_ISREG(st.st_mode) and name.lower().endswith('.zip')) else None


def _linked(p):
    """A link or a junction (os.path.islink does not see a junction): never followed."""
    try:
        return os.path.islink(p) or bool(getattr(os.lstat(p), 'st_file_attributes', 0) & REPARSE)
    except OSError:
        return True


def _label(folder):
    """The short name of a folder of the launcher (« Downloads », « upload »), as `/__setup/downloads` already says it: the last name only, never a path; no control character, 60 signs at most."""
    n = os.path.basename(os.path.normpath(str(folder))) or str(folder)
    return re.sub(r'[\x00-\x1f\x7f]', '', n).strip(' \\/')[:LABEL_MAX] or '?'


def _cut_note(label):
    cut = _cut()
    if label not in cut and len(cut) < CUT_MAX:
        cut.append(label)


def _list(p, budget, owner):
    """The names of a folder (at most MAX_ENTRIES, sorted without regard to case), counted against the budget of the look ([folders left]); [] once it is spent. A folder with more entries is noted under the short name of the launcher's folder it is in (`owner`)."""
    if budget[0] <= 0:
        return []
    budget[0] -= 1
    try:
        names = sorted(LISTDIR(p), key=SORT)
    except OSError:
        return []
    if len(names) > MAX_ENTRIES:
        _cut_note(_label(owner))
    return names[:MAX_ENTRIES]


def crowded():
    """[{ folder, n }], one per folder of the launcher that the last look (`candidates`) cut because it holds more than MAX_ENTRIES entries ([] without a cut), SOG-0895: `folder` is its SHORT name (never a path), `n` the bound the screen says — never the real count of a folder of the user,
    never the name of a file."""
    return [{'folder': f, 'n': MAX_ENTRIES} for f in _cut()]


def forget_cut():
    """A caller that may not look at all (no folder to look at) clears the notes first, so that it never reads an earlier look's."""
    del _cut()[:]


def _menus_in_folder(path, budget, owner):
    """[(cycle, base)] : the AIRAC folders holding html/eAIP/FR-menu-fr-FR.html, the folder itself and at most DEPTH levels below it; base is relative to `path`, ending with « / »."""
    found, level = [], [(path, '')]
    for _ in range(DEPTH + 1):
        below = []
        for p, rel in level:
            m = AIRAC_DIR.fullmatch(os.path.basename(p))
            if m and os.path.isfile(os.path.join(p, 'html', 'eAIP', proc_sia.MENU_NAME)):
                found.append((m.group(1), rel))
                continue
            for n in _list(p, budget, owner):
                q = os.path.join(p, n)
                if not _linked(q) and os.path.isdir(q):
                    below.append((q, rel + n + '/'))
        level = below
    return found


def candidates(dirs):
    """The SIA eAIP packages present in the launcher's folders: [{ kind: 'folder' | 'zip', path, name, cycle, base, mtime }] (base: the path of the AIRAC folder inside the package, ending with « / »).
    One look lists at most VISIT_MAX folders in all; a link or a junction is never followed. The look is kept while the top of the launcher's folders does not change (the names, dates and sizes
    of their entries): the read of each aerodrome does not look again."""
    tops, sign, cut = [], [], []
    for folder in dirs:
        try:
            names = sorted(LISTDIR(folder), key=SORT)
        except OSError:
            continue
        shaped = [(n, st) for n, st in ((n, _shape(folder, n)) for n in names[:SCAN_MAX]) if st]      # only what can be a package is counted against the bound (a PDF beside it is not looked at, nor does it change the signature)
        if len(names) > SCAN_MAX or len(shaped) > MAX_ENTRIES:
            cut.append(_label(folder))
        shaped = shaped[:MAX_ENTRIES]
        tops.append((folder, [n for n, _st in shaped]))
        sign.extend((folder, n, st.st_mtime_ns, st.st_size) for n, st in shaped)
    key = tuple(sign)
    if key in _SEEN:
        found, below = _SEEN[key]
        del _cut()[:]
        for f in [*cut, *below]:      # the look kept says the cuts of the levels below too
            _cut_note(f)
        return list(found)
    del _cut()[:]
    for f in cut:
        _cut_note(f)
    out, budget = [], [VISIT_MAX - len(tops)]
    for folder, names in tops:
        for n in names:
            p = os.path.join(folder, n)
            try:
                if _linked(p):
                    continue
                if os.path.isdir(p):
                    for cycle, rel in _menus_in_folder(p, budget, folder):
                        out.append({'kind': 'folder', 'path': p, 'name': n, 'cycle': cycle, 'base': rel, 'mtime': os.path.getmtime(p)})
                elif n.lower().endswith('.zip') and os.path.isfile(p):
                    with zip_guard.open_zip(p) as zf:
                        for i in zf.infolist():
                            m = MENU.fullmatch(i.filename.replace('\\', '/'))
                            if m:
                                out.append({'kind': 'zip', 'path': p, 'name': n, 'cycle': m.group(2), 'base': f'{m.group(1)}AIRAC-{m.group(2)}/', 'mtime': os.path.getmtime(p)})
            except (OSError, ValueError, zipfile.BadZipFile):
                continue
    out = [c for c in out if proc_sia.CYCLE_DIR.fullmatch(c['cycle'])]
    _SEEN.clear()
    _SEEN[key] = (tuple(out), tuple(_cut()))
    return list(out)


def _vac_prefix(base):
    """The VAC atlas of the same disc (<disc>/Atlas-VAC/…), when the AIRAC folder is under <disc>/FRANCE/ ; None otherwise."""
    parts = base.rstrip('/').split('/')
    if len(parts) < 2 or parts[-2] != 'FRANCE':
        return None
    disc = '/'.join(parts[:-2])
    return (disc + '/' if disc else '') + VAC_DIR


def _put(tmp, body):
    """The temporary file, FRESH ('xb': a file that exists is an error, never followed); the case of the interrupted copy replaces it."""
    with open(tmp, 'xb') as f:
        f.write(body)


def _write(path, body):
    """Written under a temporary name, renamed when complete: an interrupted copy never leaves a half file under a final name."""
    tmp = path.with_name(path.name + '.part')
    try:
        if os.path.lexists(tmp):
            tmp.unlink()      # a file or a link planted under that name (the cache may hold hostile files, K1626): removed, never followed
        _put(tmp, body)
        tmp.replace(path)
    finally:
        if os.path.lexists(tmp):
            tmp.unlink()


def _pick(dirs, calendar):
    """The package taken: the most recent one in force (cycle ≤ `calendar`, never a future cycle); None without one. Of several bases of one cycle in one package (a disc holds FRANCE, RUN, PAC-N…) the France one
    comes first, whatever the order of the members: it is the one that carries the atlas of the VAC (`_vac_prefix`)."""
    found = [c for c in candidates(dirs) if c['cycle'] <= calendar]
    return max(found, key=lambda c: (c['cycle'], c['mtime'], _vac_prefix(c['base']) is not None)) if found else None


def _source(pick):
    return _ZipSource(pick['path']) if pick['kind'] == 'zip' else _FolderSource(pick['path'])


def _claim(data, rels):
    import chart_keep
    chart_keep.claim(data, rels)


def take(data, dirs, calendar, icaos=None):
    """Copies the most recent package in force (cycle ≤ `calendar`) into data/local/eaip/<its cycle>/: the menu, the AD 2 pages and the PDFs proc_sia reads, for every aerodrome of the menu or for `icaos` only.
    Returns None without a package in force, else { name (the file or folder name, never a path), cycle, copied, unchanged, bytes, aerodromes, vac }. ValueError if the package cannot be read."""
    pick = _pick(dirs, calendar)
    if pick is None:
        return None
    cache = Path(data) / 'local' / 'eaip' / pick['cycle']
    cache.mkdir(parents=True, exist_ok=True)
    html = pick['base'] + 'html/eAIP/'
    copied = unchanged = total = 0
    mine = []      # the charts this taking wants: click copies no more (tools/chart_keep.py)
    try:
        with _source(pick) as src:
            menu = src.read(html + proc_sia.MENU_NAME, PAGE_MAX)
            if menu is None:
                raise ValueError('no-menu')
            total += len(menu)
            if (cache / proc_sia.MENU_NAME).is_file():
                unchanged += 1
            else:
                _write(cache / proc_sia.MENU_NAME, menu)
                copied += 1
            codes = proc_sia.icao_list(menu.decode('utf-8', 'replace'))[:MAX_AERODROMES]
            if icaos is not None:
                codes = sorted({str(i) for i in icaos if proc_sia.ICAO_RE.fullmatch(str(i))})
            done = 0
            for icao in codes:
                dest = cache / proc_sia.page_name(icao)
                if dest.is_file():
                    page, unchanged = dest.read_bytes(), unchanged + 1
                else:
                    page = src.read(html + proc_sia.page_name(icao), PAGE_MAX)
                    if page is None:
                        continue
                    total += len(page)
                    if total > TOTAL_MAX:
                        raise ValueError('too-large')
                    _write(dest, page)
                    copied += 1
                done += 1
                try:
                    wanted = proc_sia.procedure_files(proc_sia.pdf_names(icao, page.decode('utf-8', 'replace')))
                except ValueError:                        # more than 64 final charts: the page is left to the reader, which says it
                    continue
                for name in wanted:
                    target = safe_path(cache, name)
                    mine.append(f"eaip/{pick['cycle']}/{name}")
                    if target.is_file():
                        unchanged += 1
                        continue
                    body = src.read(f'{html}Cartes/{icao}/{name}', PDF_MAX)
                    if body is None:                      # not in the package: the reader asks the network for it
                        continue
                    total += len(body)
                    if total > TOTAL_MAX:
                        raise ValueError('too-large')
                    _write(target, body)
                    copied += 1
            vac = _vac_icaos(src, pick)
            if vac:
                _write_vac_index(cache, pick, vac)
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, KeyError, EOFError, RuntimeError) as e:      # a damaged zip (bad deflate data), deflate64 (Windows' Explorer) or an encrypted one: said as unreadable
        raise ValueError(f'unreadable: {type(e).__name__}') from None
    finally:
        _claim(data, mine)
    return {'name': pick['name'], 'cycle': pick['cycle'], 'copied': copied, 'unchanged': unchanged, 'bytes': total, 'aerodromes': done, 'vac': len(vac)}


def _vac_icaos(src, pick):
    """The aerodromes whose VAC the atlas of the package's disc holds (the names of `<disc>/Atlas-VAC/PDF_AIPparSSection/VAC/AD/` only, never a file read), sorted; [] without an atlas."""
    prefix = _vac_prefix(pick['base'])
    return sorted({m.group(1) for m in (VAC_NAME.fullmatch(n) for n in src.names(prefix)) if m}) if prefix else []


def _write_vac_index(cache, pick, vac):
    """vac-index.json of the cycle cache (what `proc_sia.vac_local` reads); written only when it changes."""
    body = (json.dumps({'schema': 1, 'cycle': pick['cycle'], 'icaos': vac}) + '\n').encode('utf-8')
    target = cache / proc_sia.VAC_INDEX
    try:
        if target.is_file() and target.read_bytes() == body:
            return
    except OSError:
        pass
    _write(target, body)


def take_vac_index(data, dirs, calendar, cycle):
    """SOG-0909 (ii): the index of the VAC atlas ALONE, for a build that reads the cache of `cycle` (the build is without the network and `take` may never have run): the package in force (`_pick`) when its cycle is
    `cycle` and it holds an atlas, whose aerodromes are written to vac-index.json in data/local/eaip/<cycle>/ — the names of the atlas only, nothing else copied. An atlas of ANOTHER cycle is never put under this one.
    Returns { name, cycle, vac } or None (no package in force, another cycle, no atlas). ValueError if the package cannot be read."""
    pick = _pick(dirs, calendar)
    if pick is None or pick['cycle'] != cycle or not _vac_prefix(pick['base']):
        return None
    try:
        with _source(pick) as src:
            vac = _vac_icaos(src, pick)
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, KeyError, EOFError, RuntimeError) as e:
        raise ValueError(f'unreadable: {type(e).__name__}') from None
    if not vac:
        return None
    cache = Path(data) / 'local' / 'eaip' / cycle
    cache.mkdir(parents=True, exist_ok=True)
    _write_vac_index(cache, pick, vac)
    return {'name': pick['name'], 'cycle': cycle, 'vac': len(vac)}


def _signature(pick):
    """What says that the package is the same one: its kind, name, cycle, date and (a zip) size, and the forms that chose the charts (a widened form reads the package again)."""
    size = os.path.getsize(pick['path']) if pick['kind'] == 'zip' else 0
    return {'kind': pick['kind'], 'name': pick['name'], 'cycle': pick['cycle'], 'mtime': int(pick['mtime'] * 1000), 'size': size,
            'forms': [CHART_NAME.pattern, DATA_NAME.pattern, ATLAS_NAME.pattern, MAX_CHARTS, MAX_DATA, MAX_AERODROMES]}


def _done(eaip, vac, sig):
    """The number of charts of the last complete copy when it was from this very package and every one of them is still a file, else None (the package is then read again). The file
    is read bounded and checked: a name of another form, a field of more, anything else, and it counts for nothing."""
    try:
        path = eaip.parent / DONE_NAME
        if not path.is_file() or path.is_symlink() or path.stat().st_size > DONE_MAX:
            return None
        doc, why = safe_json.loads(path.read_bytes()[:DONE_MAX + 1].decode('utf-8'))      # the common reader: a text nested too deep, NaN… are unreadable, never an exception
        if why or not isinstance(doc, dict) or set(doc) != {'package', 'eaip', 'vac'} or doc['package'] != sig:
            return None
        lists = ((eaip, doc['eaip'], (CHART_NAME, DATA_NAME)), (vac, doc['vac'], (ATLAS_NAME,)))
        if not all(isinstance(names, list) and len(names) <= MAX_AERODROMES * (MAX_CHARTS + MAX_DATA) and all(isinstance(x, str) and any(f.fullmatch(x) for f in forms) for x in names) for _f, names, forms in lists):
            return None
        if not all(safe_path(folder, x).is_file() for folder, names, _form in lists for x in names):
            return None
        return len(doc['eaip']) + len(doc['vac'])
    except (OSError, ValueError):
        return None


def taken(data):
    """The cycle of the last COMPLETE copy of the charts of a package (`take_charts`), read from DONE_NAME, or None: a missing, linked, oversized or ill-formed file counts for nothing (the file is read bounded, by
    the common reader, and its shape is checked: a name or a cycle of another form is unreadable, never an exception)."""
    try:
        path = Path(data) / 'local' / 'eaip' / DONE_NAME
        if not path.is_file() or path.is_symlink() or path.stat().st_size > DONE_MAX:
            return None
        doc, why = safe_json.loads(path.read_bytes()[:DONE_MAX + 1].decode('utf-8'))
        cycle = doc.get('package', {}).get('cycle') if not why and isinstance(doc, dict) and isinstance(doc.get('package'), dict) else None
        return cycle if isinstance(cycle, str) and proc_sia.CYCLE_DIR.fullmatch(cycle) else None
    except (OSError, ValueError):
        return None


CYCLES_MAX = 64      # cycle folders looked at under one root, the most recent first
HELD_ENTRIES = 5000      # entries looked at in one cycle folder to find a chart in it (a bound of the look, never a count)


def held(data, calendar=None):
    """The most recent cycle of which this station HOLDS charts (a PDF in data/local/vac/<cycle>/ or data/local/eaip/<cycle>/), or None (`calendar`: the cycle in force, a cycle later than it is not held, the register never serves it): the ergonomist's rule of 31 Dec 2026 (corrected the same evening): the line SAYS that a package is
    older than what the station holds; nothing is refused. Folders named as a cycle only (proc_sia.CYCLE_DIR), a link is not followed, a cycle folder looked at for a PDF at most HELD_ENTRIES entries; nothing is written, no path leaves."""
    best = None
    for sub in ('vac', 'eaip'):
        root = Path(data) / 'local' / sub
        try:
            names = sorted((e.name for e in os.scandir(root) if proc_sia.CYCLE_DIR.fullmatch(e.name) and (calendar is None or e.name <= calendar) and e.is_dir(follow_symlinks=False)), reverse=True)[:CYCLES_MAX]
        except OSError:
            continue
        for name in names:
            if best is not None and name <= best:
                break
            try:
                with os.scandir(root / name) as it:
                    for i, e in enumerate(it):
                        if i >= HELD_ENTRIES:
                            break
                        if e.name.lower().endswith('.pdf') and e.is_file(follow_symlinks=False):
                            best = name
                            break
            except OSError:
                continue
    return best


def state(data, dirs, calendar):
    """What the line « SIA eAIP package » of Data says, READ ONLY (it opens a zip only to list its names, copies nothing, writes nothing, no path and no name in the answer): { found: bool, cycle: str | None,
    past: bool, taken: str | None }. `found`: a package of the launcher's folders (the same pick as `take_charts`: the most recent one that is not later than `calendar`, the cycle in force); `cycle` its cycle;
    `past`: that cycle is older than `calendar`; `taken`: the cycle of the last complete copy of a package's charts (None without one: the package may since have left Downloads, the charts stay);
    `heldCycle`: that most recent cycle (None without a chart); `older`: the package is OLDER than it (`held`): the line SAYS it before the gesture; taking is never refused (the user, 16 Dec and 31 Dec 2026: an old edition stays valid)."""
    pick = _pick(dirs, calendar)
    mine = held(data, calendar)
    return {'found': pick is not None, 'cycle': pick['cycle'] if pick else None, 'past': bool(pick and pick['cycle'] < calendar), 'taken': taken(data), 'older': bool(pick and mine and pick['cycle'] < mine), 'heldCycle': mine}


def take_charts(data, dirs, calendar, cancelled=None, progress=None):
    """Copies the CHARTS of the package in force (the one `take` picks) for the per-page chart file: for every aerodrome of the menu, the AD 2 charts its page cites whose name is a CHART_NAME of
    that aerodrome (at most MAX_CHARTS) into data/local/eaip/<cycle>/, and the VAC of the atlas into data/local/vac/<cycle>/. Nothing asked on the network; a file already there is not copied again.
    After a complete copy, DONE_NAME says from which package (`_signature`) and which charts: the next call with the same package, when every one of them is still a file, opens nothing of the
    package. Stops between two files when `cancelled()`; `progress(done, total)` after each aerodrome. Returns None without a package in force, else { name (never a path), cycle, copied, unchanged, bytes,
    stopped }. ValueError if the package cannot be read or exceeds TOTAL_MAX."""
    pick = _pick(dirs, calendar)
    if pick is None:
        return None
    stop = cancelled or (lambda: False)
    eaip = Path(data) / 'local' / 'eaip' / pick['cycle']
    vac = Path(data) / 'local' / 'vac' / pick['cycle']
    html = pick['base'] + 'html/eAIP/'
    n = {'copied': 0, 'unchanged': 0, 'bytes': 0}
    sig = _signature(pick)
    known = _done(eaip, vac, sig)
    if known is not None:                 # the same package, all of it already here: not one page of it read again
        import chart_keep
        chart_keep.claim(data, [f"{root}/{pick['cycle']}/{name}" for root, name in chart_keep._listed(data) or ()])
        return {'name': pick['name'], 'cycle': pick['cycle'], **dict(n, unchanged=known), 'stopped': False}
    got = {'eaip': [], 'vac': []}

    def put(src, folder, name, member):
        target = safe_path(folder, name)
        if target.is_file():
            n['unchanged'] += 1
            got['eaip' if folder == eaip else 'vac'].append(name)
            return
        body = src.read(member, PDF_MAX)
        if body is None:
            return
        n['bytes'] += len(body)
        if n['bytes'] > TOTAL_MAX:
            raise ValueError('too-large')
        folder.mkdir(parents=True, exist_ok=True)
        _write(target, body)
        n['copied'] += 1
        got['eaip' if folder == eaip else 'vac'].append(name)
    stopped = False
    try:
        with _source(pick) as src:
            menu = src.read(html + proc_sia.MENU_NAME, PAGE_MAX)
            if menu is None:
                raise ValueError('no-menu')
            codes = proc_sia.icao_list(menu.decode('utf-8', 'replace'))[:MAX_AERODROMES]
            for i, icao in enumerate(codes):
                if stop():
                    stopped = True
                    break
                page = src.read(html + proc_sia.page_name(icao), PAGE_MAX)
                if page is not None:
                    cited = proc_sia.pdf_names(icao, page.decode('utf-8', 'replace'))
                    names = [x for x in cited if (m := CHART_NAME.fullmatch(x)) and m.group(1) == icao][:MAX_CHARTS] + [x for x in cited if (m := DATA_NAME.fullmatch(x)) and m.group(1) == icao][:MAX_DATA]
                    for name in names:
                        if stop():
                            stopped = True
                            break
                        put(src, eaip, name, f'{html}Cartes/{icao}/{name}')
                if stopped:
                    break
                if progress:
                    progress(i + 1, len(codes))
            prefix = _vac_prefix(pick['base'])
            if prefix and not stopped:
                for folder, form in ((prefix, VAC_NAME), (prefix[:-len(VAC_DIR)] + VACH_DIR, VACH_NAME)):
                    for name in [x for x in src.names(folder) if form.fullmatch(x)]:
                        if stop():
                            stopped = True
                            break
                        put(src, vac, name, folder + name)
    except (zipfile.BadZipFile, zlib.error, NotImplementedError, KeyError, EOFError, RuntimeError) as e:      # as in take: said as unreadable
        raise ValueError(f'unreadable: {type(e).__name__}') from None
    finally:
        _claim(data, [f"{root}/{pick['cycle']}/{name}" for root in got for name in got[root]])
    if not stopped:                       # a complete copy only: a stopped one is read again at the next pass
        eaip.parent.mkdir(parents=True, exist_ok=True)
        _write(eaip.parent / DONE_NAME, json.dumps({'package': sig, **got}, ensure_ascii=True, separators=(',', ':')).encode('ascii'))
    return {'name': pick['name'], 'cycle': pick['cycle'], **n, 'stopped': stopped}
