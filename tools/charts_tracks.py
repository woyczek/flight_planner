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
Standard library only; the arguments are strict."""
import json
import os
import stat
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import aero_charts as AC
import charts_verdict as CV

NAME = 'verdict_tracks.json'
EXPORT = 'chart_tracks.json'      # the export (folder of the charts) and the delivered file (frame/aerodb/)
SCHEMA = 1
MAX_X = 20000
MAX_FILE_X = 4 * 1024 * 1024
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
    """`{ (sha256, page): { icao, verdict, at } }`: the WORDS of the owner (`good` | `bad`); None when the file is not taken. The traces of the withdrawals are `rows_of`'s."""
    rows = rows_of(data)
    return None if rows is None else {k: v for k, v in rows.items() if v['verdict'] in VERDICTS}


def rows_of(data):
    """`{ (sha256, page): { icao, verdict, at, was? } }` of the file: the words (`good` | `bad`) and the traces of withdrawals (`withdrawn`, with `was`); `{}` when there is none, None when the file is not taken (the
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
        if doc['schema'] != CV.SCHEMA or not isinstance(doc['tracks'], list):
            return None
    except (AC.Refused, OSError):
        return None
    out = {}
    for x in doc['tracks'][:MAX_ENTRIES]:
        try:
            AC._exact(x, ('sha256', 'page', 'icao', 'verdict', 'at'), ('was',))
            AC._text(x['sha256'], AC.SHA, 64)
            AC._text(x['icao'], AC.ICAO, 5)
            AC._text(x['at'], CV.AT, 20)
            AC._int(x['page'], 1, AC.MAX_PAGE)
            if x['verdict'] not in VERDICTS + ('withdrawn',) or ('was' in x) != (x['verdict'] == 'withdrawn') or ('was' in x and x['was'] not in VERDICTS):
                continue
        except AC.Refused:
            continue
        out[(x['sha256'], x['page'])] = {'icao': x['icao'], 'verdict': x['verdict'], 'at': x['at'], **({'was': x['was']} if 'was' in x else {})}
    return out


def of(data, root=None):
    """`{ (sha256, page): 'good' | 'bad' }`: what the cards and the pages say: the words delivered with the suite, then the owner's own over them; `{}` for a file that cannot be taken."""
    out = {k: v['verdict'] for k, v in read_delivered(root)['entries'].items()}
    out.update({k: v['verdict'] for k, v in (load(data) or {}).items()})
    return out


def _body(held):
    rows = [{'sha256': s, 'page': n, 'icao': held[(s, n)]['icao'], 'verdict': held[(s, n)]['verdict'], 'at': held[(s, n)]['at'], **({'was': held[(s, n)]['was']} if 'was' in held[(s, n)] else {})} for s, n in sorted(held)]
    return json.dumps({'schema': CV.SCHEMA, 'tracks': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def run(job, args, ctx):
    """{ ok: True, card } | { ok: False, reason } with reason `busy` | `unavailable` | `unknown` (no such page among the CURRENT pages of a VAC of this aerodrome, or a withdrawal of nothing) |
    `too-many` | `too-large` | `bad-file` | `unwritable` | `unreadable` (the file of the tracks cannot be read: it is not written over). The card is the page as the queue now says it."""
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
            held[key] = {'icao': args['icao'], 'verdict': args['verdict'], 'at': CV._now()}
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
    """The canonical bytes of the file: `entries` = { (sha256, page): { icao, verdict } }."""
    rows = [{'sha256': s, 'page': n, 'icao': entries[(s, n)]['icao'], 'verdict': entries[(s, n)]['verdict']} for s, n in sorted(entries)]
    return json.dumps({'schema': SCHEMA, 'tracks': rows}, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode('utf-8')


def parse(raw):
    """`{ entries: { (sha256, page): { icao, verdict } }, dropped, refused }` of the bytes of a file: never an exception. `refused`: `unreadable` (not strict JSON of our schema). A row that is not
    taken, or a key already there, is left out and counted in `dropped`."""
    out = {'entries': {}, 'dropped': 0, 'refused': None}
    try:
        doc = AC._strict(raw, MAX_FILE_X)
        AC._exact(doc, ('schema', 'tracks'))
        if type(doc['schema']) is not int or doc['schema'] != SCHEMA or not isinstance(doc['tracks'], list):
            raise AC.Refused('bad-schema')
    except AC.Refused:
        out['refused'] = 'unreadable'
        return out
    for x in doc['tracks'][:MAX_X]:
        try:
            AC._exact(x, ('sha256', 'page', 'icao', 'verdict'))
            AC._text(x['sha256'], AC.SHA, 64)
            AC._text(x['icao'], AC.ICAO, 5)
            AC._int(x['page'], 1, AC.MAX_PAGE)
            if x['verdict'] not in VERDICTS:
                raise AC.Refused('bad-value')
        except AC.Refused:
            out['dropped'] += 1
            continue
        key = (x['sha256'], x['page'])
        if key in out['entries']:
            out['dropped'] += 1
        else:
            out['entries'][key] = {'icao': x['icao'], 'verdict': x['verdict']}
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
            final[key] = {'icao': x['icao'], 'verdict': x['verdict']}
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
