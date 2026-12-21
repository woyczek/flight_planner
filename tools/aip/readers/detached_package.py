"""Detached route headings and separate point/leg rows, contract v1-package.
READS: supplied original package member texts and explicit layout parameters.
WRITES: none; returns JSON for data/sia/<zone>/<filename>.geojson assembly.

The reader consumes bounded HTML texts only. A route heading is its own type-1
row; type-2 points alternate with type-3 legs. Distance belongs to the leg's own
cell. No blank cell inherits permission, altitude or distance. Printed courses
are not interpreted by this family and remain explicitly counted unread. Closed
column/band/block/cover settings select compatible physical variants, never a
country, publisher, host or input filename. Defaults preserve the eight-cell form. VFR sections are outside
this profile; FRA remarks remain point remarks, never generated DCT links.
"""

DECLARATION = {'contract': 'v1-package', 'cases': ['aip_detached_package']}
import math
import json
import re

import aip_directions as directions
import eaip_annexe15 as core
from aip.common import MAX_NM, Refusal, lines_of
from aip.html_tables import Tables, PointRegistry, cells, point_of, is_id, nm, cover_edition, text_of

FAMILY = 'detached_package'
READING = 6
MAX_PAGES = 64
MAX_MEMBER_CHARS = 8000000
_ROUTE = re.compile(r'^([A-Z]{1,2}[0-9]{1,4}[A-Z]?)$')
_ROW = re.compile(r'^Table-row-type-([123])$')
_DISTANCE = re.compile(r'^([0-9]{1,4}(?:\.[0-9]{1,2})?)(?: NM)?$')
_BAND = re.compile(r'^(FL [0-9]{2,3}|[0-9]{3,5} ft AMSL|UNL) (FL [0-9]{2,3}|[0-9]{3,5} ft AMSL|SFC|GND)$', re.I)
_BAND_ALT = re.compile(r'^(FL [0-9]{2,3}|[0-9]{3,5} ft ALT|UNL) (FL [0-9]{2,3}|[0-9]{3,5} ft ALT|SFC|GND)$', re.I)
EXTRA = ('nm', 'incomplete', 'remarks')


class BlockTables(Tables):
    def handle_starttag(self, tag, attrs):
        if tag in ('div', 'p'):
            self.handle_data(' ')
        super().handle_starttag(tag, attrs)
    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag in ('div', 'p'):
            self.handle_data(' ')


def identify(members, profile):
    style = (profile.get('layout') or {}).get('coverStyle', 'full-year')
    if style == 'indexed-short-year':
        from aip.numbered_annex import identify as indexed
        return indexed(members, profile)
    if style == 'paired-short-year':
        from aip.paired_cover import identify as paired
        return paired(members, profile)
    if style != 'full-year':
        raise Refusal('bad-values', 'unknown detached cover style')
    return cover_edition(members, profile)


def _layout(profile):
    box = profile.get('layout') or {}
    numbered=box.get('tableStyle','classified')=='numbered-alternating'
    if box.get('tableStyle','classified') not in ('classified','numbered-alternating'):
        raise Refusal('bad-values','closed detached table style required')
    if numbered and (box.get('coverStyle')!='indexed-short-year' or box.get('legColumns',8)!=8 or box.get('directionColumns')!=[4,5] or box.get('distanceColumn')!=2 or box.get('bandColumn')!=3 or box.get('blockSeparators',False) or 'sectionColumns' in box or 'sectionDirections' in box):
        raise Refusal('bad-values','numbered physical declaration mismatch')
    bounds = box.get('bounds')
    cols = box.get('directionColumns')
    count = box.get('legColumns', 8)
    if (type(count) is not int or count not in (7, 8)
            or type(box.get('blockSeparators', False)) is not bool
            or box.get('bandReference', 'AMSL') not in ('AMSL', 'ALT')):
        raise Refusal('bad-values', 'unknown detached column or boundary grammar')
    if (not isinstance(bounds, list) or len(bounds) != 4
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in bounds)
            or not -90 <= bounds[0] < bounds[1] <= 90 or not -180 <= bounds[2] < bounds[3] <= 180
            or not isinstance(cols, list) or len(cols) != 2 or cols[0] == cols[1]
            or any(type(v) is not int or not 0 <= v < count for v in cols)
            or any(type(box.get(k)) is not int or not 0 <= box[k] < count for k in ('distanceColumn', 'bandColumn'))):
        raise Refusal('bad-values', 'missing or invalid detached table layout')
    counts = box.get('sectionColumns')
    flows = box.get('sectionDirections')
    if counts is not None or flows is not None:
        parts = box.get('parts')
        if (not isinstance(parts, list) or not 1 <= len(parts) <= 3 or any(p not in ('3.1', '3.2', '3.3') for p in parts)
                or len(set(parts)) != len(parts)
                or not isinstance(counts, list) or len(counts) != len(parts)
                or any(type(n) is not int or n not in (7, 8) for n in counts)
                or not isinstance(flows, list) or len(flows) != 2 * len(parts)
                or any(type(c) is not int or not 0 <= c < counts[i // 2] for i, c in enumerate(flows))
                or any(flows[i] == flows[i + 1] for i in range(0, len(flows), 2))):
            raise Refusal('bad-values', 'invalid per-section detached columns')
    return box


def _page_box(page, box):
    if 'sectionColumns' not in box:
        return box
    headings = [line[4:] for line in lines_of(text_of(page))[:8] if re.fullmatch(r'ENR 3[.][123]', line)]
    if len(headings) != 1 or headings[0] not in box['parts']:
        raise Refusal('not-enr', 'route page section is not unambiguous')
    i = box['parts'].index(headings[0])
    return dict(box, legColumns=box['sectionColumns'][i], directionColumns=box['sectionDirections'][2*i:2*i+2])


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
    numbered=box.get('tableStyle')=='numbered-alternating'
    if numbered:
        from aip import numbered_annex as N
        identify(members,profile)
    elif (box.get('coverStyle') == 'paired-short-year' or box.get('datumRef') is not None
            or 'sectionColumns' in box or box.get('legColumns', 8) != 8
            or box.get('blockSeparators', False) or box.get('bandReference', 'AMSL') != 'AMSL'):
        from aip.paired_cover import datum
        datum(members, profile, identify(members, profile)['latest']['date'])
    pages = members.get('routes')
    pages = [pages] if isinstance(pages, str) else pages
    if (not isinstance(members.get('points'), str) or not isinstance(pages, list) or not pages
            or len(pages) > MAX_PAGES or any(not isinstance(p, str) or len(p) > MAX_MEMBER_CHARS for p in pages)
            or len(members['points']) > MAX_MEMBER_CHARS
            or sum(map(len, pages)) + len(members['points']) > 64 * 1024 * 1024):
        raise Refusal('bad-values', 'invalid or oversized table members')
    tables = BlockTables if box.get('blockSeparators', False) else Tables
    band_pattern = _BAND_ALT if box.get('bandReference') == 'ALT' else _BAND
    count = box.get('legColumns', 8)
    registry, segments, names = PointRegistry(), [], set()
    getcells=N.cells if numbered else cells
    getkind=N.kind if numbered else _kind
    point_reader=N.point if numbered else point_of
    capture=(lambda page,points=False:N.tables(page,points)) if numbered else (lambda page,points=False:tables(page,classes=('ENR-table',)).tables)
    retained=0
    unread = 0
    for table in capture(members['points'],True):
        for row in table['rows']:
            v = getcells(row)
            if row['deleted']:continue
            if len(v)<2 or not is_id(v[0]):
                if numbered:unread+=1
                continue
            pt = point_reader(v[0] + ' ' + v[1], box['bounds']) if _shape(row) and (not numbered or N.shape(row,[1]*4)) else None
            if pt:
                pt['remarks'] = '; '.join(v[3:])
                registry.remember(pt)
            else:
                unread += 1
    for member_index,page in enumerate(pages):
        page_box = _page_box(page, box)
        count = page_box.get('legColumns', 8)
        for table_index,table in enumerate(capture(page)):
            route = prev = pending = None
            remarks_of = {}      # ONE string per distinct text of remarks in a table: equal legs share it, a distinct text costs the bytes of the input
            notes = ' '.join(' '.join(getcells(r)) for r in table['rows'] if getkind(r) is None)
            if numbered and len(notes)>N.MAX_CONTEXT:raise Refusal('too-many-objects','numbered context bound')
            if not numbered:notes=notes[:4000]
            prev_row=None;prev_note=''
            for row_index,row in enumerate(table['rows'],2 if numbered else 0):
                if row['deleted']:
                    continue
                v, kind = getcells(row), getkind(row)
                heading = (N.TITLE if numbered else _ROUTE).fullmatch(v[0]) if v else None
                if kind == '1':
                    route, prev, pending = (heading[1] if heading else None), None, None
                    if route:
                        names.add(route)
                elif kind == '2' and route:
                    pt = (point_reader(v[0],box['bounds']) if numbered and len(v)==8 and not any(v[1:7]) else point_of(v[1]+' '+v[2],box['bounds']) if not numbered and len(v)>=3 and _shape(row) else None)
                    registry.remember(pt)
                    if pt and prev and pending:
                        if prev['id'] != pt['id'] and abs(nm(prev, pt) - pending['nm']) <= max(.25, pending['nm'] * .02):
                            segment=dict(pending,route=route,a=prev,b=pt)
                            if numbered:
                                segment['numberedSource']={**segment['numberedSource'],'fromRowIndex':prev_row,'toRowIndex':row_index,'pointRemarks':[{'rowIndex':i,'text':t} for i,t in ((prev_row,prev_note),(row_index,v[7])) if t]}
                                retained+=len(json.dumps(segment,ensure_ascii=False,allow_nan=False,separators=(',',':')))+1
                                if retained>N.MAX_JSON:raise Refusal('too-many-objects','numbered retained JSON bound')
                            segments.append(segment)
                            if len(segments) > core.MAX_SEGMENTS:      # an untrusted package: refuse at the bound, not after the whole page is held
                                raise Refusal('bad-values', 'too many legs')
                        else:
                            unread += 1
                    elif prev is not None or pt is None:
                        unread += 1
                    prev, pending = pt, None
                    prev_row=row_index
                    if numbered:prev_note=v[7]
                elif kind == '3' and route:
                    if pending is not None:
                        prev = None
                    pending = None
                    distance = _DISTANCE.fullmatch(v[box['distanceColumn']]) if len(v) == count and _shape(row, leg=True) else None
                    if numbered and not v[box['distanceColumn']].endswith(' NM'):distance=None
                    if not prev or not distance or not 0 < float(distance[1]) <= MAX_NM:
                        unread += 1
                        continue
                    band = band_pattern.fullmatch(v[box['bandColumn']])
                    lower, upper = (core.level_ft(band[2].upper()), core.level_ft(band[1].upper())) if band else (None, None)
                    if numbered:lower,upper=N.band(v[box['bandColumn']])
                    if not numbered and (lower is None or upper is None or lower > upper):
                        lower = upper = None
                    tail = ' '.join(v[count-1:])
                    if tail not in remarks_of:
                        remarks_of[tail] = (tail+' '+notes).strip() if numbered else (tail + ' ' + notes).strip()[:4000]
                    pending = dict(nm=float(distance[1]), lower=lower, upper=upper,
                                   remarks=remarks_of[tail],
                                   incomplete=['track', 'availability', 'aircraft-eligibility'] + (['vertical-limits'] if lower is None else []))
                    facts = N.direction(v) if numbered else directions.columns(v, {'mode': 'series-by-direction', 'columns': dict(zip(('F', 'B'), page_box['directionColumns']))})
                    directions.apply(pending, facts)
                    if numbered:
                        pending['numberedSource']={'memberIndex':member_index,'tableIndex':table_index,'legRowIndex':row_index,'rawCells':v,'verticalReference':'unread','lowerState':'read' if lower is not None else 'unread','upperState':'unlimited' if v[3].startswith('UNL ') else 'read' if upper is not None else 'unread'}
                        pending['incomplete'].append('other-published-constraints')
                elif route:
                    if numbered:route=None
                    prev = pending = None
                    unread += 1
                elif numbered:unread+=1
            if pending is not None:
                unread += 1
    points, kept = registry.settle(segments)
    result=dict(points=points, segments=kept, extra=EXTRA+(('numberedSource',) if numbered else ()),
                stats=dict(routes=len(names), unread=unread, unjoined=unread + len(segments) - len(kept),
                           conflicting_points=len(registry.conflicts), direction_unknown=sum(s.get('dir') not in ('F', 'B', 'FB') for s in kept),
                           track_unread=len(kept), availability_unread=len(kept)))

    if numbered and len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>N.MAX_JSON:raise Refusal('too-many-objects','numbered full JSON bound')
    return result
