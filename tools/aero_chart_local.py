"""The charts that the readers of the eAIP have already put on this workstation, as a source of the per-page chart file (`tools/aero_charts.py`; SOG-0843, the relay's GO of 9 Dec 2026:
« charts-build prend comme originaux les PDF déjà sur le poste »). ZERO network: nothing here asks anything of anybody; it lists, hashes and reads files that exist.

Two places under data/local/ (never published, never synchronised):
  * `eaip/<cycle>/`, the cache of the French procedure reader (tools/proc_sia.py: the AD 2 pages, the coding tables, the final ILS / LOC approach charts). Only the files whose PUBLISHED name says
    a chart kind of the closed list are listed: `AD_2_<ICAO>_<KIND>_….pdf` with KIND in ADC APDC GMC SID STAR IAC VAC. The coding tables (`DATA`) and anything else are not charts and are not listed;
  * `vac/<cycle>/`, the VAC of the VFR atlas (tools/regen/vfr.py, the eAIP package): `AD-2.<ICAO>.pdf`, genre VAC.
For each place, ONE cycle: the most recent folder `AAAA-MM-JJ` that is not later than the cycle in force (the 28-day calendar of proc_ead.lib_cycle, AIRAC 2401 = 2024-01-25) and holds at least one
chart of the closed form — the rule of the procedures (92cd8ddc6; the ergonomist's decision of 9 Dec 2026: one rule for the charts and the procedures). A cycle downloaded ahead is not yet in force;
an older one is read when it is the most recent on the disk, and each of its entries says its `cycle`, so that the page marks it « périmé ». Every folder on the way is a real folder and
every file a real file (no link, no junction, no reparse point) of at most 32 MB; at most MAX_FILES names are listed per folder.
The title of an entry is the published file name without `.pdf` (`titleFrom: 'file'`), its genre the kind that this name says (`genreFrom: 'published'`). Nothing is calibrated here except a VAC:
  * a VAC goes through `automatic_seed` of `vac_auto` (tools/report-vfr, the suite's own reader since 14 December 2026) in a bounded child (`tools/pdf_vac_child.py`, through pdf_guard: a hashed owned
    copy under data/local/upload/, one child per PDF, the `vectors` libraries required). Its answer is revalidated here field by field. A VAC that it does not calibrate stays listed, without calage;
    the calage is `automatic` (« calage automatique, à vérifier » on the Map, Q-0323);
  * an IAC, a SID, a STAR, an ADC… is listed without calage, and never superposable until a calage exists (the author's workbench, or a GeoPDF).
The file of local sources, `local-sources.json` in the folder of the chart file (aero_charts.FOLDER), is written by the build next to it, never published, and read back by the builder and by the route of the original:
{ schema, tool, files: { <rel>: { sha256, size, mtime } }, read: { <sha256>: { pages, boxes, native, auto? } } }. The hash of a file is recomputed only when its size or its mtime changed; a PDF is read
again (page count, geometry, native and automatic calage) only when its hash or the readers changed (`tool`). Read back, it is an UNTRUSTED input: strict JSON, closed shapes, a relative path of a
closed form under eaip/ or vac/ only; the route recomputes the hash of the bytes it serves. Standard library only."""
import hashlib
import itertools
import json
import math
import os
import re
import stat
import sys
import tempfile
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as A  # noqa: E402
import plan_fit as PFIT  # noqa: E402
import vac_plan_facts as PF  # noqa: E402
import safe_json  # noqa: E402

ROOTS = ('eaip', 'vac')
KINDS = ('ADC', 'APDC', 'GMC', 'SID', 'STAR', 'IAC', 'VAC', 'VACH')
IAC_KINDS = ('IAC', 'SID', 'STAR', 'ADC')      # the charts read by ONE reader (`iac_graticule`, `iac_page`): the graticule printed on the frame of their plan view (the SID and STAR enter it on 16 Dec 2026, the ADC on 1 Jan 2027: a plan with no graduated frame says `few-graduations`, as an IAC does)
NO_POINTS_KINDS = ('ADC',)      # the kinds of IAC_KINDS whose drawing names no waypoint: no calage by named points is tried for them (`aero_charts.iac_todo`), the graticule is the whole of the reading; the published points still judge it
AUTO_KINDS = ('IAC', 'SID', 'STAR', 'ADC', 'VAC', 'VACH')      # the kinds a reader TRIES to calibrate by itself: the graticule of the charts of IAC_KINDS (`iac_page`) and of the VFR atlas (GRATICULE_KINDS). A kind that gains a reader goes here and leaves NO_AUTO_KINDS by itself
NO_AUTO_KINDS = tuple(k for k in KINDS if k not in AUTO_KINDS)      # APDC, GMC: no automatic calage is tried; a page of these with no calage is served with the cause `no-auto` (tools/charts_queue.py)
GRATICULE_KINDS = ('VAC', 'VACH')      # the charts of the VFR atlas, calibrated by their graticule; the circuits are read of a VAC alone (circuits)
CYCLE = re.compile(r'\d{4}-\d{2}-\d{2}')
# a space only inside a name, never two, never before « .pdf », never « .. » (the SIA publishes « …_CAT_ 1_2_3.pdf » at LFBO, « RWY_ 05-23_ENV » at LFBD)
EAIP_NAME = re.compile(r'(?!.*\.\.)AD_2_([A-Z0-9]{4})_(ADC|APDC|GMC|SID|STAR|IAC|VAC)(?:_ ?[A-Za-z0-9.-]+(?: [A-Za-z0-9.-]+)*)*\.pdf')
VAC_NAME = re.compile(r'AD-2\.([A-Z0-9]{4})\.pdf')
DATA_NAME = re.compile(r'(?!.*\.\.)AD_2_([A-Z0-9]{4})_DATA(?:_ ?[A-Za-z0-9.-]+(?: [A-Za-z0-9.-]+)*)*\.pdf')      # the coding tables of the procedures: COPIED to the workstation like a chart, so that the page that opened one works off the network; NEVER listed, read, calibrated or counted as a chart (`_named` does not know them)
VACH_NAME = re.compile(r'AD-3\.(LF\d{3}|[A-Z0-9]{4})\.pdf')      # the heliport charts of the atlas: a heliport of its own (LFnnn) or the H chart of an aerodrome
REL = re.compile(r'(?!.*(?:\.\.|  ))(eaip|vac)/(\d{4}-\d{2}-\d{2})/([A-Za-z0-9][A-Za-z0-9._ -]{0,159}(?<! )\.pdf)')
NAME_MAX = 160
MAX_FILES = 20000                      # names listed in one folder of a cycle
MANIFEST = A.FOLDER + ('local-sources.json',)
MAX_MANIFEST = 16 * 1024 * 1024
MANIFEST_DEPTH = 13      # levels under the root that the file of local sources may have: the DEEPEST record the validators allow, plus two (a bound protects against a hostile nesting, it is not a place to grow). That record
#                          is the plan of a VAC, read/<sha>/auto/<page>/plan/axes/<axis>/ends/<end>/xy: 11 levels (the other records are 8 at most). The plan of 18 Dec 2026 took the file past the 8 that it had before:
#                          the reader refused the WHOLE file after ONE VAC was read (`too-deep`). The case K2039 builds that record, measures it and fails when a level is added without this number; the writer
#                          (`write_manifest`) passes its output through the SAME check as the reader (`check_manifest`), so the file is never one that the reader refuses
OPENED = A.FOLDER + ('opened.json',)   # the charts put in data/local/ one by one, by a click in the Map (SOG-0903 lot 2, tools/chart_keep.py)
MAX_OPENED = 4000
MAX_OPENED_BYTES = 1024 * 1024
AUTO_PAGES = 20                        # pdf_vac_child.AUTO_PAGES: a PDF of more pages is not a chart of the atlas (measured: 15 at most, a heliport book)
BLANK_INSIDE_MAX = 0.5          # the share of the frame of the map that the blanks inside it may cover, together
BLANK_FOOTER, BLANK_SIDE = 24, 59          # the two bounds of a rectangle to blank that the parent checks (the reader keeps 25 and 60)
CHILD = os.path.join(TOOLS, 'pdf_vac_child.py')
IAC_CHILD = os.path.join(TOOLS, 'pdf_iac_child.py')      # the graticule labels and the waypoint symbols of the plan of an approach chart (iac_graticule.read)
ADC_CHILD = os.path.join(TOOLS, 'pdf_adc_child.py')      # the same reading, and the runways that the plan of an aerodrome chart draws (vac_plan_facts.read_adc_page)
IAC_PAGES = 2                            # pdf_iac_child.IAC_PAGES: the plan of an approach chart is on its first pages
MAX_IAC_TEXT = 100_000                   # one page of that child: 100 labels of each kind and 600 symbols at most
TIMEOUT = 120                          # seconds for ONE VAC (the child of one PDF)
MAX_TEXT = 10_000
# Three states of an epoch of the circuit reading (`vac_auto.CIRCUIT_READING`), ONE mechanism (the ergonomist, 14 Dec 2026): VALIDATED = its hands are served without a reserve; READABLE =
# served too, and the answer says `validated: false` (the screen says « reading in progress, check on the VAC ») until the reference aerodromes are validated: validation removes the warning,
# never gates the display; any OTHER epoch is a reader that this build does not know: the calage is kept, no hand, and the answer says `newer-reader`, never `not-read`.
CIRCUIT_VALIDATED = (1, 8, 9)          # 1 (bdd6cd9ba), 8 (the readers re-delivered on 9 Dec 2026), 9 (6f5f1f02b): `circuit_rows`, the stage of the rows of a page, is the same in the three (SOG-0863)
CIRCUIT_READABLE = (16, 18, 19, 20, 26, 33, 38, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58)    # 12 to 14 Dec 2026 (3a10e9145, 05492cadf, b6125a1be, 15511854e): the rows of the published final turns, through more stages of the author's tool; 26 (15 Dec 2026, the relay's OK): + raw sourceOnly/doute markers and familyDirectionCandidates, served « to check »; 33 (15 Dec 2026, the LFLE delivery): every raw hand keeps sourceOnly/doute and sourceRole=unqualified-turn, the same rule; 38 (17 Dec 2026; 34, 35, 36 and 37 were never delivered to any workstation, so they are not listed): `circuit_rows` is the one of epoch 33 except the stroke width 1.28 and an open two-point stroke whose fill flag is set (`has_no_fill_area`); the same from 36 to 38, which add the drawn-track model of the page, the printed reference pair (`vac_reference_pair`), the graticule captions read natively (`vac_graticule_labels`: more pages calibrated) and the attachment of entries to proven runways; 43 (19 Dec 2026, the relay's OK): the epoch of the author's reader delivered on 19 Dec (Codex repository, 31282fd3ad to c61ff74e07: one graticule per chart, reciprocal arrows, ULM entries of the auxiliary runways), readable, to check; `circuit_rows` is the same (K1583 pins its hash)
# 46: the same circuit rows; unqualified altitude/height order remains raw evidence, not a read cote.
# 45: the same circuit rows, with trace/heading/none provenance for aircraft type; readable for review.
# 44: source reference signs are separate from tracks; existing final-turn rows unchanged, readable for review.
CIRCUIT_UNDERSTOOD = CIRCUIT_VALIDATED + CIRCUIT_READABLE      # what is accepted, NEVER what is written: the manifest keeps the epoch the child returned (epoch_of); case K1583 is red on a new epoch
CIRCUIT_FORM = 1                       # DECLARED DEBT (SOG-0855 lifts it): the `reading` of the answer to the page stays the form 1 that the page still compares to; the TRUE epoch of the child's read is the field `epoch` next to it. The `reading` of the answer to the page (`base/charts { action: 'circuits' }`, frame/aerodb/chart_pages.js): the form of the rows served, not the author's epoch (whose number moves with his product)
CIRCUIT_HANDS = ('MG', 'MD')
CIRCUIT_UNREAD = ('unsupported-circuit-layout', 'circuit-unread', 'ambiguous-turn-association', 'page-bound', 'failed')
MAX_CIRCUIT_ROWS = 32
MAX_EPOCH = 999                        # the bound of an epoch of the circuit reading, the one the child returned or the one stamped
CIRCUIT_RUNWAY = re.compile(r'(0[1-9]|[12][0-9]|3[0-6])[LRC]?')
CIRCUIT_METHOD = 'published_final_turn_glyph'
CIRCUIT_ID = re.compile(r'[A-Z0-9]{4}:(0[1-9]|[12][0-9]|3[0-6])[LRC]?:M[GD]:auto(-native|-published)?-p[0-9]{1,2}')
# Everything that decides what a read of a PDF gives (SOG-0863, E14): the two children and what they load (the author's tool, pdf_child), the two readers that revalidate their answer (native, local) with the geometry
# they call (ground_geo), the guard that starts the children and its two helpers, and the JSON reader of the answers. NOT the builder (aero_charts, aero_chart_* merge what was read) nor the staging copy: they
# do not change what a PDF says. tests/v3 case K1583 keeps this list at least as big as the import closure of the children.
TOOL_FILES = (('report-vfr', 'vac_auto.py'), ('report-vfr', 'vac_auxiliary_entries.py'), ('report-vfr', 'vac_parser.py'), ('report-vfr', 'vac_source_contract.py'), ('report-vfr', 'vac_trace_geometry.py'), ('report-vfr', 'vac_reviewed.py'), ('report-vfr', 'vac_font_labels.py'), ('report-vfr', 'vac_runway_table.py'), ('report-vfr', 'vac_circuit_indications.py'), ('report-vfr', 'vac_runway_axes.py'), ('report-vfr', 'vac_aircraft_glyphs.py'), ('report-vfr', 'vac_pictogram_paths.py'), ('report-vfr', 'vac_published_turns.py'), ('report-vfr', 'vac_arrow_path_turns.py'), ('report-vfr', 'vac_stroke_hand_evidence.py'), ('report-vfr', 'vac_return_loops.py'), ('report-vfr', 'vac_caption_mask_turns.py'), ('report-vfr', 'vac_family_directions.py'), ('report-vfr', 'vac_glider_glyphs.py'), ('report-vfr', 'vac_map_observations.py'), ('report-vfr', 'vac_source_frames.py'), ('report-vfr', 'vac_trace_roles.py'), ('report-vfr', 'vac_circuit_text.py'), ('report-vfr', 'vac_drawing_conventions.py'), ('report-vfr', 'vac_endpoint_turns.py'), ('report-vfr', 'vac_forward_categories.py'), ('report-vfr', 'vac_heading_overprints.py'), ('report-vfr', 'vac_route_legends.py'), ('report-vfr', 'vac_drawn_tracks.py'), ('report-vfr', 'vac_trace_capture.py'), ('report-vfr', 'vac_track_geometry.py'), ('report-vfr', 'vac_track_metadata.py'), ('report-vfr', 'vac_track_words.py'), ('report-vfr', 'vac_cartographic_symbols.py'), ('report-vfr', 'vac_embedded_panels.py'), ('report-vfr', 'vac_named_references.py'), ('chart_reference_facts.py',), ('report-vfr', 'vac_reference_pair.py'), ('report-vfr', 'vac_graticule_labels.py'), ('pdf_vac_child.py',), ('pdf_geo_child.py',), ('pdf_child.py',), ('aero_chart_native.py',), ('aero_chart_local.py',),
              ('ground_geo.py',), ('pdf_guard.py',), ('pdf_pool.py',), ('low_priority.py',), ('optional_libs.py',), ('state_home.py',), ('safe_json.py',),
              ('iac_graticule.py',), ('pdf_iac_child.py',), ('pdf_adc_child.py',), ('vac_plan_facts.py',), ('plan_fit.py',), ('chart_points.py',))


def tool_print():
    """The hash of the readers: a change of the author's tool, of a child or of anything it loads (TOOL_FILES) reads every PDF again. The name of each file is part of the hash."""
    h = hashlib.sha256()
    for parts in TOOL_FILES:
        h.update('/'.join(parts).encode('utf-8') + b'\0')
        try:
            with open(os.path.join(TOOLS, *parts), 'rb') as f:
                h.update(hashlib.sha256(f.read()).digest())
        except OSError:
            h.update(b'-')
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------ the files on the disk
def in_force(today):
    """The first day of the AIRAC cycle in force on `today` ('AAAA-MM-JJ'): aero_cycles.airac_start, the one function of the cycle in force (SOG-0863, D13)."""
    import aero_cycles
    return aero_cycles.airac_start(today)


def _names(path, counts):
    """The names of a real folder, at most MAX_FILES (counted `source-too-large` beyond); None when it cannot be listed."""
    names = []
    try:
        with os.scandir(path) as it:
            for i, e in enumerate(it):
                if i >= MAX_FILES:
                    counts.add('local', 'source-too-large')
                    break
                names.append(e.name)
    except OSError:
        return None
    return names


def _cycles(data, root, today, counts):
    """The cycle folders of data/local/<root>/ not later than the cycle in force, the most recent first (real folders only, every link of the chain)."""
    top = ('local', root)
    if not (A._chain_ok(data, top) and A._real_dir(os.path.join(data, *top))):
        return []
    names = _names(os.path.join(data, *top), counts) or []
    last = in_force(today)
    return sorted((n for n in names if CYCLE.fullmatch(n) and n <= last and A._chain_ok(data, top + (n,)) and A._real_dir(os.path.join(data, *top, n))), reverse=True)


def read_list(data):
    """The list of the clicks (OPENED): {} when there is none, None when it is there and cannot be read (held by another program, too big, damaged, not a real file): whoever
    writes it then writes nothing, or the copies it names would be taken for a package and hide the other charts."""
    file = os.path.join(os.path.realpath(data), *OPENED)
    if not os.path.lexists(file):
        return {}
    if not A._chain_ok(data, OPENED[:-1]) or A._lstat_file(file, MAX_OPENED_BYTES) is None:
        return None
    try:
        doc, why = safe_json.loads(A._read_file(file, MAX_OPENED_BYTES).decode('utf-8', 'replace'))
    except OSError:
        return None
    if why or not isinstance(doc, dict) or doc.get('schema') != 1 or not isinstance(doc.get('files'), list):
        return None
    return doc


def read_opened(data):
    """The paths under data/local/ (`eaip|vac/<cycle>/<name>`) of the charts put there one by one by a click; an absent or unreadable list is empty."""
    files = (read_list(data) or {}).get('files') or []
    return {r for r in files[:MAX_OPENED] if isinstance(r, str) and REL.fullmatch(r)}


def _named(root, name):
    """(icao, kind) of the published name of a chart of this place, or None."""
    if len(name) > NAME_MAX:
        return None
    if root == 'eaip':
        m = EAIP_NAME.fullmatch(name)
        return (m.group(1), m.group(2)) if m else None
    for pattern, kind in ((VAC_NAME, 'VAC'), (VACH_NAME, 'VACH')):
        m = pattern.fullmatch(name)
        if m:
            return m.group(1), kind
    return None


def listing(data, today, counts):
    """[(rel, icao, kind, title)] of the charts of the two places, each from its most recent cycle not later than the one in force that holds a chart, sorted by rel; with them, one by one, the
    charts that a click put there (`_clicked`): they are no package, so they neither choose the cycle of their place nor hide another chart."""
    out, opened = [], read_opened(data)
    for root in ROOTS:
        for cycle in _cycles(data, root, today, counts):
            names = _names(os.path.join(data, 'local', root, cycle), counts)
            if names is None:
                counts.add('local', 'source-unreadable')
                continue
            found = []
            for name in sorted(names):
                m = _named(root, name)
                if m and f'{root}/{cycle}/{name}' not in opened:
                    found.append((f'{root}/{cycle}/{name}', *m, name[:-4]))
            if found:
                out += found
                break
    return _clicked(data, today, opened, out) if opened else out


def _clicked(data, today, opened, out):
    """`out` with the charts that a click put in data/local/: per published name the most recent cycle. One is left out when its place already lists the same name of that cycle or a newer one, or
    when that place holds a package of a newer cycle (the clicked one is then an old edition); a newer clicked edition replaces the listed one of the same name."""
    held, newest = {}, {root: '' for root in ROOTS}
    for rel, *_ in out:
        root, cycle, name = rel.split('/')
        held[root, name] = cycle
        newest[root] = max(cycle, newest[root])
    seen, more, last = set(), [], in_force(today)
    for rel in sorted(opened, key=lambda r: r.split('/')[1], reverse=True):
        root, cycle, name = rel.split('/')
        m = _named(root, name)
        if not m or cycle > last or (root, name) in seen:
            continue
        if not A._chain_ok(data, ('local', root, cycle)) or A._lstat_file(path_of(data, rel), A.MAX_ORIGINAL) is None:
            continue
        seen.add((root, name))
        if held.get((root, name), '') >= cycle or newest[root] > cycle:
            continue
        more.append((rel, *m, name[:-4]))
    if not more:
        return out
    newer = {(r[0].split('/')[0], r[0].split('/')[2]) for r in more}
    return sorted([r for r in out if (r[0].split('/')[0], r[0].split('/')[2]) not in newer] + more)


def path_of(data, rel, root=None):
    """The path of a chart of `rel`. `root`: the real path of the data folder, when the caller asks for many charts and has resolved it once (a loop of a call: the folder does not change during it; the check of the FILE, link or reparse point, is `A._lstat_file`'s, chart by chart)."""
    return os.path.join(root if root is not None else os.path.realpath(data), 'local', *rel.split('/'))


def _digest(path, known):
    """(sha256, size, mtime) of a real file of 1 byte to 32 MB, the hash taken from `known` when its size and mtime are the ones recorded; None otherwise."""
    st = A._lstat_file(path, A.MAX_ORIGINAL)
    if st is None or st.st_size < 1:
        return None
    if isinstance(known, dict) and known.get('size') == st.st_size and known.get('mtime') == st.st_mtime_ns:
        return known['sha256'], st.st_size, st.st_mtime_ns
    try:
        with open(path, 'rb') as f:
            body = f.read(A.MAX_ORIGINAL + 1)
    except OSError:
        return None
    if len(body) != st.st_size:
        return None
    return hashlib.sha256(body).hexdigest(), st.st_size, st.st_mtime_ns


def scan(data, today, manifest, counts):
    """(rows, files): rows [(sha256, icao, kind, title, path, cycle)] of the charts on the disk, files { rel: { sha256, size, mtime } } for the file of local sources."""
    rows, files = [], {}
    for rel, icao, kind, title in listing(data, today, counts):
        if not A._chain_ok(data, ('local',) + tuple(rel.split('/')[:2])):
            counts.add('local', 'source-unreadable')
            continue
        path = path_of(data, rel)
        got = _digest(path, manifest['files'].get(rel))
        if got is None:
            counts.add('local', 'source-unreadable')
            continue
        files[rel] = {'sha256': got[0], 'size': got[1], 'mtime': got[2]}
        rows.append((got[0], icao, kind, title, path, rel.split('/')[1]))
    return rows, files


def _on_disk(data, parts):
    """What is at data/<parts>, walked from data/ one name at a time and NEVER beyond a link: 'gone' (a name is not found), 'unreadable' (a link or a junction on the way, whose target may be a disk
    that is unplugged, or any other failure: a lock, a disk of synchronisation that does not answer), 'there'."""
    cur = os.path.realpath(data)
    for part in parts:
        cur = os.path.join(cur, part)
        try:
            st = os.lstat(cur)
        except (FileNotFoundError, NotADirectoryError):
            return 'gone'
        except OSError:
            return 'unreadable'
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & A.REPARSE:
            return 'unreadable'
    return 'there'


def unread(data, today, manifest, files):
    """{ rel: record } of the files recorded in `manifest` that this pass did not take up (`files`, from `scan`) because they COULD NOT BE READ: a link or a junction on their way (not looked beyond),
    the chart listed but its file giving nothing, a folder above it that is there and cannot be listed, or the list of the clicks unreadable. Nothing of them is retired (the reads cost hours). A file
    that has left, or that a newer cycle replaces, is not one."""
    listed = {r[0] for r in listing(data, today, A.Counts())}
    clicks = read_list(data) is None
    shut = {}

    def closed(parts):
        if parts not in shut:
            shut[parts] = _on_disk(data, parts) == 'there' and _names(os.path.join(os.path.realpath(data), *parts), A.Counts()) is None
        return shut[parts]

    out = {}
    for rel, record in manifest['files'].items():
        if rel in files:
            continue
        root, cycle, name = rel.split('/')
        state = _on_disk(data, ('local', root, cycle, name))
        if state == 'unreadable' or state == 'there' and (clicks or rel in listed or closed(('local',)) or closed(('local', root)) or closed(('local', root, cycle))):
            out[rel] = record
    return out


# ------------------------------------------------------------------------------------------------ the file of local sources (written by the build, read back as an untrusted input)
def _empty(tool=''):
    return {'schema': 1, 'tool': tool, 'files': {}, 'read': {}}


def check_geometry(g):
    A._exact(g, ('media', 'crop', 'rotate'))
    for b in (g['media'], g['crop']):
        if not isinstance(b, list) or len(b) != 4:
            raise A.Refused('bad-value')
        for v in b:
            A._number(v, -A.MAX_COORD, A.MAX_COORD)
        if b[2] - b[0] < 1 or b[3] - b[1] < 1:
            raise A.Refused('bad-value')
    if A._int(g['rotate'], 0, 270) % 90:
        raise A.Refused('bad-value')
    return g


def check_circuits(c):
    """The circuit attributes the author's tool read on ONE page (SOG-0855 (a)): { reading: 1, rows: [{ runway, hand }], unread: [reason] }. Attributes only: no coordinate, no identifier,
    no verdict; a runway without a row is NOT an absence (the reader gives no proof, FORMAT-VAC.md)."""
    A._exact(c, ('reading', 'rows', 'unread'))
    if type(c['reading']) is not int or c['reading'] not in CIRCUIT_UNDERSTOOD:
        raise A.Refused('bad-value')
    if not isinstance(c['rows'], list) or len(c['rows']) > MAX_CIRCUIT_ROWS or not isinstance(c['unread'], list) or len(c['unread']) > len(CIRCUIT_UNREAD):
        raise A.Refused('bad-shape')
    seen = set()
    for r in c['rows']:
        A._exact(r, ('id', 'runway', 'hand', 'page', 'sha256', 'handMethod', 'status'), ('preferred','details'))      # `preferred: True`: the hand that the chart marks as preferred (FORMAT-VAC.md), when the reader gives it
        if not isinstance(r['runway'], str) or not CIRCUIT_RUNWAY.fullmatch(r['runway']) or r['hand'] not in CIRCUIT_HANDS or (r['runway'], r['hand']) in seen:
            raise A.Refused('bad-value')
        if r.get('preferred', True) is not True or r['handMethod'] != CIRCUIT_METHOD or r['status'] != 'check' or not isinstance(r['id'], str) or not CIRCUIT_ID.fullmatch(r['id']):
            raise A.Refused('bad-value')
        if 'details' in r:
            if not isinstance(r['details'],list) or not 1<=len(r['details'])<=8:raise A.Refused('bad-value')
            for d in r['details']:
                A._exact(d,('aircraftTypes','aircraftBasis','altitudeFt','heightFt'))
                if not d['aircraftTypes'] or not _closed_list(d['aircraftTypes'],META_TYPES,8):raise A.Refused('bad-value')
                if d['aircraftBasis'] not in META_BASES:raise A.Refused('bad-value')
                for name in ('altitudeFt','heightFt'):
                    if d[name] is not None:A._int(d[name],1,100000)
                if d['altitudeFt'] is not None and d['heightFt'] is not None and d['heightFt']>d['altitudeFt']:raise A.Refused('bad-value')
        A._int(r['page'], 1, AUTO_PAGES)
        A._text(r['sha256'], A.SHA, 64)
        seen.add((r['runway'], r['hand']))
    if len(set(c['unread'])) != len(c['unread']) or any(x not in CIRCUIT_UNREAD for x in c['unread']):
        raise A.Refused('bad-value')
    return c


def check_auto(pages):
    """The author's calage of the pages of one VAC: [{ page, size: [w, h], cal: { lon, lat, residual? } | None }], at most AUTO_PAGES."""
    import iac_graticule
    if not isinstance(pages, list) or len(pages) > AUTO_PAGES:
        raise A.Refused('bad-shape')
    seen = set()
    for p in pages:
        A._exact(p, ('page', 'size', 'cal'), ('circuits', 'epoch', 'scale', 'sight', 'plan'))
        if 'scale' in p:
            A._int(p['scale'], iac_graticule.SCALE_RANGE[0], iac_graticule.SCALE_RANGE[1])
        if 'sight' in p and (type(p['sight']) is not str or p['sight'] not in A.SIGHTS):      # the attribute of the page: a closed label, nothing else
            raise A.Refused('bad-value')
        if 'circuits' in p:
            check_circuits(p['circuits'])
        if 'plan' in p:
            try:
                check_plan(p['plan'], p['size'], p['cal'])
            except A.Refused:
                del p['plan']      # a plan that does not pass is dropped ALONE: the page keeps its calage, and the file of local sources keeps its other pages
        if 'epoch' in p:      # the child read this page at an epoch that this build does not understand: the calage is kept, the circuits are not (and the manifest says which epoch it was)
            if 'circuits' in p or A._int(p['epoch'], 1, MAX_EPOCH) in CIRCUIT_UNDERSTOOD:
                raise A.Refused('bad-value')
        if A._int(p['page'], 1, AUTO_PAGES) in seen:
            raise A.Refused('bad-value')
        seen.add(p['page'])
        if not isinstance(p['size'], list) or len(p['size']) != 2:
            raise A.Refused('bad-value')
        for v in p['size']:
            A._number(v, 1, A.MAX_COORD)
        cal = p['cal']
        if cal is not None:
            A._exact(cal, ('lon', 'lat'), ('residual', 'frame', 'blank'))
            if ('frame' in cal) != ('blank' in cal):
                raise A.Refused('bad-shape')
            if 'blank' in cal:
                check_blank(cal['frame'], cal['blank'], p['size'])
            for fit in (cal['lon'], cal['lat']):
                if not A._finite(fit, 4) or fit[0] == fit[2]:
                    raise A.Refused('bad-value')
            if 'residual' in cal:
                A._number(cal['residual'], 0, A.MAX_RESIDUAL)
    return pages


def check_blank(frame, blank, size):
    """The rectangles to blank of one page, top-left points, with the frame of the calibrated map that they were found under: revalidated here, on what the child says. A rectangle never bites that
    frame (it is under it), stays inside the page above its footer, and is 60 pt a side at least; the runway table is kept by the reader itself (vac_auto.clear_of)."""
    w, h = size

    def box(b):
        return A._finite(b, 4) and -1 <= b[0] < b[2] <= w + 1 and -1 <= b[1] < b[3] <= h + 1
    if not box(frame) or not isinstance(blank, list) or not 1 <= len(blank) <= A.MAX_BLANK:
        raise A.Refused('bad-value')
    inside = 0.0
    for b in blank:
        if not box(b):
            raise A.Refused('bad-value')
        below = b[1] >= frame[3]
        corner = (0 <= b[0] - frame[0] <= 1 and 0 <= b[1] - frame[1] <= 1 and b[2] <= frame[2] - 20 and b[3] <= frame[3] - 20 and min(b[2] - b[0], b[3] - b[1]) >= 79)
        if not (below or corner) or b[3] > h - BLANK_FOOTER or b[2] - b[0] < BLANK_SIDE or b[3] - b[1] < BLANK_SIDE:
            raise A.Refused('bad-value')
        if corner and not below:
            inside += (b[2] - b[0]) * (b[3] - b[1])
    # A chart read the wrong way must never hide flight information (Sécurisation, 31 Dec 2026): the blanks INSIDE the frame cover half of it at the most, together; beyond, the record is refused and the map stays whole.
    if inside > BLANK_INSIDE_MAX * (frame[2] - frame[0]) * (frame[3] - frame[1]):
        raise A.Refused('bad-value')


def check_plan(plan, size, cal):
    """The facts that the child read on the PLAN of a page, { frame, axes: [{ ends: [{ runway, xy }, { runway, xy }], width }] }: revalidated on what the child says (SOG-0947). The frame is one of the rectangles that the author's
    reader found under the map (`cal['blank']`), every end stands in it, the two numbers of an axis are reciprocal, no number is printed at two ends, at most PF.MAX_AXES axes, a strip is longer than PF.STRIP_LENGTH_PT[0]."""
    A._exact(plan, ('frame', 'axes'), ('bar', 'north'))
    frame = plan['frame']
    if cal is None or 'blank' not in cal or not A._finite(frame, 4) or not any(all(abs(a - b) <= .05 for a, b in zip(frame, r)) for r in cal['blank']):
        raise A.Refused('bad-value')
    return _check_plan_body(plan)


def check_page_plan(plan, size):
    """The facts that the child read on the plan of an ADC (`vac_plan_facts.read_adc_page`): the same closed form as the plan of a VAC, whose frame is the WHOLE page (`size`)."""
    A._exact(plan, ('frame', 'axes'), ('bar', 'north'))
    if not A._finite(plan['frame'], 4) or not A._finite(size, 2) or any(abs(a - b) > .05 for a, b in zip(plan['frame'], [0.0, 0.0, size[0], size[1]])):
        raise A.Refused('bad-value')
    return _check_plan_body(plan)


def _check_plan_body(plan):
    frame, axes = plan['frame'], plan['axes']
    if not isinstance(axes, list) or not 1 <= len(axes) <= PF.MAX_AXES:
        raise A.Refused('bad-shape')
    names = []
    for axis in axes:
        A._exact(axis, ('ends', 'width'))
        A._number(axis['width'], PF.STRIP_WIDTH_PT[0], PF.STRIP_WIDTH_PT[1])
        ends = axis['ends']
        if not isinstance(ends, list) or len(ends) != 2:
            raise A.Refused('bad-shape')
        for end in ends:
            A._exact(end, ('runway', 'xy'))
            A._text(end['runway'], PF.NUMBER, 3)
            if not A._finite(end['xy'], 2) or not (frame[0] - 1 <= end['xy'][0] <= frame[2] + 1 and frame[1] - 1 <= end['xy'][1] <= frame[3] + 1):
                raise A.Refused('bad-value')
            names.append(end['runway'])
        if PF.reciprocal(ends[0]['runway']) != ends[1]['runway'] or ends[0]['runway'] > ends[1]['runway'] or math.dist(ends[0]['xy'], ends[1]['xy']) < PF.STRIP_LENGTH_PT[0] - 1:
            raise A.Refused('bad-value')
    if len(set(names)) != len(names):
        raise A.Refused('bad-value')
    inside = lambda q: A._finite(q, 2) and frame[0] - 1 <= q[0] <= frame[2] + 1 and frame[1] - 1 <= q[1] <= frame[3] + 1
    if 'bar' in plan:      # the graphic scale: its length on the page and on the ground
        bar = plan['bar']
        A._exact(bar, ('metres', 'pt', 'xy'))
        A._int(bar['metres'], PF.BAR_METRES[0], PF.BAR_METRES[1])
        A._number(bar['pt'], PF.BAR_PT[0], PF.BAR_PT[1])
        if not inside(bar['xy']):
            raise A.Refused('bad-value')
    if 'north' in plan:      # the north arrow: from its tail to its head
        north = plan['north']
        A._exact(north, ('tail', 'head'))
        if not inside(north['tail']) or not inside(north['head']) or not PF.SHAFT_PT[0] - 1 <= math.dist(north['tail'], north['head']) <= PF.SHAFT_PT[1] + 1:
            raise A.Refused('bad-value')
    return plan


def check_iac(v):
    """The calage of the pages of ONE approach chart by its graticule: { sig, pages: [{ page, size, cal: { lon, lat, residual } | None, why }] }, at most IAC_PAGES pages; `sig` the signature of the
    published points and of the aerodrome position it was judged with: another one, the chart is read again. A page has a calage XOR the closed reason why not (iac_graticule.WHY); `on`: how many published
    points have their symbol on them, with a calage."""
    import iac_graticule
    A._exact(v, ('sig', 'pages'))
    A._text(v['sig'], re.compile(r'[0-9a-f]{16}'), 16)
    if not isinstance(v['pages'], list) or len(v['pages']) > IAC_PAGES:
        raise A.Refused('bad-shape')
    seen = set()
    for p in v['pages']:
        A._exact(p, ('page', 'size', 'cal', 'why', 'on'), ('by', 'facts', 'scale', 'dropped', 'droppedWhy', 'tried', 'pointReferences'))
        if 'pointReferences' in p:
            import chart_reference_facts as R
            try: R.check(p['pointReferences'], page=p['page'])
            except ValueError: raise A.Refused('bad-value') from None
        if 'tried' in p:      # the points were tried and were too few, on a page left without a calage by the graticule
            if p['cal'] is not None or p['why'] not in iac_graticule.GRID_OPEN:
                raise A.Refused('bad-value')
            A.PLAN.check_tried(p['tried'], A.Refused, iac_graticule.POINTS_MIN, iac_graticule.MAX_FIXES)
        if 'scale' in p:      # the scale printed on the page (iac_graticule.printed_scale)
            A._int(p['scale'], iac_graticule.SCALE_RANGE[0], iac_graticule.SCALE_RANGE[1])
        A._int(p['on'], 0, iac_graticule.MAX_FIXES)
        if 'dropped' in p or 'droppedWhy' in p:      # the symbols left out of the fit, on a page left without a calage by the points (SOG-0963)
            if p['cal'] is not None or p['why'] not in ('scale-break', 'points-disagree'):
                raise A.Refused('bad-value')
            A.PLAN.check_dropped(p, A.Refused, iac_graticule.MAX_DROPPED)
        if ('by' in p) != ('facts' in p) or ('by' in p and (p['by'] != 'points' or p['cal'] is None or p['on'] < iac_graticule.POINTS_MIN)):
            raise A.Refused('bad-value')
        if 'facts' in p:      # what the calage by the named points measured: metres of the ground for a point of the page, the turn (degrees), the largest miss (points), the offset of the words from their symbols (points)
            f = p['facts']
            A._exact(f, ('metres', 'turn', 'miss', 'bias'), ('dropped', 'droppedWhy'))
            A.PLAN.check_dropped(f, A.Refused, iac_graticule.MAX_DROPPED)      # the symbols left out of the fit (SOG-0963)
            A._number(f['metres'], iac_graticule.POINTS_METRES[0], iac_graticule.POINTS_METRES[1])
            A._number(f['turn'], -180.0, 180.0)
            A._number(f['miss'], 0, iac_graticule.POINTS_RESIDUAL_PT)
            if not isinstance(f['bias'], list) or len(f['bias']) != 2 or not A._finite(f['bias'], 2):
                raise A.Refused('bad-value')
        if A._int(p['page'], 1, IAC_PAGES) in seen or not isinstance(p['size'], list) or len(p['size']) != 2 or (p['cal'] is None) == (p['why'] is None):
            raise A.Refused('bad-value')
        seen.add(p['page'])
        for x in p['size']:
            A._number(x, 1, A.MAX_COORD)
        if p['why'] is not None and p['why'] not in iac_graticule.WHY + iac_graticule.WHY_POINTS:
            raise A.Refused('bad-value')
        cal = p['cal']
        if cal is not None:
            A._exact(cal, ('lon', 'lat', 'residual'), ('lonV', 'latU'))
            A._number(cal['residual'], 0, A.MAX_RESIDUAL)
            for fit in (cal['lon'], cal['lat']):
                if not A._finite(fit, 4) or fit[0] == fit[2] or fit[1] == fit[3]:
                    raise A.Refused('bad-value')
            if ('lonV' in cal) != ('latU' in cal) or ('lonV' in cal and (not A._finite([cal['lonV'], cal['latU']], 2) or 'by' not in p)):      # the cross terms of a turned page: the calage by the named points only
                raise A.Refused('bad-value')
    return v


PAGE_KEYS = frozenset(str(n) for n in range(1, A.NATIVE_READ_PAGES + 1))      # the pages whose geometry and native calage are read: '1' .. '40' (three before the forty: an older file is valid)


def check_read(r):
    """What the readers gave for one PDF: { pages, boxes: { '<n>': geometry }, native: { '<n>': record | None }, auto?: [...] }."""
    A._exact(r, ('pages', 'boxes', 'native'), ('auto', 'circuitReading', 'iac', 'tool'))
    if 'tool' in r:      # the print of the readers that made THIS read, written only when it differs from the one of the file (a chart read alone, by a click, while the others were read by older readers)
        A._text(r['tool'], re.compile(r'[0-9a-f]{64}'), 64)
    if 'iac' in r:
        check_iac(r['iac'])
    if 'circuitReading' in r:      # the epoch the CHILD returned for this read (epoch_of), whatever it is: the launcher understands one (CIRCUIT_UNDERSTOOD) and says the others as « not understood »
        A._int(r['circuitReading'], 0, MAX_EPOCH)      # 0: the child gave no epoch (an older tool) or its pages disagree: the read is kept, nothing of its circuits is understood
    A._int(r['pages'], 1, A.MAX_PAGE)
    for key in ('boxes', 'native'):
        if not isinstance(r[key], dict) or len(r[key]) > A.NATIVE_READ_PAGES:
            raise A.Refused('bad-shape')
        for k, v in r[key].items():
            if k not in PAGE_KEYS:
                raise A.Refused('bad-value')
            if key == 'boxes':
                check_geometry(v)
            elif v is not None and A.check_georef(v)['origin'] != 'native':
                raise A.Refused('bad-value')
    if 'auto' in r:
        check_auto(r['auto'])
        if 'circuitReading' in r and (epoch_of(r['auto']) or 0) != r['circuitReading']:      # the stamp is what the child returned: the pages that it kept must say the same (a stamp of this build's own would not)
            raise A.Refused('bad-value')
    return r


def check_manifest(doc):
    """The file of local sources, validated as a whole (one bad record: none of it is trusted); the ONE check of the reader and of the writer. Raises A.Refused (or KeyError, TypeError, ValueError on a shape that is not one)."""
    A._exact(doc, ('schema', 'tool', 'files', 'read'), ('stopped',))
    if 'stopped' in doc and doc['stopped'] is not True:      # written by a build the page stopped, absent after a whole one
        raise A.Refused('bad-value')
    if doc['schema'] != 1 or not isinstance(doc['files'], dict) or not isinstance(doc['read'], dict) or len(doc['files']) > A.MAX_ENTRIES or len(doc['read']) > A.MAX_ENTRIES:
        raise A.Refused('bad-shape')
    A._text(doc['tool'], re.compile(r'[0-9a-f]{64}|'), 64)
    for rel, v in doc['files'].items():
        A._text(rel, REL, 200)
        A._exact(v, ('sha256', 'size', 'mtime'))
        A._text(v['sha256'], A.SHA, 64)
        A._int(v['size'], 1, A.MAX_ORIGINAL)
        A._int(v['mtime'], 0, 1 << 70)
    for s, r in doc['read'].items():
        A._text(s, A.SHA, 64)
        check_read(r)
        for p in r.get('iac', {}).get('pages', []):
            if 'pointReferences' in p:
                import chart_reference_facts as R
                try: R.check(p['pointReferences'], sha256=s, page=p['page'])
                except ValueError: raise A.Refused('bad-value') from None
    return doc


def read_manifest(data):
    """The file of local sources, validated as a whole (one bad record: none of it is trusted), or an empty one."""
    path = os.path.join(os.path.realpath(data), *MANIFEST)
    if not A._chain_ok(data, MANIFEST[:-1]) or A._lstat_file(path, MAX_MANIFEST) is None:
        return _empty()
    try:
        return check_manifest(A._strict(A._read_file(path, MAX_MANIFEST), MAX_MANIFEST, depth=MANIFEST_DEPTH))
    except (A.Refused, OSError, KeyError, TypeError, ValueError):
        return _empty()


ASIDE_LIMIT = 3      # the copies of a refused file, of THIS print of the readers: three refusals in a row of a file that this very launcher has just written is a defect of the suite, not of the station (Sécurisation, 19 Dec 2026); beyond, nothing is written and the pilot is told
ASIDE_TOTAL = 12      # the copies of a file whatever their print: a ceiling for the folder (each copy is at most the bound of its file); at it, nothing is written either
ASIDE_LIST = 300      # the entries of the folder that are looked at; the rest is ignored
ASIDE_NAMES = ('pages.json', 'local-sources.json')


class AsideFull(A.HeldIndex):
    """The previous chart file is refused in its content and its copies are at their bound: nothing replaces it, nothing is erased (the full build says `aside-full`)."""


class AsideDisk(A.HeldIndex):
    """A refused chart file that could not be put aside (a disk error): nothing replaces it, nothing is erased (the full build says `disk`)."""


def _aside_pattern(name):
    return re.compile(re.escape(name) + r'\.refuse-([0-9a-f]{12})-[0-9]{8}-[0-9]{1,3}')


def aside_counts(folder, name):
    """(the copies of `name` made with THIS print of the readers, the copies of `name` whatever their print): a listing of at most ASIDE_LIST entries, by a strict pattern; a copy is never opened."""
    pattern, mine, total, mark = _aside_pattern(name), 0, 0, tool_print()[:12]
    try:
        with os.scandir(folder) as it:
            for n, e in enumerate(itertools.islice(it, ASIDE_LIST + 1)):
                if n == ASIDE_LIST:      # a listing cut by its bound counts as FULL: the copies beyond it are not counted, so none is made
                    return ASIDE_LIMIT, ASIDE_TOTAL
                m = pattern.fullmatch(e.name)
                if m:
                    total += 1
                    mine += m.group(1) == mark
    except OSError:
        pass
    return mine, total


def aside_room(folder, name):
    """True when a refused `name` can still be put aside."""
    mine, total = aside_counts(folder, name)
    return mine < ASIDE_LIMIT and total < ASIDE_TOTAL


def aside(folder, name):
    """Put the file `name` (a content-refused one) aside, in the same folder: `<name>.refuse-<12 hexadecimals of the print>-<YYYYMMDD>-<n>`, a name never taken, never written over, never erased.
    → (the path of the copy, None) | (None, 'aside-full' | 'disk')."""
    if not aside_room(folder, name):
        return None, 'aside-full'
    day, mark = time.strftime('%Y%m%d', time.gmtime()), tool_print()[:12]
    src = os.path.join(folder, name)
    for n in range(1, ASIDE_TOTAL + 2):
        dest = os.path.join(folder, f'{name}.refuse-{mark}-{day}-{n}')
        if os.path.lexists(dest):
            continue
        try:
            os.rename(src, dest)      # under Windows a rename onto a name that exists fails: nothing is replaced
            return dest, None
        except OSError:
            return None, 'disk'
    return None, 'aside-full'


def aside_or_hold(folder, name):
    """`aside` for the full build: a copy beside the refused file, or an exception that keeps it (`AsideFull`, `AsideDisk`: both are `HeldIndex`, nothing replaces the file)."""
    why = aside(folder, name)[1]
    if why:
        raise AsideFull if why == 'aside-full' else AsideDisk


def unaside(dest, folder, name):
    """Put the copy back where it was (the new file could not take its place)."""
    try:
        os.rename(dest, os.path.join(folder, name))
    except OSError:
        pass


def manifest_state(data):
    """'absent' | 'ok' | 'refused' (the CONTENT is refused: shape, value, depth, size of the text) | 'io' (not a plain file, over the bound, a folder that is not a folder, a read that fails: not a refusal of the content)."""
    path = os.path.join(os.path.realpath(data), *MANIFEST)
    if not A._chain_ok(data, MANIFEST[:-1]):
        return 'io'
    if not os.path.lexists(path):
        return 'absent'
    if A._lstat_file(path, MAX_MANIFEST) is None:
        return 'io'
    try:
        check_manifest(A._strict(A._read_file(path, MAX_MANIFEST), MAX_MANIFEST, depth=MANIFEST_DEPTH))
        return 'ok'
    except OSError:
        return 'io'
    except (A.Refused, KeyError, TypeError, ValueError):
        return 'refused'


def refused(data):
    """True when the file of local sources is THERE and the reader refuses its content: it reads as empty (a job that writes puts it aside, `aside`)."""
    return manifest_state(data) == 'refused'


MAX_STATE_AERODROMES = 2000


def current(man, r, tp=None):
    """Was this read made by the readers of today? The age of the readers is kept PER CHART (the user, 19 Dec 2026: a chart opened is read at once by the current readers, whatever the age of the others):
    the print of the read itself when it has one, else the one of the file."""
    return r.get('tool', man['tool']) == (tp if tp is not None else tool_print())      # `tp`: the print, when the caller asks for many charts (it does not change during a call; computing it opens and hashes every file of TOOL_FILES)


def calibrated(r):
    """A chart read with a calage: a native record on one of its pages, or a page the author's tool calibrated."""
    return any(v is not None for v in r['native'].values()) or any(p['cal'] is not None for p in (r.get('auto') or []) + (r.get('iac') or {}).get('pages', []))


def state(data, today):
    """What the page says of the charts of this workstation (the line « Cartes du poste » of Données, SOG-0843), WITHOUT reading any PDF: the names listed by the rule of the cycles,
    their size and date against the file of local sources (a chart is « read » when its file is the one recorded, with the same readers; « stale » when the file is the one recorded but the readers have changed since: still served, to be read again). { ok, onDisk, read, calibrated, stale, vac, cycle,
    stopped, complete, aerodromes: { ICAO: 'read' | 'stale' | 'unread' } } — `vac` how many of the charts on the disk are VACs of the atlas (data/local/vac/, read or not: 0 is « atlas absent de ce poste », SOG-0851), `vacAt` the aerodromes that have a VAC on this disk (SOG-0903 lot 2: the line « VAC absente » of an aerodrome), `cycle` the oldest cycle of the charts listed (null without any), `stopped` true when the last build was stopped
    with charts left to read, `complete` when every chart on the disk is read; at most MAX_STATE_AERODROMES aerodromes."""
    counts = A.Counts()
    man = read_manifest(data)
    tp, root = tool_print(), os.path.realpath(data)
    on_disk = done = cal = atlas = stale = 0
    cycles, by, vac_at = set(), {}, set()
    for rel, icao, kind, _title in listing(data, today, counts):
        on_disk += 1
        if kind == 'VAC':
            vac_at.add(icao)
        atlas += kind == 'VAC' and rel.startswith('vac/')
        cycles.add(rel.split('/')[1])
        f = man['files'].get(rel)
        st = A._lstat_file(path_of(data, rel, root), A.MAX_ORIGINAL) if f else None
        recorded = man['read'].get(f['sha256']) if st is not None and f['size'] == st.st_size and f['mtime'] == st.st_mtime_ns else None      # the file is the one that was read, by SOME readers
        r = recorded if recorded is not None and current(man, recorded, tp) else None
        if r is not None:
            done += 1
            cal += calibrated(r)
        elif recorded is not None:      # SOG-0863 (E14): read by readers that are not the current ones: `stale`, still served by the chart file, to be read again (never « not read yet »)
            stale += 1
        by.setdefault(icao, []).append('read' if r is not None else 'stale' if recorded is not None else 'unread')
    return {'ok': True, 'onDisk': on_disk, 'read': done, 'calibrated': cal, 'stale': stale, 'vac': atlas, 'vacAt': sorted(vac_at)[:MAX_STATE_AERODROMES], 'cycle': min(cycles) if cycles else None, 'stopped': man.get('stopped') is True and done < on_disk,
            'complete': on_disk > 0 and done == on_disk,
            'aerodromes': {k: 'read' if all(x == 'read' for x in v) else 'unread' if 'unread' in v else 'stale' for k, v in sorted(by.items())[:MAX_STATE_AERODROMES]}}


MAX_MENU = 4 * 1024 * 1024
MAX_PUBLISHED = 5000
_PUBLISHED = {}      # { (cycle, folder mtime, menu size, menu mtime): complete }: cache_complete reads every AD 2 page, so a cycle that has not changed is not read again


def published(data, today):
    """The published list of the French eAIP on this workstation (SOG-0855, the aerodromes with no chart): { ok: True, cycle, outdated, complete, aerodromes: [ICAO] } read from the cache of the
    cycle (`data/local/eaip/<cycle>/`, the most recent not later than the one in force that holds an AD 2 page) and NOTHING else: no network, nothing written. `complete` is `proc_sia.cache_complete`
    (the menu, the AD 2 page of every aerodrome of the menu, and the PDF that each page asks for): only then is an aerodrome absent from `aerodromes` an aerodrome the AIP does not publish. No cycle
    on the disk, an unreadable menu or a menu of more than MAX_PUBLISHED aerodromes: `aerodromes` is empty and `complete` false (never a list that may be partial); { ok: False } on a failure."""
    import proc_sia as S
    none = {'ok': True, 'cycle': None, 'outdated': False, 'complete': False, 'aerodromes': []}
    try:
        top = ('local', 'eaip')
        if not (A._chain_ok(data, top) and A._real_dir(os.path.join(data, *top))):
            return none
        cycle = S.local_cycle(os.path.join(os.path.realpath(data), *top), in_force(today))
        if cycle is None or not CYCLE.fullmatch(cycle) or not A._chain_ok(data, top + (cycle,)):
            return none
        folder = os.path.join(os.path.realpath(data), *top, cycle)
        menu = A._lstat_file(os.path.join(folder, S.MENU_NAME), MAX_MENU)
        out = {**none, 'cycle': cycle, 'outdated': cycle < in_force(today)}
        if menu is None:
            return out
        icaos = S.icao_list(A._read_file(os.path.join(folder, S.MENU_NAME), MAX_MENU).decode('utf-8', 'replace'))
        if not icaos or len(icaos) > MAX_PUBLISHED:
            return out
        key = (cycle, os.stat(folder).st_mtime_ns, menu.st_size, menu.st_mtime_ns)
        if key not in _PUBLISHED:
            _PUBLISHED.clear()
            _PUBLISHED[key] = bool(S.cache_complete(folder))
        return {**out, 'complete': _PUBLISHED[key], 'aerodromes': icaos}
    except (OSError, ValueError, ImportError):
        return {'ok': False, 'reason': 'unreadable'}


ICAO = re.compile(r'[A-Z0-9]{4,5}')
CIRCUIT_STATES = ('not-read', 'newer-reader', 'obsolete', 'unreadable')
CIRCUIT_FAMILY = {'VAC': 'fixed', 'VACH': 'rotary'}      # the family of the aircraft a chart of the atlas is for (SOG-0957): the launcher gives it from the KIND of the file it read, never from a name or a text


def circuits(data, icao, today):
    """What the author's tool read of the circuits of ONE aerodrome's VAC of the atlas (data/local/vac/), WITHOUT reading any PDF and without network (SOG-0855 route (B) (b)):
    { ok: True, icao, cycle, outdated, sha256, reading, epoch, validated, pages, read, rows: [{ runway, hand, page, handMethod, status }], unread: [reason] } or { ok: False, reason } with a closed reason —
    `not-read` (no VAC of this aerodrome on the disk, or not read), `newer-reader` (read by a reader whose epoch this build does not know), `obsolete` (the file changed since the read: its hash is not the one
    that was read, so nothing is said; when only the READERS changed the reading is served with `stale: True`), `unreadable` (the file of local sources or the file on the disk cannot be trusted). The rows are the reader's attributes, never a verdict: no row
    for a runway says nothing about its absence."""
    if not isinstance(icao, str) or not ICAO.fullmatch(icao):
        return {'ok': False, 'reason': 'unreadable'}
    man = read_manifest(data)
    # A VAC is a VAC, whatever its folder (the user, 19 Dec 2026; the ergonomist): the one of the atlas (`vac/`) and the one of the eAIP (`eaip/`, `AD_2_<ICAO>_VAC.pdf`) are read by the same function. When an aerodrome has both,
    # the one with a reading of the circuits and the most RECENT cycle wins; on the same cycle the atlas wins, because it is the only one on which the reader of the hands has been validated (the hands of the eAIP one stay « to check »).
    files = sorted(((r.split('/')[1], r.startswith('vac/'), r) for r, i, kind, _t in listing(data, today, A.Counts()) if i == icao and kind == 'VAC'), reverse=True)
    read_of = lambda r: man['read'].get((man['files'].get(r) or {}).get('sha256'))
    rel = next((r for _c, _a, r in files if (read_of(r) or {}).get('circuitReading') and 'auto' in read_of(r)), files[0][2] if files else None)
    family = CIRCUIT_FAMILY['VAC']      # the circuits are read of a VAC alone: a heliport chart (VACH) is never read for them
    f = man['files'].get(rel) if rel else None
    if f is None:
        return {'ok': False, 'reason': 'not-read'}
    st = A._lstat_file(path_of(data, rel), A.MAX_ORIGINAL) if A._chain_ok(data, ('local',) + tuple(rel.split('/')[:2])) else None
    if st is None:
        return {'ok': False, 'reason': 'unreadable'}
    if f['size'] != st.st_size or f['mtime'] != st.st_mtime_ns:      # the FILE changed: the rows may be of another file, nothing is said
        return {'ok': False, 'reason': 'obsolete'}
    r = man['read'].get(f['sha256'])
    stale = r is not None and not current(man, r)      # the READERS changed (an update): the earlier reading of the same file is still served, marked, until it is read again (SOG-0955); the age is the one of THIS read
    if r is None or 'auto' not in r or not r.get('circuitReading'):      # never read, or a read with no epoch (an older file: the next build reads it again) or whose child gave none
        return {'ok': False, 'reason': 'not-read'}
    if r['circuitReading'] not in CIRCUIT_UNDERSTOOD:      # read, by a reader that this build does not know: said as such
        return {'ok': False, 'reason': 'newer-reader'}
    rows, unread = [], set()
    for p in r['auto']:
        c = p.get('circuits')
        if c is None:      # a page whose circuits were not understood (another epoch of the tool): said, never an absence
            unread.add('failed')
            continue
        rows += [{'runway': x['runway'], 'hand': x['hand'], 'page': x['page'], 'handMethod': x['handMethod'], 'status': x['status'], 'family': family, **({'details':x['details']} if 'details' in x else {}), **({'preferred': True} if x.get('preferred') is True else {})} for x in c['rows']]
        unread.update(c['unread'])
    cycle = rel.split('/')[1]
    return {'ok': True, 'icao': icao, 'cycle': cycle, 'outdated': cycle < in_force(today), 'sha256': f['sha256'], 'reading': CIRCUIT_FORM, 'epoch': r['circuitReading'], 'validated': r['circuitReading'] in CIRCUIT_VALIDATED and not stale and rel.startswith('vac/'), 'pages': r['pages'], 'read': len(r['auto']), 'rows': rows,
            'unread': sorted(unread), 'onTrace': on_track(data, f['sha256']), **({'stale': True} if stale else {})}


_WROTE = {}      # path -> (size, mtime) of the file this launcher wrote and validated last: a file that is still that one is not read again to be judged


def write_manifest(data, doc, note=None):
    """Replace the file of local sources (its folder is the one of the chart file); nothing to list removes it. Written only when its bytes change, and only bytes that the reader accepts. A file there that the
    reader REFUSES (its content) is put aside, never erased (`aside`; `note['aside']` names it, `note['why']` says why a write did not happen: 'aside-full' | 'disk'); False when nothing was written."""
    note = note if note is not None else {}
    folder = os.path.join(os.path.realpath(data), *MANIFEST[:-1])
    target = os.path.join(folder, MANIFEST[-1])
    if not A._chain_ok(data, MANIFEST[:-1]):
        note['why'] = 'disk'
        return False

    def judged():
        try:
            st = os.lstat(target)
        except OSError:
            return 'absent'
        return 'ok' if _WROTE.get(target) == (st.st_size, st.st_mtime_ns) else manifest_state(data)
    if not doc['files']:
        state = judged()
        if state == 'refused':      # nothing to list, and a file that cannot be read: it is put aside, not removed
            dest, why = aside(folder, MANIFEST[-1])
            if why:
                note['why'] = why
                return False
            note.setdefault('aside', []).append('local-sources')
            return True
        try:
            if state != 'absent' and A._lstat_file(target, MAX_MANIFEST) is not None:
                os.remove(target)
        except OSError:
            pass
        _WROTE.pop(target, None)
        return True
    raw = json.dumps(doc, ensure_ascii=False, separators=(',', ':'), sort_keys=True, allow_nan=False).encode('utf-8')
    if len(raw) > MAX_MANIFEST:
        note['why'] = 'disk'
        return False
    try:
        check_manifest(A._strict(raw, MAX_MANIFEST, depth=MANIFEST_DEPTH))      # the writer never writes what the reader would refuse: the same bytes, the same bound, the same validation
    except (A.Refused, KeyError, TypeError, ValueError):
        note['why'] = 'disk'
        return False
    try:
        if A._lstat_file(target, MAX_MANIFEST) is not None and A._read_file(target, MAX_MANIFEST) == raw:
            return True
    except OSError:
        pass
    state = judged()
    if state == 'io':
        note['why'] = 'disk'
        return False
    if state == 'refused' and not aside_room(folder, MANIFEST[-1]):      # said BEFORE anything is written
        note['why'] = 'aside-full'
        return False
    os.makedirs(folder, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.local-sources-', suffix='.tmp', dir=folder)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())      # on the disk BEFORE the replacement, as the chart file is (aero_charts.build): a power cut leaves the old manifest or the new one, never a half file under the name
        dest = None
        if state == 'refused':      # the order: the new file is ready and read back above; the old one is put aside; the new one takes its place; if that fails, the old one comes back
            dest, why = aside(folder, MANIFEST[-1])
            if why:
                note['why'] = why
                return False
        if not A._replace(temp, target, None):
            if dest:
                unaside(dest, folder, MANIFEST[-1])
            note['why'] = 'disk'
            return False
        if dest:
            note.setdefault('aside', []).append('local-sources')
        try:
            st = os.lstat(target)
            _WROTE[target] = (st.st_size, st.st_mtime_ns)
        except OSError:
            pass
        return True
    finally:
        try:
            os.remove(temp)
        except OSError:
            pass


def rels_of(data, sha):
    """[the parts under data/] of every local original that the file of local sources names under this hash, the most recent cycle first (then by name): a chart that did not change from one cycle to the next has the SAME bytes under
    two names, and the older copy is the first to leave (a copy made room for another is the one opened longest ago). The route of the original tries them in this order, each checked for its chain and its hash."""
    files = read_manifest(data)['files']
    return [('local',) + tuple(r.split('/')) for r in sorted((r for r in files if files[r]['sha256'] == sha), key=lambda r: (r.split('/')[1], r.rsplit('/', 1)[-1], r), reverse=True)]


def rel_of(data, sha):
    """The first of `rels_of`, or None."""
    return next(iter(rels_of(data, sha)), None)


def epoch_of(pages):
    """The `circuitReading` epoch that the CHILD returned for the pages of one VAC (SOG-0863, E15): the one that the pages agree on, read from the circuits it kept or from the epoch it marked (a page that says nothing does not vote); None when no page
    says (an older tool) or when they disagree; the manifest then stamps 0 (« the child gave no epoch »), a read that is kept and not read again."""
    found = {p['circuits']['reading'] if 'circuits' in p else p.get('epoch') for p in pages or []} - {None}      # a page that says nothing (no circuits, no epoch) is said « not understood » by circuits(), it does not vote
    return found.pop() if len(found) == 1 else None


# ------------------------------------------------------------------------------------------------ the automatic calage of a VAC (a bounded child)
def auto_of(text, number, sha=None):
    """One page of the answer of the child, revalidated: { page, size, cal, circuits? } (check_auto); ValueError on anything else. `sha`: the hash of the PDF that was read: a circuit row that
    names another PDF or another page than this one is refused."""
    if not isinstance(text, str) or len(text) > MAX_TEXT + MAX_TRACK_TEXT:
        raise ValueError('page')
    doc, why = safe_json.loads(text)
    if why or not isinstance(doc, dict) or not {'size', 'cal'} <= set(doc) <= {'size', 'cal', 'circuits', 'scale', 'sight', 'tracks', 'plan'}:
        raise ValueError('page')
    if len(text) > MAX_TEXT and len(json.dumps({k: v for k, v in doc.items() if k != 'tracks'})) > MAX_TEXT:      # the tracks alone may pass the bound of a page
        raise ValueError('page')
    cal = doc['cal']
    rec = {'page': number, 'size': doc['size'], 'cal': None}
    if doc.get('scale') is not None:      # the scale printed on the page, read by the child (iac_graticule.printed_scale): revalidated by check_auto below
        rec['scale'] = doc['scale']
    if doc.get('sight') is not None:      # the attribute of the page (a label), read by the child from the text it already had: revalidated by check_auto below, never a text
        rec['sight'] = doc['sight']
    plan = doc.get('plan')      # the runway strips of the plan sheet, read by the child (tools/vac_plan_facts.py): revalidated by check_auto below
    circuits = doc.get('circuits')
    if circuits is not None:
        if isinstance(circuits, dict) and type(circuits.get('reading')) is int and circuits['reading'] not in CIRCUIT_UNDERSTOOD:
            if not 1 <= circuits['reading'] <= MAX_EPOCH:
                raise ValueError('page')
            rec['epoch'] = circuits['reading']
            circuits = None      # another epoch of the reading: the calage is kept, the circuits of the page are not understood, and the epoch is kept to be said
        else:
            try:
                rec['circuits'] = check_circuits(circuits)
            except (A.Refused, TypeError, KeyError):
                raise ValueError('page') from None
            if any(r['page'] != number or (sha is not None and r['sha256'] != sha) for r in rec['circuits']['rows']):
                raise ValueError('page')
    if cal is not None:
        second = {'mapFrameBoundsPdf', 'blankBoundsPdf'}
        if not isinstance(cal, dict) or set(cal) - second != {'longitude', 'latitude', 'residualPdfPt'} or len(set(cal) & second) == 1:
            raise ValueError('page')
        rec['cal'] = {'lon': cal['longitude'], 'lat': cal['latitude']}
        r = cal['residualPdfPt']
        if type(r) in (int, float) and 0 <= r <= A.MAX_RESIDUAL:
            rec['cal']['residual'] = r
        if second <= set(cal):
            rec['cal'].update(frame=cal['mapFrameBoundsPdf'], blank=cal['blankBoundsPdf'])
    if plan is not None:
        rec['plan'] = plan
    try:
        check_auto([rec])
    except A.Refused:
        raise ValueError('page') from None
    return rec


# ------------------------------------------------------------------------------------------------ the tracks that the reader found and nobody reviewed, kept beside the reads (one file a PDF)
TRACKS = ('tracks',)                   # under the folder of the chart file: <sha256>.json. NOT in the file of local sources: one bad record there loses every read
TRACKS_SCHEMA = 2                      # 2: a third place in each track, what the reader read about it (maps.16); no earlier form is read (an alpha: the next read writes this one)
MAX_TRACK_TEXT = 160_000               # pdf_vac_child.TRACK_CHARS and its wrapping
TRACK_DEPTH = 10      # the deepest track file is 7 levels (pages/page/tracks/track/segments/segment/point), the reader took 8: no margin; the writer reads its output with this bound
MAX_TRACK_FILE = 2 * 1024 * 1024       # pdf_vac_child.PDF_TRACK_CHARS and the sizes of twenty pages


META_PHASES = ('departure', 'arrival', 'mixed', 'unknown')
META_HANDS = ('MD', 'MG')
META_TYPES = ('all', 'glider', 'helicopter', 'jet', 'powered-aircraft', 'towing', 'turboprop', 'ultralight')
META_SCOPES = ('default-all', 'explicit')
META_BASES = ('trace', 'heading', 'none')
META_KEYS = ('runways', 'hands', 'phase', 'aircraftTypes', 'aircraftScope', 'aircraftBasis', 'closed', 'altitudeFt', 'heightFt')      # what the child keeps of what the reader read about a track (pdf_vac_child.meta_of)
META_RUNWAY = re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
MAX_META_RUNWAYS = 8
META_FEET = 60000


def _closed_list(v, allowed, most):
    """True for a list of at most `most` values of `allowed`, sorted, each once."""
    return isinstance(v, list) and len(v) <= most and all(isinstance(x, str) and x in allowed for x in v) and v == sorted(set(v))


def check_vertical(rows):
    keys={'altitudeFt','heightFt','altitudeReference','heightReference','aircraftTypes','aircraftBasis','source'}
    if not isinstance(rows,list) or len(rows)>128:return False
    for r in rows:
        if not isinstance(r,dict) or set(r)!=keys or any(r[k]is not None and (type(r[k])is not int or not 0<=r[k]<=META_FEET) for k in ('altitudeFt','heightFt')):return False
        if r['altitudeReference']not in (None,'AMSL','MSL','STD') or r['heightReference']not in (None,'AGL','ASFC','AAL') or r['aircraftBasis']not in ('caption','trace','unknown') or not _closed_list(r['aircraftTypes'],META_TYPES,8):return False
        src=r['source']
        if not isinstance(src,dict) or set(src)!={'sha256','page','box'} or not isinstance(src['sha256'],str) or not re.fullmatch('[a-f0-9]{64}',src['sha256']) or type(src['page'])is not int or not 1<=src['page']<=2000 or not A._finite(src['box'],4) or any(abs(n)>10000 for n in src['box']):return False
    return True


META_ARROWS = 16      # pdf_vac_child.MAX_META_ARROWS
META_ARROW_PAGE = 10000      # pdf_vac_child.ARROW_PAGE_LIMIT


def check_arrows(rows):
    """The optional `arrows` of a track: at most META_ARROWS of exactly `{ at: [x, y], axis: [dx, dy] }`, in points of the page, `at` within the page bounds, `axis` a unit direction (to 1e-3), each tip once, sorted as the child writes them. True, or False for anything else."""
    if not isinstance(rows, list) or not 0 < len(rows) <= META_ARROWS:
        return False
    num = lambda v: type(v) in (int, float) and -1e9 <= v <= 1e9  # noqa: E731      # a comparison, never `isfinite`: a huge integer would raise OverflowError there; NaN and infinity fail it
    seen = []
    for r in rows:
        if not isinstance(r, dict) or set(r) != {'at', 'axis'}:
            return False
        at, axis = r['at'], r['axis']
        if not all(isinstance(p, list) and len(p) == 2 and all(num(v) for v in p) for p in (at, axis)) or any(abs(v) > META_ARROW_PAGE for v in at) or abs(math.hypot(*axis) - 1) > 1e-3:
            return False
        seen.append(at)
    return seen == sorted(seen) and len({tuple(a) for a in seen}) == len(seen)


META_AIRCRAFT = 16      # pdf_vac_child.MAX_AIRCRAFT


def check_aircraft(rows):
    """The optional `aircraft` of a page of tracks: at most META_AIRCRAFT of exactly `{ at: [x, y], axis, state }`, `at` within the page bounds, `state` `read` with an `axis` that is a unit direction (to 1e-3) or `doubt` with `axis` None; each
    centre once, sorted as the child writes them. True, or False for anything else."""
    if not isinstance(rows, list) or not 0 < len(rows) <= META_AIRCRAFT:
        return False
    num = lambda v: type(v) in (int, float) and -1e9 <= v <= 1e9  # noqa: E731      # a comparison, never `isfinite`: a huge integer would raise OverflowError there; NaN and infinity fail it
    seen = []
    for r in rows:
        if not isinstance(r, dict) or set(r) != {'at', 'axis', 'state'}:
            return False
        at, ax, st = r['at'], r['axis'], r['state']
        if not (isinstance(at, list) and len(at) == 2 and all(num(v) for v in at)) or any(abs(v) > META_ARROW_PAGE for v in at):
            return False
        if not (st == 'read' and isinstance(ax, list) and len(ax) == 2 and all(num(v) for v in ax) and abs(math.hypot(*ax) - 1) <= 1e-3 or st == 'doubt' and ax is None):
            return False
        seen.append(at)
    return seen == sorted(seen) and len({tuple(a) for a in seen}) == len(seen)


META_ROUTE_ROLES = ('arrival', 'departure')
META_ROUTE_POINT = re.compile(r'[A-Z][A-Z0-9]{0,4}')      # pdf_vac_child.ROUTE_POINT: the named point of a route legend


def check_route(r):
    """The optional `route` of a track (SERA, 24 Dec 2026): exactly `{ role: 'arrival' | 'departure', point }`, the point one to five capitals or digits, the first a capital. True, or False for anything else."""
    return isinstance(r, dict) and set(r) == {'role', 'point'} and r['role'] in META_ROUTE_ROLES and isinstance(r['point'], str) and META_ROUTE_POINT.fullmatch(r['point']) is not None


def check_meta(m):
    """What the reader read about ONE track (maps.16), exactly `META_KEYS` (and, when a route legend binds the track, its `route`), every value in its closed list or bound: True, or False for anything else."""
    if not isinstance(m, dict) or set(m)-{'verticalObservations','route','arrows'} not in (set(META_KEYS),set(META_KEYS)-{'aircraftBasis'}) or 'verticalObservations'in m and not check_vertical(m['verticalObservations']) or 'route' in m and not check_route(m['route']) or 'arrows' in m and not check_arrows(m['arrows']):
        return False
    rows = m['runways']
    return (isinstance(rows, list) and len(rows) <= MAX_META_RUNWAYS and all(isinstance(r, str) and META_RUNWAY.fullmatch(r) for r in rows) and rows == sorted(set(rows))
            and m.get('aircraftBasis','none') in META_BASES
            and _closed_list(m['hands'], META_HANDS, 2) and m['phase'] in META_PHASES and _closed_list(m['aircraftTypes'], META_TYPES, len(META_TYPES)) and m['aircraftScope'] in META_SCOPES
            and (m['closed'] is None or type(m['closed']) is bool)
            and all(m[k] is None or (type(m[k]) is int and 0 <= m[k] <= META_FEET) for k in ('altitudeFt', 'heightFt')))


def check_tracks(tracks,sha256=None):
    """[[id, [[[u, v], …], …], meta], …] within the bounds of the child: True, or False for anything else (a track of two places, the form of before, is not kept)."""
    if not isinstance(tracks, list) or len(tracks) > 256:
        return False
    points = 0
    for t in tracks:
        if not (isinstance(t, list) and len(t) in (3,4) and isinstance(t[0], str) and 0 < len(t[0]) <= 96 and isinstance(t[1], list) and len(t[1]) <= 512 and check_meta(t[2])):
            return False
        if len(t)==4:
            from chart_reference_facts import check_link
            if not check_link(t[3],sha256) or len(t[1])!=1 or not isinstance(t[1][0],list) or len(t[1][0])!=2:return False
        for s in t[1]:
            if not isinstance(s, list):
                return False
            points += len(s)
            if points > 20_000 or not all(A._finite(p, 2) for p in s):
                return False
    return True


def tracks_in(text):
    """The tracks of one page of the child's answer, revalidated: [[id, segments]] | None (not kept). A bad shape loses the tracks of the page, never its calage."""
    doc, why = safe_json.loads(text) if isinstance(text, str) and len(text) <= MAX_TEXT + MAX_TRACK_TEXT else (None, 'size')
    tracks = None if why or not isinstance(doc, dict) else doc.get('tracks')
    return tracks if check_tracks(tracks) else None


def aircraft_in(text):
    """The aircraft symbols of one page of the child's answer, revalidated: [{ at, azimuth, state }] | None (none, or not kept). A bad shape loses the symbols of the page, never its tracks."""
    doc, why = safe_json.loads(text) if isinstance(text, str) and len(text) <= MAX_TEXT + MAX_TRACK_TEXT else (None, 'size')
    rows = None if why or not isinstance(doc, dict) else doc.get('aircraft')
    return rows if check_aircraft(rows) else None


def write_tracks(data, sha, pages, tracks, aircraft=None):
    """Replace the kept tracks of one PDF: { schema, sha256, pages: { '<n>': { size, tracks[, aircraft] } } }, only the pages whose tracks are kept (`aircraft`: the symbols of that page, when the reader read some; a page of symbols without tracks is not kept). Atomic; best effort (no file: « not kept »)."""
    folder = os.path.join(os.path.realpath(data), *A.FOLDER, *TRACKS)
    if not A.SHA.fullmatch(sha) or not A._chain_ok(data, A.FOLDER + TRACKS):
        return False
    sizes = {p['page']: p['size'] for p in pages}
    doc = {'schema': TRACKS_SCHEMA, 'sha256': sha, 'pages': {str(n): {'size': sizes[n], 'tracks': t, **({'aircraft': aircraft[n]} if aircraft and aircraft.get(n) else {})} for n, t in sorted(tracks.items()) if sizes.get(n) is not None}}
    if not doc['pages']:      # nothing kept: no file (an older one says something else)
        try:
            os.remove(os.path.join(folder, sha + '.json'))
        except OSError:
            pass
        return True
    temp = None
    try:
        raw = json.dumps(doc, separators=(',', ':'), allow_nan=False).encode('utf-8')
        if len(raw) > MAX_TRACK_FILE or safe_json.loads_strict(raw, MAX_TRACK_FILE, depth=TRACK_DEPTH)[1]:      # never a file the reader refuses
            return False
        os.makedirs(folder, exist_ok=True)
        fd, temp = tempfile.mkstemp(prefix='.tracks-', suffix='.tmp', dir=folder)
        with os.fdopen(fd, 'wb') as f:
            f.write(raw)
        os.replace(temp, os.path.join(folder, sha + '.json'))
        temp = None
        return True
    except (OSError, ValueError):
        return False
    finally:
        if temp:
            try:
                os.remove(temp)
            except OSError:
                pass


def prune_tracks(data, shas):
    """Remove the kept tracks of the PDFs that are not read any more (a chart reissued or gone); only files of the closed name <sha256>.json."""
    folder = os.path.join(os.path.realpath(data), *A.FOLDER, *TRACKS)
    if not A._chain_ok(data, A.FOLDER + TRACKS):
        return
    try:
        names = os.listdir(folder)
    except OSError:
        return
    for name in names:
        if name.endswith('.json') and A.SHA.fullmatch(name[:-5]) and name[:-5] not in shas:
            try:
                os.remove(os.path.join(folder, name))
            except OSError:
                pass


def read_tracks(data, sha):
    """{ page: { size, tracks } } kept for this PDF by this workstation's reader; {} when there is no file or it is refused (untrusted: bounded, strict, revalidated)."""
    path = os.path.join(os.path.realpath(data), *A.FOLDER, *TRACKS, sha + '.json')
    if not A.SHA.fullmatch(sha) or not A._chain_ok(data, A.FOLDER + TRACKS) or A._lstat_file(path, MAX_TRACK_FILE) is None:
        return {}
    try:
        doc = A._strict(A._read_file(path, MAX_TRACK_FILE), MAX_TRACK_FILE, depth=TRACK_DEPTH)
        A._exact(doc, ('schema', 'sha256', 'pages'))
        if doc['schema'] != TRACKS_SCHEMA or doc['sha256'] != sha or not isinstance(doc['pages'], dict) or len(doc['pages']) > AUTO_PAGES:
            return {}
        out = {}
        for n, p in doc['pages'].items():
            A._exact(p, ('size', 'tracks'), ('aircraft',))
            if not (n.isdigit() and 1 <= int(n) <= AUTO_PAGES) or not A._finite(p['size'], 2) or not check_tracks(p['tracks'],sha) or 'aircraft' in p and not check_aircraft(p['aircraft']):
                return {}
            out[int(n)] = p
        return out
    except (A.Refused, OSError, KeyError, TypeError, ValueError):
        return {}


MAX_ON_TRACK = 64


def on_track(data, sha):
    """The drawn tracks of this PDF that carry a hand (maps.16, `onTrace` of the circuits): [{ runway, hand, id, page }] for every track of the kept file (this workstation's reader) that has exactly ONE hand, once for each runway the reader
    gave it, sorted by runway, hand and id, at most MAX_ON_TRACK. A track with two hands, or none, is not there (never a choice between two); no file, or a file that is refused: []. Nothing is read from a PDF."""
    out = []
    for page, kept in sorted(read_tracks(data, sha).items()):
        for tid, _segments, meta, *_link in kept['tracks']:      # a track of a reference (VAC/VACH) has a fourth element, its link: not needed here
            if len(meta['hands']) == 1:
                out += [{'runway': r, 'hand': meta['hands'][0], 'id': tid, 'page': page} for r in meta['runways']]
    return sorted(out, key=lambda x: (x['runway'], x['hand'], x['id'], x['page']))[:MAX_ON_TRACK]


def auto_read(data, originals, cancelled=None, versions_of=None, child=None, deadline=None, clock=None, progress=None, workers=None, checkpoint=None):
    """({ sha256: [page] }, [(source, code, n)]): the author's calage of every VAC ({ sha256: path }); see the header. A missing `vectors` library is said once and nothing is read. The VACs are read by up
    to `pdf_pool.size()` bounded children at once (SOG-0903 lot 4), the answers taken one at a time here; no limit of time (a pause by a gesture of the pilot keeps what was read, the rest is read next time);
    `deadline` (seconds, with `clock`) stays for the cases that ask for one; `workers` is for the cases."""
    import aero_chart_native as N
    import aip_capture
    import pdf_guard
    import pdf_pool
    out, counts = {}, {}

    def count(code, n=1):
        counts[code] = counts.get(code, 0) + n
    try:
        pdf_guard.require('vectors', versions_of)
    except pdf_guard.PdfError:
        return {}, [('local', 'auto-unavailable', 1)] if originals else []
    clock = clock or time.monotonic
    limit = None if deadline is None else clock() + deadline
    shas = sorted(originals)

    def one(sha, cancel):
        body = N._bytes(originals[sha], sha)
        if not body:
            return ('count', 'original-mismatch' if body == b'' else 'auto-unreadable')
        try:
            with aip_capture.staged_pdf(body, data) as (root, path):
                res = pdf_guard.read_many(str(root), [str(path)], pack=1, timeout=TIMEOUT, child=child or CHILD, versions_of=versions_of, cancel=cancel)[0]
        except pdf_guard.PdfError as e:
            if e.reason in ('missing', 'version', 'failed'):
                return ('stop', 'auto-unavailable')
            return None if e.reason == 'cancelled' else ('count', 'auto-timeout' if e.reason == 'timeout' else 'auto-unreadable')      # a reading too LONG is said as such: it is taken again, a PDF unreadable is not
        except (OSError, ValueError):
            return ('count', 'auto-unreadable')
        if isinstance(res, dict) and res.get('error') == 'cancelled':
            return None
        if isinstance(res, dict) and res.get('error') == 'timeout':
            return ('count', 'auto-timeout')
        if not isinstance(res, dict) or 'error' in res or type(res.get('pages')) is not int or not 1 <= res['pages'] <= AUTO_PAGES or not isinstance(res.get('texts'), list):
            return ('count', 'auto-unreadable')
        pages, bad, tracks, aircraft = [], 0, {}, {}
        for number, text in enumerate(res['texts'][:AUTO_PAGES], 1):
            try:
                pages.append(auto_of(text, number, sha))
            except ValueError:
                bad += 1
                continue
            found = tracks_in(text)
            if found is not None:
                tracks[number] = found
                symbols = aircraft_in(text)
                if symbols is not None:
                    aircraft[number] = symbols
        return ('read', pages, bad, tracks, aircraft)

    seen, late = [0], []

    def allow():
        if limit is not None and clock() > limit:
            late.append(1)
            return False
        return True

    def merge(sha, got):
        seen[0] += 1
        if got[0] == 'count':
            count(got[1])
        elif got[0] == 'stop':      # the library is missing: said ONCE (the children already started answer the same)
            if got[1] not in counts:
                count(got[1])
            return False
        else:
            if got[2]:
                count('auto-invalid', got[2])
            out[sha] = got[1]
            write_tracks(data, sha, got[1], got[3], got[4])
        return True

    if not pdf_pool.collect(shas, one, merge, cancelled=cancelled, progress=progress, workers=workers, allow=allow, checkpoint=(lambda: checkpoint((out, [('local', code, n) for code, n in sorted(counts.items())]))) if checkpoint else None):
        if cancelled is not None and cancelled():      # the VACs calibrated so far go with the stop: the build keeps them
            raise A.Cancelled((out, [('local', code, n) for code, n in sorted(counts.items())]))
        if late:
            count('source-too-large', len(shas) - seen[0])
    return out, [('local', code, n) for code, n in sorted(counts.items())]


# ------------------------------------------------------------------------------------------------ the calage of an approach chart by its graticule (a bounded child, then the pure fit and its witness)
def iac_of(text):
    """One page of the answer of the child, revalidated: { size, lats, lons, marks, skew, frame }; ValueError on anything else. Only numbers, the letters of the hemispheres and point names of the closed form
    (iac_graticule.NAME) leave the child."""
    if not isinstance(text, str) or len(text) > MAX_IAC_TEXT:
        raise ValueError('page')
    doc, why = safe_json.loads(text)
    if why or not isinstance(doc, dict) or set(doc) - {'plan'} not in ({'size', 'lats', 'lons', 'marks', 'skew', 'frame', 'uses', 'near', 'notScale', 'scale', 'breaks'}, {'size', 'lats', 'lons', 'marks', 'skew', 'frame', 'uses', 'near', 'notScale', 'scale', 'breaks', 'pointReferences'}):
        raise ValueError('page')
    if 'plan' in doc:      # the runways of the plan of an ADC (its own child): revalidated as the plan of a VAC, whose frame is here the whole page
        try:
            check_page_plan(doc['plan'], doc['size'])
        except (A.Refused, TypeError, KeyError, ValueError):
            raise ValueError('page') from None
    if not A._finite([doc['skew']], 1) or not 0 <= doc['skew'] <= 100:
        raise ValueError('page')
    if not A._finite(doc['size'], 2) or min(doc['size']) < 1 or not all(isinstance(doc[k], list) for k in ('lats', 'lons', 'marks')):
        raise ValueError('page')
    if doc['frame'] is not None and not A._finite(doc['frame'], 4):
        raise ValueError('page')
    for key, letters, limit in (('lats', ('N', 'S'), 90), ('lons', ('E', 'W'), 180)):
        if len(doc[key]) > 100:
            raise ValueError('page')
        for t in doc[key]:
            if not isinstance(t, list) or len(t) != 3 or (t[1] is not None and t[1] not in letters) or not A._finite([t[0], t[2]], 2) or not 0 <= t[0] <= limit:
                raise ValueError('page')
    import iac_graticule
    if type(doc['notScale']) is not bool or (doc['scale'] is not None and (type(doc['scale']) is not int or not iac_graticule.SCALE_RANGE[0] <= doc['scale'] <= iac_graticule.SCALE_RANGE[1])):
        raise ValueError('page')
    if not isinstance(doc['uses'], dict) or not isinstance(doc['near'], dict) or len(doc['uses']) > 600 or len(doc['near']) > 600:
        raise ValueError('page')
    for name, n in doc['uses'].items():      # how many times a name is written on the page, and where its word stands from its symbol: only for the names of the symbols
        if type(name) is not str or not iac_graticule.NAME.fullmatch(name) or type(n) is not int or not 1 <= n <= iac_graticule.MAX_WORDS:
            raise ValueError('page')
    for name, d in doc['near'].items():
        if type(name) is not str or not iac_graticule.NAME.fullmatch(name) or not isinstance(d, list) or len(d) != 2 or not A._finite(d, 2) or max(abs(d[0]), abs(d[1])) > 200:
            raise ValueError('page')
    if not isinstance(doc['breaks'], list) or len(doc['breaks']) > iac_graticule.MAX_BREAKS or not all(isinstance(b, list) and len(b) == 2 and A._finite(b, 2) for b in doc['breaks']):
        raise ValueError('page')
    if len(doc['marks']) > 600 or not all(isinstance(m, list) and len(m) == 3 and A._finite(m[:2], 2) and type(m[2]) is str and (not m[2] or iac_graticule.NAME.fullmatch(m[2])) for m in doc['marks']):
        raise ValueError('page')
    if 'pointReferences' in doc:
        import chart_reference_facts as R
        R.check(doc['pointReferences'])
    return doc


def iac_page(number, doc, points, arp, matches=None, ends=None):
    """The stored record of one page: the calage of its graticule, refused when the published points contradict it (tools/iac_graticule.py), and how many of them are on their symbol. A page that the
    graticule does not calibrate (no graduated frame: the causes of GRID_OPEN) gets the calage by its NAMED POINTS when `matches` is given (`fit_points`; record `by: 'points'`, `n` the points it rests on,
    `facts` the scale, the turn, the offset of the words from their symbols: shown with the page so that the owner sees the measure). Too few matches leave the cause of the grid; a page that the published points
    contradict is never overruled."""
    import chart_points
    import iac_graticule as G
    cal, why = G.fit(doc, arp)
    if cal is not None and (cal['residual'] > A.MAX_RESIDUAL or cal['lon'][1] == cal['lon'][3] or cal['lat'][1] == cal['lat'][3]):
        cal, why = None, 'no-frame'
    on = 0
    if cal is not None:
        found = G.contradiction(G.framed(G.laid(cal, points, doc['size']), doc['frame']), doc['marks'], G.scale(cal))
        why = G.refused(found)
        cal, on = (None, 0) if why else (cal, found['on'])
    if cal is not None and doc.get('plan') and ends:      # an ADC: the runway ends that the plan draws against the published thresholds laid by the graticule (SOG-0932): a calage that puts them far off is refused, nothing corrected
        seen = PFIT.witness(cal, doc['plan'], ends)
        if seen is not None and seen['mean'] > PFIT.WITNESS_M:
            cal, on, why = None, 0, 'contradicted'
        elif seen is not None:
            on += seen['on']
    rec = {'page': number, 'size': [float(v) for v in doc['size']], 'cal': cal, 'why': why, 'on': on}
    if 'pointReferences' in doc:
        import chart_reference_facts as R
        rec['pointReferences'] = R.check(doc['pointReferences'], page=number)
    if doc.get('scale') is not None:
        rec['scale'] = doc['scale']      # the scale PRINTED on the page: the starting size of a hand calage, never a calage
    if cal is None and why in G.GRID_OPEN and doc.get('notScale'):
        rec['why'] = 'not-to-scale'      # the chart says so: no fit by the points is tried (a drawing that is not to scale has no scale to fit)
    elif cal is None and why == 'no-position' and matches == 'foreign':
        rec['why'] = 'zone-not-read'      # another State's aerodrome: the position is not looked for in the zone of the SIA base, which says nothing of whether the base knows it
    elif cal is None and why in G.GRID_OPEN and matches == 'unreadable':
        rec['why'] = 'base-unreadable'      # the base of the points is there and refused (too large, not readable): the cause says it, the page is not left to fail without a word
    elif cal is None and why in G.GRID_OPEN and why != 'no-position' and isinstance(matches, dict) and not matches:      # (`no-position`: the grid cannot even say its hemisphere; that cause is the one to say)
        rec['why'] = 'no-points'      # the base of this workstation holds NO point of this aerodrome: its own cause, with its own way out (import the zone in « Données »), never « too few points »
    elif cal is None and why in G.GRID_OPEN and isinstance(matches, dict) and matches:      # (a word, `foreign` or `unreadable`, is not a set of points: the points were not tried)
        pcal, pwhy, facts = G.fit_points(doc, matches)
        if pcal is not None and (pcal['lon'][1] == pcal['lon'][3] or pcal['lat'][1] == pcal['lat'][3]):
            pcal, pwhy = None, 'points-disagree'
        if pcal is not None:
            rec.update(cal=pcal, why=None, on=min(facts['n'], G.MAX_FIXES), by='points', facts={k: facts[k] for k in ('metres', 'turn', 'miss', 'bias', 'dropped', 'droppedWhy') if k in facts})
        elif pwhy == 'few':
            rec['tried'] = {'n': min(facts['n'], G.MAX_FIXES), 'need': G.POINTS_MIN, 'close': bool(facts.get('close'))}      # the second attempt is said beside the cause of the grid: how many symbols were recognised, how many the fit needs (a similitude has four unknowns: two points carry it, the third controls it) and whether they are too close together
        else:
            rec['why'] = pwhy
            if pwhy in ('scale-break', 'points-disagree') and 'dropped' in facts:
                rec.update(dropped=facts['dropped'], droppedWhy=facts['droppedWhy'])      # which symbols were left out and why: the owner reads which points not to take for a hand calage
    if rec['cal'] is None and rec['why'] in ('no-position', 'no-points') and isinstance(matches, chart_points.Unbuilt):
        rec['why'] = 'no-base'      # nothing is built to read: the one true cause, with its way out (the block of the base), never « longitude without E or W » nor « no named point »
    return rec


def iac_read(data, todo, cancelled=None, versions_of=None, child=None, deadline=None, clock=None, progress=None, workers=None, checkpoint=None):
    """({ sha256: { sig, pages } }, [(source, code, n)]): the calage of every approach chart of `todo`, { sha256: (path, { id: (lon, lat) }, sig, arp, matches, kind, ends) }. Each PDF is read in a bounded child (pdf_guard,
    an owned hashed copy), what it says is revalidated, the fit and its witness are pure; a PDF that cannot be read is counted and not stored (it is read again next time). Up to `pdf_pool.size()` children
    at once (SOG-0903 lot 4), the answers taken one at a time here; no limit of time (see auto_read); `deadline` / `clock` / `workers` are for the cases."""
    import aero_chart_native as N
    import aip_capture
    import pdf_guard
    import pdf_pool
    out, counts = {}, {}

    def count(code, n=1):
        counts[code] = counts.get(code, 0) + n
    try:
        pdf_guard.require('vectors', versions_of)
    except pdf_guard.PdfError:
        return {}, [('local', 'auto-unavailable', 1)] if todo else []
    clock = clock or time.monotonic
    limit = None if deadline is None else clock() + deadline
    shas = sorted(todo)

    def one(sha, cancel):
        path, points, sig, arp, matches, kind, ends = todo[sha]
        body = N._bytes(path, sha)
        if not body:
            return ('count', 'original-mismatch' if body == b'' else 'auto-unreadable')
        try:
            with aip_capture.staged_pdf(body, data) as (root, staged):
                res = pdf_guard.read_many(str(root), [str(staged)], pack=1, timeout=TIMEOUT, child=child or (ADC_CHILD if kind == 'ADC' else IAC_CHILD), versions_of=versions_of, cancel=cancel)[0]
        except pdf_guard.PdfError as e:
            if e.reason in ('missing', 'version', 'failed'):
                return ('stop', 'auto-unavailable')
            return None if e.reason == 'cancelled' else ('count', 'auto-timeout' if e.reason == 'timeout' else 'auto-unreadable')      # a reading too LONG is said as such: it is taken again, a PDF unreadable is not
        except (OSError, ValueError):
            return ('count', 'auto-unreadable')
        if isinstance(res, dict) and res.get('error') == 'cancelled':
            return None
        if isinstance(res, dict) and res.get('error') == 'timeout':
            return ('count', 'auto-timeout')
        if not isinstance(res, dict) or 'error' in res or type(res.get('pages')) is not int or not 1 <= res['pages'] <= AUTO_PAGES or not isinstance(res.get('texts'), list):
            return ('count', 'auto-unreadable')
        pages, bad = [], 0
        for number, text in enumerate(res['texts'][:IAC_PAGES], 1):
            try:
                doc = iac_of(text)
                if 'pointReferences' in doc:
                    import chart_reference_facts as R
                    R.check(doc['pointReferences'], sha256=sha, page=number)
                pages.append(iac_page(number, doc, points, arp, matches, ends))
            except ValueError:
                bad += 1
        return ('read', {'sig': sig, 'pages': pages}, bad)

    seen, late = [0], []

    def allow():
        if limit is not None and clock() > limit:
            late.append(1)
            return False
        return True

    def merge(sha, got):
        seen[0] += 1
        if got[0] == 'count':
            count(got[1])
        elif got[0] == 'stop':      # the library is missing: said ONCE (the children already started answer the same)
            if got[1] not in counts:
                count(got[1])
            return False
        else:
            if got[2]:
                count('auto-invalid', got[2])
            out[sha] = got[1]
        return True

    if not pdf_pool.collect(shas, one, merge, cancelled=cancelled, progress=progress, workers=workers, allow=allow, checkpoint=(lambda: checkpoint((out, [('local', code, n) for code, n in sorted(counts.items())]))) if checkpoint else None):
        if cancelled is not None and cancelled():      # the charts calibrated so far go with the stop: the build keeps them
            raise A.Cancelled((out, [('local', code, n) for code, n in sorted(counts.items())]))
        if late:
            count('source-too-large', len(shas) - seen[0])
    return out, [('local', code, n) for code, n in sorted(counts.items())]


# ------------------------------------------------------------------------------------------------ what the build takes
def entries(rows, read, frames, runways=None, whys=None):
    """The entries of the local charts: one per page of each PDF (its page count read, else page 1), genre and title as published, the author's automatic calage on the pages of a VAC that it
    calibrated (`frames` is filled with its frame, put in the frame of the drawn page by the build), and the `cycle` of its folder. The same PDF in the two places gives one entry per page.
    `runways` ({ (aerodrome, cycle): { number: { lon, lat } } }, `chart_points.runways`) adds the SECOND sheet of a VAC page, its plan (SOG-0947): see `plan_entry`. `whys` is filled with the cause of the log of each plan
    that stays uncalibrated, per (sha256, page)."""
    out, seen = [], set()
    for sha, icao, kind, title, _path, cycle in rows:
        if sha in seen:
            continue
        seen.add(sha)
        r = read.get(sha) or {}
        total = r.get('pages') if type(r.get('pages')) is int else 1
        auto = {p['page']: p for p in r.get('auto') or []} if kind in GRATICULE_KINDS else {}
        if kind in IAC_KINDS:      # the calage of its graticule, in the shape of the one of a VAC: the same method, the same frame
            auto = {p['page']: p for p in (r.get('iac') or {}).get('pages') or []}
        for page in range(1, total + 1):
            e = {'sha256': sha, 'page': page, 'aerodrome': icao, 'genres': [kind], 'title': title, 'titleFrom': 'file', 'genreFrom': 'published', 'state': 'current', 'georef': None, 'cycle': cycle}
            a = auto.get(page)
            if kind == 'ADC' and (r.get('native') or {}).get(str(page)) is not None:
                a = None      # a GeoPDF of the publisher keeps its page: the ADC has no calage of ours beside it (merge would drop both, `georef-conflict`)
            if a and a.get('scale') is not None:
                e['scale'] = a['scale']      # printed on the page: a fact of the page, with or without a calage
            if a and a.get('sight') is not None:
                e['sight'] = a['sight']      # which chart the page is: a label of the page, with or without a calage
            if a and a['cal']:
                e['georef'] = {'origin': 'automatic', 'method': 'automatic_points_fit' if a.get('by') == 'points' else 'automatic_graticule_fit', 'datum': 'WGS84'}
                if 'residual' in a['cal']:
                    e['georef'].update(residual=a['cal']['residual'], unit='pt')
                f = A._frame_record('media', (a['cal']['lon'], a['cal']['lat']), None, {'widthPt': a['size'][0], 'heightPt': a['size'][1]}, cross=(a['cal']['lonV'], a['cal']['latU']) if 'lonV' in a['cal'] else None)
                if f is not None:
                    if 'blank' in a['cal']:
                        f['blank'] = a['cal']['blank']
                    frames[(sha, page)] = f
                if kind in IAC_KINDS:
                    e['confirmed'] = a['on']
                    if a.get('by') == 'points':
                        e['facts'] = a['facts']
            elif a and kind in IAC_KINDS:
                e['why'] = a['why']
                for k in ('dropped', 'droppedWhy', 'tried'):
                    if k in a:
                        e[k] = a[k]
            out.append(e)
            if a and a.get('cal') and kind in GRATICULE_KINDS:
                try:
                    p = plan_entry(e, a, (runways or {}).get((icao, cycle)) or {}, frames, whys)
                except (ArithmeticError, ValueError, TypeError, KeyError):
                    p = None      # a plan that cannot be made never loses the charts of the build
                if p is not None:
                    out.append(p)
    return out


def runway_ends(data, rows):
    """{ (aerodrome, cycle): { number: { lon, lat } } } of the VACs of `rows` (`chart_points.runways`): the published ends that the plans are paired with, read once per aerodrome and cycle."""
    import chart_points
    out = {}
    for _sha, icao, kind, _title, _path, cycle in rows:
        if kind in GRATICULE_KINDS and (icao, cycle) not in out:
            out[(icao, cycle)] = chart_points.runways(data, icao, cycle)[0]
    return out


def plan_entry(e, a, ends, frames, whys=None):
    """The entry of the PLAN of the VAC page `e` (`drawing: 'plan'`, SPEC § 5 octies), or None when the page has no plan to speak of: the plan facts of the child (`a['plan']`), else the ONE rectangle of the second drawing that the
    author's reader found (`cal.blank`); several rectangles and no facts say nothing of which is the plan. The plan is calibrated by the thresholds of its runways (`plan_fit.fit`, `ends` the published ends of the aerodrome) or has
    no calage and says why (`no-thresholds`, `contradicted`); `frames` gets its frame (the box of `drawingBox` is put by the build, `aero_charts_plan.framed`). Never judged: a plan waits for its verdict."""
    plan, blank = a.get('plan'), (a['cal'] or {}).get('blank') or []
    frame = plan['frame'] if plan else (blank[0] if len(blank) == 1 else None)
    if frame is None:
        return None
    p = {k: e[k] for k in ('sha256', 'page', 'aerodrome', 'title', 'titleFrom', 'genreFrom', 'state', 'cycle') if k in e}
    p.update(genres=['VAC'], georef=None, drawing='plan')
    size = {'widthPt': a['size'][0], 'heightPt': a['size'][1]}
    cal, why = PFIT.fit(plan, ends, a['size']) if plan else (None, 'no-runway-drawn')
    axes = (cal['lon'], cal['lat']) if cal else ([0.0, 0.0, size['widthPt'], 1.0], [0.0, 0.0, size['heightPt'], 1.0])      # a plan with no calage still has its frame (its box), on axes that say nothing
    f = A._frame_record('media', axes, frame, size, cross=(cal['lonV'], cal['latU']) if cal else None)
    if f is None:
        return None
    frames[(e['sha256'], e['page'], 'plan')] = f
    if cal:
        p['georef'] = {'origin': 'automatic', 'method': PFIT.METHOD, 'datum': 'WGS84', 'residual': cal['residual'], 'unit': 'pt', 'control': cal['facts']['control']}
    else:
        p['why'] = PFIT.WHY_FILE[why]
        if whys is not None:
            whys[(e['sha256'], e['page'])] = why
    return p


def stored(sha, got):
    """What the readers gave for ONE PDF, in the form of the file of local sources, or None when its page count was not read."""
    pages = (got.get('pages') or {}).get(sha)
    if type(pages) is not int or not 1 <= pages <= A.MAX_PAGE:
        return None
    r = {'pages': pages, 'boxes': {str(p): g for (s, p), g in (got.get('geometry') or {}).items() if s == sha and 1 <= p <= A.NATIVE_READ_PAGES},
         'native': {str(p): g for (s, p), g in (got.get('native') or {}).items() if s == sha and 1 <= p <= A.NATIVE_READ_PAGES}}
    try:
        return check_read(json.loads(json.dumps(r, allow_nan=False)))
    except (A.Refused, ValueError, TypeError):
        return None


def restored(sha, r):
    """The reader's form ({ native, pages, geometry }) of what the file of local sources keeps for one PDF."""
    return {'pages': {sha: r['pages']}, 'native': {(sha, int(k)): v for k, v in r['native'].items()}, 'geometry': {(sha, int(k)): v for k, v in r['boxes'].items()}}
