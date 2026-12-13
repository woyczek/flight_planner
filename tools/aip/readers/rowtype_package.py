"""The family of the eAIP pages whose rows say their TYPE in an attribute (`row_type`): Norway (SOG-0744, lot C).

Contract `v1-package` (frame/aerodb/SPEC.md § 5 octies): the reader is given the TEXT of the members that the profile names, by role (`cover`, `gen`, `points`, `routes`), and says what they hold: `identify(members, profile)` the edition, `read(members, profile)` the points and the legs. Whether the pages come from a deposited package or from the site of the publisher (`aip.site_fetch`) is not the reader's business.

The layout of an ENR 3.2 page of this family: a row `row_type="ROUTE"` names the route (« L901 (RNAV) »); the rows `1_START`, `1`, `1_END` are the points of the route (the row carries the route in `RD`: a point of another route is not joined), and between two points a row `2` is the leg: its own cell of class `Geo` is the DISTANCE (the other numbers of the row, hidden database values included, are never read as a length), the limits are in a cell that the page makes span the rows of several legs (`rowspan`, expanded ONLY where the page bounds it: a blank cell never inherits an expired span), the direction is in the two series columns. What an amendment deleted and what is hidden is not read. A distance that does not agree with the two positions is not a leg.

The layout needs only the profile (`layout.bounds`, `directionMode`, `directionLabels`, `directionColumns`, `continueUnbordered`); the names of the attributes and the patterns of the groups are CODE here (a profile carries no free pattern).
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_rowtype_package'], 'note': 'the eAIP pages whose rows say their type in an attribute (Norway, SOG-0744 lot C)'}
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import aip_directions as directions  # noqa: E402
import eaip_annexe15 as core  # noqa: E402
from aip.common import MAX_NM, Refusal  # noqa: E402
from aip.html_tables import PointRegistry, Tables, cell_text, cells, cover_edition, grid, is_id, nm  # noqa: E402

FAMILY = 'rowtype_package'
MAX_MEMBER_CHARS = 8000000
_POS = re.compile(r'\b(\d{6}(?:\.\d+)?[NS])\s+(\d{7}(?:\.\d+)?[EW])\b', re.A)
_ROUTE = re.compile(r'([A-Z]{1,2}\d{1,4}[A-Z]?)\s+\((RNAV|RNP)(?:\s+[^)]*)?\)\Z', re.A)
_DISTANCE = re.compile(r'\d{1,4}(?:\.\d{1,2})?\Z', re.A)
_UP = re.compile(r'Upper limit:\s*(FL\s*\d{2,3}|\d{3,5}\s*FT(?:\s+AMSL)?|UNL)\b', re.A | re.I)
_LO = re.compile(r'Lower limit:\s*(FL\s*\d{2,3}|\d{3,5}\s*FT(?:\s+AMSL)?|SFC|GND)\b', re.A | re.I)
_BEACON = re.compile(r'\(([A-Z0-9]{2,5})\)\s*$', re.A)
_BEACON_NAMED = re.compile(r'.+\b(?:D?VOR(?:/DME)?|NDB|DME)\s+([A-Z0-9]{2,5})\Z', re.A)
_FIX = re.compile(r'([A-Z][A-Z0-9]{1,5})(?:\s+\((?:FIR|UIR|FIR/UIR) BDRY\))?\Z', re.A)
EXTRA = ('nm', 'incomplete', 'remarks')
GROUPS = {'group_attribute': 'tgpostprocessinfo', 'group_pattern': r'DIR_SEG_\d+', 'scope_attribute': 'row_type', 'scope_value': 'ROUTE', 'scope_pattern': _ROUTE.pattern}


def _layout(profile):
    """The layout of the profile, checked: bounds and the two direction columns are the whole of what the page needs."""
    box = profile.get('layout') or {}
    labels, columns = box.get('directionLabels') or [], box.get('directionColumns') or []
    if not isinstance(box.get('bounds'), list) or len(box['bounds']) != 4 or not box.get('directionMode') or len(labels) != len(columns) or not labels:
        raise Refusal('not-enr', 'the profile does not say the layout of the tables')
    return box, {'mode': box['directionMode'], 'columns': dict(zip(labels, columns)), 'continue_unbordered': bool(box.get('continueUnbordered')), **GROUPS}


def identify(members, profile):
    """The edition of the package or of the pages (`aip.html_tables.cover_edition`)."""
    return cover_edition(members, profile)


def _point(text, bounds, pid=None):
    """`{ id, lat, lon, precision, remarks }` of a point written in `text`: the identifier is the `pid` given (the row of the ENR 4.4), the code in brackets, the code after a « VOR/DME » or the fix itself; None when the position or the identifier is not one or the position is outside `bounds`."""
    m = _POS.search(text)
    if not m:
        return None
    name = text[:m.start()].strip(' △▲?')
    beacon = _BEACON.search(name) or _BEACON_NAMED.fullmatch(name)
    fix = _FIX.fullmatch(name)
    pid = pid or (beacon[1] if beacon and beacon[1] not in ('FIR', 'UIR') else fix[1] if fix else None)
    lat, lon = core.dms(m[1]), core.dms(m[2])
    if not pid or not is_id(pid) or lat is None or lon is None or not (bounds[0] <= lat <= bounds[1] and bounds[2] <= lon <= bounds[3]):
        return None
    return {'id': pid, 'lat': lat, 'lon': lon, 'precision': [10 ** (-len(x.split('.')[1][:-1])) if '.' in x else 1 for x in m.groups()], 'remarks': 'FIR BDRY' if 'FIR BDRY' in name else ''}


def read(members, profile):
    """{ points, segments, extra, stats } of the pages; a layout of the profile that does not fit them (a span outside the bounds, a column outside the row) is a Refusal `not-enr`, never an error up to the server."""
    try:
        return _read(members, profile)
    except Refusal:
        raise
    except (IndexError, KeyError, TypeError, ValueError):
        raise Refusal('not-enr', 'the layout of the profile does not fit the pages') from None


def _read(members, profile):
    box, layout = _layout(profile)
    bounds = box['bounds']
    routes = members['routes'] if isinstance(members['routes'], list) else [members['routes']]
    registry, segments, unread, names = PointRegistry(), [], [], set()
    for table in Tables(members['points'], classes=('ENR-table',)).tables:
        for row in table['rows']:
            values = cells(row)
            if row['deleted'] or len(values) < 2 or not is_id(values[0]):
                continue
            pt = _point(values[0] + ' ' + values[1], bounds, values[0])
            if pt:
                pt['remarks'] = values[3] if len(values) > 3 else ''
                registry.remember(pt)
            else:
                unread.append({'point': values[0], 'reason': 'invalid-enr44-point'})
    for page in routes:
        for table in Tables(page).tables:
            _table(table, bounds, layout, registry, segments, unread, names)
    points, kept = registry.settle(segments)
    return {'points': points, 'segments': kept, 'extra': EXTRA,
            'stats': {'routes': len(names), 'unread': len(unread), 'conflicting_points': len(registry.conflicts), 'precision_reconciled': len(registry.reconciled), 'unjoined': len(unread) + len(segments) - len(kept)}}


def _table(table, bounds, layout, registry, segments, unread, names):
    """The legs of ONE table, appended to `segments`; what is not read is said in `unread`."""
    route = prev = pending = context = None
    expanded_rows = list(grid(table['rows'], reset=lambda r: r['attrs'].get('row_type') == 'ROUTE'))
    groups = directions.html_groups(expanded_rows, layout)
    for row, expanded in expanded_rows:
        if row['deleted']:
            continue
        kind = row['attrs'].get('row_type') or ''
        values = cells(row)
        if kind == 'ROUTE':
            m = _ROUTE.fullmatch(values[0]) if values else None
            route, prev, pending, context = (m[1] if m else None), None, None, None
            if route:
                names.add(route)
            else:
                unread.append({'reason': 'route-heading-unread'})
        elif kind in ('1_START', '1', '1_END'):
            if not route or (row['attrs'].get('rd') or row['attrs'].get('RD')) != route:
                prev = pending = None
                unread.append({'reason': 'point-route-mismatch'})
                continue
            pt = _point(values[1], bounds) if len(values) > 1 else None
            registry.remember(pt)
            if prev and pt and pending and pending.get('unread'):
                unread.append({'route': route, 'a': prev['id'], 'b': pt['id'], 'reason': pending['unread']})
            elif prev and pt and pending:
                if prev['id'] != pt['id'] and abs(nm(prev, pt) - pending['nm']) <= max(.25, pending['nm'] * .02):
                    segments.append(dict(pending, route=route, a=prev, b=pt))
                else:
                    unread.append({'route': route, 'a': prev['id'], 'b': pt['id'], 'reason': 'unmatched-distance'})
            elif prev is not None or pt is None:
                unread.append({'route': route, 'reason': 'unread-point-or-leg'})
            prev, pending = pt, None
        elif kind == '2' and route and prev:
            own = [c for c in row['cells'] if 'Geo' in (c['attrs'].get('class') or '').split()]
            distance = cell_text(own[0]) if len(own) == 1 else ''
            if not _DISTANCE.fullmatch(distance) or not 0 < float(distance) <= MAX_NM:
                pending = {'unread': 'unread-distance'}
                continue
            text = ' '.join(cell_text(c) for c in {id(c): c for c in expanded if c is not None}.values())
            up, lo = _UP.search(text), _LO.search(text)
            lower, upper = (core.level_ft(lo[1].upper()) if lo else None), (core.level_ft(up[1].upper()) if up else None)
            if lower is None or upper is None or lower > upper:
                lower = upper = None
            pending = {'nm': float(distance), 'lower': lower, 'upper': upper, 'remarks': text[:4000],
                       'incomplete': ['direction', 'availability', 'aircraft-eligibility', 'magnetic-track'] + (['vertical-limits'] if lower is None else [])}
            facts = directions.html_cells(expanded, layout, context)
            ids = {expanded[i]['attrs'].get(layout['group_attribute']) for i in layout['columns'].values() if i < len(expanded) and expanded[i] is not None}
            if len(ids) == 1:
                facts = groups.get((route, next(iter(ids))), facts)
            directions.apply(pending, facts)
            context = facts
