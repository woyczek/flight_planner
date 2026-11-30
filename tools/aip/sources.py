"""The profiles of the sources, read once (SOG-0741, 0b): `frame/aerodb/sources/<id>.json`, the ONLY declaration of a source with a dated file and a reader.

`load()` → `{ id: profile }`, each profile valid against `frame/aerodb/sources/schema.json`, named after its id, with a reader that is a key of the closed table, a host (only for a fetch) that is in the closed list of the hosts decided, and a template of the name that `aip.sets.Rule` accepts. A profile that fails any of these is NOT loaded and is named in `problems()` (the build never runs on a profile that nobody can trust). The files are read bounded (`safe_json`): at most MAX_FILES profiles of at most MAX_BYTES, nothing is written, nothing is executed.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import safe_json  # noqa: E402
from aip import readers, schema, sets  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'frame', 'aerodb', 'sources')
MAX_FILES = 400      # « perhaps 350 readers »: a profile each
MAX_BYTES = 64 * 1024
HOSTS = ()      # the CLOSED list of the hosts that a profile may fetch from: a host is ADDED here by a decision (no profile fetches yet), never read from a profile alone
SKIP = ('schema.json', 'index.json')


def _read(folder):
    out, problems = {}, []
    try:
        names = sorted(n for n in os.listdir(folder) if n.endswith('.json') and n not in SKIP)
    except OSError:
        return out, ['folder-unreadable']
    if len(names) > MAX_FILES:
        problems.append('too-many-profiles')
        names = names[:MAX_FILES]
    sch, why = safe_json.read(os.path.join(folder, 'schema.json'), MAX_BYTES * 4, encoding='utf-8')
    if why or not isinstance(sch, dict):
        return out, ['schema-unreadable']
    for n in names:
        p, why = safe_json.read(os.path.join(folder, n), MAX_BYTES, encoding='utf-8')
        sid = n[:-5]
        if why or not isinstance(p, dict):
            problems.append(f'unreadable:{sid}')
            continue
        bad = schema.errors(p, sch)
        if bad:
            problems.append(f'schema:{sid}')
        elif p.get('id') != sid:
            problems.append(f'name:{sid}')
        elif not readers.known(p['reader']):
            problems.append(f'reader:{sid}')
        elif 'fetch' in p['intake'] and p.get('host') not in HOSTS:
            problems.append(f'host:{sid}')
        else:
            try:
                sets.Rule(p)
            except (ValueError, KeyError):
                problems.append(f'file:{sid}')
                continue
            out[sid] = p
    return out, problems


def load(folder=None):
    """{ id: profile } of the valid profiles of the folder (frame/aerodb/sources/ by default)."""
    return _read(folder or FOLDER)[0]


def problems(folder=None):
    """The problems of the profiles, as `kind:id` strings, sorted ([] when every profile is loaded)."""
    return sorted(_read(folder or FOLDER)[1])


def rule_of(profile):
    return sets.Rule(profile)


def hand_of(intake):
    """The hand of a source from the ordered list of its ways in (SOG-0741, decision of the ergonomist: no field `hand`): only deposits → « only » (the launcher tries nothing), a fetch with a deposit as a second way → « fallback » (it takes the file itself, the deposit is a fallback after a failure), a fetch alone → « none » (nothing to deposit); the EAD is a way that the USER takes (no profile uses it yet: to confirm with the first one)."""
    taken = 'fetch' in intake
    deposit = any(w.startswith('deposit-') for w in intake)
    return 'fallback' if taken and deposit else 'none' if taken else 'only'
