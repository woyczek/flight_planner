"""The verdicts of the owner on the charts of the page « Planches » (SOG-0903 lot 2, lot B1 of the calibration service; `base/charts-verdict { action: 'set' | 'undo' }`).

A verdict is the owner's word on ONE page of ONE chart (the key: the SHA-256 of the whole PDF and the page number, checked against the chart file of the workstation):
  · `good` — the automatic calage is right; `bad` — it is wrong (the page is then left out of the Map); `not-a-map` — the page is no map; `manual` — the owner's own calage (`georef`: frame 'bl',
    box, four corners), which replaces the page's calage on the Map;
  · `good` and `bad` judge the calage that was SHOWN: they carry its `print` (the SHA-256 of what defines the card: key, aerodrome, calage corners, cause) and are refused with `changed` when the page
    has changed since (a new build), and ignored on reading when it changes later; `manual` and `not-a-map` follow the page, whatever the calage of the next build.
  · the file (`verdicts.json`, in the folder of the chart file, never in the repository) holds the verdicts SORTED by (sha256, page), ONE per page, canonical JSON, at most 1 MiB and 20 000
    entries; no path, no file name, no name of the owner. It is untrusted data on every read (bounded before the parse, strict, every entry revalidated: an invalid one is ignored and COUNTED).
  · writing: atomic (a temporary file beside it, fsync, replace), under a lock that refuses a second writer (`busy`), refused when the target or the folder is a link; the verb creates no other file
    and no folder. `undo` takes the opaque token of the last answers (kept in memory only, 32 at most, each used once) and puts the page back as it was.
Standard library only; the arguments are strict (an unknown key, a boolean for a number, a NaN, a text that is not hexadecimal: refused)."""
import collections
import hashlib
import json
import os
import re
import secrets
import stat
import sys
import threading
import time

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as AC
import chart_lock

NAME = 'verdicts.json'
SCHEMA = 1
PRINT_VERSION = 1      # the version of `print_of`: a delivered `good`/`bad` is inactive, visibly, when the file says another one
VERDICTS = ('good', 'bad', 'not-a-map', 'manual')
KINDS = VERDICTS + ('withdrawn',)      # `withdrawn`: the owner takes back the verdict DELIVERED with the suite for a page (the entry names it, `was`); it judges nothing else
MAX_FILE = 1024 * 1024
MAX_ENTRIES = 20000
MAX_ARGS = 4096
UNDO_KEEP = 32
TOKEN = re.compile(r'[0-9a-f]{16}')
AT = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
SET_KEYS = {'action', 'sha256', 'page', 'icao', 'print', 'verdict'}
PAGE_KEYS = {'action', 'sha256', 'page', 'icao'}      # `withdraw` and `withdraw-undo`
# SOG-0947: each of the two may carry `drawing` (AC.DRAWINGS): the sheet judged is (sha256, page, drawing); ABSENT = the page itself
MAX_SPAN = 5.0      # degrees: a chart that covers more than this, in longitude or latitude, is not a chart of an aerodrome
FRAME_KEYS = {'frame', 'box', 'corners'}

WAIT_S = 1.0      # how long a gesture waits for the one writer (another gesture, a few milliseconds) and for the chart file when a reader holds it a moment: never refused for a job, `busy` only past this
_WRITE = threading.Lock()


def _under(data):
    return AC._under(data, AC.FOLDER)


class Section:
    """The place of a gesture that writes a verdict: `_WRITE` (the one writer of the verdicts) and THEN the lock of the charts (`chart_lock`), in this order and never the other (`chart_commit.Batch.finish` takes the lock of the charts and never `_WRITE`).
    With it the read of the chart file and the write of the owner's word are one section against the end of a whole pass: a word given while the pass derives is read by it before it writes, or after it has written (20 Dec 2026). `enter` raises
    `chart_lock.LockRefused` (`busy`, `disk`); `leave` gives both back, in the reverse order."""

    def __init__(self, data):
        self.data = data
        self.lock = None

    def enter(self):
        if not _WRITE.acquire(timeout=WAIT_S):
            raise chart_lock.LockRefused('busy')
        try:
            if os.path.isdir(_under(self.data)):      # no folder of the charts: nothing to write (the gesture says `unavailable`), and nothing is created for a lock
                self.lock = chart_lock.hold(self.data)
                self.lock.__enter__()
        except BaseException:
            self.lock = None
            _WRITE.release()
            raise

    def leave(self):
        try:
            if self.lock is not None:
                self.lock.__exit__(None, None, None)
        finally:
            self.lock = None
            _WRITE.release()


def section_refusal(e):
    """The closed reason of a gesture whose place was not given: `busy`, or `unwritable` for a lock file that cannot be opened."""
    return {'ok': False, 'reason': 'busy' if e.reason == 'busy' else 'unwritable'}


_UNDO = collections.OrderedDict()      # token -> (key, the entry before, the entry set): memory only


def print_of(e):
    """The print of an index entry: the SHA-256 of what defines its card (key, aerodrome, the calage's origin, method, box and corners, the cause): equal on every workstation that reads the same chart."""
    g = e['georef']
    body = [e['sha256'], e['page'], e['aerodrome'], None if g is None else [g['origin'], g['method'], g.get('box'), g.get('corners')], e.get('why')]
    if 'drawing' in e:      # a page keeps the print it had; the plan sheet of the page has its own
        body += [e['drawing'], e['drawingBox']]
    return hashlib.sha256(json.dumps(body, ensure_ascii=True, separators=(',', ':')).encode('ascii')).hexdigest()


def quad_ok(corners):
    """Four DISTINCT corners that make a CONVEX, simple quadrilateral (the four vector products of consecutive sides have the same sign: a crossed « bow tie » is refused) of a plausible size: a surface
    that is not null and spans of at most MAX_SPAN degrees (AC.check_georef bounds the numbers, not the shape)."""
    pts = [tuple(p) for p in corners]
    if len(set(pts)) != 4:
        return False
    cross = [(pts[(i + 1) % 4][0] - pts[i][0]) * (pts[(i + 2) % 4][1] - pts[(i + 1) % 4][1]) - (pts[(i + 1) % 4][1] - pts[i][1]) * (pts[(i + 2) % 4][0] - pts[(i + 1) % 4][0]) for i in range(4)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (all(v > 1e-12 for v in cross) or all(v < -1e-12 for v in cross)) and max(xs) - min(xs) <= MAX_SPAN and max(ys) - min(ys) <= MAX_SPAN


def _manual(g):
    """The calage record of a manual verdict from the page's { frame, box, corners }, revalidated by the function that validates every calage of the file (AC.check_georef), or None."""
    if not isinstance(g, dict) or set(g) != FRAME_KEYS:
        return None
    rec = {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84', **g}
    try:
        AC.check_georef(rec)
    except AC.Refused:
        return None
    return rec if quad_ok(rec['corners']) else None


def _drawing_ok(a):
    """No `drawing`, or one of the closed list (SOG-0947): a word outside it refuses the whole gesture, it is never read as the page."""
    return 'drawing' not in a or (isinstance(a['drawing'], str) and a['drawing'] in AC.DRAWINGS)


def check(a):
    """Argument check (→ 400 if None): { action: 'undo', token } or { action: 'set', sha256, page, icao, print, verdict, georef? } (georef only and always with 'manual'), at most 4 KiB once serialised."""
    if not isinstance(a, dict):
        return None
    try:
        if len(json.dumps(a, separators=(',', ':'), allow_nan=False)) > MAX_ARGS:
            return None
    except (TypeError, ValueError):
        return None
    if a.get('action') == 'deliver':
        return {'action': 'deliver'} if set(a) == {'action'} else None
    if str(a.get('action')).startswith('tracks-'):      # the verdict of the tracks found on a page (SOG-0960): tools/charts_tracks.py
        import charts_tracks
        return charts_tracks.check(a)
    if a.get('action') in ('withdraw', 'withdraw-undo'):
        if set(a) - {'drawing'} != PAGE_KEYS or not _drawing_ok(a):
            return None
        sha, page, icao = a['sha256'], a['page'], a['icao']
        return {k: a[k] for k in PAGE_KEYS | {'drawing'} if k in a} if (isinstance(sha, str) and AC.SHA.fullmatch(sha) and isinstance(icao, str) and AC.ICAO.fullmatch(icao) and type(page) is int and 1 <= page <= AC.MAX_PAGE) else None
    if a.get('action') == 'undo':
        return {'action': 'undo', 'token': a['token']} if set(a) == {'action', 'token'} and isinstance(a['token'], str) and TOKEN.fullmatch(a['token']) else None
    if a.get('action') != 'set' or not SET_KEYS <= set(a) <= SET_KEYS | {'georef', 'drawing'} or not _drawing_ok(a):
        return None
    sha, page, icao, pr, verdict = (a[k] for k in ('sha256', 'page', 'icao', 'print', 'verdict'))
    if not (isinstance(sha, str) and AC.SHA.fullmatch(sha) and isinstance(pr, str) and AC.SHA.fullmatch(pr) and isinstance(icao, str) and AC.ICAO.fullmatch(icao)
            and type(page) is int and 1 <= page <= AC.MAX_PAGE and verdict in VERDICTS and ('georef' in a) == (verdict == 'manual')):
        return None
    out = {k: a[k] for k in SET_KEYS | {'drawing'} if k in a}
    if verdict == 'manual':
        rec = _manual(a['georef'])
        if rec is None:
            return None
        out['georef'] = rec
    return out


def _entry_ok(x):
    """A verdict of the file, revalidated (AC.Refused when it is not)."""
    AC._exact(x, ('sha256', 'page', 'icao', 'print', 'verdict', 'at'), ('georef', 'was', 'drawing'))
    if 'drawing' in x and (not isinstance(x['drawing'], str) or x['drawing'] not in AC.DRAWINGS):
        raise AC.Refused('bad-value')
    AC._text(x['sha256'], AC.SHA, 64)
    AC._text(x['print'], AC.SHA, 64)
    AC._text(x['icao'], AC.ICAO, 5)
    AC._text(x['at'], AT, 20)
    AC._int(x['page'], 1, AC.MAX_PAGE)
    if x['verdict'] not in KINDS or ('georef' in x) != (x['verdict'] == 'manual') or ('was' in x) != (x['verdict'] == 'withdrawn') or ('was' in x and x['was'] not in VERDICTS):
        raise AC.Refused('bad-value')
    if 'georef' in x:
        g = x['georef']
        AC.check_georef(g)
        if not isinstance(g, dict) or g['origin'] != 'manual' or 'corners' not in g or 'blank' in g or 'residual' in g or 'control' in g or not quad_ok(g['corners']):
            raise AC.Refused('bad-value')


NAMED = 7      # the entries not taken that a loader keeps the KEYS of, to name their cards (charts_delivery.causes)


def lose(out, x):
    """An entry that is not taken: counted (`dropped`), and its readable keys kept (`lost`, NAMED at most): the aerodrome, the SHA-256 and the page, each only in its own form; never another word of it."""
    out['dropped'] += 1
    k = {}
    if isinstance(x, dict):
        for name, form in (('icao', AC.ICAO), ('sha256', AC.SHA)):
            if isinstance(x.get(name), str) and form.fullmatch(x[name]):
                k[name] = x[name]
        if type(x.get('page')) is int and 1 <= x['page'] <= AC.MAX_PAGE:
            k['page'] = x['page']
        if x.get('drawing') in AC.DRAWINGS:
            k['drawing'] = x['drawing']
    if ('icao' in k or ('sha256' in k and 'page' in k)) and len(out.get('lost', ())) < NAMED:
        out.setdefault('lost', []).append(k)


_SAID = set()      # the lines already said by this launcher: a page that reads the plan again does not repeat them


def say_unread(what, data, rows):
    """One line in the window of the launcher when files of the charts are not read, so that the owner can copy it: `rows` = [(word, why, path of the file | None)]. `why` is a closed code; for a
    `bad-file`, the Windows attributes and the reparse mark of the file, or of the folder that is not a plain one (a file kept « on demand » by a synchronisation carries them). Never a path."""
    parts = []
    for word, why, path in rows:
        if why == 'bad-file' and path:
            cur, at, down = path, 'file', os.path.realpath(data)
            for folder in AC.FOLDER:      # a folder of the chain that is not a plain one is the culprit, whatever the file says
                down = os.path.join(down, folder)
                if path.startswith(down) and os.path.lexists(down) and not AC._real_dir(down):
                    cur, at = down, f'folder {folder}'
                    break
            try:
                st = os.lstat(cur)
                why += f", {at}: attributes 0x{getattr(st, 'st_file_attributes', 0):x}, reparse 0x{getattr(st, 'st_reparse_tag', 0):x}"
            except OSError:
                pass
        parts.append(f'{word} ({why})' if why else word)
    line = f"  {what} : {' ; '.join(parts)}."
    if line not in _SAID and len(_SAID) < 100:
        _SAID.add(line)
        print(line, flush=True)


def load(data):
    """`{ 'entries': { (sha256, page): verdict }, 'dropped': n, 'refused': code | None }` (and `lost`, `lose`, when entries are not taken) — never an exception, never a path. A file that is absent is empty; a file that is a link, too big or not valid
    JSON is `refused` (and nothing is read from it); an entry that is invalid, or a second one for the same page, is `dropped` (counted)."""
    out = {'entries': {}, 'dropped': 0, 'refused': None}
    path = os.path.join(AC._under(data, AC.FOLDER), NAME)
    try:
        if not AC._chain_ok(data, AC.FOLDER):
            out['refused'] = 'bad-file'
            return out
        st = os.lstat(path)
    except FileNotFoundError:
        return out
    except OSError:      # there, but not to be looked at now: never taken for « no verdict », never written over
        out['refused'] = 'unreadable'
        return out
    if not stat.S_ISREG(st.st_mode) or getattr(st, 'st_file_attributes', 0) & AC.REPARSE or st.st_size > MAX_FILE:
        out['refused'] = 'too-large' if st.st_size > MAX_FILE else 'bad-file'
        return out
    try:
        doc = AC._strict(AC._read_file(path, MAX_FILE), MAX_FILE)
        AC._exact(doc, ('schema', 'verdicts'))
        if doc['schema'] != SCHEMA or type(doc['schema']) is not int or not isinstance(doc['verdicts'], list):
            raise AC.Refused('bad-schema')
    except (AC.Refused, OSError):
        out['refused'] = 'unreadable'
        return out
    for x in doc['verdicts'][:MAX_ENTRIES + 1]:
        try:
            _entry_ok(x)
        except AC.Refused:
            lose(out, x)
            continue
        key = AC.key_of(x)
        if key in out['entries']:
            lose(out, x)
        else:
            out['entries'][key] = x
    if len(doc['verdicts']) > MAX_ENTRIES:
        out['dropped'] += len(doc['verdicts']) - MAX_ENTRIES
    return out


def applies(e, v):
    """Does the verdict `v` (or None) apply to the index entry `e` now? Its aerodrome must be the page's; `good` and `bad` also need the page to be the one that was judged (the print)."""
    if v is None or v['icao'] != e['aerodrome'] or v['verdict'] == 'withdrawn':
        return False
    return v['verdict'] in ('manual', 'not-a-map') or v['print'] == print_of(e)


def keep_judged(data, previous, derived, listed):
    """A new reading of the SAME PDF never takes away what the owner judged (the ergonomist's condition of 16 December 2026: the reader changes, the chart does not). For each current page of the previous index whose
    verdict applied to it: (a) a page that the new reading lost is kept as it was, while its PDF is still listed (`listed(sha)`); (b) a « good » or « bad » whose calage the new reading computes otherwise, or not at
    all, keeps the calage that was judged. A calage laid by hand and « not a map » apply whatever is read. `derived` ({ (sha256, page): entry }) is changed in place; the verdicts file is only read. Returns the
    number of pages kept. A verdicts file that is refused (held, not a file) says nothing: EVERY current page is then kept as judged, until a pass that can read it."""
    got = load(data)
    known, blind = got['entries'], got['refused'] is not None
    kept = 0
    for e in previous['pages']:
        key = AC.key_of(e)
        v = known.get(key)
        if e['state'] != 'current' or not (blind or applies(e, v)):
            continue
        new = derived.get(key)
        if new is None:
            if not listed(e['sha256']):
                continue
            derived[key] = dict(e)
        elif not blind and applies(new, v):
            continue
        else:
            calage = ('georef', 'why', 'confirmed', 'facts', 'gap', 'apart')      # what the print is made of, and what belongs to that calage
            derived[key] = {k: x for k, x in new.items() if k not in calage} | {k: e[k] for k in calage if k in e} | {'aerodrome': e['aerodrome']}
        kept += 1
    return kept


def overlay_pages(got, data):
    """The answer of `base/charts { action: 'page' }` with the verdicts (the owner's own, then those DELIVERED with the suite: tools/charts_delivery.py `resolve`): a manual calage replaces the page's (no cause,
    no « confirmed »); `good` changes nothing there. A page that nothing draws carries `cause`, the closed list of the queue of Maintenance › Cartes (charts_queue.cause_of); a page judged `bad` or
    `not-a-map` stays, without calage, with that word as its cause."""
    if not isinstance(got, dict) or not got.get('pages'):
        return got
    import charts_delivery as D
    import charts_queue as Q
    ctx = D.context(data)
    said = bool(ctx['local'] or ctx['delivered'])
    judged = ctx['tracks']      # the verdict of the tracks found on a page (SOG-0960): apart from the calage, a mark on the row
    bare = lambda e: {k: x for k, x in e.items() if k not in ('why', 'confirmed', 'facts')}
    served = lambda e: {k: x for k, x in e.items() if k not in ('facts', 'scale', 'gap', 'apart')}      # the page reads neither: its entry has a closed list of keys, and a key more refuses the aerodrome's WHOLE answer (SOG-0948)
    seen = set()      # (sha256, page) that a reader of TODAY read: the word `sightRead`, the same fact as on the card of the queue (SOG-1051), for the Map to tell « read, no header » from « not read again yet »
    if any(e['genres'][0] in ('VAC', 'VACH') for e in got['pages']):
        try:
            Q.geometry_of(data, seen)
        except OSError:
            seen.clear()      # the readers' print could not be computed: nothing is said read
    rows = []
    for e in got['pages']:
        t = {'tracks': judged[(e['sha256'], e['page'])]} if (e['sha256'], e['page']) in judged else {}
        v = D.resolve(e, ctx)[0] if said else None
        if v is not None and v['verdict'] in ('not-a-map', 'bad'):
            rows.append(served(bare(e) | {'georef': None, 'cause': v['verdict']} | t))
            continue
        if v is not None and v['verdict'] == 'manual' or v is not None and v['verdict'] == 'good' and v.get('georef'):
            e = bare(e) | {'georef': v['georef']}
        elif v is not None and v['verdict'] != 'good':
            continue
        cause = None if e['georef'] is not None else Q.cause_of(e, e['genres'][0])
        rows.append(served(e | ({'cause': cause} if cause else {}) | t))
    return {**got, 'pages': [r | {'sightRead': True} if (r['sha256'], r['page']) in seen and r['genres'][0] in ('VAC', 'VACH') else r for r in rows]}      # true only, never false (as on the card)


def _body(entries):
    rows = [entries[k] for k in sorted(entries)]
    return json.dumps({'schema': SCHEMA, 'verdicts': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


CALAGES = 'verdict_calages.json'      # beside the verdicts: the calage that each « good » / « bad » judged (SOG-0938), so that it comes back whatever a later reading says. A file of its own: an older copy of the suite
# ignores it, where it would drop a verdict that had one key more
MAX_CALAGES = 4 * MAX_FILE      # a calage is some 400 bytes, a verdict under 200: room for the calage of every verdict that the verdicts file can hold


def calages(data):
    """`{ (sha256, page, print): calage record }` of CALAGES, `{}` when there is none, None when the file is not taken (the verdicts then hold as they did without it, and it is not written over). An entry that is not
    taken is left out. Never an exception, never a path."""
    path = os.path.join(AC._under(data, AC.FOLDER), CALAGES)
    try:
        os.lstat(path)
    except FileNotFoundError:      # the only « there is none »: a file that cannot be looked at is never written over
        return {}
    except OSError:
        return None
    try:
        if not AC._chain_ok(data, AC.FOLDER) or AC._lstat_file(path, MAX_CALAGES) is None:
            return None
        doc = AC._strict(AC._read_file(path, MAX_CALAGES), MAX_CALAGES)
        AC._exact(doc, ('schema', 'calages'))
        if doc['schema'] != SCHEMA or not isinstance(doc['calages'], list):
            return None
    except (AC.Refused, OSError):
        return None
    out = {}
    for x in doc['calages'][:MAX_ENTRIES]:
        try:
            AC._exact(x, ('sha256', 'page', 'print', 'georef'), ('drawing',))
            if 'drawing' in x and x['drawing'] not in AC.DRAWINGS:
                continue
            AC._text(x['sha256'], AC.SHA, 64)
            AC._text(x['print'], AC.SHA, 64)
            AC._int(x['page'], 1, AC.MAX_PAGE)
            AC.check_georef(x['georef'])
            if x['georef'] is None or 'corners' not in x['georef']:
                continue
        except AC.Refused:
            continue
        out[(*AC.key_of(x), x['print'])] = x['georef']
    return out


def _calage_body(held):
    rows = [{'sha256': k[0], 'page': k[1], 'print': k[-1], 'georef': held[k], **({'drawing': k[2]} if len(k) == 4 else {})} for k in sorted(held)]
    return json.dumps({'schema': SCHEMA, 'calages': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def _keep_calage(data, entries, key, pr, georef):
    """The calage `georef` that the verdict being written on `key` (print `pr`) judged. Never a refusal of the gesture: what cannot be kept is only not there, and said in one line of the launcher's window."""
    if georef is None or 'corners' not in georef:
        return
    held, why = calages(data), 'unreadable'
    if held is not None:
        held[(*key, pr)] = georef
        body = _calage_body(held)
        if len(held) > MAX_ENTRIES or len(body) > MAX_CALAGES:      # only then: the calages of verdicts that are no longer the page's go
            body = _calage_body({k: g for k, g in held.items() if k[:-1] == key or (entries.get(k[:-1]) or {}).get('print') == k[-1]})
        why = _replace(data, CALAGES, body, MAX_CALAGES)
    if why:
        say_unread('Calage jugé non gardé', data, [(CALAGES, why, os.path.join(AC._under(data, AC.FOLDER), CALAGES))])


def _write(data, entries):
    """The verdicts file. Closed code or None."""
    return 'too-many' if len(entries) > MAX_ENTRIES else _replace(data, NAME, _body(entries))


def _replace(data, name, body, limit=MAX_FILE):
    """Atomically (temporary file beside it, fsync, replace). The folder of the chart file must exist (it is never created here) and neither it nor the target may be a link. Closed code or None."""
    if len(body) > limit:
        return 'too-large'
    folder = AC._under(data, AC.FOLDER)
    if not AC._chain_ok(data, AC.FOLDER) or not AC._real_dir(folder):
        return 'unavailable'
    path, tmp = os.path.join(folder, name), os.path.join(folder, name + '.tmp')
    for p in (path, tmp):
        if os.path.lexists(p) and AC._lstat_file(p, 1 << 40) is None:
            return 'bad-file'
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
        return 'unwritable'
    return None


def _card(data, doc, key):
    """The card of the page `key` as the queue now says it (the verdicts and the delivered ones read again), or None when the page is not a current one."""
    import charts_delivery as D
    import charts_queue
    e = next((x for x in doc['pages'] if AC.key_of(x) == key and x['state'] == 'current'), None)
    seen = set()
    boxes, read = charts_queue.geometry_of(data, seen) if e else (None, None)
    return charts_queue.card(e, ctx=D.context(data), boxes=boxes, read=read, sight_read=seen) if e else None      # with the frames of the file of local sources: the card that answers a verdict carries the box of its page like the queue's (20 Dec 2026), the page replaces its card by this one


def _now():
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())


def _taken_back(e, key, icao, kind, pr):
    """The entry `withdrawn` of the verdict `kind` on the page `key`: the next export writes it, so that the verdict leaves whatever already holds it."""
    return {'sha256': key[0], 'page': key[1], 'icao': icao, 'print': pr or print_of(e), 'verdict': 'withdrawn', 'was': kind, 'at': _now(), **({'drawing': key[2]} if len(key) == 3 else {})}


def _mark(e, v):
    """`charts_delivery.mark_of` for a verdict of the owner `v`."""
    import charts_delivery as D
    return D.mark_of(e, {'kind': v['verdict'], 'georef': v.get('georef'), 'print': v['print']})


def _given_back(e, x):
    """The verdict of the entry `x` of the export, as the owner's own again."""
    out = {'sha256': x['sha256'], 'page': x['page'], 'icao': x['icao'], 'print': x.get('print') or print_of(e), 'verdict': x['kind'], 'at': _now()}
    if x.get('drawing'):
        out['drawing'] = x['drawing']
    if x['kind'] == 'withdrawn':
        out['was'] = x['was']
    if x['kind'] == 'manual':
        out['georef'] = _manual({k: x['georef'][k] for k in ('frame', 'box', 'corners')})
    return out


def _remember(token, key, before, after):
    _UNDO[token] = (key, before, after)
    while len(_UNDO) > UNDO_KEEP:
        _UNDO.popitem(last=False)


def _withdraw(data, doc, entries, args):
    """`withdraw` / `withdraw-undo` (SOG-0938). `withdraw` takes away the verdict SHOWN. Newer than what is under it (saved in the export, delivered with the suite, or nothing): what is under comes back, nothing
    is written for the export, the answer carries a `token` for `undo` and, when a verdict came back, `withdrawTo: { from: 'export' | 'delivered', v }`. Delivered, or saved in the export: a local entry
    `withdrawn`, which the next export writes; `withdraw-undo` takes that back while nothing has been exported. Refused: `unknown` (no such current page, or not the aerodrome's, or nothing withdrawn to undo),
    `no-delivered` (nothing to take away), `local-verdict` (saved over another delivered verdict), `export-unread` (nobody can say what is under it), `exported` (the withdrawal is in the export).
    → { ok: True, card, token?, withdrawTo? } | { ok: False, reason }."""
    import charts_delivery as D
    key = AC.key_of(args)
    e = next((x for x in doc['pages'] if AC.key_of(x) == key and x['state'] == 'current'), None)
    if e is None or e['aerodrome'] != args['icao']:
        return {'ok': False, 'reason': 'unknown'}
    ctx, cur, token, back = D.context(data), entries.get(key), None, None
    d, x = (held if held is not None and held['icao'] == args['icao'] else None for held in (ctx['delivered'].get(key), ctx['export'].get(key)))
    if args['action'] == 'withdraw':
        mine = cur if cur is not None and cur['verdict'] != 'withdrawn' else None
        under = D.beneath(e, mine, ctx) if mine is not None else None
        if under is not None:
            # the verdict shown is newer than what is under it: IT is taken away and what was under comes back. Nothing goes to the export; `undo` with the token gives it again, as it was
            if ctx['exportRefused'] or (x is None and ctx['exportDropped']):      # nobody can say what is under it
                return {'ok': False, 'reason': 'export-unread'}
            origin, held = under
            if origin == 'export':
                entries[key] = _given_back(e, held)
            else:
                del entries[key]
            token = secrets.token_hex(8)
            if held is not None and held['kind'] != 'withdrawn':
                back = {'from': origin, 'v': held['kind']}
        else:
            if d is not None and d['kind'] != 'withdrawn':
                if mine is not None and not D.takes_back(e, mine['verdict'], _mark(e, mine), d):      # saved over another delivered verdict: not decided yet
                    return {'ok': False, 'reason': 'local-verdict'}
                was, pr = d['kind'], None
            elif x is not None and x['kind'] != 'withdrawn':
                was, pr = x['kind'], D.mark_of(e, x)
            else:
                return {'ok': False, 'reason': 'no-delivered'}
            if cur is None or cur['verdict'] != 'withdrawn':
                entries[key] = _taken_back(e, key, args['icao'], was, pr)
    else:
        if cur is None or cur['verdict'] != 'withdrawn':
            return {'ok': False, 'reason': 'unknown'}
        if x is not None and x['kind'] == 'withdrawn':
            return {'ok': False, 'reason': 'exported'}
        if (d is None or d['kind'] == 'withdrawn') and x is not None:      # a saved verdict that is not delivered: what comes back is what the export holds
            entries[key] = _given_back(e, x)
        else:
            del entries[key]
    why = _write(data, entries)
    if why:
        return {'ok': False, 'reason': why}
    out = {'ok': True, 'card': _card(data, doc, key)}
    if token:
        _remember(token, key, cur, entries.get(key))
        out['token'] = token
    if back and (out['card'] or {}).get('verdict') == back['v']:      # « revenu », never « retiré »: said only when the card does show it
        out['withdrawTo'] = back
    return out


def _loaded(data, cancelled):
    """The chart file, read as `aero_charts._load` does, but a reader that holds it a moment (`busy`) or the replacement of the file by a build (an OSError of the instant) is waited for, WAIT_S at most."""
    end = time.monotonic() + WAIT_S
    while True:
        try:
            return AC._load(data, cancelled)
        except (AC.Refused, OSError) as e:
            if (isinstance(e, AC.Refused) and e.code != 'busy') or time.monotonic() >= end:
                raise
            time.sleep(0.02)


def run(job, args, ctx):
    """`base/charts-verdict`: { ok: True, token, card } | { ok: False, reason } with reason `busy` | `unavailable` | `unknown` (no such page, or not the aerodrome's) | `changed` | `no-calage` (good or bad
    on a page without a calage) | `too-many` | `too-large` | `bad-file` | `unwritable`. The card is the page as the queue now says it. Never an exception, never a path."""
    data = ctx['data']
    if args['action'] == 'deliver':      # the export (the complete file of the delivered verdicts and the owner's): tools/charts_delivery.py, its own lock: a verdict given meanwhile never waits for it
        import charts_delivery
        return charts_delivery.deliver(data)
    if args['action'].startswith('tracks-'):      # its own file, the same writer: tools/charts_tracks.py
        import charts_tracks
        return charts_tracks.run(job, args, ctx)
    place = Section(data)
    try:
        place.enter()
    except chart_lock.LockRefused as e:
        return section_refusal(e)
    try:
        try:
            doc, _st = _loaded(data, job.cancelled)
        except AC.Refused as r:
            return {'ok': False, 'reason': 'busy' if r.code == 'busy' else 'unavailable'}
        except (AC.Cancelled, OSError):
            return {'ok': False, 'reason': 'unavailable'}
        if doc is None:
            return {'ok': False, 'reason': 'unavailable'}
        known = load(data)
        if known['refused']:      # a file that cannot be read is never replaced behind the owner's back
            return {'ok': False, 'reason': known['refused']}
        entries = dict(known['entries'])
        if args['action'] in ('withdraw', 'withdraw-undo'):
            return _withdraw(data, doc, entries, args)
        if args['action'] == 'undo':
            hit = _UNDO.pop(args['token'], None)
            if hit is None:
                return {'ok': False, 'reason': 'unknown'}
            key, before, after = hit
            if entries.get(key) != after:
                return {'ok': False, 'reason': 'changed'}
            if before is not None:
                entries[key] = before
            else:
                import charts_delivery as D
                ctx = D.context(data)
                e = next((p for p in doc['pages'] if AC.key_of(p) == key and p['state'] == 'current'), None)
                pr = _mark(e, after) or after['print']
                x = ctx['export'].get(key)
                saved = x is not None and x['kind'] != 'withdrawn' and D.takes_back(e, after['verdict'], pr, x)
                # it is already saved, or the export cannot be read to say so: « Annuler » is then a withdrawal (SOG-0938), which the next export writes only if it holds THIS verdict
                if key not in ctx['delivered'] and (saved or ctx['exportRefused'] or (x is None and ctx['exportDropped'])):
                    entries[key] = _taken_back(e, key, after['icao'], after['verdict'], pr)
                else:
                    del entries[key]
            token = None
        else:
            key = AC.key_of(args)
            e = next((x for x in doc['pages'] if AC.key_of(x) == key and x['state'] == 'current'), None)
            if e is None or e['aerodrome'] != args['icao']:
                return {'ok': False, 'reason': 'unknown'}
            import charts_delivery as D
            seen = D.context(data)
            shown, _na = D.resolve(e, seen)
            if D.card_print(e, shown) != args['print']:      # the print of what the card SHOWS, the delivered calage included: one that changed since is never judged unseen
                return {'ok': False, 'reason': 'changed'}
            if args['verdict'] in ('good', 'bad') and e['georef'] is None and args['print'] == print_of(e):      # no calage read here and none shown: nothing to judge
                return {'ok': False, 'reason': 'no-calage'}
            after = {k: args[k] for k in ('sha256', 'page', 'icao', 'print', 'verdict', 'georef', 'drawing') if k in args} | {'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
            before = entries.get(key)
            entries[key] = after
            token = secrets.token_hex(8)
            if args['verdict'] in ('good', 'bad'):      # kept BEFORE the verdict is written: a verdict is never there without the calage that it judged
                g, dg = D.card_georef(e, shown) or e['georef'], (seen['delivered'].get(key) or {}).get('georef')
                if g and not (dg and all(g.get(k) == dg[k] for k in ('frame', 'box', 'corners'))):      # the DELIVERED calage is not kept: the delivery holds it, and another delivered one is another card
                    _keep_calage(data, entries, key, args['print'], g)
        why = _write(data, entries)
        if why:
            return {'ok': False, 'reason': why}
        if token:
            _remember(token, key, before, after)
        out = {'ok': True, 'card': _card(data, doc, key)}
        if token:
            out['token'] = token
        return out
    finally:
        place.leave()
