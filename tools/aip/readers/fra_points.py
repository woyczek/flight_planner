"""The family of a State whose ENR gives DESIGNATED POINTS and whose route sections are published NIL: Lithuania (SOG-0745, lot D).

Contract `v1-package` (frame/aerodb/SPEC.md § 5 octies): the reader is given the TEXT of the pages of the documents that the profile names, by role — `enr31`, `enr32`, `enr33` (the three sections of routes) and `enr44` (the designated points), each a LIST of page texts — and says what they hold: `identify(members, profile)` the edition and the sections, `read(members, profile)` the points. Where the documents come from (the EAD library, a deposit) is not the reader's business.

What it establishes, and nothing more: the page of each section prints the country and the publisher of the profile, a footer `ENR <part>-<n>` in sequence and a date; the three route sections are PUBLISHED NIL — the page itself says « NIL … Nėra » — and ONLY the sections read this way are listed in the set (`routeSections`: the profile declares nothing); the points of the ENR 4.4 are the rows `<identifier> <latitude> <longitude>` with the FRA relevance printed in brackets (`(EXA)`: the printed letters, kept as printed; a point that does not print them is refused, never given a role). A section that is not NIL is refused (`not-routes`: another reader of routes is needed): nothing is guessed. A FRA relevance or a reference to a SID or a STAR is not a leg and not a procedure.

The default layout remains bilingual. `layout.sectionStyle: headed` selects branded English pages with printed page numbers and full-year amendments; `layout.pointsPart` selects the closed choice 4.4 or 4.4.1. For 4.4.1, the separate `enr44nil` role must prove that ENR 4.4 is NIL. An explicit Nil FRA relevance cell is preserved as an empty list, never supplied with a role. No State identifier chooses a parser. Titles and page shapes remain code; `layout.bounds` gives the coordinate box.
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_fra_points'], 'note': 'a State whose route sections are published NIL and whose ENR 4.4 gives designated points (Lithuania, SOG-0745 lot D)'}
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



_HEAD_PARTS = {**PARTS, '4.4.1': 'NAME-CODE DESIGNATORS FOR FRA SIGNIFICANT POINTS'}
_HEAD = re.compile(r'^ENR (3\.[123]|4\.4(?:\.1)?) - ([1-9][0-9]{0,3})$')
_DAY = re.compile(r'^([0-9]{2}) ([A-Z]{3}) (20[0-9]{2})$')
_FULL_AMDT = re.compile(r'^(?:AIRAC )?AMDT ([0-9]{1,3})/(20[0-9]{2})$')
_CHART_REFERENCE = re.compile(r'^[A-Z]{5} chart,?$')
_ROLE_CELL = re.compile(r'^Nil (?:\(([EXADI]+)\)|Nil)(?: |$)')


def _headed_page(text, part, number, profile):
    if not isinstance(text, str) or len(text) > 200000 or any(len(x) > 400 for x in text.splitlines()):
        raise Refusal('too-many-pages', 'page text outside bounds')
    lines = [' '.join(x.split()) for x in text.splitlines() if x.strip()]
    country, publisher = 'AIP ' + str(profile['country']).upper(), str(profile['publisher']).upper()
    if not any(x.upper().startswith(country) for x in lines[:5]) or publisher not in [x.upper() for x in lines[:5]]:
        raise Refusal('not-enr', 'country or publisher absent from printed heading')
    heads = [_HEAD.fullmatch(x) for x in lines if _HEAD.fullmatch(x)]
    if len(heads) != 1 or heads[0].groups() != (part, str(number)):
        raise Refusal('not-enr', 'printed section or page sequence differs')
    dates = [core.date_of(*m.groups()) for x in lines[-6:] if (m := _DAY.fullmatch(x))]
    amdts = [m for x in lines[-6:] if (m := _FULL_AMDT.fullmatch(x))]
    if not dates or None in dates or len(set(dates)) != 1 or len(amdts) != 1 or dates[0][:4] != amdts[0][2]:
        raise Refusal('no-amendment', 'page date or amendment unreadable or inconsistent')
    body = []
    for line in lines:
        if line.upper() == publisher or _HEAD.fullmatch(line) or _DAY.fullmatch(line) or _FULL_AMDT.fullmatch(line):
            continue
        if line.upper().startswith(country):
            rest = line[len(country):].strip()
            if rest and not _DAY.fullmatch(rest):
                raise Refusal('not-enr', 'unexpected text attached to country heading')
            continue
        if line in ('ENR 3 ATS ROUTES', 'ENR ' + part + ' ' + _HEAD_PARTS[part]):
            continue
        body.append(line)
    return body, dict(page=number, date=dates[0], amdt=amdts[0][1] + '/' + amdts[0][2])


def _headed_section(texts, part, profile, nil=False):
    if not isinstance(texts, (list, tuple)) or not 1 <= len(texts) <= MAX_PAGES:
        raise Refusal('not-enr', 'missing or oversized section')
    records = []
    for index, text in enumerate(texts, 1):
        body, record = _headed_page(text, part, index, profile)
        blank = body == ['THIS PAGE IS INTENTIONALLY LEFT BLANK']
        if blank and (index == 1 or index != len(texts)):
            raise Refusal('not-enr', 'blank page is not the final page')
        if nil and not blank and body not in (['NIL'], ['Nil']):
            raise Refusal('not-routes', 'section is not explicitly published NIL')
        records.append(record)
    if 'ENR ' + part + ' ' + _HEAD_PARTS[part] not in ' '.join(texts[0].split()):
        raise Refusal('not-enr', 'first-page English title absent')
    latest = max(records, key=lambda x: x['date'])
    return dict(part=part, pages=len(texts), pageAmendments=records, latest={k: latest[k] for k in ('date','amdt')}, publishedNil=nil)


def _headed_identify(members, profile):
    choice = (profile.get('layout') or {}).get('pointsPart', '4.4')
    if choice == '4.4.1':
        part = '4.4.1'
    elif choice == '4.4':
        part = '4.4'
    else:
        raise Refusal('not-enr', 'unsupported point section')
    expected = set(ROLES.values()) | ({'enr44nil'} if part == '4.4.1' else set())
    if not isinstance(members, dict) or set(members) != expected:
        raise Refusal('not-enr', 'required sections differ')
    info = _headed_section(members['enr44'], part, profile)
    if part == '4.4.1':
        _headed_section(members['enr44nil'], '4.4', profile, nil=True)
    info['routeSections'] = [dict(state='published-NIL', **_headed_section(members[ROLES[p]], p, profile, nil=True)) for p in ('3.1','3.2','3.3')]
    return info


def _headed_read(members, profile):
    info = _headed_identify(members, profile)
    box = (profile.get('layout') or {}).get('bounds')
    if not isinstance(box, list) or len(box) != 4:
        raise Refusal('bad-values', 'point bounds absent')
    registry, nil_roles = PointRegistry(), 0
    for page, original in enumerate(members['enr44'], 1):
        body, record = _headed_page(original, info['part'], page, profile)
        if body == ['THIS PAGE IS INTENTIONALLY LEFT BLANK']:
            continue
        text = '\n'.join(body)
        rows = [r for r in _START.finditer(text) if not _CHART_REFERENCE.fullmatch(r[0].strip())]
        if len(re.findall(r'\b[0-9]{6}[NS]\b', text, re.A)) != len(rows):
            raise Refusal('bad-values', 'position without its own point row')
        for index, row in enumerate(rows):
            stop = rows[index + 1].start() if index + 1 < len(rows) else len(text)
            tail = [x.strip() for x in text[row.end():stop].splitlines() if x.strip()]
            lon = row[3] or (tail.pop(0) if tail else '')
            lat = core.dms(row[2]) if re.fullmatch(r'[0-9]{6}[NS]', row[2], re.A) else None
            lon = core.dms(lon) if re.fullmatch(r'[0-9]{7}[EW]', lon, re.A) else None
            role = _ROLE_CELL.match(tail[0]) if tail else None
            if lat is None or lon is None or not box[0] <= lat <= box[1] or not box[2] <= lon <= box[3] or not role:
                raise Refusal('bad-values', 'coordinates or explicit relevance cell unreadable')
            remarks = '\n'.join(tail).split('\nName-code')[0]
            printed = ([role[1]] if role[1] else []) + re.findall(r'^\(([EXADI]+)\)(?: |$)', remarks, re.M | re.A)
            flags = list(dict.fromkeys(''.join(printed)))
            nil_roles += not flags
            registry.remember(dict(id=row[1],lat=lat,lon=lon,precision=[1,1],remarks=' '.join(remarks.split())[:1000],fraRelevance=flags,page=page))
    if not registry.points or registry.conflicts or len(registry.points) > core.MAX_POINTS:
        raise Refusal('bad-values', 'points absent, conflicting or outside bounds')
    return dict(points=list(registry.points.values()),segments=[],extra=(),stats=dict(points=len(registry.points),unjoined=0,explicit_nil_relevance=nil_roles))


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
    if (profile.get('layout') or {}).get('sectionStyle') == 'headed':
        return _headed_identify(members, profile)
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
    if (profile.get('layout') or {}).get('sectionStyle') == 'headed':
        return _headed_read(members, profile)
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
