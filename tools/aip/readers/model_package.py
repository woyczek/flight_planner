"""THE MODEL reader of the family PACKAGE (contract `v1-package`, frame/aerodb/SPEC.md § 5 octies): an eAIP package of an INVENTED layout. Copy it to start a reader of a package; delete what the layout does not need.

The reader is given the TEXTS of the members that the profile names, by role (`aip.package.read_members` read the archive: it never opens a file), and exposes the same three things as a reader of pages:

- `FAMILY` (its module name and its key in the table), `MAX_MEMBER_CHARS` (the longest text of a member it takes, at most 8 000 000);
- `identify(members, profile)` → `{ latest: { date, amdt }, pages }`: the edition, from the member `cover` (« AMDT 05/26 EFFECTIVE 12 NOV 26 », « XLAND » printed on it: another State is refused);
- `read(members, profile)` → `{ points, segments, extra, stats }`: the points from the member `points` (rows of a table: identifier, latitude, longitude) and the legs from the members `routes` (rows: route, from, to, distance, lower, upper), a leg being emitted ONLY if its two points are known and the geodesic distance agrees with the printed one (2 % or a quarter of a mile).

The layout (invented): `cover` has `<p>` lines; `points` and `routes` have tables. The tables are read by `aip.package.rows_of` (the standard HTML parser): a reader never runs a pattern on a page and never reads `profile['id']`, `['zone']` or `['reader']`.
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_package'], 'note': 'the MODEL reader of the family PACKAGE (an eAIP package of an invented layout)'}
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from aip.common import MAX_NM, Refusal, lines_of  # noqa: E402
from aip.package import rows_of, text_of  # noqa: E402
import eaip_annexe15 as core  # noqa: E402

FAMILY = 'model_package'
MAX_MEMBER_CHARS = 8000000
_AMDT = re.compile(r'AMDT (\d{2})/(\d{2}) EFFECTIVE (\d{2}) ([A-Z]{3}) (\d{2})\Z', re.A)
_ID = re.compile(r'[A-Z]{5}\Z', re.A)
_ROUTE = re.compile(r'[A-Z]{1,2}\d{1,4}[A-Z]?\Z', re.A)
_NUM = re.compile(r'\d{1,4}(?:\.\d{1,2})?\Z', re.A)


def identify(members, profile):
    """The edition of the package, or Refusal: not-enr (the State of the cover is not `profile['country']`, no cover), no-amendment (no readable date)."""
    cover = members.get('cover')
    if not isinstance(cover, str):
        raise Refusal('not-enr', 'the package has no cover member')
    lines = lines_of(text_of(cover))
    if not any(str(profile['country']).upper() in line.upper() and 'AIP' in line.upper() for line in lines[:6]):
        raise Refusal('not-enr', f'the cover does not print {profile["country"]}')
    a = next((m for line in lines[:12] if (m := _AMDT.fullmatch(line))), None)
    iso = core.date_of(a[3], a[4], 2000 + int(a[5])) if a else None
    if not iso:
        raise Refusal('no-amendment', 'the amendment and its date are unreadable')
    return {'latest': {'date': iso, 'amdt': f'{a[1]}/{2000 + int(a[2])}'}, 'pages': len(members)}


def read(members, profile):
    """{ points, segments, extra, stats }: the points of the table `points`, the legs of the tables `routes`."""
    box = (profile.get('layout') or {}).get('bounds') or [-90, 90, -180, 180]
    south, north, west, east = box[:4]
    points, bad = {}, 0
    for row in rows_of(members.get('points', '')):
        if len(row) >= 3 and _ID.fullmatch(row[0]):
            lat, lon = core.dms(row[1].replace(' ', '')), core.dms(row[2].replace(' ', ''))
            if lat is not None and lon is not None and south <= lat <= north and west <= lon <= east:
                points.setdefault(row[0], {'id': row[0], 'lat': lat, 'lon': lon})
            else:
                bad += 1
    pages = members.get('routes', [])
    segments, unjoined = [], 0
    for number, page in enumerate(pages if isinstance(pages, list) else [pages], 1):
        for row in rows_of(page):
            if len(row) < 6 or not _ROUTE.fullmatch(row[0]):
                continue
            a, b = points.get(row[1]), points.get(row[2])
            if not (a and b and _NUM.fullmatch(row[3])):
                unjoined += 1
                continue
            nm = float(row[3])
            if not 0 < nm <= MAX_NM or abs(_nm(a, b) - nm) > max(.25, nm * .02):
                bad += 1
                continue
            segments.append({'route': row[0], 'a': a, 'b': b, 'nm': nm, 'trk': 0, 'page': number, 'lower': core.level_ft(row[4]), 'upper': core.level_ft(row[5])})
    return {'points': list(points.values()), 'segments': segments, 'extra': ('nm', 'trk', 'page'), 'stats': {'bad_rows': bad, 'unjoined': unjoined}}


def _nm(a, b):
    p, q = math.radians(a['lat']), math.radians(b['lat'])
    v = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b['lon'] - a['lon']) / 2) ** 2
    return 3440.065 * 2 * math.asin(min(1, math.sqrt(v)))
