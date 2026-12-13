"""Detached route headings and separate point/leg rows, contract v1-package.

The reader consumes bounded HTML texts only. A route heading is its own type-1
row; type-2 points alternate with type-3 legs. Distance belongs to the leg's own
cell. No blank cell inherits permission, altitude or distance. Printed courses
are absent in this family and remain explicitly unread. VFR sections are outside
this profile; FRA remarks remain point remarks, never generated DCT links.
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_detached_package']}
import math
import re

import aip_directions as directions
import eaip_annexe15 as core
from aip.common import MAX_NM, Refusal
from aip.html_tables import Tables, PointRegistry, cells, point_of, is_id, nm, cover_edition

FAMILY = 'detached_package'
MAX_MEMBER_CHARS = 8000000
_ROUTE = re.compile(r'^([A-Z]{1,2}[0-9]{1,4}[A-Z]?)$')
_ROW = re.compile(r'^Table-row-type-([123])$')
_DISTANCE = re.compile(r'^([0-9]{1,4}(?:\.[0-9]{1,2})?)(?: NM)?$')
_BAND = re.compile(r'^(FL [0-9]{2,3}|[0-9]{3,5} ft AMSL|UNL) (FL [0-9]{2,3}|[0-9]{3,5} ft AMSL|SFC|GND)$', re.I)
EXTRA = ('nm', 'incomplete', 'remarks')


def identify(members, profile):
    return cover_edition(members, profile)


def _layout(profile):
    box = profile.get('layout') or {}
    bounds = box.get('bounds')
    cols = box.get('directionColumns')
    if (not isinstance(bounds, list) or len(bounds) != 4
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in bounds)
            or not -90 <= bounds[0] < bounds[1] <= 90 or not -180 <= bounds[2] < bounds[3] <= 180
            or not isinstance(cols, list) or len(cols) != 2 or cols[0] == cols[1]
            or any(type(v) is not int or not 0 <= v < 8 for v in cols)
            or any(type(box.get(k)) is not int or not 0 <= box[k] < 8 for k in ('distanceColumn', 'bandColumn'))):
        raise Refusal('bad-values', 'missing or invalid detached table layout')
    return box


def _kind(row):
    found = [m[1] for token in row['attrs'].get('class', '').split() if (m := _ROW.fullmatch(token))]
    return found[0] if len(found) == 1 else None


def _shape(row, leg=False):
    """No silent inheritance from a merged row or an unsupported column span."""
    for i, cell in enumerate(row['cells']):
        attrs = cell['attrs']
        if attrs.get('rowspan', '1') != '1':
            return False
        if leg and attrs.get('colspan', '1') != ('2' if i == 0 else '1'):
            return False
    return True


def read(members, profile):
    box = _layout(profile)
    pages = members.get('routes')
    pages = [pages] if isinstance(pages, str) else pages
    if (not isinstance(members.get('points'), str) or not isinstance(pages, list) or not pages
            or len(pages) > 64 or any(not isinstance(p, str) or len(p) > MAX_MEMBER_CHARS for p in pages)
            or len(members['points']) > MAX_MEMBER_CHARS
            or sum(map(len, pages)) + len(members['points']) > 64 * 1024 * 1024):
        raise Refusal('bad-values', 'invalid or oversized table members')
    registry, segments, names = PointRegistry(), [], set()
    unread = 0
    for table in Tables(members['points'], classes=('ENR-table',)).tables:
        for row in table['rows']:
            v = cells(row)
            if row['deleted'] or len(v) < 2 or not is_id(v[0]):
                continue
            pt = point_of(v[0] + ' ' + v[1], box['bounds']) if _shape(row) else None
            if pt:
                pt['remarks'] = '; '.join(v[3:])
                registry.remember(pt)
            else:
                unread += 1
    for page in pages:
        for table in Tables(page, classes=('ENR-table',)).tables:
            route = prev = pending = None
            remarks_of = {}      # ONE string per distinct text of remarks in a table: equal legs share it, a distinct text costs the bytes of the input
            notes = ' '.join(' '.join(cells(r)) for r in table['rows'] if _kind(r) is None)[:4000]
            for row in table['rows']:
                if row['deleted']:
                    continue
                v, kind = cells(row), _kind(row)
                heading = _ROUTE.fullmatch(v[0]) if v else None
                if kind == '1':
                    route, prev, pending = (heading[1] if heading else None), None, None
                    if route:
                        names.add(route)
                elif kind == '2' and route:
                    pt = point_of(v[1] + ' ' + v[2], box['bounds']) if len(v) >= 3 and _shape(row) else None
                    registry.remember(pt)
                    if pt and prev and pending:
                        if prev['id'] != pt['id'] and abs(nm(prev, pt) - pending['nm']) <= max(.25, pending['nm'] * .02):
                            segments.append(dict(pending, route=route, a=prev, b=pt))
                            if len(segments) > core.MAX_SEGMENTS:      # an untrusted package: refuse at the bound, not after the whole page is held
                                raise Refusal('bad-values', 'too many legs')
                        else:
                            unread += 1
                    elif prev is not None or pt is None:
                        unread += 1
                    prev, pending = pt, None
                elif kind == '3' and route:
                    if pending is not None:
                        prev = None
                    pending = None
                    distance = _DISTANCE.fullmatch(v[box['distanceColumn']]) if len(v) == 8 and _shape(row, leg=True) else None
                    if not prev or not distance or not 0 < float(distance[1]) <= MAX_NM:
                        unread += 1
                        continue
                    band = _BAND.fullmatch(v[box['bandColumn']])
                    lower, upper = (core.level_ft(band[2].upper()), core.level_ft(band[1].upper())) if band else (None, None)
                    if lower is None or upper is None or lower > upper:
                        lower = upper = None
                    tail = ' '.join(v[7:])
                    if tail not in remarks_of:
                        remarks_of[tail] = (tail + ' ' + notes).strip()[:4000]
                    pending = dict(nm=float(distance[1]), lower=lower, upper=upper,
                                   remarks=remarks_of[tail],
                                   incomplete=['track', 'availability', 'aircraft-eligibility'] + (['vertical-limits'] if lower is None else []))
                    facts = directions.columns(v, {'mode': 'series-by-direction', 'columns': dict(zip(('F', 'B'), box['directionColumns']))})
                    directions.apply(pending, facts)
                elif route:
                    prev = pending = None
                    unread += 1
            if pending is not None:
                unread += 1
    points, kept = registry.settle(segments)
    return dict(points=points, segments=kept, extra=EXTRA,
                stats=dict(routes=len(names), unread=unread, unjoined=unread + len(segments) - len(kept),
                           conflicting_points=len(registry.conflicts), direction_unknown=sum(s.get('dir') not in ('F', 'B', 'FB') for s in kept),
                           track_unread=len(kept), availability_unread=len(kept)))
