"""THE MODEL READER of the contract (frame/aerodb/SPEC.md § 5 octies): a family of an INVENTED layout, as short as a real one can be, that the cases of the contract run on. Copy it to start a reader; delete what the layout does not need.

The layout (invented, one table per route, page text as the child of `pdf_guard` gives it):

    <PUBLISHER> AIP <COUNTRY>            (the first lines of the first page say the State: a document of another State is refused)
    ENR 3.2 - <page>                     (the part, the number of the page)
    AMDT <nn>/<yy> <dd> <MON> <yy>       (the amendment and its date, on every page)
    Z1                                   (the designator of a route, alone on its line)
    ABCDE 450000N 0100000E               (a point: five letters, latitude, longitude)
    000°/180° 1.0 NM FL100 FL200         (the leg to the next point: track / reverse track, distance, lower and upper limits)
    FGHIJ 450100N 0100000E

What a reader MUST do (the contract) is in the three functions below; what it MUST NOT do is in `aip/common.py` (no file, no network, no process, no `eval`, no test on which source it serves). The numbers that a State needs (a window of latitudes and longitudes where its points can be) come from the `layout` of its profile, never from a constant here.
"""

DECLARATION = {'contract': 'v1'}
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from aip.common import MAX_NM, Refusal, lines_of  # noqa: E402
import eaip_annexe15 as core  # noqa: E402

FAMILY = 'model'
MAX_PAGES = 200
_HEAD = re.compile(r'ENR (3\.[123]) - (\d{1,3})\Z', re.A)
_AMDT = re.compile(r'AMDT (\d{2})/(\d{2}) (\d{2}) ([A-Z]{3}) (\d{2})\Z', re.A)
_ROUTE = re.compile(r'[A-Z]{1,2}\d{1,4}[A-Z]?\Z', re.A)
_POINT = re.compile(r'([A-Z]{5}) (\d{6}[NS]) (\d{7}[EW])\Z', re.A)
_LEVEL = r'(FL\d{2,3}|\d{3,5} FT|UNL|SFC|GND)'
_LEG = re.compile(r'(\d{3})°/(\d{3})° (\d{1,4}(?:\.\d{1,2})?) NM ' + _LEVEL + ' ' + _LEVEL + r'\Z', re.A)


def identify(texts, profile):
    """{ part, pages, amendments: [{ page, date, amdt }], latest: { date, amdt } } of a document, or a Refusal: not-enr (the State or the heading is not the one printed on every page), no-amendment (a page without its date)."""
    country = str(profile['country']).upper()
    part, amendments = None, []
    for number, text in enumerate(texts, 1):
        lines = lines_of(text)
        if not any(country in line.upper() and 'AIP' in line.upper() for line in lines[:3]):
            raise Refusal('not-enr', f'page {number}: the State printed is not {profile["country"]}')
        head = next((m for line in lines[:6] if (m := _HEAD.fullmatch(line))), None)
        if not head or (part and head[1] != part):
            raise Refusal('not-enr', f'page {number}: another part of the ENR, or no heading')
        part = head[1]
        a = next((m for line in lines[:8] if (m := _AMDT.fullmatch(line))), None)
        iso = core.date_of(a[3], a[4], 2000 + int(a[5])) if a else None
        if not iso:
            raise Refusal('no-amendment', f'page {number}: the amendment and its date are unreadable')
        amendments.append({'page': number, 'date': iso, 'amdt': f'{a[1]}/{2000 + int(a[2])}'})
    latest = max(amendments, key=lambda x: (x['date'], x['amdt']))
    return {'part': part, 'pages': len(texts), 'amendments': amendments, 'latest': {'date': latest['date'], 'amdt': latest['amdt']}}


def _nm(a, b):
    p, q = math.radians(a['lat']), math.radians(b['lat'])
    v = math.sin((q - p) / 2) ** 2 + math.cos(p) * math.cos(q) * math.sin(math.radians(b['lon'] - a['lon']) / 2) ** 2
    return 3440.065 * 2 * math.asin(min(1, math.sqrt(v)))


def read(texts, profile):
    """{ points, segments, stats } of the pages: a leg is emitted ONLY with its own printed track and distance and two consecutive valid points whose distance agrees with the printed one (2 % or a quarter of a mile); anything else is COUNTED in `stats`, never bridged into a shortcut."""
    window = profile.get('layout') or {}
    south, north, west, east = (window.get('bounds') or [-90, 90, -180, 180])[:4]
    points, segments, bad, unjoined = {}, [], 0, 0
    for page, text in enumerate(texts, 1):
        route, last, leg = None, None, None
        for line in lines_of(text):
            if _ROUTE.fullmatch(line):
                route, last, leg = line, None, None
                continue
            m = _POINT.fullmatch(line)
            if m and route:
                lat, lon = core.dms(m[2]), core.dms(m[3])
                here = {'id': m[1], 'lat': lat, 'lon': lon} if lat is not None and lon is not None and south <= lat <= north and west <= lon <= east else None
                if here:
                    old = points.get(here['id'])
                    if old and (old['lat'], old['lon']) != (here['lat'], here['lon']):
                        bad += 1
                        here = None
                    else:
                        points.setdefault(here['id'], here)
                if last and leg and here:
                    nm, trk = float(leg[3]), int(leg[1])
                    if 0 < nm <= MAX_NM and trk <= 360 and abs(_nm(last, here) - nm) <= max(.25, nm * .02):
                        lo, up = core.level_ft(leg[4]), core.level_ft(leg[5])
                        segments.append({'route': route, 'a': last, 'b': here, 'nm': nm, 'trk': trk, 'page': page, 'lower': lo, 'upper': up})
                    else:
                        bad += 1
                elif last and leg:
                    unjoined += 1
                last, leg = here, None
                continue
            m = _LEG.fullmatch(line)
            if m and route:
                leg = m
    return {'points': list(points.values()), 'segments': segments, 'extra': ('nm', 'trk', 'page'), 'stats': {'bad_legs': bad, 'unjoined': unjoined}}
