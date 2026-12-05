"""SOG-0772 — the EAD in « Mettre à jour » (Q-0173: « les deux : Mettre à jour la lance, la fiche aussi »; the ergonomist and Sécurisation, 1 Dec 2026).

What the update of the launcher does with the sources whose profile takes the EAD FIRST (`intake` begins with `ead`), when the access to the EAD is configured: ONE session of the library for all the countries of the update (36 requests expected for the eight countries, a HARD bound of 60 counted by the code), each source in its own `try`, one attempt at most by source and by AIRAC cycle, nothing at all when there is nothing to take.

  · `plan(...)` decides WITHOUT any request what an update will do and says it before the launch: `{ configured, blocked, current, sources: [{ source, zone, documents, state }], documents, zones, requests, seconds, over }`, the state of a source being `undeclared` (its profile has the personal licence and the box « personal use » of the launcher is not ticked: NOTHING is asked of the EAD for it, the cause is `personal-undeclared`), `to-read`, `already` (« déjà lu pour l'édition en vigueur »: its set in force is of the cycle in force, or its stamp is and says no failure), `unread` (SOG-0824: the attempt of the cycle was made and FAILED, its row carries the `code`; never said « already read »), `no-account`, `blocked` (a refusal of the connection or of the host less than 24 h ago) or `over` (above the bound of the update: « {m} autres attendront »). The library is NOT opened when no source is `to-read`.
  · `run(...)` takes the sources `to-read`, ONE session created and CLOSED here (never global): a document that the library does not have, or that the writer refuses, stops nobody (`failed`, the last refusal is noted by the writer); a refusal of the HOST (403, 429, a page of protection), a refusal of the connection or of the credentials, a SystemExit of `proc_ead` (`outside-ead`) or a bound stops the WHOLE sub-phase (the rest is `not-tried`, never retried) and a stop of `BLOCK_CODES` forbids a new connection for 24 h, WHATEVER the gesture (SOG-0825: the door, `ead_take.EadSession`, reads and writes that suspension); the stamp of a source is written in a `finally` (any exception of the attempt consumes the attempt of the cycle); the deadline (5 minutes) and the cancellation are looked at BETWEEN documents.
  · The stamps: `data/local/ead/<source>.json` `{ source, cycle, day }`, plus `code` when the attempt FAILED (SOG-0824; closed keys, read as UNTRUSTED), written for each source attempted (a success, an « unchanged », a failure consume the attempt of the cycle); `data/local/ead/connection.json` `{ code, at }` (the refusal that forbids a connection for 24 h). `Relire avec l'EAD` (the gesture of the card, `base/ead take`) is the only replay inside a cycle (the attempt-per-cycle rule does not hold it, the suspension does) and the door notes its stamp as soon as a session has been tried.
Nothing here reads the secret: `ead_take.EadSession` does, by THE function (`regen_jobs._ead_credentials`); `configured` is a boolean given by the caller."""
import datetime
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import safe_json  # noqa: E402

FOLDER = ('local', 'ead')
SOURCE = re.compile(r'[a-z0-9_]{2,24}\Z')
DAY = re.compile(r'20[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])\Z')
CODE = re.compile(r'[a-z0-9-]{1,60}\Z')      # SOG-0824: why an attempt failed, as the stamp keeps it
PENDING = 'unfinished'      # the code of a gesture whose door has closed and whose writer has not said its end yet
MAX_DOCUMENTS = 16      # the documents of an update (SOG-0772, Sécurisation): above, « {m} others will wait for the next update »
MAX_SECONDS = 300      # the deadline of the sub-phase
BLOCK_SECONDS = 24 * 3600      # a refusal of the connection or of the host: no new connection by an update before
OPEN_REQUESTS = 6      # the requests that open the library (login page, login, home, the AIP library, the advanced search: 1 or 2 events)
MIN_DELAY = 1.0      # the seconds between two requests (`proc_ead.MIN_DELAY`)
BLOCK_CODES = ('library-unavailable', 'credentials-refused', 'host-refused', 'outside-ead')      # the stops that forbid a new connection for 24 hours, whatever the gesture: written by the door (`ead_take.EadSession`); the SystemExit of `proc_ead` is `outside-ead`: an address or a redirect outside the EAD


def _certified(data):
    """The box « personal use » of the LAUNCHER (`data/local/personal_use.json`, SOG-0238), read here and nowhere else of this module: false without the file, with an unreadable one or on any error (a source under a personal licence is neither read nor asked of the EAD without it)."""
    try:
        import personal_use
        return personal_use.certified(data)
    except Exception:
        return False


def _personal(profile):
    return profile.get('licence') == 'personal'


def _folder(data):
    return os.path.join(os.path.realpath(str(data)), *FOLDER)


def _safe_path(data, name):
    root = os.path.realpath(str(data))
    folder = os.path.join(root, *FOLDER)
    if os.path.islink(os.path.join(root, FOLDER[0])) or os.path.islink(folder):
        return None
    path = os.path.join(folder, name)
    return None if os.path.commonpath([os.path.realpath(path), root]) != root else path


def read_stamp(data, source):
    """`{ source, cycle, day }` of the last attempt of the source, plus `code` when it failed, or None: the file is UNTRUSTED (bounded, never a link, closed keys, the shapes checked again)."""
    try:
        if not isinstance(source, str) or not SOURCE.match(source):
            return None
        path = _safe_path(data, source + '.json')
        if path is None or os.path.islink(path):
            return None
        v, why = safe_json.read(path, 512)
        if why or not isinstance(v, dict) or set(v) - {'code'} != {'source', 'cycle', 'day'} or v['source'] != source or not (isinstance(v['cycle'], str) and DAY.match(v['cycle'])) or not (isinstance(v['day'], str) and DAY.match(v['day'])):
            return None
        if 'code' in v and not (isinstance(v['code'], str) and CODE.match(v['code'])):
            return None
        return dict(v)
    except Exception:
        return None


def write_stamp(data, source, cycle, day, code=None):
    """Notes the attempt of `source` for the AIRAC cycle `cycle` (atomic); `code`: why it failed, None for a success (a code of another shape is written `failed`); never raises."""
    try:
        if not SOURCE.match(source) or not DAY.match(str(cycle)) or not DAY.match(str(day)):
            return False
        path = _safe_path(data, source + '.json')
        if path is None:
            return False
        os.makedirs(os.path.dirname(path), exist_ok=True)
        part = path + '.part'
        if os.path.islink(part):
            return False
        failed = {} if code is None else {'code': code if isinstance(code, str) and CODE.match(code) else 'failed'}
        with open(part, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'source': source, 'cycle': cycle, 'day': day, **failed}, sort_keys=True) + '\n')
        os.replace(part, path)
        return True
    except Exception:
        return False


def note_end(data, source, code):
    """The end of a gesture whose door has just noted a PENDING attempt (SOG-0824): `code` None clears it (the set is installed), else it says why nothing was. A stamp that is not pending is never touched, none is created."""
    s = read_stamp(data, source)
    return bool(s and s.get('code') == PENDING and write_stamp(data, source, s['cycle'], s['day'], code))


def read_block(data, now):
    """The seconds that remain before a gesture may open a new connection (0: it may), from `connection.json` `{ code, at }` (UNTRUSTED: bounded, never a link, the shapes checked again)."""
    try:
        path = _safe_path(data, 'connection.json')
        if path is None or os.path.islink(path):
            return 0
        v, why = safe_json.read(path, 256)
        if why or not isinstance(v, dict) or set(v) != {'code', 'at'} or v['code'] not in BLOCK_CODES or type(v['at']) is not int or not 0 < v['at'] < 1 << 40:
            return 0
        return max(0, v['at'] + BLOCK_SECONDS - int(now))
    except Exception:
        return 0


def write_block(data, code, now):
    try:
        if code not in BLOCK_CODES:
            return False
        path = _safe_path(data, 'connection.json')
        if path is None:
            return False
        os.makedirs(os.path.dirname(path), exist_ok=True)
        part = path + '.part'
        if os.path.islink(part):
            return False
        with open(part, 'w', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'code': code, 'at': int(now)}, sort_keys=True) + '\n')
        os.replace(part, path)
        return True
    except Exception:
        return False


def candidates(profiles, zones):
    """The profiles that take the EAD FIRST, of the zones asked, in a fixed order (zone, id)."""
    out = [p for p in profiles.values() if (p.get('intake') or [''])[0] == 'ead' and p['zone'] in zones]
    return sorted(out, key=lambda p: (p['zone'], p['id']))


def _documents(profile):
    from aip import ead_take
    try:
        return [name for _, name in ead_take._names(profile)]
    except ead_take.EadError:
        return []


def in_force_cycle(data, profile, today):
    """The AIRAC cycle of the set in force of the source (read from the NAMES of its files), or None."""
    try:
        from aip import sets
        rule = sets.Rule(profile)
        folder = os.path.join(os.path.realpath(str(data)), 'sia', 'zones', profile['zone'])
        rels = ['zones/%s/%s' % (profile['zone'], n) for n in os.listdir(folder)] if os.path.isdir(folder) else []
        cur = rule.sets_of(rels, today).get('inForce')
        return (cur or {}).get('cycle')
    except Exception:
        return None


def plan(data, zones, configured, today, now, profiles=None, certified=None):
    """What an update would do with the EAD, decided WITHOUT any request (see the header). `certified`: the box « personal use » of the launcher (None: read here, from `data/local/personal_use.json`); a source whose profile has the personal licence is `undeclared` without it, whatever its other state: nothing is asked of the EAD for it."""
    import aero_cycles
    from aip import sources
    profiles = profiles if profiles is not None else sources.load()
    certified = _certified(data) if certified is None else bool(certified)
    current = aero_cycles.airac_start(today)
    blocked = read_block(data, now)
    rows, taken = [], 0
    for p in candidates(profiles, set(zones)):
        docs = _documents(p)
        row = {'source': p['id'], 'zone': p['zone'], 'documents': docs}
        stamp = read_stamp(data, p['id'])
        if _personal(p) and not certified:
            row['state'] = 'undeclared'
        elif not configured:
            row['state'] = 'no-account'
        elif in_force_cycle(data, p, today) == current or (stamp and stamp['cycle'] == current and 'code' not in stamp):
            row['state'] = 'already'
        elif stamp and stamp['cycle'] == current:      # SOG-0824: the attempt of the cycle was made and failed
            row['state'], row['code'] = 'unread', stamp['code']
        elif blocked:
            row['state'] = 'blocked'
        elif taken + len(docs) > MAX_DOCUMENTS:
            row['state'] = 'over'
        else:
            row['state'] = 'to-read'
            taken += len(docs)
        rows.append(row)
    todo = [r for r in rows if r['state'] == 'to-read']
    countries = {n[:2] for r in todo for n in r['documents']}
    requests = (OPEN_REQUESTS + len(countries) + 2 * sum(len(r['documents']) for r in todo)) if todo else 0
    return {'configured': bool(configured), 'certified': certified, 'blockedSeconds': blocked, 'current': current, 'sources': rows,
            'documents': sum(len(r['documents']) for r in todo), 'zones': len({r['zone'] for r in todo}), 'requests': requests, 'seconds': int(requests * MIN_DELAY),
            'over': sum(len(r['documents']) for r in rows if r['state'] == 'over'), 'overSources': [r['source'] for r in rows if r['state'] == 'over']}


def run(data, zones, secrets_folder, today, now=None, library_factory=None, say=None, cancelled=None, install=None, profiles=None, configured=None, clock=time.monotonic, budget=None, certified=None):
    """The sub-phase of an update (see the header): `{ plan, results: [{ source, zone, state, code?, message? }], requests, stopped }`; `install(data, source, secrets_folder, today=…, session=…)` is `base_upload.ead_install`; never raises."""
    import base_upload
    from aip import ead_take, sources
    given, now = now, int(time.time() if now is None else now)      # `given`: the door dates a refusal at the moment it meets it
    profiles = profiles if profiles is not None else sources.load()
    if configured is None:
        import regen_jobs
        configured = regen_jobs.ead_configured(secrets_folder) if secrets_folder else False
    p = plan(data, zones, configured, today, now, profiles, certified)
    names = {'no-account': 'no-credentials', 'blocked': 'connection-refused-recently', 'over': 'over-bound', 'undeclared': 'personal-undeclared', 'unread': 'attempt-failed'}
    results = [{'source': r['source'], 'zone': r['zone'], 'state': 'already' if r['state'] == 'already' else 'not-tried', **({'code': names[r['state']]} if r['state'] in names else {}), **({'previous': r['code']} if r['state'] == 'unread' else {})}
               for r in p['sources'] if r['state'] != 'to-read']
    pending = [r for r in p['sources'] if r['state'] == 'to-read']
    out = {'plan': p, 'results': results, 'requests': 0, 'stopped': ''}
    if not pending:
        return out      # nothing to take: the library is NOT opened
    install = install or base_upload.ead_install
    started, cycle = clock(), p['current']
    day = today.isoformat() if hasattr(today, 'isoformat') else str(today)
    held = None
    try:
        with ead_take.EadSession(secrets_folder, library_factory, say, data=data, cancelled=cancelled, now=given, **({'budget': budget} if budget else {})) as session:
            held = session
            while pending:
                if cancelled and cancelled():
                    out['stopped'] = 'cancelled'
                    break
                if clock() - started > MAX_SECONDS:
                    out['stopped'] = 'deadline'
                    break
                r = pending.pop(0)
                end = 'failed'      # SOG-0824: what the stamp keeps unless the set is installed (or found unchanged)
                try:
                    res = install(data, r['source'], secrets_folder, today=today, session=session)
                    results.append({'source': r['source'], 'zone': r['zone'], 'state': 'read' if res.get('replaced', True) else 'unchanged'})
                    end = None
                except base_upload.Refused as e:
                    end = str(e.code or e.reason)[:60]
                    results.append({'source': r['source'], 'zone': r['zone'], 'state': 'failed', 'code': str(e.code or e.reason)[:60], 'message': str(e.message or e.reason)[:300]})
                    if getattr(e, 'stop', False):
                        out['stopped'] = str(e.code or e.reason)[:60]
                        break
                except Exception as e:      # the disk, a bug of the writer: this source failed, the sub-phase stops, and the attempt of the cycle is consumed all the same
                    results.append({'source': r['source'], 'zone': r['zone'], 'state': 'failed', 'code': 'failed', 'message': type(e).__name__})
                    out['stopped'] = 'failed'
                    break
                finally:      # ONE attempt by source and by cycle, whatever the attempt did (Sécurisation, 1 Dec 2026)
                    write_stamp(data, r['source'], cycle, day, end)
    except ead_take.EadError as e:      # the library does not open (a refusal of the connection or of the host), the secret vanished, a bound, a « Stop »
        out['stopped'] = e.state
    except Exception:
        out['stopped'] = 'failed'
    out['requests'] = getattr(held, 'requests', 0) if held is not None else 0
    for r in pending:
        results.append({'source': r['source'], 'zone': r['zone'], 'state': 'not-tried', 'code': out['stopped'] or 'not-tried'})
    out['results'] = results
    return out
