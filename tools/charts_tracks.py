"""The verdict of the owner on the TRACKS found on a page of a VAC (SOG-0960; `base/charts-verdict { action: 'tracks-set' | 'tracks-withdraw' }`).

The word of the owner on ONE page of ONE chart (the key: the SHA-256 of the whole PDF and the page number, as for the verdicts of the calage), apart from the calage:
  · `good`: the tracks that the reader found on this page are right (the Map draws them as reviewed); `bad`: they are wrong (the Map serves none of them). One word per page, or none.
  · independent of the verdict of the calage: none of the two commands the other, a manual calage does not take it back, and a VAC edited again (another hash) inherits nothing: the key is the hash.
  · the file (`verdict_tracks.json`, in the folder of the chart file, never in the repository) is a file of its own, as `verdict_calages.json` is: an older copy of the launcher ignores it, where it would
    drop a verdict that had one key more. At most 1 MiB and 20 000 rows, sorted, canonical JSON; untrusted data on every read (bounded before the parse, strict, every row revalidated, an invalid one
    left out); a file that cannot be read is never written over.
  · the EXPORT (slice B): `chart_tracks.json`, one name for two files as `chart_verdicts.json` has — the export in the folder of the charts, written by the gesture « livrer » (tools/charts_delivery.py `deliver`) and
    copied by the author's session to frame/aerodb/, where it is the DELIVERED file. Form `{ schema: 1, tracks: [{ sha256, page, icao, verdict }] }`: no date, no path, no author; sorted by (sha256, page), canonical JSON, at most
    MAX_X rows and MAX_FILE_X bytes; read as untrusted data on every workstation (bounded before the parse, strict, every row revalidated, a row that is not taken left out and counted, nothing copied as it is). The export is
    COMPLETE: what is delivered plus the owner's words on CURRENT VAC pages (the owner's wins). A delivered word applies to the SAME sha256 and page only (the key), whatever the aerodrome it says; the owner's own always wins. A delivered
    word is not taken back here (`delivered`): the owner changes it, or a later delivery does. Older copies and exports without the file read as today.
  · a word taken back by a GESTE that the export already holds leaves a TRACE in the owner's file (SOG-0964, ergonomist 18 Dec 2026, the same structure as the calages' `withdrawn`): a row `{ sha256, page, icao,
    verdict: 'withdrawn', was: good | bad, at }`. The next export drops a word of the previous export ONLY for such a trace; a word that the export holds and the workstation says nothing of (no trace, or a page that
    is no longer a current VAC page here) stays in it as it is, neither counted nor removed (K1863: no verdict is lost without a word). The trace judges no page: `of` never reads it.
  · writing: the one writer of tools/charts_verdict.py (the same lock, the same atomic replacement), on the atomic channel (tools/atomic_gestures.py): never refused for a reading in the background.
  · the PRINT (21 Dec 2026, the ergonomist: « un verdict ne vaut que pour les tracés qu'il a jugés »): a word `good` | `bad` carries `print`, 16 lowercase hexadecimal signs, the print of the tracks of the
    page that the launcher READ when it wrote the word (`print_of`: the canonical form of every track, the points rounded to half a point, everything the Map paints). A word applies only while the page's
    current print is the same: else the word STAYS in the file, readable and never rewritten, and the page counts « to judge » (`judged`: `why` `changed`); a word with no print (every word before this) is read
    the same way (`why` `old`) and is never given the print of today's tracks. The gesture says the print the screen showed: if it is no longer the current one the launcher refuses `changed` and writes nothing,
    and the word it writes carries ITS OWN print. The two files are written in schema 2 (the owner's, the export); schema 1 is still read. An older launcher refuses a schema 2 file whole (never written over).
Standard library only; the arguments are strict."""
import hashlib
import json
import os
import re
import stat
import sys
import threading
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_chart_local as L
import aero_charts as AC
import charts_verdict as CV

NAME = 'verdict_tracks.json'
EXPORT = 'chart_tracks.json'      # the export (folder of the charts) and the delivered file (frame/aerodb/)
SCHEMA = 2      # the export and the delivered file, as written; READ_SCHEMAS are the forms that are read (1: no print)
READ_SCHEMAS = (1, 2)
OWN_SCHEMA = 2      # the owner's file: its own number (it shared the one of the calages before the print)
PRINT = re.compile(r'[0-9a-f]{16}\Z')
MAX_X = 20000
MAX_FILE_X = 4 * 1024 * 1024
VERDICTS = ('good', 'bad')
MAX_FILE = 1024 * 1024
MAX_ENTRIES = 20000
VAC_GENRES = ('VAC', 'VACH')
SET_KEYS = {'action', 'sha256', 'page', 'icao', 'verdict'}      # `print` (the print the screen showed) may be added: SET_KEYS | {'print'}
PAGE_KEYS = {'action', 'sha256', 'page', 'icao'}


def check(a):
    """Argument check (None when refused): { action: 'tracks-set', sha256, page, icao, verdict } or { action: 'tracks-withdraw', sha256, page, icao }."""
    if not isinstance(a, dict) or a.get('action') not in ('tracks-set', 'tracks-withdraw'):
        return None
    keys = SET_KEYS if a['action'] == 'tracks-set' else PAGE_KEYS
    if set(a) != keys and not (a['action'] == 'tracks-set' and set(a) == keys | {'print'}):
        return None
    if 'print' in a and not (isinstance(a['print'], str) and PRINT.fullmatch(a['print'])):
        return None
    sha, page, icao = a['sha256'], a['page'], a['icao']
    if not (isinstance(sha, str) and AC.SHA.fullmatch(sha) and isinstance(icao, str) and AC.ICAO.fullmatch(icao) and type(page) is int and 1 <= page <= AC.MAX_PAGE):
        return None
    if 'verdict' in a and a['verdict'] not in VERDICTS:
        return None
    return {k: a[k] for k in a}


def load(data):
    """`{ (sha256, page): { icao, verdict, at, print? } }`: the WORDS of the owner (`good` | `bad`); None when the file is not taken. The traces of the withdrawals are `rows_of`'s."""
    rows = rows_of(data)
    return None if rows is None else {k: v for k, v in rows.items() if v['verdict'] in VERDICTS}


def rows_of(data):
    """`{ (sha256, page): { icao, verdict, at, print?, was? } }` of the file: the words (`good` | `bad`) and the traces of withdrawals (`withdrawn`, with `was`); `{}` when there is none, None when the file is not taken (the
    verdicts of the tracks then read as none, and it is never written over). A row that is not taken is left out. Never an exception, never a path."""
    path = os.path.join(AC._under(data, AC.FOLDER), NAME)
    try:
        os.lstat(path)
    except FileNotFoundError:      # the only « there is none »: a file that cannot be looked at is never written over
        return {}
    except OSError:
        return None
    try:
        if not AC._chain_ok(data, AC.FOLDER) or AC._lstat_file(path, MAX_FILE) is None:
            return None
        doc = AC._strict(AC._read_file(path, MAX_FILE), MAX_FILE)
        AC._exact(doc, ('schema', 'tracks'))
        if type(doc['schema']) is not int or doc['schema'] not in READ_SCHEMAS or not isinstance(doc['tracks'], list):
            return None      # an older launcher meets schema 2 here: the file is not taken, and never written over
    except (AC.Refused, OSError):
        return None
    out = {}
    for x in doc['tracks'][:MAX_ENTRIES]:
        try:
            AC._exact(x, ('sha256', 'page', 'icao', 'verdict', 'at'), ('was',) + (('print',) if doc['schema'] == 2 else ()))
            if 'print' in x and (x['verdict'] not in VERDICTS or not isinstance(x['print'], str) or not PRINT.fullmatch(x['print'])):
                continue
            AC._text(x['sha256'], AC.SHA, 64)
            AC._text(x['icao'], AC.ICAO, 5)
            AC._text(x['at'], CV.AT, 20)
            AC._int(x['page'], 1, AC.MAX_PAGE)
            if x['verdict'] not in VERDICTS + ('withdrawn',) or ('was' in x) != (x['verdict'] == 'withdrawn') or ('was' in x and x['was'] not in VERDICTS):
                continue
        except AC.Refused:
            continue
        out[(x['sha256'], x['page'])] = {'icao': x['icao'], 'verdict': x['verdict'], 'at': x['at'], **({'print': x['print']} if 'print' in x else {}), **({'was': x['was']} if 'was' in x else {})}
    return out


def print_of(page):
    """The print of the tracks of ONE page as the reader kept them (`page` = { size, tracks }, already revalidated by `read_tracks`): 16 hexadecimal signs. The tracks are sorted by (id, first point); each is
    its id, its segments in the order read, the points rounded to half a point (a rounding or a float of another workstation never makes a page to judge again; half a point is not seen on the screen) and
    ALL of what the Map paints (the meta: runways, hands, phase, aircraft, scope, closed, altitude, height). A renvoi of a VAC / VACH (a fourth element: its link to another chart) adds its target and the
    target's published position, rounded to five decimals: the Map draws the segment to that position, so it is judged too (the sources of the link are where it was read, not painted). The size of the page
    is not in it (the same PDF has the same size)."""
    q = lambda v: int(round(v * 2))
    rows = []
    for tid, segments, meta, *link in page['tracks']:
        cut = [[[q(p[0]), q(p[1])] for p in s] for s in segments]
        row = [tid, cut, meta]
        if link:
            row.append([link[0]['target'], [round(float(v), 5) for v in link[0]['position']]])
        rows.append(row)
    rows.sort(key=lambda r: (r[0], r[1][0][0] if r[1] and r[1][0] else []))
    raw = json.dumps(rows, ensure_ascii=True, separators=(',', ':'), sort_keys=True).encode('ascii')
    return hashlib.sha256(raw).hexdigest()[:16]


_PRINTS = {}      # (real root, sha256) -> (signature of the file, { page: print }): what a file of tracks said, kept while the file does not change (size, date, inode)
_PRINTS_LOCK = threading.Lock()
MAX_PRINTS = AC.MAX_ENTRIES      # a guard rail of memory, at least the PDFs an index can hold: never emptied in the middle of a build (a full memory only stops adding: slower, never another answer)


_clock = time.monotonic      # the clock of the budget (a case puts its own: no sleep in a case)


def look(root, data, sha, chain, may_read=True):
    """`({ page: print }, read)`: the pages of this PDF on which the reader of this workstation found tracks, each with its print ({} when there is no file or it is refused), or `(None, False)` when the file must be read
    and `may_read` is false; `read` says that a file was really read (a budget counts those). The ONE memory of what the files of tracks said: the queue (`tracksFound`) and the words of the tracks (`judged`) both ask
    here, so that a file is read once for both. The guards are those of `L.read_tracks`, applied at EVERY ask, hit or not: a valid sha256, the folder chain without a link (`chain`), a real file (no link, no junction)
    of at most MAX_TRACK_FILE bytes. The file is read again only when its size, date or inode changed; the signature kept is the one taken BEFORE the read (a write in between is seen by the next ask). At the limit the
    answers of the OTHER roots go first, then this one is added all the same: nothing is emptied in the middle of a build."""
    key = (root, sha)
    st = AC._lstat_file(os.path.join(root, *AC.FOLDER, *L.TRACKS, sha + '.json'), L.MAX_TRACK_FILE) if chain and AC.SHA.fullmatch(sha) else None
    if st is None:
        with _PRINTS_LOCK:
            _PRINTS.pop(key, None)      # the file is gone (or is no longer one): its answer goes with it
        return {}, False
    sig = (st.st_size, st.st_mtime_ns, st.st_ino)
    with _PRINTS_LOCK:
        kept = _PRINTS.get(key)
    if kept is not None and kept[0] == sig:
        return kept[1], False
    if not may_read:
        return None, False
    got = {n: print_of(p) for n, p in L.read_tracks(data, sha).items() if p['tracks']}
    with _PRINTS_LOCK:
        if key not in _PRINTS and len(_PRINTS) >= MAX_PRINTS:
            for k in [k for k in _PRINTS if k[0] != root]:
                del _PRINTS[k]
        _PRINTS[key] = (sig, got)
    return got, True


def ask(data, sha, state, clock=None):
    """`{ page: print }` of this PDF for ONE build, or None when the file is not read YET (`state['tracksPending']` then holds it: the page never counts it as « without tracks »). `state` is the context of the
    build (a dict): the root and the chain once per build, the answers asked (`tracksPrints`, `tracksAsked`), the deadline (`tracksDeadline`, None = no limit: the card that answers a verdict reads what it needs) and the
    files read (`tracksReads`). The budget is looked at BETWEEN two files, and a build always reads at least ONE file that the memory does not know: every ask moves the memory forward, the loop of the screen ends."""
    if 'tracksRoot' not in state:
        state['tracksRoot'] = os.path.realpath(data)
        state['tracksChain'] = AC._chain_ok(data, AC.FOLDER + L.TRACKS)      # the folders of the chain once per build, not once per PDF
    memo = state.setdefault('tracksPrints', {})
    state.setdefault('tracksAsked', set()).add(sha)
    if sha not in memo:
        end = state.get('tracksDeadline')
        pages, read = look(state['tracksRoot'], data, sha, state['tracksChain'], end is None or (clock or state.get('tracksClock') or _clock)() < end or not state.get('tracksReads'))
        state['tracksReads'] = state.get('tracksReads', 0) + read
        if pages is None:
            state.setdefault('tracksPending', set()).add(sha)
            return None
        memo[sha] = pages
    return memo[sha]


def forget_unasked(state):
    """After a COMPLETE build: the answers of this root that the build did not ask for (a PDF that left the index) are forgotten, so that the memory does not follow an index that got thinner."""
    root, asked = state.get('tracksRoot'), state.get('tracksAsked', set())
    if root is None:
        return
    with _PRINTS_LOCK:
        for key in [k for k in _PRINTS if k[0] == root and k[1] not in asked]:
            del _PRINTS[key]


def prints(data, sha, state=None):
    """`{ page: print }` of this PDF (the gesture, the export and the cases: no budget, the file is read when the memory does not know it). `state`: the context of a build, to share its root and its chain."""
    return ask(data, sha, {} if state is None else dict(state, tracksDeadline=None, tracksReads=0)) or {}


def judged(data, root=None, state=None):
    """`{ (sha256, page): { verdict, why } }` of every word there is (the delivered ones, the owner's own): `why` None when the word APPLIES (its print is the current one), `changed` (another print, or no tracks
    now), `old` (no print: a word from before the print) or `pending` (the file of its PDF is not read yet: the budget of the build, `state`; the word is neither applied nor said « to judge », its PDF is in
    `state['tracksPending']`). A word that applies wins (the owner's first, then the delivered one); else the owner's word is said, else the delivered one. Without `state`: no budget."""
    words, cache = {}, {}
    state = {} if state is None else state
    for key, x in read_delivered(root)['entries'].items():
        words.setdefault(key, []).append(x)
    for key, x in (load(data) or {}).items():
        words.setdefault(key, []).insert(0, x)
    out = {}
    for key, rows in words.items():
        if key[0] not in cache:
            cache[key[0]] = ask(data, key[0], state)      # one file per PDF, whatever the number of its pages
        if cache[key[0]] is None:
            out[key] = {'verdict': rows[0]['verdict'], 'why': 'pending'}
            continue
        now = cache[key[0]].get(key[1])
        pick = None
        for x in rows:
            why = 'old' if 'print' not in x else None if x['print'] == now else 'changed'
            if why is None:
                pick = {'verdict': x['verdict'], 'why': None}
                break
            if pick is None:
                pick = {'verdict': x['verdict'], 'why': why}
        out[key] = pick
    return out


def of(data, root=None):
    """`{ (sha256, page): 'good' | 'bad' }`: what the cards and the pages say: the words that APPLY (the print of the word is the current print of the page), the owner's own over the delivered ones; the other
    words are `judged`'s (`changed` | `old`) and say nothing here. `{}` for a file that cannot be taken."""
    return {k: v['verdict'] for k, v in judged(data, root).items() if v['why'] is None}


def _body(held):
    rows = [{'sha256': s, 'page': n, 'icao': held[(s, n)]['icao'], 'verdict': held[(s, n)]['verdict'], 'at': held[(s, n)]['at'], **({'print': held[(s, n)]['print']} if 'print' in held[(s, n)] else {}),
             **({'was': held[(s, n)]['was']} if 'was' in held[(s, n)] else {})} for s, n in sorted(held)]
    return json.dumps({'schema': OWN_SCHEMA, 'tracks': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def run(job, args, ctx):
    """{ ok: True, card } | { ok: False, reason } with reason `busy` | `unavailable` | `unknown` (no such page among the CURRENT pages of a VAC of this aerodrome, or a withdrawal of nothing) |
    `too-many` | `too-large` | `bad-file` | `unwritable` | `unreadable` (the file of the tracks cannot be read: it is not written over) | `changed` (a `tracks-set` that carries the print the screen showed, and the
    tracks of the page are no longer those: nothing is written). A `tracks-set` on a page that holds no tracks now is `unknown`. The word written carries the launcher's OWN print. The card is the page as the queue now says it."""
    data = ctx['data']
    place = CV.Section(data)
    try:
        place.enter()
    except CV.chart_lock.LockRefused as e:
        return CV.section_refusal(e)
    try:
        try:
            doc, _st = CV._loaded(data, job.cancelled)
        except AC.Refused as r:
            return {'ok': False, 'reason': 'busy' if r.code == 'busy' else 'unavailable'}
        except (AC.Cancelled, OSError):
            return {'ok': False, 'reason': 'unavailable'}
        if doc is None:
            return {'ok': False, 'reason': 'unavailable'}
        key = (args['sha256'], args['page'])
        e = next((x for x in doc['pages'] if (x['sha256'], x['page']) == key and x['state'] == 'current'), None)
        if e is None or e['aerodrome'] != args['icao'] or not set(e['genres']) & set(VAC_GENRES):
            return {'ok': False, 'reason': 'unknown'}
        held = rows_of(data)
        if held is None:      # a file that cannot be read is never replaced behind the owner's back
            return {'ok': False, 'reason': 'unreadable'}
        delivered, export = read_delivered(ctx.get('root'))['entries'], read_export(data)
        if args['action'] == 'tracks-withdraw':
            word = held.get(key)
            if word is None or word['verdict'] not in VERDICTS:      # a word that comes from the suite is not the owner's to take back: said, nothing written
                return {'ok': False, 'reason': 'delivered' if key in delivered else 'unknown'}
            if key not in delivered and (export['refused'] or key in export['entries']):      # the export holds it (or cannot be read): the withdrawal leaves its TRACE, the only thing that takes a word out of the next export
                held[key] = {'icao': word['icao'], 'verdict': 'withdrawn', 'was': word['verdict'], 'at': CV._now()}
            else:
                del held[key]
        else:
            now = prints(data, key[0]).get(key[1])
            if now is None:      # no tracks kept for this page now: nothing to judge
                return {'ok': False, 'reason': 'unknown'}
            if 'print' in args and args['print'] != now:      # the tracks were read again between the screen and the click: the word would bless tracks nobody looked at
                return {'ok': False, 'reason': 'changed'}
            held[key] = {'icao': args['icao'], 'verdict': args['verdict'], 'at': CV._now(), 'print': now}
        for k in [k for k, v in held.items() if v['verdict'] == 'withdrawn' and (k in delivered or (not export['refused'] and k not in export['entries']))]:
            del held[k]      # a trace goes once the export no longer holds the word, or the suite delivers it. A WORD of a page that is no longer a current VAC page here (a build changes the hash) stays in the file as it is (ergonomist, 18 Dec 2026, the same rule B as for the export): cleaning the old editions will be a gesture of its own
        if len(held) > MAX_ENTRIES:
            return {'ok': False, 'reason': 'too-many'}
        why = CV._replace(data, NAME, _body(held), MAX_FILE)
        if why:
            return {'ok': False, 'reason': why}
        return {'ok': True, 'card': CV._card(data, doc, key)}
    finally:
        place.leave()


# ---- the export and the delivered file (slice B) -------------------------------------------------------------------------------------------------------------------------------------------------------------

def suite_path(root=None):
    """The delivered file: a fixed place under the suite (the same folder as the delivered calages)."""
    import charts_delivery as D
    return os.path.join(root or D.ROOT, 'frame', 'aerodb', EXPORT)


def body_of(entries):
    """The canonical bytes of the file: `entries` = { (sha256, page): { icao, verdict, print? } }."""
    rows = [{'sha256': s, 'page': n, 'icao': entries[(s, n)]['icao'], 'verdict': entries[(s, n)]['verdict'], **({'print': entries[(s, n)]['print']} if 'print' in entries[(s, n)] else {})}
            for s, n in sorted(entries)]
    return json.dumps({'schema': SCHEMA, 'tracks': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def parse(raw):
    """`{ entries: { (sha256, page): { icao, verdict, print? } }, dropped, refused }` of the bytes of a file: never an exception. `refused`: `unreadable` (not strict JSON of our schema). A row that is not
    taken, or a key already there, is left out and counted in `dropped`."""
    out = {'entries': {}, 'dropped': 0, 'refused': None}
    try:
        doc = AC._strict(raw, MAX_FILE_X)
        AC._exact(doc, ('schema', 'tracks'))
        if type(doc['schema']) is not int or doc['schema'] not in READ_SCHEMAS or not isinstance(doc['tracks'], list):
            raise AC.Refused('bad-schema')
    except AC.Refused:
        out['refused'] = 'unreadable'
        return out
    for x in doc['tracks'][:MAX_X]:
        try:
            AC._exact(x, ('sha256', 'page', 'icao', 'verdict'), ('print',) if doc['schema'] == 2 else ())
            AC._text(x['sha256'], AC.SHA, 64)
            AC._text(x['icao'], AC.ICAO, 5)
            AC._int(x['page'], 1, AC.MAX_PAGE)
            if x['verdict'] not in VERDICTS or 'print' in x and not (isinstance(x['print'], str) and PRINT.fullmatch(x['print'])):
                raise AC.Refused('bad-value')
        except AC.Refused:
            out['dropped'] += 1
            continue
        key = (x['sha256'], x['page'])
        if key in out['entries']:
            out['dropped'] += 1
        else:
            out['entries'][key] = {'icao': x['icao'], 'verdict': x['verdict'], **({'print': x['print']} if 'print' in x else {})}
    out['dropped'] += max(0, len(doc['tracks']) - MAX_X)
    return out


def _read(path):
    """The file at `path` as untrusted data: absent is empty; a link, a file that is not a regular one, a file too big (refused BEFORE the parse): `refused`."""
    empty = lambda why=None: {'entries': {}, 'dropped': 0, 'refused': why}      # noqa: E731
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return empty()
    except OSError:      # there, but not to be looked at now: never taken for « nothing delivered »
        return empty('unreadable')
    if not stat.S_ISREG(st.st_mode) or getattr(st, 'st_file_attributes', 0) & AC.REPARSE:
        return empty('bad-file')
    if st.st_size > MAX_FILE_X:
        return empty('too-large')
    try:
        return parse(AC._read_file(path, MAX_FILE_X))
    except (AC.Refused, OSError):
        return empty('unreadable')


def read_delivered(root=None):
    return _read(suite_path(root))


def read_export(data):
    try:
        if not AC._chain_ok(data, AC.FOLDER):
            return {'entries': {}, 'dropped': 0, 'refused': 'bad-file'}
    except OSError:
        return {'entries': {}, 'dropped': 0, 'refused': 'bad-file'}
    return _read(os.path.join(AC._under(data, AC.FOLDER), EXPORT))


def export_plan(data, pages, root=None):
    """What the next export of the tracks holds: `{ ok: True, final, toExport, exported, delivered }` — `final` = what is delivered, then the owner's words on the CURRENT VAC pages of `pages` ({ (sha256, page): entry })
    over it, then the words of the PREVIOUS EXPORT that nothing above says anything of (kept as they are, unless the owner took them back by a gesture: the trace); `toExport` the words that are new (not delivered as they are, not yet in the export), `exported` those already in the export, `delivered` the rows of the delivered file. `{ ok: False, reason, cause }` when the
    owner's file, the delivered one or the previous export cannot be taken (an export made without them would take words away): `cause` = [{ file, why }] in the closed words of the plan of the calages."""
    rows, delivered, export = rows_of(data), read_delivered(root), read_export(data)
    mine = None if rows is None else {k: v for k, v in rows.items() if v['verdict'] in VERDICTS}
    traces = set() if rows is None else {k for k, v in rows.items() if v['verdict'] == 'withdrawn'}
    cause = []
    if mine is None:
        cause.append({'file': 'verdicts', 'why': 'unreadable'})
    if delivered['refused'] or delivered['dropped']:
        cause.append({'file': 'delivered', 'why': delivered['refused'] or 'unreadable'})
    if export['refused']:      # the previous export is present and not taken: a new one built without it would take every word it holds away, in silence (K1863); nothing is written over it
        cause.append({'file': 'export', 'why': export['refused']})
    if cause:
        return {'ok': False, 'reason': 'unavailable', 'cause': cause}
    final = dict(delivered['entries'])
    for key, x in mine.items():
        e = pages.get(key)
        if e is not None and e['aerodrome'] == x['icao'] and set(e['genres']) & set(VAC_GENRES):
            if 'print' in x or 'print' not in final.get(key, {}):      # the owner's word wins, but a word with no print never takes the print of a delivered word away
                final[key] = {'icao': x['icao'], 'verdict': x['verdict'], **({'print': x['print']} if 'print' in x else {})}
    for key, x in export['entries'].items():      # what the last export holds stays in it as it is, unless the workstation says something of it: delivered or given over it above, or taken back by a gesture (its trace). A word that this workstation does not know (another workstation, a file lost, a page no longer current here) is neither counted nor removed
        if key not in final and key not in traces:
            final[key] = x
    new = [k for k, x in final.items() if delivered['entries'].get(k) != x]
    done = [k for k in new if export['entries'].get(k) == final[k]]
    removed = [k for k in sorted(traces) if k in export['entries'] and k not in final]      # SOG-0964: a word that the export holds and that the owner took back: to save like any other difference
    return {'ok': True, 'final': final, 'toExport': len(new) - len(done) + len(removed), 'exported': len(done), 'delivered': len(delivered['entries']), 'removed': len(removed)}


def elsewhere(delivered):
    """{ (aerodrome, page): { sha256 } } of the delivered words: where a card of the same aerodrome and the same page that is none of these hashes is ANOTHER EDITION of a chart that has words (SOG-0954 / ergonomist 18 Dec 2026: the cause `edition` of the tracks)."""
    out = {}
    for (sha, page), x in delivered.items():
        out.setdefault((x['icao'], page), set()).add(sha)
    return out


def not_applied(delivered, indexed):
    """`{ absent, stale, other }` — how many DELIVERED words do not apply on this workstation, by cause (a closed list, always the three): `absent` (no page under that key: another edition of the chart, or never downloaded here), `stale` (the page is no
    longer the one in force), `other` (a current page that is not a VAC page of the aerodrome the word names). `indexed` = { (sha256, page): entry } of the whole index of the workstation."""
    out = {'absent': 0, 'stale': 0, 'other': 0}
    for key, x in delivered.items():
        e = indexed.get(key)
        if e is None:
            out['absent'] += 1
        elif e['state'] != 'current':
            out['stale'] += 1
        elif e['aerodrome'] != x['icao'] or not set(e['genres']) & set(VAC_GENRES):
            out['other'] += 1
    return out


def write_export(data, plan):
    """The export file of the plan, atomically in the folder of the charts: `{ ok: True, bytes, sha256 }` or `{ ok: False, reason }` (`too-many`, `too-large`, `invalid`, `bad-file`, `unavailable`, `unwritable`, `busy`)."""
    import hashlib
    if len(plan['final']) > MAX_X:
        return {'ok': False, 'reason': 'too-many'}
    body = body_of(plan['final'])
    back = parse(body)
    if len(body) > MAX_FILE_X:
        return {'ok': False, 'reason': 'too-large'}
    if back['refused'] or back['dropped'] or body_of(back['entries']) != body:
        return {'ok': False, 'reason': 'invalid'}
    if not CV._WRITE.acquire(timeout=CV.WAIT_S):
        return {'ok': False, 'reason': 'busy'}
    try:
        why = CV._replace(data, EXPORT, body, MAX_FILE_X)
    finally:
        CV._WRITE.release()
    return {'ok': False, 'reason': why} if why else {'ok': True, 'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}
