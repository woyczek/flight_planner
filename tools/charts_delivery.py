"""The verdicts DELIVERED with the suite, and the export that carries the owner's own to the next version (SOG-0903 lot 2, lot B2 of the calibration service).

Two files, ONE name and ONE form (`chart_verdicts.json`):
  · the DELIVERED file, `frame/aerodb/chart_verdicts.json`, shipped with the suite (read only, at a fixed place in the code);
  · the EXPORT, `chart_verdicts.json` in the folder of the chart file, written by the owner's gesture « livrer » (`deliver`) on the workstation that has the repository (a git folder at the root of the suite) and
    copied byte for byte, by the author's session, to frame/aerodb/ on a branch; the application never writes in the tree of the repository.
The form: `{ schema: 1, printVersion, reader, entries }` (`reader`: the version of the chart reader that made the pages, `charts-pages/1`); an entry is ONE verdict of ONE page (the key: `sha256` of the whole PDF + `page`), `kind` one of a CLOSED list with its own schema — `good` and `bad` carry
the `print` of the card they judged (a `good` also carries the calage it judged, `georef`: frame, box, four corners), `manual` carries the owner's calage (`georef`: frame, box, four corners), `not-a-map` nothing, `withdrawn` the verdict it takes back (`was`) — and, when the page's title
is a title written on the page (never a file name), `title` (≤ 200, no control character, no path nor address form), which only serves to SAY « another edition of the chart » and never applies anything.
No path, no file name, no author, no date. Sorted by (sha256, page), canonical JSON, one entry per key; at most MAX_ENTRIES entries and MAX_FILE bytes (measured on the chart index of the author: 4 015
pages; margin of four). The export is the COMPLETE file: what is delivered, plus the owner's verdicts (the last one wins, an entry that replaces another is ONE entry); only entries of CURRENT pages of
the author's index.
What a delivered verdict does (`resolve`): the owner's own verdict of the page wins, always (even `bad` and `not-a-map`); else the delivered one applies only when the SHA-256 of the whole PDF is the same
and, for `good` and `bad`, the print is the same and the file's printVersion is ours; otherwise the card says why (`notApplied`: `print`, or `edition` when a verdict is delivered for the same title of
another edition; `no-airport` or `too-far` when a delivered calage fails the CHECK of position: a convex simple quadrilateral that holds the aerodrome of its entry or lies at most NEAR_KM from it, the same check when the export is written and when the delivered file is read, never on the owner's own calage). `print` is said for « faux » ONLY (a « bon » of another calage is no-one's business: nothing is left out). A delivered `withdrawn` applies nothing. The file is UNTRUSTED data on every read: bounded before the parse, strict, every entry revalidated, an invalid one is ignored and COUNTED.
Standard library only."""
import hashlib
import json
import math
import os
import re
import stat
import sys
import threading

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as AC
import charts_tracks as CT
import charts_verdict as CV

NAME = 'chart_verdicts.json'
SCHEMA = 1
MAX_ENTRIES = 50000      # the ceiling of Sécurisation; the author's index holds 4 015 current pages, the largest entry (a manual calage) ~520 bytes: the bytes bind first, with a margin of four
MAX_FILE = 8 * 1024 * 1024
MAX_LIST = 2000
RUNWAY = 'automatic_runway_thresholds'      # the calage of the plan under a VAC by the thresholds of a runway (SOG-0947): a « good » on it is delivered like the points', with its method said
POINTS = 'automatic_points_fit'      # the calage by the named points (tools/iac_graticule.py fit_points): a « good » on it is delivered like the grid's, with its method said
NEED = {'good': ('print', 'georef'), 'bad': ('print',), 'manual': ('georef',), 'not-a-map': (), 'withdrawn': ('was',)}
SHOWN = re.compile(r'(?:[A-Za-z]:|https?|\\\\|//)', re.I)

NEAR_KM = 10.0      # a delivered calage must lay the aerodrome of its entry inside its quadrilateral or at most this far from it. Measured on the chart index of the author (895 current calages): the largest gap is 0 km, the aerodrome is inside the quadrilateral in 895 of 895; the 10 km are a margin
READER = re.compile(r'charts-pages/[0-9]{1,3}')
ROOT = os.path.dirname(TOOLS)      # the root of the suite (the cases put another one here)
_WRITE = threading.Lock()


def suite_path(root=None):
    """The delivered file: a fixed place under the suite."""
    return os.path.join(root or ROOT, 'frame', 'aerodb', NAME)


def has_repo(root=None):
    """A git folder at the root of the suite (a pilot's archive has none): the workstation that delivers."""
    return os.path.exists(os.path.join(root or ROOT, '.git'))


def _title_ok(t):
    return isinstance(t, str) and 0 < len(t) <= AC.MAX_TITLE and not AC.BAD.search(t) and '\\' not in t and '..' not in t and '://' not in t and not SHOWN.match(t)


def title_of(e):
    """The title of an index entry that may go in the file: one WRITTEN ON THE PAGE (`titleFrom: 'page'`), well formed; else None (omitted, never repaired)."""
    return e['title'] if e.get('titleFrom') == 'page' and _title_ok(e.get('title')) else None


def _entry_ok(x):
    """A verdict of the file, revalidated (AC.Refused when it is not): the schema of its kind, nothing else."""
    kind = x.get('kind') if isinstance(x, dict) else None
    need = NEED.get(kind) if isinstance(kind, str) else None
    if need is None:
        raise AC.Refused('bad-value')
    AC._exact(x, ('sha256', 'page', 'icao', 'kind') + need, ('title', 'method', 'drawing'))
    if 'drawing' in x and (not isinstance(x['drawing'], str) or x['drawing'] not in AC.DRAWINGS):
        raise AC.Refused('bad-value')      # a word outside the closed list refuses the entry: never read as the page
    if 'method' in x and (kind != 'good' or x['method'] not in ('points', 'runway') or (x['method'] == 'runway') != (x.get('drawing') == 'plan')):      # the method of a « good » that is not the grid's: the named points (16 Dec 2026); absent, the grid
        raise AC.Refused('bad-value')
    AC._text(x['sha256'], AC.SHA, 64)
    AC._text(x['icao'], AC.ICAO, 5)
    AC._int(x['page'], 1, AC.MAX_PAGE)
    if 'title' in x and not _title_ok(x['title']):
        raise AC.Refused('bad-value')
    if kind in ('good', 'bad'):
        AC._text(x['print'], AC.SHA, 64)
    if kind in ('good', 'manual') and CV._manual(x['georef']) is None:      # the same function validates the calage of a manual verdict and the calage a « good » judged
        raise AC.Refused('bad-value')
    if kind == 'withdrawn' and x['was'] not in CV.VERDICTS:
        raise AC.Refused('bad-value')


def parse(raw):
    """`{ entries: { (sha256, page): entry }, dropped, refused, printVersion }` of the bytes of a file: never an exception. `refused`: `unreadable` (not strict JSON of our schema)."""
    out = {'entries': {}, 'dropped': 0, 'refused': None, 'printVersion': None, 'reader': None}
    try:
        doc = AC._strict(raw, MAX_FILE)
        AC._exact(doc, ('schema', 'printVersion', 'reader', 'entries'))
        if type(doc['schema']) is not int or doc['schema'] != SCHEMA or type(doc['printVersion']) is not int or not 1 <= doc['printVersion'] <= 1000 or not isinstance(doc['entries'], list) \
                or not isinstance(doc['reader'], str) or not READER.fullmatch(doc['reader']):
            raise AC.Refused('bad-schema')
    except AC.Refused:
        out['refused'] = 'unreadable'
        return out
    out['printVersion'], out['reader'] = doc['printVersion'], doc['reader']
    for x in doc['entries'][:MAX_ENTRIES]:
        try:
            _entry_ok(x)
        except AC.Refused:
            CV.lose(out, x)
            continue
        key = AC.key_of(x)
        if key in out['entries']:
            CV.lose(out, x)
        else:
            out['entries'][key] = x
    out['dropped'] += max(0, len(doc['entries']) - MAX_ENTRIES)
    return out


def _empty(refused=None):
    return {'entries': {}, 'dropped': 0, 'refused': refused, 'printVersion': None, 'reader': None}


def _read(path):
    """The file at `path` read as untrusted data: absent is empty; a link, a file that is not a regular one, a file too big (refused BEFORE the parse): `refused`."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return _empty()
    except OSError:      # there, but not to be looked at now: never taken for « nothing delivered »
        return _empty('unreadable')
    if not stat.S_ISREG(st.st_mode) or getattr(st, 'st_file_attributes', 0) & AC.REPARSE:
        return _empty('bad-file')
    if st.st_size > MAX_FILE:
        return _empty('too-large')
    try:
        return parse(AC._read_file(path, MAX_FILE))
    except (AC.Refused, OSError):
        return _empty('unreadable')


def read_delivered(root=None):
    return _read(suite_path(root))


def read_export(data):
    try:
        if not AC._chain_ok(data, AC.FOLDER):
            return _empty('bad-file')
    except OSError:
        return _empty('bad-file')
    return _read(os.path.join(AC._under(data, AC.FOLDER), NAME))


MAX_UNCHECKED_KM = 300.0      # a calage with no position to check it against must still be a chart: no two corners farther apart than this (a drawing of one aerodrome, never a country)


def plausible(corners):
    """True when the four corners are inside the bounds of the globe and no two are more than MAX_UNCHECKED_KM apart (the one check left when the base gives no position)."""
    if not all(-180 <= c[0] <= 180 and -90 <= c[1] <= 90 for c in corners):
        return False
    k = math.cos(math.radians(sum(c[1] for c in corners) / 4)) * 111.32
    return all(math.hypot((a[0] - b[0]) * k, (a[1] - b[1]) * 110.57) <= MAX_UNCHECKED_KM for a in corners for b in corners)


def position(e, corners, ctx, unknown_ok=False):
    """The check of position of a calage that comes from a file: None when it holds, `no-airport` when the aerodrome of the entry is not in the SIA base of the cycle of the page (or its position is not readable), `too-far`
    when the aerodrome is neither inside the quadrilateral nor at most NEAR_KM from it. One function for the export (nothing out of bounds is delivered) and for the reading of the delivered file (ignored, counted and
    said, never applied); never on the owner's own calage. `unknown_ok`: a position that the base does not give is no refusal (a delivered MANUAL calage read on a station with NO base at all: nothing to check it
    against, the ergonomist, 21 Dec 2026; a position that IS known still decides, a base that is built without THIS aerodrome or refused still says `no-airport`, and the extent of the corners is bounded: `plausible`);
    the export never says it (nothing leaves unchecked)."""
    cycle = e.get('cycle')
    if cycle not in ctx['arps']:
        import chart_points
        ctx['arps'][cycle] = chart_points.arps(ctx['data'], cycle)
    pos = ctx['arps'][cycle].get(e['aerodrome'])
    if pos is None:
        import chart_points
        return None if unknown_ok and not chart_points.built(ctx['data'], cycle) and plausible(corners) else 'no-airport'
    k = math.cos(math.radians(pos[1])) * 111.32
    q = [((c[0] - pos[0]) * k, (c[1] - pos[1]) * 110.57) for c in corners]
    inside = False
    for i in range(4):
        (x1, y1), (x2, y2) = q[i], q[(i + 1) % 4]
        if (y1 > 0) != (y2 > 0) and 0 < (x2 - x1) * (0 - y1) / (y2 - y1) + x1:
            inside = not inside
    if inside:
        return None
    for i in range(4):
        (x1, y1), (x2, y2) = q[i], q[(i + 1) % 4]
        dx, dy = x2 - x1, y2 - y1
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, (-x1 * dx - y1 * dy) / (dx * dx + dy * dy)))
        if math.hypot(x1 + t * dx, y1 + t * dy) <= NEAR_KM:
            return None
    return 'too-far'


def context(data, root=None, known=None, deadline=None, clock=None):
    """Everything that decides a card, read ONCE: the owner's verdicts (`local`), the delivered ones, the export, the titles of the delivered ones (for `edition`). `deadline` (an instant of `clock`): the files of
    tracks that the memory does not know are read within it, the rest is `tracksPending` (the queue of the Maintenance page); None: no limit (the card that answers a verdict)."""
    known, deliv, exp = known or CV.load(data), read_delivered(root), read_export(data)
    titles = {}
    for (sha, page, *_drawing), d in deliv['entries'].items():
        if 'title' in d:
            titles.setdefault((d['icao'], d['title'], page), set()).add(sha)
    lost = {'verdicts': known.get('lost', []), 'export': exp.get('lost', []), 'delivered': deliv.get('lost', [])}
    state = {} if deadline is None else {'tracksDeadline': deadline, 'tracksClock': clock}
    said = CT.judged(data, root, state)      # the words of the tracks, applied or not (the print of the word against the print of the page now)
    return {**state, 'lost': lost, 'local': known['entries'], 'localDropped': known['dropped'], 'localRefused': known['refused'], 'delivered': deliv['entries'], 'deliveredDropped': deliv['dropped'],
            'deliveredRefused': deliv['refused'], 'printVersion': deliv['printVersion'], 'data': data, 'arps': {}, 'far': set(), 'calages': CV.calages(data) or {}, 'tracks': {k: v['verdict'] for k, v in said.items() if v['why'] is None}, 'tracksJudged': {k: v for k, v in said.items() if v['why'] in ('changed', 'old')}, 'export': exp['entries'], 'exportDropped': exp['dropped'], 'exportRefused': exp['refused'], 'titles': titles}


def canon(x):
    """The content of an entry that makes it the same verdict (its title is a label)."""
    return json.dumps({k: v for k, v in x.items() if k != 'title'}, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def export_of(le, title=None, e=None):
    """The entry of the file for a verdict of the owner (the file `verdicts.json`): no instant, no print for what does not judge a calage."""
    k = le['verdict']
    out = {'sha256': le['sha256'], 'page': le['page'], 'icao': le['icao'], 'kind': k}
    if le.get('drawing'):
        out['drawing'] = le['drawing']      # the plan sheet of the page: its own entry, never the page's
    if k in ('good', 'bad'):
        out['print'] = le['print']
    if k == 'good':      # the calage that was judged: the page's own, when it is a calage of the grid or of the named points with its frame (else a « good » is not exported: nothing to carry)
        g = e['georef'] if e is not None else None
        if g is None or g['origin'] != 'automatic' or g['method'] not in ('automatic_graticule_fit', POINTS, RUNWAY) or 'corners' not in g:
            return None
        out['georef'] = {x: g[x] for x in ('frame', 'box', 'corners')}
        if g['method'] == POINTS:      # the owner's verdict on his calage by the named points is delivered as it is; the method is said so that the other workstation does not call it the grid's
            out['method'] = 'points'
        if g['method'] == RUNWAY:      # the same for the plan calibrated by the thresholds of a runway
            out['method'] = 'runway'
    elif k == 'manual':
        out['georef'] = {x: le['georef'][x] for x in ('frame', 'box', 'corners')}
    elif k == 'withdrawn':
        out['was'] = le['was']
    if title:
        out['title'] = title
    return out


def mark_of(e, x):
    """What tells the verdict of the entry `x` (`kind`, and `print` or `georef`) on the page `e` from another one of the same kind: the print of its calage (by hand: of the page with it). None when there is nothing
    to tell (« not a map »), or no page to compute it from."""
    if x['kind'] == 'manual':
        return None if e is None else CV.print_of(with_georef(e, CV._manual({k: x['georef'][k] for k in CV.FRAME_KEYS})))
    return x.get('print')


def takes_back(e, was, pr, x):
    """Is the entry `x` of the export the verdict (`was`, mark `pr`) that a withdrawal takes back, or that withdrawal already written? Another verdict of the same page, saved earlier, is not (SOG-0938)."""
    if x['kind'] == 'withdrawn':
        return True
    m = mark_of(e, x)
    return x['kind'] == was and (m is None or m == pr)


def beneath(e, mine, ctx):
    """What is under the verdict `mine` of the owner on the page `e`, when `mine` is NEWER than it: `('export', x)` (the saved one), `('delivered', d)`, `(None, None)` (nothing: never saved); None when `mine` is
    itself what is delivered or saved, so that taking it away is a withdrawal. The one rule of the card (`withdrawTo`) and of the gesture (SOG-0938: the verdict SHOWN is taken away, what was under it comes back)."""
    key = AC.key_of(e)
    d, x = (h if h is not None and h['icao'] == e['aerodrome'] else None for h in (ctx['delivered'].get(key), ctx['export'].get(key)))
    pr = mark_of(e, {'kind': mine['verdict'], 'georef': mine.get('georef'), 'print': mine['print']})
    if any(h is not None and h['kind'] != 'withdrawn' and takes_back(e, mine['verdict'], pr, h) for h in (d, x)):
        return None
    if x is not None and not (d is not None and canon(x) == canon(d)):
        return 'export', x
    return ('delivered', d) if d is not None and d['kind'] != 'withdrawn' else (None, None)


def hides(e, lv, key, ctx):
    """Does the entry `withdrawn` `lv` of the owner take back something: a delivered verdict, or the saved one that it names (over a delivered withdrawal too)?"""
    d, x = ctx['delivered'].get(key), ctx['export'].get(key)
    if d is not None and d['kind'] != 'withdrawn':
        return True
    return x is not None and takes_back(e, lv['was'], lv['print'], x) and (d is None or x['kind'] != 'withdrawn')


def state_of(key, ex, ctx):
    """`delivered` (the same entry is in the delivered file), `exported` (in the export, not yet in the suite) or `todo` for the entry `ex` of the owner."""
    d, x = ctx['delivered'].get(key), ctx['export'].get(key)
    if d is not None and canon(ex) == canon(d) and (x is None or canon(x) == canon(d)):      # an export that still says otherwise is to be saved again, or ITS verdict would leave with the next copy
        return 'delivered'
    return 'exported' if x is not None and canon(ex) == canon(x) else 'todo'


def shown_georef(d):
    """The calage record of the DELIVERED entry `d` (`good` | `manual`), as the card and the Map show it on a workstation that reads none."""
    g = d['georef']
    if d['kind'] == 'manual':
        return CV._manual(g)
    return {'origin': 'automatic', 'method': {'points': POINTS, 'runway': RUNWAY}.get(d.get('method'), 'automatic_graticule_fit'), 'datum': 'WGS84', **{k: g[k] for k in ('frame', 'box', 'corners')}}


def with_georef(e, g):
    """The page `e` with the calage `g` that its card shows instead of what this workstation reads. Its cause is left out, so that the print is the one of a workstation that reads this calage itself."""
    return {k: v for k, v in e.items() if k != 'why'} | {'georef': g}


def card_georef(e, v):
    """The calage that the card of `e` shows instead of what this workstation reads, or None."""
    return v['georef'] if v is not None and v.get('georef') and (v.get('source') == 'delivered' or v['verdict'] in ('good', 'bad')) else None


def card_print(e, v):
    """The print of the card of `e` under the verdict `v` (`resolve`, or None): of the page, or, where the card shows the DELIVERED calage (and a `good` or `bad` given on it), of the page WITH it. A
    gesture sends it back: a calage that changed since it was shown is another card (`changed`), never judged unseen."""
    g = card_georef(e, v)
    return CV.print_of(e if g is None else with_georef(e, g))


def judged(e, lv, ctx):
    """The page as the owner's verdict `lv` judged it, or None when `lv` judges another card: `e` when the print is its own; for a `good` or `bad` given on a card that showed the DELIVERED calage (this
    workstation had none, or another), `e` with that calage (another delivered calage later is another card: the verdict no longer judges it). The calage of the owner's own EXPORT gives back the same way a
    `good` whose page a later reading calibrates otherwise (16 Dec 2026): the verdicts file holds no calage, the export does, and only the print that was judged lets it back."""
    if CV.applies(e, lv):
        return e
    if lv['verdict'] not in ('good', 'bad') or lv['icao'] != e['aerodrome']:
        return None
    kept = ctx['calages'].get((*AC.key_of(e), lv['print']))      # the calage that was judged, kept beside the verdicts (SOG-0938)
    if kept is not None and lv['print'] == CV.print_of(with_georef(e, kept)):
        return with_georef(e, kept)
    for held in (ctx['delivered'], ctx['export']):
        d = held.get(AC.key_of(e))
        if d is not None and d['icao'] == e['aerodrome'] and d['kind'] in ('good', 'manual'):
            seen = with_georef(e, shown_georef(d))
            if lv['print'] == CV.print_of(seen):
                return seen
    return None


def resolve(e, ctx):
    """`(verdict, notApplied)` of the index entry `e`: the verdict in the form of the owner's own (with `source`: `local` | `delivered`), or None; `notApplied`: `print` | `edition` | `no-airport` | `too-far` | None."""
    key = AC.key_of(e)
    lv = ctx['local'].get(key)
    seen = judged(e, lv, ctx) if lv is not None else None
    if seen is not None:      # a verdict on the delivered calage of a page with none here carries that calage: its card and the Map know what was judged
        return {**lv, 'source': 'local', **({} if seen is e else {'georef': seen['georef']})}, None
    d = ctx['delivered'].get(key)
    if lv is not None and lv['verdict'] == 'withdrawn':
        return None, None
    if d is None:
        title = title_of(e)
        others = ctx['titles'].get((e['aerodrome'], title, e['page'])) if title else None
        return None, ('edition' if others and e['sha256'] not in others else None)
    if d['icao'] != e['aerodrome'] or d['kind'] == 'withdrawn':
        return None, None
    if d['kind'] == 'bad' and (d['print'] != CV.print_of(e) or ctx['printVersion'] != CV.PRINT_VERSION):
        return None, 'print'      # « faux » for another calage than the one that was judged: said, and it judges nothing here
    if d['kind'] in ('good', 'manual'):
        why = position(e, d['georef']['corners'], ctx, d['kind'] == 'manual')
        if why:
            ctx['far'].add(key)      # a calage that fails the check of position: never applied, COUNTED, and said (`notApplied`: `no-airport` | `too-far`)
            return None, why
    v = {'sha256': d['sha256'], 'page': d['page'], 'icao': d['icao'], 'print': d.get('print'), 'verdict': d['kind'], 'source': 'delivered'}
    if d['kind'] == 'manual':
        v['georef'] = CV._manual(d['georef'])
        if ctx['arps'].get(e.get('cycle'), {}).get(e['aerodrome']) is None:
            v['unchecked'] = True      # no position was there to check it against: the card says so
    elif d['kind'] == 'good':      # the judged calage replaces the page's automatic one when this workstation's differs or has none (a native or manual calage of the page is never replaced)
        g, p = d['georef'], e['georef']
        if p is None or (p['origin'] == 'automatic' and any(p.get(k) != g[k] for k in ('frame', 'box', 'corners'))):
            v['georef'] = shown_georef(d)
    return v, None


def leaving(le, e, ctx):
    """`(entry, None)` of the export for the owner's verdict `le` on the page `e`, or `(None, cause)` when it cannot leave: `not-exportable` (a « good » on a page whose calage is not one of the grid or of the named points, with its frame),
    `no-airport` or `too-far` (a calage, good or manual, that fails the check of position). The one place where the export decides; the card says `local-only` and the cause for what it refuses."""
    ex = export_of(le, title_of(e), e)
    if ex is None:
        return None, 'not-exportable'
    if ex['kind'] in ('good', 'manual'):
        why = position(e, ex['georef']['corners'], ctx)
        if why:
            return None, why
    return ex, None


def fields(e, ctx):
    """`(verdict, extras)` of a card: the verdict that applies and the closed fields the page needs (`verdict`, `source`, `delivery`, `localOnly`, `deliveredBehind`, `withdrawal`, `notApplied`, `positionUnchecked`)."""
    key = AC.key_of(e)
    v, na = resolve(e, ctx)
    x = {}
    if v is not None:
        x['verdict'], x['source'] = v['verdict'], v['source']
        if v.get('unchecked'):
            x['positionUnchecked'] = True
        if v['source'] == 'local':
            seen = with_georef(e, v['georef']) if v['verdict'] in ('good', 'bad') and v.get('georef') else e
            ex, why = leaving(v, seen, ctx)
            x['delivery'] = state_of(key, ex, ctx) if ex is not None else 'local-only'      # `local-only`: a verdict that stays on this workstation (the export refuses it), `localOnly` says why
            if why:
                x['localOnly'] = why
            d = ctx['delivered'].get(key)
            if d is not None and d['kind'] != 'withdrawn' and (ex is None or canon(ex) != canon(d)):
                x['deliveredBehind'] = True
        else:
            x['delivery'] = 'delivered'
    lv = ctx['local'].get(key)
    xe = ctx['export'].get(key)
    if v is not None and v['source'] == 'local' and not ctx['exportRefused'] and not (xe is None and ctx['exportDropped']):
        under = beneath(e, ctx['local'][key], ctx)      # what « Retirer ce verdict » would bring back, for the page to say it before the gesture
        if under is not None and under[1] is not None and under[1]['kind'] != 'withdrawn':
            x['withdrawTo'] = {'from': under[0], 'v': under[1]['kind']}
    if lv is not None and lv['verdict'] == 'withdrawn' and hides(e, lv, key, ctx):      # of a delivered verdict, or of one saved in the export (SOG-0938)
        x['withdrawal'] = 'exported' if xe is not None and xe['kind'] == 'withdrawn' else 'todo'
    if na:
        x['notApplied'] = na
    return v, x


def plan(data, ctx=None):
    """What the next export holds: `{ ok, final: { key: entry }, items: [(key, entry, state)], toExport, exported, delivered }`, only entries of CURRENT pages of the author's index (a verdict whose page is gone,
    or whose card has changed since a `good` / `bad` was given, adds nothing); the delivered file's entries are kept whole, and so are those of the PREVIOUS EXPORT: an entry leaves it only by the owner's own
    withdrawal, never because a later reading, a base not read or a page gone stops it being computed again (16 Dec 2026). `{ ok: False, reason }` when the index or one of the three files cannot be read."""
    doc, why = None, None
    try:
        doc, _st = CV._loaded(data, None)      # a build that replaces the index is waited for, as for a verdict
    except (AC.Refused, AC.Cancelled, OSError) as r:
        code = getattr(r, 'code', None)
        why = 'busy' if code == 'busy' or isinstance(r, AC.Cancelled) else code if code in ('bad-file', 'too-large') else 'unreadable'
    else:
        if doc is None:
            why = 'absent' if AC._chain_ok(data, AC.FOLDER) else 'bad-file'
    ctx = ctx or context(data)
    cause = [{'file': 'index', 'why': why}] if why else []
    # made without the verdicts, without what is delivered or without the last export, the new one would take entries away
    cause += [{'file': f, 'why': w} for f, w in (('verdicts', ctx['localRefused']), ('export', ctx['exportRefused']), ('delivered', ctx['deliveredRefused'])) if w]
    if cause:
        folder = AC._under(data, AC.FOLDER)
        paths = {'index': os.path.join(folder, AC.NAME), 'verdicts': os.path.join(folder, CV.NAME), 'export': os.path.join(folder, NAME), 'delivered': suite_path()}
        CV.say_unread('Calages à livrer non lus', data, [(x['file'], x['why'], paths[x['file']]) for x in cause])
        return {'ok': False, 'reason': 'busy' if [x['why'] for x in cause] == ['busy'] else 'unavailable', 'cause': cause}
    pages = {AC.key_of(x): x for x in doc['pages'] if x['state'] == 'current'}
    final, items, local_only, same = dict(ctx['delivered']), [], 0, set()
    for key, le in sorted(ctx['local'].items()):
        e = pages.get(key)
        d = ctx['delivered'].get(key)
        if e is None or e['aerodrome'] != le['icao']:
            continue
        if le['verdict'] in ('good', 'bad'):
            e = judged(e, le, ctx)
            if e is None:
                continue
        if le['verdict'] == 'withdrawn' and not hides(e, le, key, ctx):
            continue
        ex, _why = leaving(le, e, ctx)
        if ex is None:
            if le['verdict'] != 'withdrawn':
                local_only += 1
            continue
        st = state_of(key, ex, ctx)
        if st == 'delivered':
            same.add(key)      # his verdict IS the delivered entry: whatever an older export holds for that card, the delivered one stays, and it is not counted
        else:
            final[key] = ex
            items.append((key, ex, st))
    done = {key for key, _ex, _st in items} | same
    for key, x in sorted(ctx['export'].items()):      # what the last export holds and nothing above computed again stays in it
        le = ctx['local'].get(key)
        gone = le is not None and le['verdict'] == 'withdrawn' and (key in ctx['delivered'] or takes_back(pages.get(key), le['was'], le['print'], x))      # a withdrawal takes back ITS verdict only
        if key in done or gone or (key in ctx['delivered'] and le is None):
            continue
        st = state_of(key, x, ctx)
        if st != 'delivered':
            final[key] = x
            if key in pages and pages[key]['aerodrome'] == x['icao']:      # listed like the others, where its page is still there to name it
                items.append((key, x, st))
    return {'ok': True, 'final': final, 'items': items, 'pages': pages, 'indexed': {(x['sha256'], x['page']): x for x in doc['pages']}, 'delivered': len(ctx['delivered']),
            'toExport': sum(1 for _k, _x, s in items if s == 'todo'), 'exported': sum(1 for _k, _x, s in items if s == 'exported'), 'localOnly': local_only}


def held(ctx, root=None):
    """What the page needs to say how sure its count is: `inExport` (entries of the export as read), `matched` (those of them that are delivered as they are) and `deliveredAbsent` (the suite that the launcher
    runs from has no delivered file: everything then counts as not delivered; said in its window, which names that folder at its top: no path in this line, it may be pasted alone)."""
    absent = not os.path.lexists(suite_path(root))
    if absent:
        CV.say_unread('Calages livrés', ctx['data'], [('fichier absent du dossier de l’appli, voir « Dossier : » en tête de fenêtre', None, None)])
    same = sum(1 for k, x in ctx['export'].items() if k in ctx['delivered'] and canon(x) == canon(ctx['delivered'][k]))
    return {'inExport': len(ctx['export']), 'matched': same, 'deliveredAbsent': absent}


def delivery(data, root=None):
    """`base/charts { action: 'delivery' }` (READ ONLY): `{ ok: True, repo, toExport, exported, delivered, localOnly, entries, truncated, dropped, inExport, matched, deliveredAbsent }` — the counts of the three states and the LIST of what the export
    adds to the delivered file, each in the closed fields of a card (`sha256`, `page`, `icao`, `verdict`, `was`, `kind` (the genre of the page), `name`, `runway`); never a path. `dropped`: the entries
    that the three files lost on reading (counted, never served). On the workstation that delivers, a plan that cannot be computed is REFUSED, `{ ok: False, reason: 'busy' | 'unavailable', busy }` (`busy` as the frame reads it: ctx.launcher.state): zeros would
    empty the block without a word. Elsewhere (no git folder: nothing is drawn) the counts are zeros."""
    ctx = context(data, root)
    p = plan(data, ctx)
    out = {'ok': True, 'repo': has_repo(root), 'dropped': {'local': ctx['localDropped'], 'delivered': ctx['deliveredDropped'], 'export': ctx['exportDropped']}, **held(ctx, root)}
    if not p['ok']:
        if out['repo']:
            return {'ok': False, 'reason': p['reason'], 'busy': p['reason'] == 'busy', 'cause': p['cause']}
        return {**out, 'toExport': 0, 'exported': 0, 'delivered': len(ctx['delivered']), 'localOnly': 0, 'entries': [], 'truncated': 0}
    tk = CT.export_plan(data, p['pages'], root)      # the verdicts of the tracks go with them (SOG-0960): their own counts, apart from the calages'
    if not tk['ok']:
        for x in tk['cause']:
            CV.say_unread('Tracés à livrer non lus', data, [(x['file'], x['why'], None)])
        return {'ok': False, 'reason': 'unavailable', 'busy': False, 'cause': tk['cause']}
    if tk['toExport'] or tk['exported'] or tk['delivered']:
        out['tracks'] = {'toExport': tk['toExport'], 'exported': tk['exported'], 'delivered': tk['delivered']}
        na = CT.not_applied(CT.read_delivered(root)['entries'], p['indexed'])      # the delivered words that do not apply here, said as the calages say theirs (closed causes, counted)
        if any(na.values()):
            out['tracks']['notApplied'] = na
    rows = []
    for key, ex, _st in p['items']:
        e = p['pages'][key]
        row = {'sha256': ex['sha256'], 'page': ex['page'], 'icao': ex['icao'], 'verdict': ex['kind'], 'kind': e['genres'][0]}
        if ex.get('drawing'):
            row['drawing'] = ex['drawing']
        if ex['kind'] == 'withdrawn':
            row['was'] = ex['was']
        if e['titleFrom'] == 'page':
            row['name'] = e['title']
        if 'runway' in e:
            row['runway'] = e['runway']
        rows.append(row)
    return {**out, 'toExport': p['toExport'], 'exported': p['exported'], 'delivered': p['delivered'], 'localOnly': p['localOnly'], 'entries': rows[:MAX_LIST], 'truncated': max(0, len(rows) - MAX_LIST)}


def causes(ctx, pages):
    """Why an export is refused for entries that are not taken, for the page to say it: per file (`verdicts`, the previous `export`, the `delivered` one), how many, the cards of seven of them at most (the
    aerodrome and the page read in the entry; the chart's kind, name and runway as the index of the workstation says them) and `more`, the rest. Nothing else of their content."""
    out = []
    for file, count in (('verdicts', ctx['localDropped']), ('export', ctx['exportDropped']), ('delivered', ctx['deliveredDropped'])):
        if not count:
            continue
        cards = []
        for k in ctx['lost'][file]:
            e = pages.get((k.get('sha256'), k.get('page'), *([k['drawing']] if 'drawing' in k else [])))
            icao = k.get('icao') or (e['aerodrome'] if e else None)
            if not icao or not AC.ICAO.fullmatch(icao):
                continue
            card = {'icao': icao} | ({'page': k['page']} if 'page' in k else {})
            if e is not None and e['aerodrome'] == icao:
                card['kind'] = e['genres'][0]
                if e['titleFrom'] == 'page':
                    card['name'] = e['title']
                if 'runway' in e:
                    card['runway'] = e['runway']
            cards.append(card)
        out.append({'file': file, 'count': count, 'cards': cards, 'more': count - len(cards)})
    return out


def body_of(entries):
    """The canonical bytes of a file."""
    rows = [entries[k] for k in sorted(entries)]
    return json.dumps({'schema': SCHEMA, 'printVersion': CV.PRINT_VERSION, 'reader': AC.BUILDER, 'entries': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def _write_calages(data, root, ctx, p):
    """The export of the calages (the complete file: delivered + the owner's verdicts) of a plan that has something new: `{ ok: True, written, entries, bytes, sha256 }` or `{ ok: False, reason }`."""
    if len(p['final']) > MAX_ENTRIES:
        return {'ok': False, 'reason': 'too-many'}
    if ctx['localDropped'] or ctx['deliveredDropped'] or ctx['exportDropped']:      # an entry that is not read would be left out of the new file: nothing is written
        return {'ok': False, 'reason': 'invalid', 'causes': causes(ctx, p['pages'])}
    body = body_of(p['final'])
    if len(body) > MAX_FILE:
        return {'ok': False, 'reason': 'too-large'}
    back = parse(body)
    if back['refused'] or back['dropped'] or len(back['entries']) != len(p['final']) or body_of(back['entries']) != body:
        return {'ok': False, 'reason': 'invalid'}
    folder = AC._under(data, AC.FOLDER)
    if not AC._chain_ok(data, AC.FOLDER) or not AC._real_dir(folder):
        return {'ok': False, 'reason': 'unavailable'}
    path, tmp = os.path.join(folder, NAME), os.path.join(folder, NAME + '.tmp')
    for q in (path, tmp):
        if os.path.lexists(q) and AC._lstat_file(q, 1 << 40) is None:
            return {'ok': False, 'reason': 'bad-file'}
    try:
        with open(tmp, 'wb') as f:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return {'ok': False, 'reason': 'unwritable'}
    return {'ok': True, 'written': p['toExport'], 'entries': len(p['final']), 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def deliver(data, root=None):
    """`base/charts-deliver`: write the EXPORT (the complete file: delivered + the owner's verdicts) under the folder of the chart file. → `{ ok: True, written, entries, bytes }` or `{ ok: False, reason }`:
    `no-repo` (no git folder at the root: a pilot's archive), `busy`, `unavailable`, `nothing` (nothing new), `too-many`, `too-large`, `invalid` (an entry of one of the three files is not taken, then with `causes`; or the file would not be read back whole: refused entire),
    `bad-file` (the target or the folder is a link), `unwritable`. Atomic (a temporary file beside it, fsync, replace), under a lock; creates no other file and no folder."""
    if not has_repo(root):
        return {'ok': False, 'reason': 'no-repo'}
    if not _WRITE.acquire(blocking=False):
        return {'ok': False, 'reason': 'busy'}
    try:
        if not CV._WRITE.acquire(timeout=CV.WAIT_S):      # the writer of the verdicts is held only while they are read (a replacement of an open file fails under Windows)
            return {'ok': False, 'reason': 'busy'}
        try:
            known = CV.load(data)
        finally:
            CV._WRITE.release()
        ctx = context(data, root, known)
        p = plan(data, ctx)
        if not p['ok']:      # a file refused for its size or its kind says so to the gesture; the list stays with the closed codes of a plan
            why = ctx['localRefused'] or ctx['deliveredRefused'] or ctx['exportRefused']
            return {'ok': False, 'reason': why if why in ('too-large', 'bad-file') else p['reason'], 'cause': p['cause']}
        tk = CT.export_plan(data, p['pages'], root)      # the verdicts of the tracks (SOG-0960): their own file, written beside the export of the calages
        if not tk['ok']:
            return {'ok': False, 'reason': 'unavailable', 'cause': tk['cause']}
        if not p['toExport'] and not tk['toExport']:
            return {'ok': False, 'reason': 'nothing'}
        res = _write_calages(data, root, ctx, p) if p['toExport'] else {'ok': True, 'written': 0, 'entries': 0, 'bytes': 0}
        if not res['ok'] or not tk['toExport']:
            return res
        w = CT.write_export(data, tk)
        if not w['ok']:
            return w
        return {**res, 'tracks': tk['toExport']}
    finally:
        _WRITE.release()
