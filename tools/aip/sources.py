"""The profiles of the sources, read once (SOG-0741, 0b): `frame/aerodb/sources/<id>.json`, the ONLY declaration of a source with a dated file and a reader.

`load()` → `{ id: profile }`, each profile valid against `frame/aerodb/sources/schema.json`, named after its id, with a reader that is a key of the closed table, a host (only for a fetch) that is in the closed list of the hosts decided, and a template of the name that `aip.sets.Rule` accepts. A profile that fails any of these is NOT loaded and is named in `problems()` (the build never runs on a profile that nobody can trust). The files are read bounded (`safe_json`): at most MAX_FILES profiles of at most MAX_BYTES, nothing is written, nothing is executed.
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
HOSTS = {      # the CLOSED mapping « host -> publisher » of the hosts that a profile may fetch from: a host is ADDED here by a decision (one entry of frame/aerodb/DECISIONS.md each), never read from a profile alone
    'www.airnav.ie': 'AirNav Ireland',      # the publisher of the Irish AIP (read-only eAIP pages)
    'eaip.avians.is': 'Avians',      # the publisher of the Icelandic AIP (read-only eAIP pages)
    'aip.enaire.es': 'ENAIRE',      # the publisher of the Spanish AIP: its AIXM 5.1 sets, read-only, already taken by tools/aero_fetch.py
    'aim-prod.avinor.no': 'Avinor',      # the publisher of the Norwegian AIP (read-only eAIP pages; decision of 1 Dec 2026, lot C)
    'www.ais.fi': 'FINTRAFFIC ANS',      # the publisher of the Finnish AIP (read-only eAIP pages and PDFs; decision of 1 Dec 2026, lot C)
    'www.lvnl.nl': 'LVNL',      # the publisher of the Dutch AIP: the page of the downloads of its complete package (read-only, by the gesture of the user; decision of 1 Dec 2026, lot E)
    'eaip.lvnl.nl': 'LVNL',      # the second host of the SAME publisher: the files of its packages (the link of the page of the downloads leads there)
    'eaip.eans.ee': 'EANS',      # Ergonomist decision, 7 Dec 2026: EANS subdomain of eans.ee; URL reported by the reader author.
    'aim.eans.ee': 'EANS',      # the publisher of the Estonian AIP: the page of its eAIP and the packages (read-only, by the gesture of the user; decision of 1 Dec 2026, lot E)
    'ais.lgs.lv': 'Latvijas Gaisa Satiksme',      # the publisher of the Latvian AIP (read-only eAIP pages; decision of 1 Dec 2026, lot C)
    'eaip.isavia.is': 'Avians',      # the second host of the SAME publisher, same pages (the page of the editions of Avians links its editions there): never the host of a profile of another publisher
}
SKIP = ('schema.json', 'index.json')
FOLDER_WORDS = {'root': ('sia',), 'aixm5': ('enaire', 'dfs', 'faa')}      # the words of the root folder RESERVED to the sources of today (a NEW State that publishes AIXM 5.1 goes in the folder of its zone): a profile that writes `folder` must be in this list under that word
CASELESS_SOURCES = ('sia',)      # `caseless` is an INHERITANCE of the SIA (its patterns ignored the case); closed to the new profiles
LABEL_SOURCES = ('enaire',)      # `{label}` is open to ENAIRE alone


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
        elif 'fetch' in p['intake'] and HOSTS.get(p.get('host')) != p['publisher']:      # a host of the closed list AND registered for the publisher of the profile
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
