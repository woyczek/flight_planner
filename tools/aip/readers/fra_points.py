"""The family of a State whose ENR gives DESIGNATED POINTS and whose route sections are published NIL: Lithuania (SOG-0745, lot D).

Contract `v1-package` (frame/aerodb/SPEC.md § 5 octies): the reader is given the TEXT of the pages of the documents that the profile names, by role — `enr31`, `enr32`, `enr33` (the three sections of routes) and `enr44` (the designated points), each a LIST of page texts — and says what they hold: `identify(members, profile)` the edition and the sections, `read(members, profile)` the points. Where the documents come from (the EAD library, a deposit) is not the reader's business.

What it establishes, and nothing more: the page of each section prints the country and the publisher of the profile, a footer `ENR <part>-<n>` in sequence and a date; the three route sections are PUBLISHED NIL — the page itself says « NIL … Nėra » — and ONLY the sections read this way are listed in the set (`routeSections`: the profile declares nothing); the points of the ENR 4.4 are the rows `<identifier> <latitude> <longitude>` with the FRA relevance printed in brackets (`(EXA)`: the printed letters, kept as printed; a point that does not print them is refused, never given a role). A section that is not NIL is refused (`not-routes`: another reader of routes is needed): nothing is guessed. A FRA relevance or a reference to a SID or a STAR is not a leg and not a procedure.

The layout needs only `layout.bounds` (south, north, west, east); the titles and the shapes of the pages are CODE here.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import eaip_annexe15 as core  # noqa: E402
from aip.common import Refusal  # noqa: E402
from aip.html_tables import PointRegistry  # noqa: E402

FAMILY = 'fra_points'
MAX_MEMBER_CHARS = 8000000
MAX_PAGES = 40
PARTS = {'3.1': 'CONVENTIONAL NAVIGATION ROUTES', '3.2': 'AREA NAVIGATION ROUTES', '3.3': 'OTHER ROUTES', '4.4': 'NAME-CODE DESIGNATORS FOR SIGNIFICANT POINTS'}
ROLES = {'3.1': 'enr31', '3.2': 'enr32', '3.3': 'enr33', '4.4': 'enr44'}
_START = re.compile(r'^(?!AIRAC\b)([A-Z]{5})[ \t]+(\S+)(?:[ \t]+(\S+))?[ \t]*$', re.M | re.A)
_AMDT = re.compile(r'\b(AIRAC )?AMDT (\d{1,3})/(\d{2})\b', re.A)
_FLAGS = re.compile(r'\(([EXADI]+)\)', re.A)


def _section(texts, part, profile):
    """The facts of ONE section: its pages (sequence, date, amendment), whether it is published NIL. Refusal not-enr, too-many-pages, no-amendment, not-routes."""
    if not isinstance(texts, (list, tuple)) or not 1 <= len(texts) <= MAX_PAGES:
        raise Refusal('not-enr', f'the section {part} is absent or outside the bounds')
    if any(not isinstance(t, str) or len(t) > 200000 for t in texts):
        raise Refusal('too-many-pages', f'the text of the section {part} is outside the bounds')
    title = re.search(r'ENR\s+' + re.escape(part) + r'\s+' + re.escape(PARTS[part]).replace(r'\ ', r'\s+'), texts[0])
    if not title:
        raise Refusal('not-enr', f'the English title of the section {part} is absent')
    records = []
    for index, text in enumerate(texts):
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        if index and lines[:2] == ['SPECIALUSIS TUŠČIAS PUSLAPIS', 'THIS PAGE INTENTIONALLY LEFT BLANK'] and len(lines) == 2:
            if index != len(texts) - 1:
                raise Refusal('not-enr', f'a blank page inside the section {part}')
            continue
        head = ' '.join(lines[:5]).upper()
        foot = re.fullmatch(r'ENR ' + re.escape(part) + r'-(\d{1,4})', lines[-1]) if lines else None
        if not all(x in head for x in ('AIP', str(profile['country']).upper(), str(profile['publisher']).upper())) or not foot or int(foot[1]) != len(records) + 1:
            raise Refusal('not-enr', f'the country, the publisher, the section or the sequence of the pages differs ({part})')
        day = re.fullmatch(r'(\d{2}) ([A-Z]{3}) (20\d{2})', lines[-2]) if len(lines) > 1 else None
        iso = core.date_of(*day.groups()) if day else None
        amendment = _AMDT.search(text)
        if not iso or part == '4.4' and (not amendment or int(amendment[3]) + 2000 != int(iso[:4])):
            raise Refusal('no-amendment', f'the date or the amendment of a page of the section {part} is unreadable')
        records.append({'page': index + 1, 'date': iso, 'amdt': amendment[2] + '/' + str(2000 + int(amendment[3])) if amendment else None})
    tail = ' '.join(texts[0][title.end():].split())
    nil = part != '4.4' and bool(re.fullmatch(r'NIL (?:ENR 3 ATS MARŠRUTAI )?ENR ' + re.escape(part) + r' [A-ZĄČĘĖĮŠŲŪŽ -]+ Nėra \d{2} [A-Z]{3} 20\d{2} ENR ' + re.escape(part) + r'-1', tail))
    if part != '4.4' and not nil:
        raise Refusal('not-routes', 'the section of routes is not published NIL by the page itself: another reader of routes is needed')
    latest = max(records, key=lambda x: x['date'])
    return {'part': part, 'pages': len(texts), 'pageAmendments': records, 'latest': {k: latest[k] for k in ('date', 'amdt')}, 'publishedNil': nil}


def identify(members, profile):
    """The edition (the ENR 4.4: the latest page) and the route sections READ as published NIL (`routeSections`: the profile does not say it); Refusal when a section is absent or is not NIL, and for any page that the shapes of this family do not hold (never an error up to the server)."""
    try:
        return _identify(members, profile)
    except Refusal:
        raise
    except (IndexError, KeyError, TypeError, ValueError):
        raise Refusal('not-enr', 'a page does not have the shape of this family') from None


def _identify(members, profile):
    if not isinstance(members, dict) or set(members) != set(ROLES.values()):
        raise Refusal('not-enr', 'the four sections (the three of the routes and the designated points) are required')
    evidence = {part: _section(members[role], part, profile) for part, role in ROLES.items()}
    info = dict(evidence['4.4'])
    info['routeSections'] = [dict(state='published-NIL', **evidence[part]) for part in PARTS if part != '4.4']
    return info


def read(members, profile):
    """{ points, segments, extra, stats }: the designated points of the ENR 4.4 with the FRA relevance as printed; no leg (the sections of routes are NIL)."""
    try:
        return _read(members, profile)
    except Refusal:
        raise
    except (IndexError, KeyError, TypeError, ValueError):
        raise Refusal('not-enr', 'the layout of the profile does not fit the pages') from None


def _read(members, profile):
    box = (profile.get('layout') or {}).get('bounds')
    if not isinstance(box, list) or len(box) != 4:
        raise Refusal('not-enr', 'the profile does not say the box of the State')
    south, north, west, east = box
    registry = PointRegistry()
    for page, text in enumerate(members['enr44'], 1):
        rows = list(_START.finditer(text))
        if len(re.findall(r'\b\d{6}[NS]\b', text, re.A)) != len(rows):
            raise Refusal('bad-values', 'a position without a row of a point of its own')
        for index, row in enumerate(rows):
            stop = rows[index + 1].start() if index + 1 < len(rows) else len(text)
            tail = text[row.end():stop].splitlines()
            first = 0
            while first < len(tail) and not tail[first].strip():      # an index, not `pop(0)` (quadratic on a page of empty lines)
                first += 1
            lon = row[3] or (tail[first].strip() if first < len(tail) else '')
            tail = tail[first + (0 if row[3] else 1):]
            lat_value = core.dms(row[2]) if re.fullmatch(r'\d{6}[NS]', row[2], re.A) else None
            lon_value = core.dms(lon) if re.fullmatch(r'\d{7}[EW]', lon, re.A) else None
            body = '\n'.join(tail)
            body = re.split(r'\n(?:Pavadinimo-kodo|Name-code designator)', body)[0]
            body = re.sub(r'\n\d{2} [A-Z]{3} 20\d{2}\s*\nENR 4\.4-\d+\s*\Z', '', body)
            flags = _FLAGS.search(body)
            if lat_value is None or lon_value is None or not (south <= lat_value <= north and west <= lon_value <= east) or not flags:
                raise Refusal('bad-values', f'the point {row[1]} (page {page}): the coordinates or the FRA relevance are unreadable')
            registry.remember({'id': row[1], 'lat': lat_value, 'lon': lon_value, 'precision': [1, 1], 'remarks': ' '.join(body.split())[:1000], 'fraRelevance': list(dict.fromkeys(flags[1])), 'page': page})
    if not registry.points or registry.conflicts or len(registry.points) > core.MAX_POINTS:
        raise Refusal('bad-values', 'the points are absent, in conflict or outside the bounds')
    return {'points': list(registry.points.values()), 'segments': [], 'extra': (), 'stats': {'points': len(registry.points), 'unjoined': 0}}
