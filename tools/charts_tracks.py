"""The verdict of the owner on the TRACKS found on a page of a VAC (SOG-0960; `base/charts-verdict { action: 'tracks-set' | 'tracks-withdraw' }`).

The word of the owner on ONE page of ONE chart (the key: the SHA-256 of the whole PDF and the page number, as for the verdicts of the calage), apart from the calage:
  · `good`: the tracks that the reader found on this page are right (the Map draws them as reviewed); `bad`: they are wrong (the Map serves none of them). One word per page, or none.
  · independent of the verdict of the calage: none of the two commands the other, a manual calage does not take it back, and a VAC edited again (another hash) inherits nothing: the key is the hash.
  · the file (`verdict_tracks.json`, in the folder of the chart file, never in the repository) is a file of its own, as `verdict_calages.json` is: an older copy of the launcher ignores it, where it would
    drop a verdict that had one key more. At most 1 MiB and 20 000 rows, sorted, canonical JSON; untrusted data on every read (bounded before the parse, strict, every row revalidated, an invalid one
    left out); a file that cannot be read is never written over.
  · writing: the one writer of tools/charts_verdict.py (the same lock, the same atomic replacement), on the atomic channel (tools/atomic_gestures.py): never refused for a reading in the background.
Standard library only; the arguments are strict."""
import json
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as AC
import charts_verdict as CV

NAME = 'verdict_tracks.json'
VERDICTS = ('good', 'bad')
MAX_FILE = 1024 * 1024
MAX_ENTRIES = 20000
VAC_GENRES = ('VAC', 'VACH')
SET_KEYS = {'action', 'sha256', 'page', 'icao', 'verdict'}
PAGE_KEYS = {'action', 'sha256', 'page', 'icao'}


def check(a):
    """Argument check (None when refused): { action: 'tracks-set', sha256, page, icao, verdict } or { action: 'tracks-withdraw', sha256, page, icao }."""
    if not isinstance(a, dict) or a.get('action') not in ('tracks-set', 'tracks-withdraw'):
        return None
    keys = SET_KEYS if a['action'] == 'tracks-set' else PAGE_KEYS
    if set(a) != keys:
        return None
    sha, page, icao = a['sha256'], a['page'], a['icao']
    if not (isinstance(sha, str) and AC.SHA.fullmatch(sha) and isinstance(icao, str) and AC.ICAO.fullmatch(icao) and type(page) is int and 1 <= page <= AC.MAX_PAGE):
        return None
    if 'verdict' in a and a['verdict'] not in VERDICTS:
        return None
    return {k: a[k] for k in keys}


def load(data):
    """`{ (sha256, page): { icao, verdict, at } }` of the file, `{}` when there is none, None when the file is not taken (the verdicts of the tracks then read as none, and it is never written over).
    A row that is not taken is left out. Never an exception, never a path."""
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
        if doc['schema'] != CV.SCHEMA or not isinstance(doc['tracks'], list):
            return None
    except (AC.Refused, OSError):
        return None
    out = {}
    for x in doc['tracks'][:MAX_ENTRIES]:
        try:
            AC._exact(x, ('sha256', 'page', 'icao', 'verdict', 'at'))
            AC._text(x['sha256'], AC.SHA, 64)
            AC._text(x['icao'], AC.ICAO, 5)
            AC._text(x['at'], CV.AT, 20)
            AC._int(x['page'], 1, AC.MAX_PAGE)
            if x['verdict'] not in VERDICTS:
                continue
        except AC.Refused:
            continue
        out[(x['sha256'], x['page'])] = {'icao': x['icao'], 'verdict': x['verdict'], 'at': x['at']}
    return out


def of(data):
    """`{ (sha256, page): 'good' | 'bad' }`: what the cards and the pages say; `{}` when the file cannot be taken."""
    return {k: v['verdict'] for k, v in (load(data) or {}).items()}


def _body(held):
    rows = [{'sha256': s, 'page': n, 'icao': held[(s, n)]['icao'], 'verdict': held[(s, n)]['verdict'], 'at': held[(s, n)]['at']} for s, n in sorted(held)]
    return json.dumps({'schema': CV.SCHEMA, 'tracks': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def run(job, args, ctx):
    """{ ok: True, card } | { ok: False, reason } with reason `busy` | `unavailable` | `unknown` (no such page among the CURRENT pages of a VAC of this aerodrome, or a withdrawal of nothing) |
    `too-many` | `too-large` | `bad-file` | `unwritable` | `unreadable` (the file of the tracks cannot be read: it is not written over). The card is the page as the queue now says it."""
    data = ctx['data']
    if not CV._WRITE.acquire(timeout=CV.WAIT_S):
        return {'ok': False, 'reason': 'busy'}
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
        held = load(data)
        if held is None:      # a file that cannot be read is never replaced behind the owner's back
            return {'ok': False, 'reason': 'unreadable'}
        if args['action'] == 'tracks-withdraw':
            if key not in held:
                return {'ok': False, 'reason': 'unknown'}
            del held[key]
        else:
            held[key] = {'icao': args['icao'], 'verdict': args['verdict'], 'at': CV._now()}
        if len(held) > MAX_ENTRIES:
            return {'ok': False, 'reason': 'too-many'}
        why = CV._replace(data, NAME, _body(held), MAX_FILE)
        if why:
            return {'ok': False, 'reason': why}
        return {'ok': True, 'card': CV._card(data, doc, key)}
    finally:
        CV._WRITE.release()
