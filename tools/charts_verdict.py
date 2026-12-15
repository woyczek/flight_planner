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

NAME = 'verdicts.json'
SCHEMA = 1
VERDICTS = ('good', 'bad', 'not-a-map', 'manual')
MAX_FILE = 1024 * 1024
MAX_ENTRIES = 20000
MAX_ARGS = 4096
UNDO_KEEP = 32
TOKEN = re.compile(r'[0-9a-f]{16}')
AT = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z')
SET_KEYS = {'action', 'sha256', 'page', 'icao', 'print', 'verdict'}
FRAME_KEYS = {'frame', 'box', 'corners'}

_WRITE = threading.Lock()
_UNDO = collections.OrderedDict()      # token -> (key, the entry before, the entry set): memory only


def print_of(e):
    """The print of an index entry: the SHA-256 of what defines its card (key, aerodrome, the calage's origin, method, box and corners, the cause): equal on every workstation that reads the same chart."""
    g = e['georef']
    body = [e['sha256'], e['page'], e['aerodrome'], None if g is None else [g['origin'], g['method'], g.get('box'), g.get('corners')], e.get('why')]
    return hashlib.sha256(json.dumps(body, ensure_ascii=True, separators=(',', ':')).encode('ascii')).hexdigest()


def _manual(g):
    """The calage record of a manual verdict from the page's { frame, box, corners }, revalidated by the function that validates every calage of the file (AC.check_georef), or None."""
    if not isinstance(g, dict) or set(g) != FRAME_KEYS:
        return None
    rec = {'origin': 'manual', 'method': 'manual-references', 'datum': 'WGS84', **g}
    try:
        AC.check_georef(rec)
    except AC.Refused:
        return None
    return rec


def check(a):
    """Argument check (→ 400 if None): { action: 'undo', token } or { action: 'set', sha256, page, icao, print, verdict, georef? } (georef only and always with 'manual'), at most 4 KiB once serialised."""
    if not isinstance(a, dict):
        return None
    try:
        if len(json.dumps(a, separators=(',', ':'), allow_nan=False)) > MAX_ARGS:
            return None
    except (TypeError, ValueError):
        return None
    if a.get('action') == 'undo':
        return {'action': 'undo', 'token': a['token']} if set(a) == {'action', 'token'} and isinstance(a['token'], str) and TOKEN.fullmatch(a['token']) else None
    if a.get('action') != 'set' or not SET_KEYS <= set(a) <= SET_KEYS | {'georef'}:
        return None
    sha, page, icao, pr, verdict = (a[k] for k in ('sha256', 'page', 'icao', 'print', 'verdict'))
    if not (isinstance(sha, str) and AC.SHA.fullmatch(sha) and isinstance(pr, str) and AC.SHA.fullmatch(pr) and isinstance(icao, str) and AC.ICAO.fullmatch(icao)
            and type(page) is int and 1 <= page <= AC.MAX_PAGE and verdict in VERDICTS and ('georef' in a) == (verdict == 'manual')):
        return None
    out = {k: a[k] for k in SET_KEYS}
    if verdict == 'manual':
        rec = _manual(a['georef'])
        if rec is None:
            return None
        out['georef'] = rec
    return out


def _entry_ok(x):
    """A verdict of the file, revalidated (AC.Refused when it is not)."""
    AC._exact(x, ('sha256', 'page', 'icao', 'print', 'verdict', 'at'), ('georef',))
    AC._text(x['sha256'], AC.SHA, 64)
    AC._text(x['print'], AC.SHA, 64)
    AC._text(x['icao'], AC.ICAO, 5)
    AC._text(x['at'], AT, 20)
    AC._int(x['page'], 1, AC.MAX_PAGE)
    if x['verdict'] not in VERDICTS or ('georef' in x) != (x['verdict'] == 'manual'):
        raise AC.Refused('bad-value')
    if 'georef' in x:
        g = x['georef']
        AC.check_georef(g)
        if not isinstance(g, dict) or g['origin'] != 'manual' or 'corners' not in g or 'blank' in g or 'residual' in g:
            raise AC.Refused('bad-value')


def load(data):
    """`{ 'entries': { (sha256, page): verdict }, 'dropped': n, 'refused': code | None }` — never an exception, never a path. A file that is absent is empty; a file that is a link, too big or not valid
    JSON is `refused` (and nothing is read from it); an entry that is invalid, or a second one for the same page, is `dropped` (counted)."""
    out = {'entries': {}, 'dropped': 0, 'refused': None}
    path = os.path.join(AC._under(data, AC.FOLDER), NAME)
    try:
        if not AC._chain_ok(data, AC.FOLDER):
            out['refused'] = 'bad-file'
            return out
        st = os.lstat(path)
    except OSError:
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
            out['dropped'] += 1
            continue
        key = (x['sha256'], x['page'])
        if key in out['entries']:
            out['dropped'] += 1
        else:
            out['entries'][key] = x
    if len(doc['verdicts']) > MAX_ENTRIES:
        out['dropped'] += len(doc['verdicts']) - MAX_ENTRIES
    return out


def applies(e, v):
    """Does the verdict `v` (or None) apply to the index entry `e` now? Its aerodrome must be the page's; `good` and `bad` also need the page to be the one that was judged (the print)."""
    if v is None or v['icao'] != e['aerodrome']:
        return False
    return v['verdict'] in ('manual', 'not-a-map') or v['print'] == print_of(e)


def overlay_pages(got, data):
    """The answer of `base/charts { action: 'page' }` with the verdicts: a manual calage replaces the page's (no cause, no « confirmed »), a page `bad` or `not-a-map` is left out; `good` changes nothing there."""
    if not isinstance(got, dict) or not got.get('pages'):
        return got
    known = load(data)['entries']
    if not known:
        return got
    rows = []
    for e in got['pages']:
        v = known.get((e['sha256'], e['page']))
        if not applies(e, v):
            rows.append(e)
        elif v['verdict'] == 'manual':
            rows.append({k: x for k, x in e.items() if k not in ('why', 'confirmed')} | {'georef': v['georef']})
        elif v['verdict'] == 'good':
            rows.append(e)
    return {**got, 'pages': rows}


def _body(entries):
    rows = [entries[k] for k in sorted(entries)]
    return json.dumps({'schema': SCHEMA, 'verdicts': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def _write(data, entries):
    """Atomically (temporary file beside it, fsync, replace). The folder of the chart file must exist (it is never created here) and neither it nor the target may be a link. Closed code or None."""
    if len(entries) > MAX_ENTRIES:
        return 'too-many'
    body = _body(entries)
    if len(body) > MAX_FILE:
        return 'too-large'
    folder = AC._under(data, AC.FOLDER)
    if not AC._chain_ok(data, AC.FOLDER) or not AC._real_dir(folder):
        return 'unavailable'
    path, tmp = os.path.join(folder, NAME), os.path.join(folder, NAME + '.tmp')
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


def run(job, args, ctx):
    """`base/charts-verdict`: { ok: True, token, card } | { ok: False, reason } with reason `busy` | `unavailable` | `unknown` (no such page, or not the aerodrome's) | `changed` | `no-calage` (good or bad
    on a page without a calage) | `too-many` | `too-large` | `bad-file` | `unwritable`. The card is the page as the queue now says it. Never an exception, never a path."""
    import charts_queue
    data = ctx['data']
    if not _WRITE.acquire(blocking=False):
        return {'ok': False, 'reason': 'busy'}
    try:
        try:
            doc, _st = AC._load(data, job.cancelled)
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
        if args['action'] == 'undo':
            hit = _UNDO.pop(args['token'], None)
            if hit is None:
                return {'ok': False, 'reason': 'unknown'}
            key, before, after = hit
            if entries.get(key) != after:
                return {'ok': False, 'reason': 'changed'}
            if before is None:
                del entries[key]
            else:
                entries[key] = before
            token = None
        else:
            key = (args['sha256'], args['page'])
            e = next((x for x in doc['pages'] if (x['sha256'], x['page']) == key and x['state'] == 'current'), None)
            if e is None or e['aerodrome'] != args['icao']:
                return {'ok': False, 'reason': 'unknown'}
            if print_of(e) != args['print']:
                return {'ok': False, 'reason': 'changed'}
            if args['verdict'] in ('good', 'bad') and e['georef'] is None:
                return {'ok': False, 'reason': 'no-calage'}
            after = {k: args[k] for k in ('sha256', 'page', 'icao', 'print', 'verdict', 'georef') if k in args} | {'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
            before = entries.get(key)
            entries[key] = after
            token = secrets.token_hex(8)
        why = _write(data, entries)
        if why:
            return {'ok': False, 'reason': why}
        if token:
            _UNDO[token] = (key, before, after)
            while len(_UNDO) > UNDO_KEEP:
                _UNDO.popitem(last=False)
        e = next((x for x in doc['pages'] if (x['sha256'], x['page']) == key and x['state'] == 'current'), None)
        out = {'ok': True, 'card': charts_queue.card(e, entries.get(key) if applies(e, entries.get(key)) else None)} if e else {'ok': True, 'card': None}
        if token:
            out['token'] = token
        return out
    finally:
        _WRITE.release()
