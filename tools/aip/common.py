"""What every ENR reader shares (SOG-0741, 0b): the closed list of the refusals, the bounds, and `convert`, the one function that turns the reading of a document into a derivative set.

A reader (`aip/readers/<family>.py`) only IDENTIFIES a document and READS its points and legs; everything else is common and written once: the part check, the dates of the set, the bounds, the GeoJSON, the check that no number is infinite. A reader never writes a file, never reads one (it is given the TEXTS of the pages), never calls the network, a process or `eval`, and never tests which source it serves (`profile['id']` is not read: a layout is a FAMILY; what differs between two States is in the `layout` and the `country` of their profiles).
"""
import datetime
import json
import re
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eaip_annexe15 as core  # noqa: E402

REASONS = ('not-enr', 'not-routes', 'no-amendment', 'too-many-pages', 'no-routes', 'no-points', 'too-many-objects', 'bad-values')      # the CLOSED list of the refusals of a reader (the screen says each in words; `unread-direction` belongs to the writer)
# The TWO FAMILIES of a refusal of reading, in ONE closed table (SOG-0765, SOG-0766; the ergonomist, 1 Dec 2026): `package` — « the package is not the right one » (the pilot has a gesture: choose another) — and `reader` — « the reader does not know how to read it yet » (no gesture today). A profile may DECLARE a gap only of the second family; the line of the last refusal (SOG-0766) says each family in its own words. A code is in the table once; a case compares the table with `REASONS` and `unread-direction` (which the common writer says).
REFUSAL_FAMILY = {'not-enr': 'package', 'not-routes': 'package', 'no-amendment': 'package', 'too-many-pages': 'package', 'no-routes': 'package', 'no-points': 'package', 'too-many-objects': 'package', 'bad-values': 'package', 'unread-direction': 'reader'}
REFUSAL_CODES = tuple(REFUSAL_FAMILY)
GAP_CODES = tuple(code for code, family in REFUSAL_FAMILY.items() if family == 'reader')      # the CLOSED list of the codes that a profile may declare as a GAP: the family « the reader does not know yet » ONLY; the schema of the profiles repeats it (a case compares)
MAX_PAGES_LIMIT = 2000
MAX_AHEAD_DAYS = 56      # a set whose latest amendment date is more than two cycles after the day of the deposit is not taken (a misread date)
KEEP_SETS = 2      # sets kept at most in a zone: the one in force and the one published in advance
MAX_NM = 2000      # a published distance beyond (or zero, or infinite) is not a leg
POINT_FIELDS = ('fraRelevance', 'page')      # the fields of a point that a reader may print on it
SET_FIELDS = ('routeSections','sourceUse')      # the fields of the set that the identification of a document may give
MAX_LINE = 400      # a printed line is short: a longer one is discarded (a bounded scan: no regular expression runs on it)


class Refusal(ValueError):
    """A document that the reader does not take: `reason` is one of REASONS, `message` is said to the user in clear."""

    def __init__(self, reason, message):
        super().__init__(message)
        if reason not in REASONS:
            raise ValueError('refusal outside the closed list')
        self.reason, self.message = reason, message


def day_of(value):
    return value if isinstance(value, datetime.date) else datetime.date.fromisoformat(str(value))


def lines_of(text):
    """The non-empty lines of a page, white space reduced to single spaces; a line of more than MAX_LINE signs is DISCARDED (never searched, never cut: the first 400 signs of a long line are not a line), a line of 100 000 spaces is a line of none."""
    out = []
    for line in str(text).splitlines():
        line = ' '.join(line.split())
        if line and len(line) <= MAX_LINE:
            out.append(line)
    return out


def dated(info, deposit):
    """(date of the latest amendment, day of the deposit) of a document read by `identify`; Refusal no-amendment when the date is more than MAX_AHEAD_DAYS after the deposit."""
    try:
        eff, dep = day_of(info['latest']['date']), day_of(deposit)
    except (KeyError, TypeError, ValueError):
        raise Refusal('no-amendment', 'the date of the amendment is unreadable') from None
    if (eff - dep).days > MAX_AHEAD_DAYS:
        raise Refusal('no-amendment', f'the latest amendment date ({eff.isoformat()}) is more than {MAX_AHEAD_DAYS} days after the day of the deposit: the set is not taken')
    return eff, dep


def convert(reader, profile, rule, texts, deposit, *, native=None):
    """(GeoJSON, number of points, number of legs, identity, (effective date, deposit day)) of the document `texts` (the text of each page) deposited on `deposit`, read by the module `reader` of the family of `profile`; `rule` is the `aip.sets.Rule` of the profile. Refusal: not-enr, too-many-pages, no-amendment, not-routes, no-routes, too-many-objects, bad-values."""
    if not isinstance(texts, (list, tuple)) or not texts or any(not isinstance(t, str) for t in texts):
        raise Refusal('not-enr', 'the document has no readable page')
    if len(texts) > min(reader.MAX_PAGES, MAX_PAGES_LIMIT):
        raise Refusal('too-many-pages', 'the document is too large')
    info = reader.identify(texts, profile)
    if info.get('part') not in (profile.get('layout') or {}).get('parts', ['3.2']):
        raise Refusal('not-routes', f'ENR {info.get("part")}: this part does not give the routes (nothing is read, nothing is kept)')
    eff, dep = dated(info, deposit)
    got = reader.read(texts, profile, native=native) if native is not None else reader.read(texts, profile)
    return _finish(profile, rule, info, got, eff, dep, len(texts))


def _finish(profile, rule, info, got, eff, dep, pages):
    """What every reading ends with, whatever the family: the bounds, the GeoJSON, the check that no number is infinite."""
    points, segments, stats = got['points'], got['segments'], dict(got.get('stats') or {})
    if 'airways' in (profile.get('contents') or ()):      # a profile that gives airways needs at least one leg; one that gives POINTS ONLY (SOG-0745: a State whose route sections are published NIL) needs at least one point, and a leg is never required of it
        if not segments:
            raise Refusal('no-routes', 'no leg confirmed by its two points and its printed distance')
    else:
        if not points:
            raise Refusal('no-points', 'no point read')
        if segments:      # a profile that does not say `airways` gives no leg: the fact « airways » of its zone would be false
            raise Refusal('bad-values', 'a profile without airways gives no leg')
    if len(points) > core.MAX_POINTS or len(segments) > core.MAX_SEGMENTS:
        raise Refusal('too-many-objects', 'too many points or legs: these are not the expected pages')
    g = core.to_geojson(rule.name, f"{profile['publisher']} AIP {profile['country']}, ENR {((profile.get('layout') or {}).get('parts') or ['3.2'])[0] if 'airways' in (profile.get('contents') or ()) else info.get('part', '4.4')}", points, segments, eff.isoformat(), extra=tuple(got.get('extra') or ('nm', 'trk')))
    g['amendment'] = dict(info['latest'], pages=info.get('pages', pages))
    g['deposited'] = dep.isoformat()
    g['skipped'] = {k: v for k, v in stats.items() if isinstance(v, int) and not isinstance(v, bool)}
    g['routes'] = sorted({s['route'] for s in segments})
    extra_of = {p['id']: p for p in points if isinstance(p, dict)}      # what the reader PRINTED about a point, kept as printed (the FRA roles of a point, its page): never invented, absent when the document does not print it
    for feature in g['features']:
        if feature['properties'].get('sog') == 'point':
            for key in POINT_FIELDS:
                if key in extra_of.get(feature['properties'].get('id'), {}):
                    feature['properties'][key] = extra_of[feature['properties']['id']][key]
    for key in SET_FIELDS:      # what the reader READ of the document as a whole (never what the profile declares): the route sections that the document prints as NIL, with their pages and dates
        if key in info:
            g[key] = info[key]
    try:
        json.dumps(g, allow_nan=False)
    except ValueError:
        raise Refusal('bad-values', 'a value read is not a finite number: the set is not taken') from None
    return g, len(points), len(segments), info, (eff, dep)


def convert_package(reader, profile, rule, members, deposit):
    """The same as `convert`, for a reader of the family PACKAGE (contract `v1-package`): `members` is `{ role: text | [text, ...] }` as `aip.package.read_members` gives it (the roles of `profile['members']`, each the TEXT of a member of the archive); the reader identifies the edition (`identify(members, profile)` -> `{ latest: { date, amdt }, pages }`) and reads the points and the legs (`read(members, profile)`). There is no ENR part to check: the profile names the members it takes."""
    if not isinstance(members, dict) or not members or set(members) - set(profile.get('members') or {}):
        raise Refusal('not-enr', 'the package does not give the members that the profile names')
    if sum(len(x) if isinstance(x, str) else sum(len(y) for y in x) for x in members.values()) > reader.MAX_MEMBER_CHARS * 16:
        raise Refusal('too-many-pages', 'the members of the package are too large')
    info = reader.identify(members, profile)
    eff, dep = dated(info, deposit)
    got=reader.read(members,profile)
    if (profile.get('layout') or {}).get('routeLayout') in ('published-columns','subsection-inline','indexed-inline','history-numbered'):
        origins=getattr(members,'origins',None)
        if not isinstance(origins,dict) or set(origins)!=set(members):
            raise Refusal('bad-values','original member byte provenance required')
        sources=[]
        for role in sorted(origins):
            values=origins[role] if isinstance(origins[role],list) else [origins[role]]
            texts=members[role] if isinstance(members[role],list) else [members[role]]
            if len(values)!=len(texts):raise Refusal('bad-values','member provenance count mismatch')
            for index,source in enumerate(values):
                if not isinstance(source,dict) or set(source)!={'sha256','bytes'} or not isinstance(source['sha256'],str) or not re.fullmatch(r'[0-9a-f]{64}',source['sha256']) or type(source['bytes'])is not int or not 1<=source['bytes']<=8*1024*1024:
                    raise Refusal('bad-values','original member provenance invalid')
                sources.append({'role':role,'index':index,'sha256':source['sha256']})
        route_sources=origins['routes'] if isinstance(origins['routes'],list) else [origins['routes']]
        for segment in got['segments']:
            evidence=segment['htmlSource']
            if (profile.get('layout') or {}).get('routeLayout')in ('subsection-inline','indexed-inline','history-numbered'):
                own=origins.get(evidence['memberRole']);own=own if isinstance(own,list) else [own]
                evidence['sha256']=own[evidence['memberIndex']]['sha256']
            else:
                evidence['sha256']=route_sources[evidence['memberIndex']]['sha256']
        result=_finish(profile,rule,info,got,eff,dep,sum(1 if isinstance(x,str) else len(x) for x in members.values()))
        if (profile.get('layout') or {}).get('routeLayout')in ('subsection-inline','indexed-inline','history-numbered'):
            point_sources={p['id']:p.get('htmlSource') for p in got['points']}
            for f in result[0]['features']:
                if f['properties'].get('sog')=='point' and point_sources.get(f['properties']['id']):
                    f['properties']['htmlSource']=point_sources[f['properties']['id']]
        result[0]['readerStamp']={'name':reader.FAMILY,'version':reader.READING,'schema':1,'cycle':info['latest']['date'],'sources':sources}
        if (profile.get('layout') or {}).get('routeLayout')in ('subsection-inline','indexed-inline','history-numbered'):
            from aip_fact_encoding import measure
            from aip.indsub_sections import MAX_OUTPUT
            try:
                measure(result[0],MAX_OUTPUT)
            except ValueError:
                raise Refusal('too-many-objects','converted source-fact JSON bound') from None
        return result
    return _finish(profile, rule, info, got, eff, dep, sum(1 if isinstance(x, str) else len(x) for x in members.values()))
