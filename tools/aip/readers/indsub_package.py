"""READS: supplied original package member texts and declarative source parameters.
WRITES: none; returns JSON for data/sia/<zone>/<filename>.geojson assembly.

The shared family of inline-point eAIP route tables. The default IndSub grammar
is unchanged; banded-inline and subsection-inline are closed shared variants.

Contract `v1-package` (frame/aerodb/SPEC.md § 5 octies): the reader is given the TEXT of the members that the profile names, by role (`cover`, `gen`, `points`, `routes`), and says what the package holds: `identify(members, profile)` the edition, `read(members, profile)` the points and the legs. The archive, its bounds, the names and the writing of the set are the common part (`aip.package`, `aip.common`, `aip.sets`).

The tables are selected by their class (`ENR_4_4_table`, `ENR_3_2_table`): a page may wrap each table in a one-cell table of its own (the AMDT 12/2026), and a table nested in a selected one stays a cell.

The layout of an ENR 3.2 page of this family: one table a route, its class says the route (`ENR_3_2_<ROUTE>_IndSubTable`); the first row names the route; then, for each point of the route, a row whose first cell holds the point (name, then position: a nested table is a cell, not another row) and, between two points, a row whose `id` ends with the suffix of the profile (`<point>_1_colored`) and whose cells are the facts of the leg: the track(s) and the distance, the vertical limits, the navigation specification, the remarks and the direction columns. What the amendments deleted is not read; a distance that does not agree with the two positions is not a leg; a row with dashes only is a published gap, never a leg inferred.

Everything the layout needs is in the profile: `layout.bounds` (south, north, west, east), `legSuffix`, `columns` (the number of cells of a leg row), `trackColumn`, `bandColumn`, `navColumn`, `remarksColumn`, `pointHeaders` (the ids of the header rows of the table of the points), `directionMode`, `directionLabels` and `directionColumns` (the columns of the direction, as in the families of PDF). No State is named here.
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_indsub_package'], 'note': 'the eAIP packages with one inline-point table per route'}
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import aip_directions as directions  # noqa: E402
import eaip_annexe15 as core  # noqa: E402
from aip.common import MAX_NM, Refusal  # noqa: E402
from aip.html_tables import PointRegistry, Tables, cells, cover_edition, is_id, nm, point_of  # noqa: E402

FAMILY = 'indsub_package'
READING = 5
MAX_PAGES = 64
MAX_MEMBER_CHARS = 8000000
_POS = re.compile(r'\b(\d{6}(?:\.\d+)?[NS])\s*(\d{7}(?:\.\d+)?[EW])\b', re.A)
_TABLE = re.compile(r'ENR_3_2_([A-Z]{1,2}\d{1,4}[A-Z]?)_IndSubTable\Z', re.A)
_LEG = re.compile(r'\b(\d{1,4}(?:\.\d{1,2})?) NM\b', re.A)
_TRACK = re.compile(r'\b(\d{3})°', re.A)
_BAND = re.compile(r'^\s*(FL\s*\d{2,3}|\d{3,5} FT AMSL|UNL)\s+(FL\s*\d{2,3}|\d{3,5} FT AMSL|SFC|GND)')
POINTS_TABLE = ('ENR_4_4_table',)      # the tables are SELECTED by class: the pages of the AMDT 12/2026 wrap every table in a one-cell table (`CenteredTable w90pc …`), which is not the table
ROUTE_TABLE = ('ENR_3_2_table',)
EXTRA = ('nm', 'magTracks', 'navSpec', 'incomplete', 'remarks')


def _layout(profile):
    """The layout of the profile, with every number checked: a profile that does not say it is not read."""
    box = profile.get('layout') or {}
    need = ('bounds', 'legSuffix', 'columns', 'trackColumn', 'bandColumn', 'navColumn', 'remarksColumn')
    if any(k not in box for k in need) or not isinstance(box['bounds'], list) or len(box['bounds']) != 4:
        raise Refusal('not-enr', 'the profile does not say the layout of the tables')
    return box


def _direction(box):
    """The layout of the direction columns for `aip_directions`, or None when the profile says none."""
    if not box.get('directionMode'):
        return None
    labels, columns = box.get('directionLabels') or [], box.get('directionColumns') or []
    if len(labels) != len(columns) or not labels:
        raise Refusal('not-enr', 'the profile gives the direction columns wrongly')
    return {'mode': box['directionMode'], 'columns': dict(zip(labels, columns))}


def identify(members, profile):
    """The edition of the package (`aip.html_tables.cover_edition`): not-enr when the country or the publisher is not printed on the cover or the parts are not the ENR 4.4 and the ENR 3.2, no-amendment when the date or the amendment is unreadable or of another year."""
    if (profile.get('layout') or {}).get('routeLayout') == 'indexed-inline':
        from aip.indexed_inline import identify as identify_indexed
        return identify_indexed(members, profile)
    if (profile.get('layout') or {}).get('routeLayout') == 'subsection-inline':
        from aip.indsub_sections import identify as identify_sections
        return identify_sections(members, profile)
    if (profile.get('layout') or {}).get('routeLayout') == 'banded-inline':
        from aip.banded_route_rows import identify as identify_banded
        return identify_banded(members, profile)
    return cover_edition(members, profile)


def read(members, profile):
    """{ points, segments, extra, stats } of the package; a layout of the profile that does not fit the pages (a column outside the row, an unknown direction mode) is a Refusal `not-enr`, never an error up to the server."""
    try:
        choice = (profile.get('layout') or {}).get('routeLayout', 'indsub')
        if choice == 'indexed-inline':
            from aip.indexed_inline import read as read_indexed
            return read_indexed(members, profile)
        if choice == 'subsection-inline':
            from aip.indsub_sections import read as read_sections
            return read_sections(members, profile)
        if choice == 'banded-inline':
            from aip.banded_route_rows import read as read_banded
            return read_banded(members, profile)
        if choice != 'indsub':
            raise Refusal('bad-values', 'unknown inline table grammar')
        return _read(members, profile)
    except Refusal:
        raise
    except (IndexError, KeyError, TypeError, ValueError):
        raise Refusal('not-enr', 'the layout of the profile does not fit the pages of the package') from None


def _read(members, profile):
    """{ points, segments, extra, stats } of the package: the points of the ENR 4.4, then the legs of the tables of the routes, each leg joined to its two points and kept only if its printed distance agrees with them."""
    box = _layout(profile)
    bounds, suffix, direction = box['bounds'], box['legSuffix'], _direction(box)
    headers = set(box.get('pointHeaders') or [])
    routes = members['routes'] if isinstance(members['routes'], list) else [members['routes']]
    registry, segments, unread, names = PointRegistry(), [], [], set()
    for table in Tables(members['points'], classes=POINTS_TABLE).tables:
        for row in table['rows']:
            values = cells(row)
            if row['attrs'].get('id') in headers or row['deleted'] or len(values) < 2 or not is_id(values[0]):
                continue
            pt = point_of(values[0] + ' ' + values[1], bounds)
            if pt:
                pt['remarks'] = '; '.join(v for v in values[3:] if v)
                registry.remember(pt)
            else:
                unread.append({'point': values[0], 'reason': 'invalid-enr44-point'})
    for page in routes:
        for table in Tables(page, classes=ROUTE_TABLE).tables:
            _route(table, box, suffix, direction, registry, segments, unread, names)
    points, kept = registry.settle(segments)
    return {'points': points, 'segments': kept, 'extra': EXTRA,
            'stats': {'routes': len(names), 'unread': len(unread), 'conflicting_points': len(registry.conflicts), 'precision_reconciled': len(registry.reconciled), 'unjoined': len(unread) + len(segments) - len(kept)}}


def _route(table, box, suffix, direction, registry, segments, unread, names):
    """The legs of ONE route table, appended to `segments`; what is not read is said in `unread`."""
    ids = {m[1] for c in (table['attrs'].get('class') or '').split() if (m := _TABLE.fullmatch(c))}
    if len(ids) != 1:
        unread.append({'reason': 'route-table-identity'})
        return
    route = ids.pop()
    names.add(route)
    prev = pending = None
    heading = False
    for row in table['rows']:
        if row['deleted']:
            continue
        values = cells(row)
        if not values:
            continue
        if values[0] == route:
            heading = True
            continue
        if not heading:
            continue
        rid = row['attrs'].get('id') or ''
        if is_id(rid) or re.match(r'^[▲∆Δ](?:\s|$)', values[0]) or _POS.search(values[0]):
            pt = point_of(values[0], box['bounds'])
            registry.remember(pt)
            if prev and pt and pending and pending.get('unread'):
                unread.append({'route': route, 'a': prev['id'], 'b': pt['id'], 'reason': pending['unread']})
            elif prev and pt and pending:
                if prev['id'] != pt['id'] and abs(nm(prev, pt) - pending['nm']) <= max(.25, pending['nm'] * .02):
                    segments.append(dict(pending, route=route, a=prev, b=pt))
                else:
                    unread.append({'route': route, 'a': prev['id'], 'b': pt['id'], 'reason': 'unmatched-distance'})
            elif prev or pt is None:
                unread.append({'route': route, 'point': rid, 'reason': 'invalid-point-or-missing-leg'})
            prev, pending = pt, None
        elif rid.endswith(suffix):
            pending = None
            if prev is None or len(values) != box['columns'] or rid[:-len(suffix)] != prev['id']:
                unread.append({'route': route, 'reason': 'leg-shape'})
                continue
            pending = _leg(values, box, direction)
    if not heading:
        unread.append({'route': route, 'reason': 'route-heading-unread'})


def _leg(values, box, direction):
    """The facts of a leg row, or `{'unread': reason}` when its distance or its tracks are not those of a leg (a published gap, an invalid number)."""
    distance = _LEG.search(values[box['trackColumn']])
    tracks = [int(t) for t in _TRACK.findall(values[box['trackColumn']])]
    limits = _BAND.match(values[box['bandColumn']])
    lo, up = (core.level_ft(limits[2]), core.level_ft(limits[1])) if limits else (None, None)
    if lo is None or up is None or lo > up:
        lo, up = None, None
    miles = float(distance[1]) if distance else None
    if miles is None or not 0 < miles <= MAX_NM or not tracks or len(tracks) > 2 or any(t > 360 for t in tracks):
        return {'unread': 'published-discontinuity' if all(v in ('', '-', '- -') for v in values) else 'invalid-track-distance'}
    leg = {'nm': miles, 'lower': lo, 'upper': up, 'magTracks': tracks, 'navSpec': values[box['navColumn']], 'incomplete': ['direction', 'availability'] + (['vertical-limits'] if lo is None else []), 'remarks': values[box['remarksColumn']]}
    if direction:
        directions.apply(leg, directions.columns(values, direction))
    return leg

