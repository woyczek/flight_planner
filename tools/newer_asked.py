"""The delay of a country whose source has not published the cycle in force (the ergonomist, 31 Dec 2026): « un délai par pays, gardé sur le poste par le lanceur (il survit à un redémarrage), de 24 h : un cycle change tous les 28 jours ;
un geste du pilote passe toujours tout de suite et remet le délai à zéro ; un ÉCHEC de réseau n'arme pas le délai ». Standard library only.

One small file, `data/local/newer_asked.json` : { "<zone>": <epoch seconds of the last request of the airways that returned nothing more recent>, ... }. It is read as an UNTRUSTED entry (bounded to 64 KiB, an object, at most 400
zones, a zone name of the closed form, an integer instant in a plausible window; anything else is dropped; an unreadable file means no date at all) ; data/local is never read or written through a link or a junction (the folder of the station);
when the file cannot be written the dates are held in the memory of the process (the delay then lasts until the launcher restarts, never longer, never less within the session)."""
import json
import os
import re
import time

import safe_json

DELAY = 24 * 3600
STATE = ('local', 'newer_asked.json')
MAX_BYTES = 64 * 1024
MAX_ZONES = 400
ZONE = re.compile(r'[a-z0-9][a-z0-9_-]{0,23}\Z')
FLOOR = 1735689600      # 1 Jan 2025 : an instant before it is not a date of this suite
_MEM = {}               # the dates held by this process, by data folder (the fallback when the file cannot be written)


def _plain(path):
    """An absent folder or a REAL folder: no link, no junction, no reparse point (data/local is the folder of the station)."""
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return not os.path.islink(path) and not (hasattr(os.path, 'isjunction') and os.path.isjunction(path)) and not getattr(st, 'st_file_attributes', 0) & 0x400 and os.path.isdir(path)


def _clean(doc, now):
    if not isinstance(doc, dict):
        return {}
    out = {}
    for k, v in list(doc.items())[:MAX_ZONES]:
        if isinstance(k, str) and ZONE.match(k) and isinstance(v, int) and not isinstance(v, bool) and FLOOR <= v <= now + 86400:
            out[k] = v
    return out


def load(data, now=None):
    """{ zone: epoch } : the file (untrusted) merged with the dates held in memory (the later wins); never raises."""
    now = int(time.time() if now is None else now)
    out = {}
    folder = os.path.join(str(data), STATE[0])
    if _plain(folder):
        try:
            path = os.path.join(str(data), *STATE)
            if os.path.isfile(path) and not os.path.islink(path):
                out = _clean(safe_json.load(path, MAX_BYTES, {}), now)
        except OSError:
            out = {}
    for k, v in _clean(_MEM.get(str(data), {}), now).items():
        out[k] = max(v, out.get(k, 0))
    return out


def _write(data, doc):
    folder = os.path.join(str(data), STATE[0])
    if not _plain(folder):
        return False
    path = os.path.join(str(data), *STATE)
    tmp = path + '.tmp'
    try:
        os.makedirs(folder, exist_ok=True)
        try:      # never follow a link put in place of the temporary file (the form of data_sync._write_local): removed first, created exclusively
            os.unlink(tmp)
        except OSError:
            pass
        with open(tmp, 'xb') as f:
            f.write((json.dumps(doc, sort_keys=True, indent=1) + '\n').encode('utf-8'))
        os.replace(tmp, path)
        return True
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        return False


def stamp(data, zones, now=None):
    """The request of these zones returned nothing more recent: their delay starts at `now`. True when the file is written."""
    now = int(time.time() if now is None else now)
    doc = load(data, now)
    for z in zones or ():
        if isinstance(z, str) and ZONE.match(z):
            doc[z] = now
            _MEM.setdefault(str(data), {})[z] = now
    return _write(data, dict(sorted(doc.items())[-MAX_ZONES:]))


def clear(data, zones, now=None):
    """These zones are asked again (a gesture, a cycle that arrived): the delay is back to zero."""
    now = int(time.time() if now is None else now)
    doc = load(data, now)
    held = _MEM.setdefault(str(data), {})
    gone = [z for z in zones or () if z in doc or z in held]
    for z in gone:
        doc.pop(z, None)
        held.pop(z, None)
    return _write(data, doc) if gone else True


def active(asked, zone, now=None):
    """The instant of the last request of the zone when it is less than DELAY old, else None."""
    now = time.time() if now is None else now
    t = (asked or {}).get(zone)
    return t if isinstance(t, int) and 0 <= now - t < DELAY else None


def date_of(t):
    """The UTC date of an instant, AAAA-MM-JJ."""
    return time.strftime('%Y-%m-%d', time.gmtime(t))


def after_update(ctx, args, res):
    """The end of `base/update` (the hook of the launcher): the zones whose airways were asked WITHOUT a failure and still hold nothing of the cycle in force start their delay of 24 h; a zone that now holds it, or a failure of the network
    (nothing is armed: the rule of today holds, no new request in the session), changes nothing more. Never raises: the delay is a comfort, the update is already done."""
    try:
        data = ctx['data']
        if not args.get('fetch') or not isinstance(res, dict) or res.get('reason') == 'cancelled':
            return
        if args.get('slices') and 'airways' not in args['slices']:
            return
        fetched = res.get('fetched') if isinstance(res.get('fetched'), dict) else {}
        bad = {x.get('zone') for x in fetched.get('failed') or () if isinstance(x, dict)} | {(x if isinstance(x, str) else x.get('zone')) for x in res.get('failed') or () if isinstance(x, (str, dict))}
        asked = set(fetched.get('fetched') or ()) | set(fetched.get('unchanged') or ())
        ok = [z for z in args['zones'] if z in asked and z not in bad]
        if not ok:
            return
        import scope_table
        now = ctx.get('now')
        for row in scope_table.build(data, zones=set(ok), today=ctx.get('today'), now=now)['states']:
            code = (row.get('layers', {}).get('airways') or {}).get('newer')
            if code in ('unknown', 'asked'):
                stamp(data, [row['zone']], now)
            elif code is None:
                clear(data, [row['zone']], now)
    except Exception:  # noqa: BLE001
        return
