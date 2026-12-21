"""READS: supplied original package member texts and explicit layout parameters.
WRITES: none; returns JSON for data/sia/<zone>/<filename>.geojson assembly.

The family of the eAIP packages in the layout « Table-row-type » of the ENR 3.x: Estonia (SOG-0743, lot B).

Contract `v1-package` (frame/aerodb/SPEC.md § 5 octies): the reader is given the TEXT of the members that the profile names, by role (`cover`, `gen`, `points`, `routes`), and says what the package holds: `identify(members, profile)` the edition, `read(members, profile)` the points and the legs. The archive, its bounds, the names and the writing of the set are the common part.

The layout of an ENR 3.x page of this family: the tables have the class `ENR-table`; their rows have the class `Table-row-type-N`. A row of the type chosen by the profile (`headingRow`) and written « ROUTE (RNAV …) » opens a route; a row of type 2 is a point of the route (name and position in the same cell when `inline` is true, in the next cell otherwise); a row of type 3 between two points is the leg: the distance, the vertical limits, the true tracks printed as `123°` (when `trueTracks` is true) and the direction columns of the profile. The points of the ENR 4.4 are the rows whose first cell is an identifier. What the amendments deleted is not read; a distance that does not agree with the two positions is not a leg; a leg with no distance is a published gap, never inferred.

Everything the layout needs is in the profile (`layout.bounds`, `headingRow`, `inline`, `trueTracks`, `directionMode`, `directionLabels`, `directionColumns`). No State is named here.
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_annex_package'], 'note': 'the eAIP packages in the layout « Table-row-type » (Estonia, SOG-0743 lot B)'}
import os
import json
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import aip_directions as directions  # noqa: E402
import eaip_annexe15 as core  # noqa: E402
from aip.common import MAX_NM, Refusal  # noqa: E402
from aip.html_tables import PointRegistry, Tables, cells, cover_edition, is_id, nm, point_of  # noqa: E402

FAMILY = 'annex_package'
READING = 10
MAX_PAGES = 64
MAX_MEMBER_CHARS = 8000000
_HEADING = re.compile(r'([A-Z]{1,2}\d{1,4}[A-Z]?)\s*\((?:RNAV|RNP)[^)]*\)', re.A)
_ROW = re.compile(r'\bTable-row-type-(\d)\b', re.A)
_DISTANCE = re.compile(r'(\d{1,4}(?:\.\d{1,2})?)(?:\s*NM)?\Z', re.A)
_BAND = re.compile(r'^\s*(FL\s*\d{2,3}|\d{3,5}\s*FT(?:\s*AMSL)?|UNL)\s+(FL\s*\d{2,3}|\d{3,5}\s*FT(?:\s*AMSL)?|SFC|GND)', re.A | re.I)
_SLASH_BAND = re.compile(r'^\s*(FL\s*[0-9]{2,3}|[0-9]{3,5}\s*FT(?:\s*AMSL)?|UNL)\s*/\s*(FL\s*[0-9]{2,3}|[0-9]{3,5}\s*FT(?:\s*AMSL)?|SFC|GND)(?![A-Za-z0-9])', re.A | re.I)
_TRACK = re.compile(r'(\d{3})°', re.A)
EXTRA = ('nm', 'trueTracks', 'incomplete', 'remarks')
MAX_MIXED_JSON = 16000000
_BARE = re.compile(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]?', re.A)
_ALT_BAND = re.compile(r'^(FL *[0-9]{2,3}|[0-9]{3,5} *FT (?:ALT|AMSL)|UNL) +(FL *[0-9]{2,3}|[0-9]{3,5} *FT (?:ALT|AMSL)|SFC|GND)$', re.A | re.I)


def _layout(profile):
    """The layout of the profile, checked: a profile that does not say it is not read."""
    box = profile.get('layout') or {}
    if box.get('routeTitles','standard') not in ('standard','numeric-suffix') or box.get('pointNames','standard') not in ('standard','spaced-code-boundary'):
        raise Refusal('bad-values','closed title and point grammar required')
    if box.get('routeTitles')=='numeric-suffix' and box.get('routeLayout')!='mixed-enroute':raise Refusal('bad-values','numeric titles require mixed Annex layout')
    if not isinstance(box.get('bounds'), list) or len(box['bounds']) != 4 or not isinstance(box.get('headingRow'), int):
        raise Refusal('not-enr', 'the profile does not say the layout of the tables')
    if box.get('routeLayout', 'rnav') not in ('rnav', 'mixed-enroute', 'metric-nine', 'grouped-annex', 'published-columns'):
        raise Refusal('bad-values', 'unknown Annex route layout')
    if box.get('routeLayout') == 'metric-nine' and (box.get('directionMode') != 'series-by-direction'
            or box.get('directionLabels') != ['F','B'] or box.get('directionColumns') != [6,7]):
        raise Refusal('bad-values', 'metric direction declaration differs from physical cells')
    if type(box.get('blockSeparators', False)) is not bool:
        raise Refusal('bad-values', 'unknown block separator grammar')
    if box.get('bandSeparator', 'space') not in ('space', 'slash'):
        raise Refusal('bad-values', 'unknown vertical separator grammar')
    if box.get('distanceUnit','cell-nm') not in ('cell-nm','rnav-header-nm') or box.get('distanceUnit')=='rnav-header-nm' and box.get('routeLayout')!='grouped-annex':
        raise Refusal('bad-values','closed distance-unit proof required')
    if box.get('routeLayout') == 'grouped-annex' and (box.get('headingRow') != 1 or box.get('inline') is not False or box.get('trueTracks') is not False or box.get('directionMode') != 'series-by-direction' or box.get('directionLabels') != ['F','B'] or box.get('directionColumns') != [4,5]):
        raise Refusal('bad-values', 'grouped physical columns differ')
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
    """The edition of the package (`aip.html_tables.cover_edition`): not-enr when the country or the publisher is not printed on the cover or the parts are not the ENR 4.4 and the ENR of the profile, no-amendment when the date or the amendment is unreadable or of another year."""
    if (profile.get('layout') or {}).get('routeLayout')=='published-columns':
        from aip.published_columns import identify as identify_columns
        return identify_columns(members,profile)
    style = (profile.get('layout') or {}).get('coverStyle', 'full-year')
    if style in ('scoped-short','dated-amendment'):
        from aip.scoped_annex import identify as scoped_identity
        return scoped_identity(members, profile)
    if style == 'full-year-parts':
        from aip.paired_cover import full_year_parts
        return full_year_parts(members, profile)
    if style == 'gen-amendment':
        from aip.paired_cover import metadata_edition
        return metadata_edition(members, profile)
    if style != 'full-year':
        raise Refusal('bad-values', 'unknown annex cover grammar')
    return cover_edition(members, profile)


def read(members, profile):
    """{ points, segments, extra, stats } of the package; a layout of the profile that does not fit the pages (a column outside the row, an unknown direction mode) is a Refusal `not-enr`, never an error up to the server."""
    try:
        return _read(members, profile)
    except Refusal:
        raise
    except (IndexError, KeyError, TypeError, ValueError):
        raise Refusal('not-enr', 'the layout of the profile does not fit the pages of the package') from None


def _read(members, profile):
    """{ points, segments, extra, stats } of the package: the points of the ENR 4.4, then the legs of the routes, each leg joined to its two points and kept only if its printed distance agrees with them."""
    box = _layout(profile)
    if box.get('routeLayout')=='published-columns':
        from aip.published_columns import read as read_columns
        return read_columns(members,profile)
    bounds, direction = box['bounds'], _direction(box)
    if box.get('routeLayout') == 'grouped-annex':
        identify(members, profile)
    elif box.get('coverStyle') == 'gen-amendment' or box.get('bandSeparator') == 'slash' or box.get('datumRef') is not None or box.get('blockSeparators', False) or box.get('routeLayout') in ('mixed-enroute', 'metric-nine'):
        from aip.paired_cover import datum
        datum(members, profile, identify(members, profile)['latest']['date'])
    routes = members['routes'] if isinstance(members['routes'], list) else [members['routes']]
    if (not isinstance(members.get('points'), str) or not 1 <= len(routes) <= MAX_PAGES
            or any(not isinstance(page, str) or len(page) > MAX_MEMBER_CHARS for page in routes)
            or len(members['points']) > MAX_MEMBER_CHARS
            or sum(map(len, routes)) + len(members['points']) > 64 * 1024 * 1024):
        raise Refusal('bad-values', 'invalid or oversized table members')
    tables = Tables
    if box.get('blockSeparators', False):
        from aip.readers.detached_package import BlockTables
        tables = BlockTables
    registry, segments, unread, names = PointRegistry(), [], [], set()
    if box.get('pointNames')=='spaced-code-boundary':
        from aip.scoped_annex import point as selected_point
    else:selected_point=point_of
    if box.get('routeTitles')=='numeric-suffix':
        from aip.scoped_annex import cells as selected_cells
    else:selected_cells=cells
    for table in tables(members['points'], classes=('ENR-table',)).tables:
        for row in table['rows']:
            grouped_points = box.get('routeLayout') == 'grouped-annex'
            if grouped_points:
                from aip.scoped_annex import cells as scoped_cells, point as scoped_point, point_header
            v = scoped_cells(row) if grouped_points else selected_cells(row)
            if row['deleted'] or len(v) < 2 or not is_id(v[0]):
                if grouped_points and not row['deleted'] and any(v) and not point_header(v):
                    unread.append({'reason':'invalid-enr44-row'})
                continue
            if grouped_points and (len(v) != 3 or any(c['attrs'].get('rowspan','1') != '1' or c['attrs'].get('colspan','1') != '1' for c in row['cells'])):
                unread.append({'reason':'invalid-enr44-cell-shape'})
                continue
            pt = scoped_point(v[0] + ' ' + v[1], bounds) if grouped_points else selected_point(v[0] + ' ' + v[1], bounds)
            if pt:
                pt['remarks'] = '; '.join(x for x in v[2 if box.get('routeLayout') == 'grouped-annex' else 3:] if x)
                registry.remember(pt)
                if box.get('routeLayout') == 'grouped-annex' and len(registry.points) + len(registry.conflicts) > core.MAX_POINTS:
                    raise Refusal('too-many-objects', 'scoped point bound')
            else:
                unread.append({'point': v[0], 'reason': 'invalid-enr44-point'})
    metric = box.get('routeLayout') == 'metric-nine'
    budget = {'used': 0} if box.get('routeLayout') in ('mixed-enroute','metric-nine','grouped-annex') else None
    for member_index, page in enumerate(routes):
        for table_index, table in enumerate(tables(page, classes=('ENR-table',)).tables):
            _route(table, box, direction, registry, segments, unread, names, budget, (member_index,table_index))
    points, kept = registry.settle(segments)
    if box.get('routeLayout') == 'grouped-annex':
        points = [{k:p[k] for k in ('id','lat','lon','remarks')} for p in points]
        by_id = {p['id']:p for p in points}
        for segment in kept:
            segment['a'],segment['b'] = by_id[segment['a']['id']],by_id[segment['b']['id']]
    result = {'points': points, 'segments': kept, 'extra': EXTRA + (('verticalNotes',) if box.get('bandSeparator') == 'slash' else ()) + (('metricSource',) if metric else ('conventionalSource',) if budget is not None else ()),
            'stats': {'routes': len(names), 'unread': len(unread), 'conflicting_points': len(registry.conflicts), 'precision_reconciled': len(registry.reconciled), 'unjoined': len(unread) + len(segments) - len(kept)}}
    if box.get('routeLayout') == 'grouped-annex':
        result['extra'] += ('groupedSource',)
    if box.get('routeTitles')=='numeric-suffix':result['extra']+=('annexSource',)
    if budget is not None and len(json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(',', ':'))) > MAX_MIXED_JSON:
        raise Refusal('too-many-objects', 'mixed Annex JSON bound')
    return result


def _route(table, box, direction, registry, segments, unread, names, budget=None, location=None):
    """The legs of ONE table, appended to `segments`; what is not read is said in `unread`."""
    route = prev = pending = None
    previous_source=None
    conventional = False
    grouped = box.get('routeLayout') == 'grouped-annex'
    usage = ''; route_title = ''; route_notes = []
    if grouped:
        from aip.scoped_annex import HEADING, point as scoped_point, cells as scoped_cells, MAX_NOTES, MAX_CONTEXT, MAX_SEGMENTS as SCOPED_SEGMENTS, header as scoped_header
    if box.get('pointNames')=='spaced-code-boundary':
        from aip.scoped_annex import point as selected_point
    else:selected_point=point_of
    if box.get('routeTitles')=='numeric-suffix':
        from aip.scoped_annex import cells as selected_cells
    else:selected_cells=cells
    # A bare route name alone never decides the physical leg columns.
    has_rnav_header = False
    distance_header=None;distance_header_count=0
    if budget is not None:
        for header_index,header_row in enumerate(table['rows']):
            if header_row['deleted']:
                continue
            header_values = cells(header_row)
            if (_ROW.search(header_row['attrs'].get('class') or '') and
                    _ROW.search(header_row['attrs'].get('class') or '')[1] == str(box['headingRow']) and
                    header_values and ((HEADING if grouped else _HEADING).fullmatch(header_values[0]) or _BARE.fullmatch(header_values[0]) or box.get('routeTitles')=='numeric-suffix' and re.fullmatch(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?) ([1-9][0-9]?)',header_values[0]))):
                break
            if grouped and box.get('distanceUnit')=='rnav-header-nm':
                hv=[''.join(x.upper().split()) for x in header_values]
                if (header_row['attrs'].get('class')=='Table-row-type-3' and hv and (hv[0] in ('{RNPTYPE}','(RNAV/RNPTYPE)') or len(hv)>2 and hv[2].startswith(('DIST','GREATCIRCLEDIST')))):
                    distance_header_count+=1
                    spans=[c['attrs'].get('rowspan','1') for c in header_row['cells']]
                    following=table['rows'][header_index+1] if header_index+1<len(table['rows']) else None
                    subhead=(following is not None and not following['deleted'] and following['attrs'].get('class')=='Table-row-type-3' and [''.join(v.split()) for v in cells(following)]==['↓↑','↓','↑'] and all(c['attrs'].get('rowspan','1')=='1' and c['attrs'].get('colspan','1')=='1' for c in following['cells']))
                    shape=(len(header_row['cells'])==6 and (spans==['1']*6 or spans==['2','1','2','2','1','2'] and subhead) and all(c['attrs'].get('colspan','1')==str(span) for c,span in zip(header_row['cells'],(2,1,1,1,2,1))))
                    distance_header={'rowIndex':header_index,'column':2,'text':header_values[2]} if distance_header_count==1 and shape and _grouped_rnav_header(header_row) else None
            has_rnav_header = has_rnav_header or _rnav_header(header_row) or box.get('routeTitles')=='numeric-suffix' and _numeric_rnav_header(header_row) or grouped and _grouped_rnav_header(header_row)
    for row_index, row in enumerate(table['rows']):
        if row['deleted']:
            continue
        v = scoped_cells(row) if grouped else selected_cells(row)
        kind = _ROW.search(row['attrs'].get('class') or '')
        kind = int(kind[1]) if kind else None
        if distance_header is not None and row_index>distance_header['rowIndex'] and kind==3:
            hv=[''.join(x.upper().split()) for x in v]
            if hv and (hv[0] in ('{RNPTYPE}','(RNAV/RNPTYPE)') or len(hv)>2 and hv[2].startswith(('DIST','GREATCIRCLEDIST'))):distance_header=None
        heading = (HEADING if grouped else _HEADING).fullmatch(v[0]) if v else None
        if heading is None and box.get('routeTitles')=='numeric-suffix' and has_rnav_header and v:heading=re.fullmatch(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?) ([1-9][0-9]?)',v[0])
        bare = _BARE.fullmatch(v[0]) if budget is not None and v else None
        if kind == box['headingRow'] and (heading or bare) and (not grouped or len(v) == 2):
            route, prev, pending = heading[1] if heading else bare[0], None, None
            conventional = heading is None and not has_rnav_header
            names.add(route)
            route_title=v[0]
            if grouped:
                usage = ' '.join(v[1:]); route_title = v[0]
        elif budget is not None and kind == box['headingRow']:
            route = prev = pending = None
            conventional = False
            if v and v[0] != 'Route Designator {RNP Type}':
                unread.append({'reason': 'unread-route-heading'})
        elif kind == 2 and route:
            text = v[1] if len(v) > 1 else ''
            if not box.get('inline') and len(v) > 2:
                text += ' ' + v[2]
            pt = scoped_point(text, box['bounds']) if grouped else selected_point(text, box['bounds'])
            if pt and 'FIR BDRY' in text:
                pt['remarks'] = 'FIR BDRY'
            registry.remember(pt)
            if grouped and len(registry.points) + len(registry.conflicts) > core.MAX_POINTS:
                raise Refusal('too-many-objects', 'scoped point bound')
            if prev and pt and pending and not pending.get('unread'):
                if prev['id'] != pt['id'] and abs(nm(prev, pt) - pending['nm']) <= max(.25, pending['nm'] * .02):
                    segment = dict(pending, route=route, a=prev, b=pt)
                    if box.get('routeTitles')=='numeric-suffix':segment['annexSource']={**segment['annexSource'],'pointRows':[previous_source,{'rowIndex':row_index,'rawCells':v}]}
                    if grouped:
                        qualifiers=[{'id':p['id'],'text':'FIR BDRY'} for p in (prev,pt) if p.get('remarks')=='FIR BDRY']
                        if qualifiers:segment['groupedSource']={**segment['groupedSource'],'pointQualifiers':qualifiers}
                    if budget is not None:
                        segment.setdefault('metricSource' if box.get('routeLayout') == 'metric-nine' else 'conventionalSource', None)
                        budget['used'] += len(json.dumps(segment, ensure_ascii=False, allow_nan=False, separators=(',', ':'))) + 1
                        if budget['used'] > MAX_MIXED_JSON:
                            raise Refusal('too-many-objects', 'mixed Annex retained segment bound')
                    if grouped and len(segments) >= SCOPED_SEGMENTS:
                        raise Refusal('too-many-objects', 'scoped segment bound')
                    segments.append(segment)
                else:
                    unread.append({'route': route, 'a': prev['id'], 'b': pt['id'], 'reason': 'unmatched-distance'})
            elif prev is not None or pt is None:
                unread.append({'route': route, 'reason': pending.get('unread', 'invalid-point-or-leg') if pending else 'invalid-point-or-leg'})
            prev, pending = pt, None
            previous_source={'rowIndex':row_index,'rawCells':v}
        elif kind == 3 and route and prev:
            if budget is not None and pending is not None:
                unread.append({'route': route, 'reason': 'unpaired-leg-row'})
                prev = None
            pending = _metric_leg(row, v) if box.get('routeLayout') == 'metric-nine' else _conventional_leg(row, v, grouped=grouped) if conventional else _leg(v, box, direction)
            if box.get('routeTitles')=='numeric-suffix':
                if len(v)<3 or not re.fullmatch(r'[0-9]{1,4}(?:[.][0-9]{1,2})? NM',v[2]):pending={'unread':'numeric-title-distance-unit'}
                if not conventional and (len(v)!=7 or any(c['attrs'].get('rowspan','1')!='1' or c['attrs'].get('colspan','1')!=('2' if i==0 else '1') for i,c in enumerate(row['cells']))):pending={'unread':'numeric-title-cell-shape'}
                if not pending.get('unread'):
                    pending['annexSource']={'memberIndex':location[0],'tableIndex':location[1],'rowIndex':row_index,'routeHeading':route_title,'rawCells':v}
                    pending['incomplete'].append('other-published-constraints')
            column_distance=bool(grouped and not conventional and distance_header is not None and re.fullmatch(r'[0-9]{1,4}(?:[.][0-9]{1,2})?',v[2])) if len(v)>2 else False
            if grouped and not pending.get('unread'):
                if not column_distance and not re.fullmatch(r'[0-9]{1,4}(?:[.][0-9]{1,2})? NM',v[2]):
                    pending = {'unread':'grouped-distance-unit'}
                elif not conventional and (len(v) != 7 or any(c['attrs'].get('rowspan','1') != '1' or c['attrs'].get('colspan','1') != ('2' if i == 0 else '1') for i,c in enumerate(row['cells']))):
                    pending = {'unread':'grouped-cell-shape'}
            if grouped and not pending.get('unread'):
                pending['groupedSource'] = {'memberIndex': location[0] if location else None, 'tableIndex': location[1] if location else None, 'rowIndex': row_index, 'verticalBand': v[4 if conventional else 3], 'magneticTrack': v[1], 'routeHeading': route_title, 'routeAvailability': usage, 'tableRemarks': list(route_notes), 'verticalReference': 'unread'}
                if column_distance:pending['groupedSource']['distanceUnit']={'unit':'NM','basis':'same-table-header','header':dict(distance_header),'rawDistance':v[2]}
                pending['incomplete'].append('other-published-constraints')
        elif grouped and not route and len(v) == 1 and v[0].startswith('Route Remarks:'):
            if len(route_notes) >= MAX_NOTES or sum(map(len,route_notes)) + len(v[0]) > MAX_CONTEXT:
                raise Refusal('too-many-objects', 'scoped route note bound')
            route_notes.append(v[0])
        elif grouped and not route and not scoped_header(v):
            unread.append({'reason':'unscoped-route-row'})
        elif budget is not None and route:
            unread.append({'route': route, 'reason': 'unread-route-row'})
            prev = pending = None
    if budget is not None and pending is not None:
        unread.append({'route': route, 'reason': 'unfinished-leg'})


def _leg(v, box, direction):
    """The facts of a leg row, or `{'unread': reason}` when its distance is not one."""
    distance = _DISTANCE.fullmatch(v[2]) if len(v) > 3 else None
    if not distance or not 0 < float(distance[1]) <= MAX_NM:
        return {'unread': 'unread-distance'}
    band = (_SLASH_BAND if box.get('bandSeparator') == 'slash' else _BAND).match(v[3])
    lo, up = (core.level_ft(band[2].upper()), core.level_ft(band[1].upper())) if band else (None, None)
    if lo is None or up is None or lo > up:
        lo, up = None, None
    if box.get('routeLayout') == 'grouped-annex':
        from aip.scoped_annex import band as scoped_band
        lo, up = scoped_band(v[3])
    tracks = [int(x) for x in _TRACK.findall(v[1])] if box.get('trueTracks') else []
    leg = {'nm': float(distance[1]), 'lower': lo, 'upper': up, 'trueTracks': [t for t in tracks if t <= 360], 'remarks': ' '.join(v[6:]),
           'incomplete': ['direction', 'availability', 'aircraft-eligibility'] + ([] if tracks else ['track']) + (['vertical-limits'] if lo is None else [])}
    if box.get('bandSeparator') == 'slash':
        leg['verticalNotes'] = v[3][band.end():].strip() if band else v[3]
        if leg['verticalNotes']:
            leg['incomplete'].append('vertical-notes')
    if direction:
        directions.apply(leg, directions.columns(v, direction))
    return leg


def _rnav_header(row):
    if row['deleted'] or not _ROW.search(row['attrs'].get('class') or '') or _ROW.search(row['attrs'].get('class') or '')[1] != '3':
        return False
    v = [''.join(s.upper().split()) for s in cells(row)]
    return (len(v) == 6 and v[0] == '(RNAV/RNPTYPE)' and v[2] == 'DIST'
            and v[3] == 'UPPERLIMITLOWERLIMIT' and v[4] == 'FLSERIES')


def _conventional_leg(row, values, distance_nm=None, grouped=False):
    """The ten physical cells are source facts; untyped constraints stay raw."""
    if (len(values) != 10 or len(row['cells']) != 10
            or any(c['attrs'].get('rowspan', '1') != '1' for c in row['cells'])
            or any(c['attrs'].get('colspan', '1') != ('2' if i == 0 else '1') for i,c in enumerate(row['cells']))):
        return {'unread': 'conventional-cell-shape'}
    distance = _DISTANCE.fullmatch(values[2]) if distance_nm is None else None
    miles = float(distance[1]) if distance else distance_nm
    if type(miles) not in (int,float) or not 0 < miles <= MAX_NM:
        return {'unread': 'unread-distance'}
    band = _ALT_BAND.fullmatch(values[4]);lower = upper = None
    if band:
        upper, lower = core.level_ft(band[1]), core.level_ft(band[2])
        if lower is None or upper is None or not 0 <= lower <= upper <= 100000:
            lower = upper = None
    if grouped:
        from aip.scoped_annex import band as scoped_band
        lower, upper = scoped_band(values[4])
    raw = {'magneticTrack': values[1], 'changeoverPoint': values[3],
           'verticalBand': values[4], 'minimumFlightAltitude': values[5],
           'lateralLimits': values[6], 'control': values[9]}
    leg = {'nm': miles, 'lower': lower, 'upper': upper,
           'trueTracks': [], 'conventionalSource': raw, 'remarks': values[9],
           'incomplete': ['direction','track','availability','aircraft-eligibility']
               + ([] if lower is not None else ['vertical-limits'])
               + [k for k,i in (('changeover-point',3),('minimum-flight-altitude',5),('lateral-limits',6)) if values[i]]}
    directions.apply(leg, directions.columns(values, {'mode':'series-by-direction','columns':{'F':7,'B':8}}))
    return leg


def _metric_leg(row, values):
    """Nine physical cells, explicit KM and no inferred missing lateral cell."""
    if (len(values)!=9 or len(row['cells'])!=9
            or any(c['attrs'].get('rowspan','1')!='1' for c in row['cells'])
            or any(c['attrs'].get('colspan','1')!=('2' if i==0 else '1') for i,c in enumerate(row['cells']))):
        return {'unread':'metric-cell-shape'}
    distance=re.fullmatch(r'([0-9]{1,5}(?:[.][0-9]{1,2})?) KM',values[2])
    if not distance or not 0<float(distance[1])/1.852<=MAX_NM:
        return {'unread':'metric-distance-unread'}
    # Reuse the ten-cell decoder with an explicitly absent lateral field.
    raw={**row,'cells':row['cells'][:6]+[{'attrs':{}}]+row['cells'][6:]}
    mapped=values[:6]+['']+values[6:]
    leg=_conventional_leg(raw,mapped,float(distance[1])/1.852)
    if leg.get('unread'):return leg
    text=leg.pop('conventionalSource')
    leg['metricSource']={'distance':values[2],'magneticTrack':text['magneticTrack'],
        'verticalBand':text['verticalBand'],'minimumFlightAltitude':text['minimumFlightAltitude'],
        'control':text['control'],'reserved':values[3]}
    leg['incomplete']=[k for k in leg['incomplete'] if k!='changeover-point']
    if values[3]:leg['incomplete'].append('reserved-cell')
    return leg


def _grouped_rnav_header(row):
    v = [''.join(s.upper().split()) for s in cells(row)]
    return (not row['deleted'] and len(v) == 6 and v[0] == '{RNPTYPE}' and v[1] == 'INITIALTRACKMAG'
            and v[2] == 'GREATCIRCLEDIST(NM)' and v[3] == 'UPPERLIMITLOWERLIMIT' and v[4] == 'FLSERIES')


def _numeric_rnav_header(row):
    if row['deleted'] or row['attrs'].get('class')!='Table-row-type-3':return False
    v=[''.join(t.upper().split()) for t in cells(row)]
    return (len(v)==6 and v[0]=='(RNP/RNAV)' and v[1]=='MAGTRACK⇓⇑' and v[2]=='DIST' and v[3]=='UPPERLIMITSLOWERLIMITS' and v[4]=='DIRECTIONOFCRUISINGLEVELS'
            and all(c['attrs'].get('colspan','1')==str(n) and c['attrs'].get('rowspan','1') in ('1','2') for c,n in zip(row['cells'],(2,1,1,1,2,1))))
