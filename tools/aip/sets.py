"""The dated sets of a source, DERIVED from its profile (SOG-0741, 0b): the name of the file, the recognition of a name, the meaning of its dates, the cycle, the state (future / current / expired), the set in force and the set published in advance.

`Rule(profile)` reads `profile['file']`, a template of the name with four NAMED dates, `{effective}` (the day the data takes effect), `{amendment}` (the date of the amendment), `{deposit}` (the day it was dropped) and `{until}` (the day it stops being valid): each is eight digits (AAAAMMJJ). The date that says when the set takes effect is `{effective}`, else `{amendment}` (exactly one of them is named); the cycle of a set is the AIRAC cycle of the later of that date and the day of the deposit (a set dropped again starts from a new cycle: the deposit counts). What was written once for the Belgian source (aim_be_enr, SOG-0541) is thereby the rule of every source.
"""
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _airac_start(day):
    import aero_cycles      # here and not at the top: aero_cycles reads the profiles, which read this module
    return aero_cycles.airac_start(day)

TOKENS = ('effective', 'amendment', 'deposit', 'until')
_TOKEN = re.compile(r'\{(effective|amendment|deposit|until|label)(?::(iso))?\}')      # a named date and, after a colon, the FORM of its eight digits: none = AAAAMMJJ, `iso` = AAAA-MM-JJ
_FORMS = {None: (r'\d{8}', '%Y%m%d'), 'iso': (r'\d{4}-\d{2}-\d{2}', '%Y-%m-%d')}
LABEL = r'[A-Za-z0-9_]{1,40}'      # the ONE token that dates nothing (the label of an amendment in a name, ENAIRE): a bounded segment, never a key nor a piece of a path
FOLDERS = {'zone': None, 'root': '', 'aixm5': 'aixm5/'}      # the folder of the files under data/sia/ by its WORD: the folder of the zone (the default, never written) or one of the two words reserved to the sources of today; the path lives here, never in a profile


def _day(value):
    return value if isinstance(value, datetime.date) else datetime.date.fromisoformat(str(value))


class Rule:
    """The rule of the dated file of a source (a profile that is valid against the schema)."""

    def __init__(self, profile):
        template = str(profile['file'])
        parts, self.names, self.forms, at = [], [], {}, 0
        for m in _TOKEN.finditer(template):
            parts.append(template[at:m.start()])
            self.names.append(m.group(1))
            self.forms[m.group(1)] = m.group(2)
            at = m.end()
        parts.append(template[at:])
        starts = {'effective', 'amendment'} & set(self.names)
        if len(set(self.names)) != len(self.names) or len(starts) > 1 or self.forms.get('label'):
            raise ValueError('the template of the file names one date twice, names both {effective} and {amendment}, or gives a form to {label}')
        self.dated = bool(starts)
        if self.dated == bool(profile.get('dater')):      # a template with a date does not name a dater, a template without one MUST (the date is in the content)
            raise ValueError('a template with a date takes no dater, a template with none needs one')
        folder = profile.get('folder', 'zone')
        self.caseless = bool(profile.get('caseless'))      # an INHERITANCE of the SIA (its patterns were caseless): closed to the new profiles
        if folder not in FOLDERS:
            raise ValueError('the folder is not one of the words of the closed list')
        self.zone, self.template = str(profile['zone']), template
        self.prefix = f'zones/{self.zone}/' if FOLDERS[folder] is None else FOLDERS[folder]
        self.start = next(iter(starts)) if starts else None
        self.parts = parts
        self.file = re.compile(re.escape(parts[0]) + ''.join(f'(?P<{n}>{LABEL if n == "label" else _FORMS[self.forms[n]][0]})' + re.escape(parts[i + 1]) for i, n in enumerate(self.names)) + r'\Z', re.A | (re.I if self.caseless else 0))
        self.name = parts[0].rstrip('_')      # the name of the collection: what comes before the first date, without the last « _ »

    def file_name(self, **dates):
        """The name of the file for these dates (datetime.date or AAAA-MM-JJ), one per named date of the template."""
        return self.parts[0] + ''.join((str(dates[n]) if n == 'label' else _day(dates[n]).strftime(_FORMS[self.forms[n]][1])) + self.parts[i + 1] for i, n in enumerate(self.names))

    def dates_of(self, name):
        """{ date name: datetime.date } of a file NAME (the last segment of a path), None when it is not of the rule or has an impossible date. The name comes from a folder that any pilot of the repository can fill: a year outside 2000-2100 is not a set."""
        m = self.file.fullmatch(str(name))
        if not m or not self.dated:
            return None
        try:
            out = {k: datetime.date.fromisoformat(v) if self.forms[k] == 'iso' else datetime.date(int(v[:4]), int(v[4:6]), int(v[6:])) for k, v in m.groupdict().items() if k != 'label'}
        except ValueError:
            return None
        return out if all(2000 <= d.year <= 2100 for d in out.values()) else None

    def matches(self, rel):
        """Is this path (relative to data/sia/) a file of the rule BY ITS SHAPE (the folder, the name), whatever its date: the files that a dater reads, and the files that a filter must not leave."""
        path = str(rel).replace(chr(92), '/')
        return path.startswith(self.prefix) and bool(self.file.fullmatch(path[len(self.prefix):]))

    def shape(self, rel):
        """The RAW parts of a path of the rule (relative to data/sia/), as written in the name (strings, no date checked), or None: for the lists of dates that look at the shape alone."""
        path = str(rel).replace(chr(92), '/')
        m = self.file.fullmatch(path[len(self.prefix):]) if path.startswith(self.prefix) else None
        return m.groupdict() if m else None

    def name_matches(self, name):
        """Is this NAME (the last segment, in whatever folder: the folders of the cycles under data/local/sources/) a file of the rule by its shape."""
        return bool(self.file.fullmatch(str(name)))

    def status(self, dates, today=None):
        """The state of a set at `today`: { effective, deposited, cycle (the AIRAC cycle of the later of the date of effect and the deposit), state ('future' | 'current' | 'expired'), expires (the start of the NEXT cycle, from which it is out of date) }."""
        eff = _day(dates[self.start])
        dep = _day(dates['deposit']) if 'deposit' in dates else eff
        today = _day(today or datetime.date.today())
        cycle = _airac_start(max(eff, dep))
        expires = (datetime.date.fromisoformat(cycle) + datetime.timedelta(days=28)).isoformat()
        state = 'future' if eff > today else 'expired' if today.isoformat() >= expires else 'current'
        return {'effective': eff.isoformat(), 'deposited': dep.isoformat(), 'cycle': cycle, 'state': state, 'expires': expires}

    def _found(self, rels, today=None):
        out = []
        prefix = self.prefix
        for rel in rels:
            path = str(rel).replace(chr(92), '/')
            d = self.dates_of(path[len(prefix):]) if path.startswith(prefix) else None      # directly in the folder of the zone: a file in a folder below is no set
            if d:
                out.append((path, d, self.status(d, today)))
        return out

    def sets_of(self, rels, today=None):
        """The sets of the zone from the NAMES of its files (paths relative to data/sia/): { inForce: state of the set in force or None, next: state of the set published in advance or None (the nearest) }, each state = `status()` + `name`."""
        found = [dict(st, name=path) for path, _d, st in self._found(rels, today)]
        now = [s for s in found if s['state'] != 'future']
        later = [s for s in found if s['state'] == 'future']
        return {'inForce': max(now, key=lambda s: (s['effective'], s['deposited'])) if now else None,
                'next': min(later, key=lambda s: (s['effective'], s['deposited'])) if later else None}

    def selected(self, rels, today=None):
        """The ONLY file that the build reads. A template that names a DEPOSIT date is a set of amendments: the set in force at `today` (the latest whose date of effect is not after today; a set published in advance sleeps in the folder until its date). A template with ONE date is a set of EDITIONS (a file per edition, each complete, the name carries its date): the latest edition held, as it always was (an edition to come is kept: its cycle is the one to come). None without one."""
        today = _day(today or datetime.date.today())
        if not self.dated:
            return None
        editions = 'deposit' not in self.names
        best = None
        for path, d, _st in self._found(rels, today):
            key = (d[self.start], d.get('deposit', d[self.start]))
            if (editions or key[0] <= today) and (best is None or key > best[0]):
                best = (key, path)
        return best[1] if best else None

    def filter(self, rels, today=None):
        """The paths `rels` without the files of this source that the build does not read (see `selected`); the order is kept."""
        rels = list(rels)
        if not self.dated:      # the files whose date is in their content: none is left out here
            return rels
        keep = self.selected(rels, today)
        prefix = self.prefix
        mine = lambda path: path.startswith(prefix) and bool(self.file.fullmatch(path[len(prefix):]))      # by the NAME alone: a name of the rule with an impossible date is not a set, and is not read either
        return [r for r in rels if not mine(str(r).replace(chr(92), '/')) or str(r).replace(chr(92), '/') == keep]

    def cycle_of(self, rel):
        """The AIRAC cycle (AAAA-MM-JJ) of a file of the source (path relative to data/sia/), None when it is not one."""
        path = str(rel).replace(chr(92), '/')
        d = self.dates_of(path[len(self.prefix):]) if path.startswith(self.prefix) else None
        return _airac_start(max(d[self.start], d.get('deposit', d[self.start]))) if d else None

    def deposited_of(self, names, cycle):
        """The day of the DEPOSIT (AAAA-MM-JJ) of the set compiled in the cycle `cycle`, from the NAMES of the files of the zone; the latest if several; None without one."""
        best = None
        for name in names:
            d = self.dates_of(str(name).replace(chr(92), '/').rsplit('/', 1)[-1])
            if not d:
                continue
            st = self.status(d)
            if st['cycle'] == cycle and (best is None or st['deposited'] > best):
                best = st['deposited']
        return best


class RoleRules:
    """The rule of a source that has SEVERAL dated files, as named roles (`files`: role -> template; `dating`: the roles that date the cycle). It answers like `Rule`: the cycle of a file is the one of a file of a DATING role; the build reads, of each dating role, the file of the newest edition and, of each other role, the newest file that is not of a cycle LATER than the newest dating file (no dating file: the newest). A name that is of a role by its shape but has an impossible date is not a set and is not read; what is of no role is left alone."""

    def __init__(self, profile):
        files, dating = profile['files'], list(profile['dating'])
        if not isinstance(files, dict) or not dating or any(r not in files for r in dating):
            raise ValueError('the roles that date the cycle are not roles of the files')
        self.zone = str(profile['zone'])
        self.roles = {r: Rule({'zone': self.zone, 'file': t, 'folder': profile.get('folder', 'zone'), 'dater': profile.get('dater'), 'caseless': profile.get('caseless')}) for r, t in files.items()}
        self.dating = dating
        self.name = self.roles[dating[0]].name
        self.start = self.roles[dating[0]].start
        self.dated = self.roles[dating[0]].dated
        self.keeps_all = profile.get('folder') == 'root'      # the files of the root folder (the SIA): the build reads EVERY cycle that is there and chooses the cycle itself; nothing is left out of the list

    def matches(self, rel):
        return any(rule.matches(rel) for rule in self.roles.values())

    def shape(self, rel):
        return next((x for x in (rule.shape(rel) for rule in self.roles.values()) if x), None)

    def name_matches(self, name):
        return any(rule.name_matches(name) for rule in self.roles.values())

    def role_of(self, name):
        """The role whose template the NAME has (by its shape alone), or None."""
        return next((r for r, rule in self.roles.items() if rule.file.fullmatch(str(name))), None)

    def dates_of(self, name):
        for rule in self.roles.values():
            d = rule.dates_of(name)
            if d:
                return d
        return None

    def cycle_of(self, rel):
        """The AIRAC cycle of a file of a DATING role, None for any other file."""
        return next((c for c in (self.roles[r].cycle_of(rel) for r in self.dating) if c), None)

    def selected(self, rels, today=None):
        return self.roles[self.dating[0]].selected(rels, today)

    def sets_of(self, rels, today=None):
        return self.roles[self.dating[0]].sets_of(rels, today)

    def filter(self, rels, today=None):
        """The paths `rels` without the files of this source that the build does not read; the order is kept."""
        rels = list(rels)
        if not self.dated or self.keeps_all:
            return rels
        prefix = self.roles[self.dating[0]].prefix
        keep, limit = set(), None
        for r in self.dating:
            rule = self.roles[r]
            for _path, d, _st in rule._found(rels, today):
                cycle = _airac_start(max(d[rule.start], d.get('deposit', d[rule.start])))
                limit = cycle if limit is None or cycle > limit else limit
            chosen = rule.selected(rels, today)
            if chosen:
                keep.add(chosen)
        for r, rule in self.roles.items():
            if r in self.dating:
                continue
            ok = [(d[rule.start], path) for path, d, _st in rule._found(rels, today) if limit is None or _airac_start(max(d[rule.start], d.get('deposit', d[rule.start]))) <= limit]
            if ok:
                keep.add(max(ok)[1])
        mine = lambda path: path.startswith(prefix) and self.role_of(path[len(prefix):]) is not None
        return [x for x in rels if not mine(str(x).replace(chr(92), '/')) or str(x).replace(chr(92), '/') in keep]
