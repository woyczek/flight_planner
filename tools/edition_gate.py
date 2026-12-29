"""The EDITION GATE (the ergonomist, 29 Dec 2026, « le calendrier d'abord »): a source whose set of the edition IN FORCE is already on this computer, whole and verified, asks the network for NOTHING.

`held(data, source, today=None)` → `{ files: [{ name, bytes, edition }], bytes, edition }` when the source is covered by the gate AND every file of its set is there, VERIFIED, for the AIRAC cycle in force
(`aero_cycles.airac_start`, the ONE calendar); `None` otherwise. It opens no network, writes nothing, and reads only the folder of the source: the names, the size of each file, the file itself for its
verification (bounded, through `safe_json`) and, for the sources whose date is in the content of the file (ENAIRE), the date that `aero_cycles` already reads there. It never raises.

Covered: a source whose profile (frame/aerodb/sources/<id>.json) says `cadence: airac`, has a `fetch` intake and dates its file by `{effective}` ALONE. Not covered, and said, so that nobody believes
otherwise: a source by EDITIONS (the page of the editions is read by its own cache, tools/aip/site_cache.py), a template that names a DEPOSIT date (the day of a deposit by hand is not the edition: a set
deposited today would look current), a source with no profile (DFS, FAA, openAIP, UK Mil, NAV CANADA, NAT: their file does not say its edition) and every source with no `fetch`. A source with several
roles (ENAIRE: airspace and en route) is held only when EVERY role has a file, and every DATING role has one for the cycle in force: a role that is missing is fetched.

VERIFIED = the verification that the take itself makes of the file it has, never « a file of that name exists »: a GeoJSON set is a JSON object with a non-empty list of features (read by `safe_json`, 64 MB at
most); Ireland also has what `airnav_has_direction` asks (`directionAudit`, `levelNotes`, `navaidJoin`: a file read before the direction is read again); Iceland has all its pages (`pages.read == pages.of`,
as `avians_site.from_site`); an AIXM file (ENAIRE) is an XML text whose date is read. A file that fails is not held: the provider takes it as before.

The caller (tools/regen/base_sources.py `_fetch_source`) uses it for the take of a NEED, never for a gesture of the pilot (a click on « Mettre à jour » is a reading that the pilot asked for) and never
for a source that does not cover it. A file taken by hand is not tested here: base/pickup takes it by its own verb, and none of the five covered sources reads the folder of the downloads (Sécurisation, 29 Dec 2026, r2). Standard library only; no network module is imported (K2414)."""
import datetime
import json
import math
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import aero_cycles  # noqa: E402
import safe_json  # noqa: E402

MAX_SET = 64 * 1024 * 1024      # one file of a GeoJSON set, read for its verification
HOLD_S = 24 * 3600      # openAIP: the same layer of the same country is not asked again before this (outside a gesture of the pilot)
ASKED_FILE = '.openaip_asked.json'      # next to `.openaip_absent.json`: { 'asked': { '<country>_<layer>' | 'src_<source>': epoch } }, a file of this computer
ASKED_MAX = 4096      # names kept at most
LAYER = re.compile(r'(?:[a-z]{2}_(?:apt|asp|nav|rpp)|src_[a-z][a-z0-9_]{1,23})')      # the closed names: the layers of openAIP (tools/aero_fetch.py OPENAIP_LAYERS: K3411 compares) and `src_<source>` (the editions page of a source by editions, K3413)
_MEM = {}      # { folder: { layer: epoch } }: what this process asked, kept when the file cannot be written
EXTRA_KEYS = {'airnav': ('directionAudit', 'levelNotes', 'navaidJoin')}      # what the take of Ireland asks of the file it holds (tools/aero_fetch.py `airnav_has_direction`): the SAME three keys (K3402 compares)


def _roles(rule):
    """{ role: Rule } of a source (a source with one file has the single role None) and the roles that date the cycle."""
    if hasattr(rule, 'roles'):
        return dict(rule.roles), list(rule.dating)
    return {None: rule}, [None]


def covered(source):
    """Is the source one that the gate covers (see the head of the file)? Closed: it answers from the profile alone."""
    prof = aero_cycles.PROFILES.get(source)
    rule = aero_cycles.RULES.get(source)
    if not isinstance(prof, dict) or rule is None or source in aero_cycles.EDITION_SOURCES:
        return False
    if prof.get('cadence') != 'airac' or 'fetch' not in (prof.get('intake') or ()):
        return False
    roles, _dating = _roles(rule)
    return all(not r.dated or 'deposit' not in r.names for r in roles.values())      # a template that names a DEPOSIT date is not covered


def _verified(source, path):
    """The file is whole, as the take of the source would hold it (see the head of the file); False for anything else."""
    if path.endswith('.xml'):
        try:
            with open(path, 'rb') as f:
                head = f.read(4096)
                root = re.search(rb'<([A-Za-z_][\w:.-]*)', head)      # the first element that is no declaration or comment: the root
                if head.lstrip(b'\xef\xbb\xbf').lstrip()[:1] != b'<' or not root:      # an XML text (a byte-order mark is allowed): the date was read by the caller
                    return False
                f.seek(max(0, f.seek(0, os.SEEK_END) - 4096))
                return f.read().rstrip().endswith(b'</' + root[1] + b'>')      # the root is CLOSED at the end: a text cut after its date is not held (Sécurisation, 29 Dec 2026, r1)
        except OSError:
            return False
    doc, why = safe_json.read(path, MAX_SET, encoding='utf-8')
    if why or not isinstance(doc, dict) or not isinstance(doc.get('features'), list) or not doc['features']:
        return False
    if any(k not in doc for k in EXTRA_KEYS.get(source, ())):
        return False
    if source == 'avians':
        pages = doc.get('pages')
        return isinstance(pages, dict) and pages.get('read') is not None and pages.get('read') == pages.get('of')
    return True


def _day(today):
    """`today` as a date for the dater of ENAIRE (which compares dates); None is the day in UTC, as `aero_cycles.airac_start`."""
    if today is None:
        return datetime.datetime.now(datetime.timezone.utc).date()
    return datetime.date.fromisoformat(today) if isinstance(today, str) else (today.date() if isinstance(today, datetime.datetime) else today)


def held(data, source, today=None):
    """{ files: [{ name, bytes, edition }], bytes, edition } when the set of the cycle in force is whole and verified on this computer; None otherwise."""
    try:
        if not covered(source):
            return None
        prof, rule = aero_cycles.PROFILES[source], aero_cycles.RULES[source]
        roles, dating = _roles(rule)
        day = _day(today)
        current = aero_cycles.airac_start(day)
        prefix = next(iter(roles.values())).prefix
        folder = os.path.join(data, 'sia', *prefix.split('/')) if prefix else os.path.join(data, 'sia')
        present = dict.fromkeys(roles, False)
        fresh = dict.fromkeys(roles, False)
        out = []
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) <= 0:
                continue
            rel = prefix + name
            for role, r in roles.items():
                if not r.matches(rel):
                    continue
                present[role] = True
                if r.dated:
                    cycle, dates = r.cycle_of(rel), r.dates_of(name)
                    edition = dates[r.start].isoformat() if dates else None
                else:
                    cycle, edition = (aero_cycles.DATERS[prof['dater']](path, day) if prof.get('dater') else None), None
                if cycle == current and role in dating:
                    if not _verified(source, path):
                        return None      # a file of the cycle that fails its verification: the provider takes it again
                    fresh[role] = True
                    out.append({'name': name, 'bytes': os.path.getsize(path), 'edition': edition})
        if all(present.values()) and all(fresh[r] for r in dating) and out:
            return {'files': out, 'bytes': sum(f['bytes'] for f in out), 'edition': current}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return None


def _fresh(when, now):
    """The window of 24 h is CLOSED: a finite number with 0 <= now - when < HOLD_S; a future value (a clock set back, a file put by hand), a boolean, NaN or an infinity is not fresh."""
    return isinstance(when, (int, float)) and not isinstance(when, bool) and math.isfinite(when) and 0 <= now - when < HOLD_S


def asked_load(folder, now=None):
    """{ 'gb_asp': epoch } of the layers of openAIP asked less than 24 h ago (the older ones are of no use), from the file of this computer (bounded, `safe_json`, closed names, at most ASKED_MAX) and from the memory of
    this process; {} for a file that is missing, unreadable or of another shape. Never raises."""
    now = time.time() if now is None else now
    out = {k: v for k, v in _MEM.get(folder, {}).items() if _fresh(v, now)}
    try:
        doc, why = safe_json.read(os.path.join(folder, ASKED_FILE), 256 * 1024, encoding='utf-8')
        asked = doc.get('asked') if not why and isinstance(doc, dict) else None
        if isinstance(asked, dict):
            for k, v in list(asked.items())[:ASKED_MAX]:
                if isinstance(k, str) and LAYER.fullmatch(k) and _fresh(v, now):
                    out[k] = max(v, out.get(k, v))
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return out


def asked_save(folder, asked, now=None):
    """Writes the layers asked (those of the last 24 h only), atomically, and keeps them in the memory of the process; a write that is impossible stops nothing (the memory of the process holds)."""
    now = time.time() if now is None else now
    keep = dict(sorted((k, v) for k, v in asked.items() if isinstance(k, str) and LAYER.fullmatch(k) and _fresh(v, now))[:ASKED_MAX])
    if len(_MEM) > 16:
        _MEM.clear()
    _MEM[folder] = keep
    path = os.path.join(folder, ASKED_FILE)
    try:
        os.makedirs(folder, exist_ok=True)
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            json.dump({'asked': keep}, f)
        os.replace(path + '.tmp', path)
    except OSError:
        pass


def layer_held(data, asked, country, layer, now=None):
    """The entry `{ name, bytes, unchanged: True }` (the SAME shape as the « not modified » answer of the server) of the file of a layer of openAIP (`sia/openaip/<country>_<layer>.geojson`) when it is there, non-empty, VERIFIED as
    the take verifies it (a GeoJSON object with features) and this layer was asked less than 24 h ago (`asked` from `asked_load`): the take asks for NOTHING; `None` otherwise (it asks, conditionally, as before). The caller
    never calls it for a gesture of the pilot. Writes nothing; never raises."""
    name = f'{country}_{layer}'
    now = time.time() if now is None else now
    try:
        if not LAYER.fullmatch(name) or not isinstance(asked, dict) or not _fresh(asked.get(name), now):
            return None
        path = os.path.join(data, 'sia', 'openaip', name + '.geojson')
        if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) <= 0 or not _verified('openaip', path):
            return None
        return {'name': name + '.geojson', 'bytes': os.path.getsize(path), 'unchanged': True}
    except (OSError, ValueError, TypeError):
        return None


def editions_covered(source):
    """A source by EDITIONS that the take fetches from its site (profile `cadence: editions`, a `fetch` intake, a single rule): its editions page is asked at most once every 24 h outside a gesture (the ergonomist, 29 Dec 2026). Closed: from the profile."""
    prof = aero_cycles.PROFILES.get(source)
    rule = aero_cycles.RULES.get(source)
    return isinstance(prof, dict) and rule is not None and not hasattr(rule, 'roles') and prof.get('cadence') == 'editions' and 'fetch' in (prof.get('intake') or ()) and bool(LAYER.fullmatch('src_' + source))


def editions_held(data, asked, source, now=None):
    """`{ files: [{ name, bytes, edition }], bytes, edition }` when the editions page of the source was read by a take that ended WITHOUT error less than 24 h ago (`asked` from `asked_load`, key `src_<source>`) and the newest
    file of its set is there, non-empty and verified (a GeoJSON with features): the take asks for NOTHING (the answer of a page read this morning would be the same); `None` otherwise. Never for a gesture (the caller decides);
    writes nothing; never raises."""
    now = time.time() if now is None else now
    try:
        if not editions_covered(source) or not isinstance(asked, dict) or not _fresh(asked.get('src_' + source), now):
            return None
        rule = aero_cycles.RULES[source]
        today = datetime.datetime.fromtimestamp(now, datetime.timezone.utc).date().isoformat()
        folder = os.path.join(data, 'sia', *rule.prefix.split('/')) if rule.prefix else os.path.join(data, 'sia')
        best = None
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if os.path.islink(path) or not os.path.isfile(path) or os.path.getsize(path) <= 0 or not rule.matches(rule.prefix + name):
                continue
            dates = rule.dates_of(name)
            day = dates[rule.start].isoformat() if dates and rule.start in dates else ''
            if not day or day > today:      # a file with no date, or of an edition that is not in force yet, is never the set held (BUGS, 29 Dec 2026: a set of another edition does not wait 24 h)
                continue
            key = (day, name)
            if best is None or key > best[0]:
                best = (key, name, path)
        if best is None or not _verified(source, best[2]):
            return None
        size = os.path.getsize(best[2])
        return {'files': [{'name': best[1], 'bytes': size, 'edition': best[0][0] or None}], 'bytes': size, 'edition': best[0][0] or None}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
