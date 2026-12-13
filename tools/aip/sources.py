"""The profiles of the sources, read once (SOG-0741, 0b): `frame/aerodb/sources/<id>.json`, the ONLY declaration of a source with a dated file and a reader.

`load()` → `{ id: profile }`, each profile valid against `frame/aerodb/sources/schema.json`, named after its id, with a reader that is a key of the closed table, hosts (`host`, only for a fetch, and `hosts`) that belong to ONE publisher in all the profiles (the closed list `HOSTS` is DERIVED from them, `hosts_of`), and a template of the name that `aip.sets.Rule` accepts. A profile that fails any of these is NOT loaded and is named in `problems()` (the build never runs on a profile that nobody can trust). The files are read bounded (`safe_json`): at most MAX_FILES profiles of at most MAX_BYTES, nothing is written, nothing is executed.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import safe_json  # noqa: E402
from aip import readers, schema, sets  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'frame', 'aerodb', 'sources')
MAX_FILES = 400      # « perhaps 350 readers »: a profile each
MAX_BYTES = 64 * 1024
SKIP = ('schema.json', 'index.json')
FOLDER_WORDS = {'root': ('sia',), 'aixm5': ('enaire', 'dfs', 'faa')}      # the words of the root folder RESERVED to the sources of today (a NEW State that publishes AIXM 5.1 goes in the folder of its zone): a profile that writes `folder` must be in this list under that word
CASELESS_SOURCES = ('sia',)      # `caseless` is an INHERITANCE of the SIA (its patterns ignored the case); closed to the new profiles
LABEL_SOURCES = ('enaire',)      # `{label}` is open to ENAIRE alone


def _read(folder, closed=True):
    out, problems, owners = {}, [], {}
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
        elif _local(p) or not _hosts_agree(p, owners) or closed and _outside(p):      # a host belongs to ONE publisher (the profiles that name it say the same); a folder other than the one of the repository can only fetch from a host that the profiles of the repository gave (the closed list)
            problems.append(f'host:{sid}')
        else:
            try:
                rule_of(p)
                if p.get('folder') and p['id'] not in FOLDER_WORDS.get(p['folder'], ()):
                    problems.append(f'folder:{sid}')
                    continue
                if '{label' in json.dumps(p.get('files') or p.get('file')) and p['id'] not in LABEL_SOURCES:
                    problems.append(f'label:{sid}')
                    continue
                if p.get('caseless') and p['id'] not in CASELESS_SOURCES:
                    problems.append(f'caseless:{sid}')
                    continue
                if p.get('dater') and p['dater'] not in readers.DATERS:
                    problems.append(f'dater:{sid}')
                    continue
            except (ValueError, KeyError):
                problems.append(f'file:{sid}')
                continue
            out[sid] = p
    return out, problems


def _hosts_agree(profile, owners):
    """Records the hosts of a profile (`host`, then `hosts`) in `owners` (host -> publisher); False when one of them already belongs to ANOTHER publisher."""
    for h in [profile.get('host'), *profile.get('hosts', [])]:
        if h and owners.setdefault(h, profile['publisher']) != profile['publisher']:
            return False
    return True


LOCAL_SUFFIXES = ('.localhost', '.local', '.internal', '.localdomain')   # names that only resolve inside a machine or a network: never a publisher's site, whatever the profile says


def _local(profile):
    """Does a profile name (`host`, then each of `hosts`) a host of a local suffix? Refused in every folder, the repository's own included: `_derive` and so the closed list never hold such a name."""
    return any(h.endswith(LOCAL_SUFFIXES) for h in [profile.get('host'), *profile.get('hosts', [])] if h)


def _outside(profile):
    """Does a profile that fetches name a host (`host`, then each of `hosts`) that the closed list does not give for its publisher? Only for a folder other than the one of the repository (`closed`)."""
    return 'fetch' in profile['intake'] and any(HOSTS.get(h) != profile['publisher'] for h in [profile.get('host'), *profile.get('hosts', [])])


def _derive(folder):
    """The mapping « host -> publisher » of the valid profiles of a folder (`host` and `hosts` of each), the folder being read as the repository's own (open): the one reader of a folder is `hosts_of` below, the cases read another through here."""
    out = {}
    for p in _read(folder, closed=False)[0].values():
        for h in [p.get('host'), *p.get('hosts', [])]:
            if h:
                out[h] = p['publisher']
    return dict(sorted(out.items()))


def hosts_of():
    """The CLOSED mapping « host -> publisher » of the hosts that a profile may fetch from or follow a link to: DERIVED from the valid profiles of the folder (`host` and `hosts` of each), never written by hand (SOG-0741, the user's decision of 11 Dec 2026). A host is added or changed in a profile, by a decision written in frame/aerodb/DECISIONS.md and read by Sécurisation."""
    return _derive(FOLDER)


def load(folder=None):
    """{ id: profile } of the valid profiles of the folder (frame/aerodb/sources/ by default)."""
    return _read(folder or FOLDER)[0]


def problems(folder=None):
    """The problems of the profiles, as `kind:id` strings, sorted ([] when every profile is loaded)."""
    return sorted(_read(folder or FOLDER)[1])


def rule_of(profile):
    """The rule of the dated files of a profile: `sets.Rule` for ONE template (`file`), `sets.RoleRules` for several, as named roles (`files` and `dating`)."""
    return sets.RoleRules(profile) if 'files' in profile else sets.Rule(profile)


def may_follow(profile, host):
    """May a reader of this profile follow a link to `host`? Only to a host of the closed list that is registered for the SAME publisher as the entry host of the profile (the page of the editions of Avians links its editions on a second host of Avians); a host of the list that belongs to another publisher, and a host outside the list, are refused. It judges the HOST only (Sécurisation): the day a reader calls it, that reader must also require https, no port and no credentials in the address, and a path of the form expected for the page."""
    entry = HOSTS.get(profile.get('host'))
    return entry is not None and HOSTS.get(host) == entry


def hand_of(intake):
    """The hand of a source from the ordered list of its ways in (SOG-0741, decision of the ergonomist: no field `hand`): only deposits → « only » (the launcher tries nothing), a fetch with a deposit as a second way → « fallback » (it takes the file itself, the deposit is a fallback after a failure), a fetch alone → « none » (nothing to deposit); the EAD is a way that the USER takes (no profile uses it yet: to confirm with the first one)."""
    taken = 'fetch' in intake
    deposit = any(w.startswith('deposit-') for w in intake)
    return 'fallback' if taken and deposit else 'none' if taken else 'only'


HOSTS = {}
HOSTS.update(hosts_of())      # DERIVED from the profiles, at import: the closed list of the hosts (see `hosts_of`)
