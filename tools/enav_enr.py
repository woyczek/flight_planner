"""ENAV Italy ENR 3.2: printed PDF tables, independent of delivery service.

The complete section is required (484 pages in the observed EAD deposit).
Native PDF extraction stays in pdf_guard's bounded subprocess. This module uses
only stdlib and the existing Annex 15 GeoJSON contract. Page amendments are
evidence, never proof that the deposit is the publisher's latest complete AIP.
"""

DECLARATION = {'contract': 'legacy', 'note': 'ENAV, Italy, ENR 3.2 (SOG-0742 lot A)'}
import datetime
import re

import aim_be_enr as dates
import eaip_annexe15 as core
from naviair_enr import _nm

NAME = 'enav_it_enr'
ZONE = 'it'
SOURCE = 'ENAV AIP Italia, ENR 3.2'
FILE = re.compile(r'enav_it_enr_(\d{8})_(\d{8})\.geojson\Z', re.A)
MAX_PAGES = 600
MAX_TEXT = 200000
KEEP_SETS = dates.KEEP_SETS
status = dates.status
Refusal = dates.Refusal
REASONS = dates.REASONS
_HEAD = re.compile(r'ENR (3\.[123])(?: ([A-Z]{1,2}\d{1,4}[A-Z]?))? - (\d{1,3})\Z', re.A)
_MARK = re.compile(r'^[▲∆Δ]\s+', re.M)
_POS = re.compile(r"^(\d{2})°(\d{2})'(\d{2})''([NS])\s+(\d{3})°(\d{2})'(\d{2})''([EW])$", re.M | re.A)
_TRACK = re.compile(r'(\d{3}|-)°?\s*/\s*(\d{3}|-)°?\s*\n(\d{1,4}(?:\.\d{1,2})?)\s*(?=\n|$)', re.A)
_LEVEL = r'(?:FL\s*\d{2,3}|\d{3,5}\s*ft(?:\s*AMSL)?|UNL|SFC|GND)'
_BAND = re.compile(r'^\s*('+_LEVEL+r')\s+('+_LEVEL+r')(?=\s|$)', re.A)


def owns(texts):
    if not isinstance(texts, (list, tuple)) or not texts or not isinstance(texts[0], str):
        return False
    head = '\n'.join(texts[0].split('\n')[:8])
    return 'AIP - Italia' in head and 'ENAV - Roma' in head


def identify(texts):
    if not owns(texts):
        raise Refusal('not-enr', 'titre AIP - Italia / ENAV - Roma introuvable')
    if len(texts) > MAX_PAGES or any(not isinstance(t, str) or len(t) > MAX_TEXT for t in texts):
        raise Refusal('too-many-pages', 'document ENAV trop grand')
    amendments = []
    part = None
    for page, text in enumerate(texts, 1):
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        h = next((m for l in lines[:8] if (m := _HEAD.fullmatch(l))), None)
        if not owns([text]) or not h or part and h[1] != part:
            raise Refusal('not-enr', f'page {page} : pays ou partie ENR illisible ou différent')
        part = h[1]
        header = ' '.join(lines[:8])
        day = re.search(r'\b(\d{2}) ([A-Z]{3}) (20\d{2})\b', header)
        amdt = re.search(r'\((A?\d{2}/\d{2})\)', header)
        iso = core.date_of(*day.groups()) if day else None
        if not iso or not amdt or iso[:4] != '20'+amdt[1][-2:]:
            raise Refusal('no-amendment', f'page {page} : date et amendement ENAV illisibles')
        amendments.append({'page': page, 'route': h[2], 'sequence': int(h[3]), 'date': iso, 'amdt': amdt[1]})
    latest = max(amendments, key=lambda a: (a['date'], a['amdt']))
    return {'part': part, 'pages': len(texts), 'amendments': amendments,
            'latest': {k: latest[k] for k in ('date', 'amdt')}}


def _point(block):
    # Every marker is an event, including unreadable coordinates: never bridge it.
    pos = _POS.search(block)
    name = ' '.join(block[:pos.start()].split()) if pos else ''
    beacon = re.fullmatch(r".+\b(?:VORTAC|VOR(?:/DME)?|DVOR(?:/DME)?|NDB|DME)\s+'([A-Z]{2,4})'", name)
    pid = beacon[1] if beacon else name if re.fullmatch(r'[A-Z]{5}', name, re.A) else None
    if not pos or not pid:
        return None, 0
    g = pos.groups()
    lat, lon = core.dms(''.join(g[:4])), core.dms(''.join(g[4:]))
    if lat is None or lon is None or not (34 <= lat <= 48 and 4 <= lon <= 22):
        return None, pos.end()
    return {'id': pid, 'lat': lat, 'lon': lon}, pos.end()


def _band(tail):
    m = _BAND.match(tail)
    if not m:
        return None
    up, lo = (core.level_ft(x.replace('AMSL', '').replace('ft', 'FT').strip()) for x in m.groups())
    return (lo, up) if up is not None and lo is not None and lo <= up else None


DIRECTION_LAYOUT={'mode':'minimum-by-direction','point_x':[40,200],
                  'inherit_minimum':True,'body_top':132,
                  'cross_page':True,'footer_height':30,'leg_inset':25,
                  'header_anchor':{'text':'MNM','reference':321.714,'y':[70,150],'pick':'leftmost'},
                  'columns':{'F':[295,339],'B':[339,383]}}


def parse(texts, info,native=None):
    groups = []
    last = None
    for text, meta in zip(texts, info['amendments']):
        route = meta['route']
        if not route:
            last = None
            continue
        # A continuation is admitted only for adjacent pages of the same route.
        if not last or route != last['route'] or meta['sequence'] != last['sequence']+1:
            last = {'route': route, 'sequence': meta['sequence'], 'pieces': [], 'orphan': meta['sequence'] != 1}
            groups.append(last)
        last['sequence'] = meta['sequence']
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        start = next((i+1 for i, l in enumerate(lines) if l == '1 2 3 4 5 6'), None)
        body = '\n'.join(lines[start:]) if start is not None else ''
        last['pieces'].append((meta['page'], body))
        if not body:
            last = None  # a blank/missing table cannot conceal a continuation
    points = {}
    conflicts = set()
    segments = []
    unread = []
    notes = []
    routes = set()
    for group in groups:
        route = group['route']
        routes.add(route)
        body = ''
        ranges = []
        for page, piece in group['pieces']:
            ranges.append((len(body), page))
            body += piece+'\n'
            if 'NOTE REMARKS' in piece:
                notes.append({'route': route, 'page': page, 'text': piece.split('NOTE REMARKS', 1)[1].strip()})
        markers = list(_MARK.finditer(body))
        if not markers:
            continue  # intentionally blank reverse pages are not failed legs
        if group['orphan']:
            unread.append({'route': route, 'page': ranges[0][1], 'reason': 'missing-first-route-page'})
            continue
        if not re.match(re.escape(route)+r'\n\((?:RNAV|RNP) \d+(?:\.\d+)?\)\n', body):
            unread.append({'route': route, 'page': ranges[0][1], 'reason': 'route-table-heading-mismatch'})
            continue
        events = []
        for i, m in enumerate(markers):
            end = markers[i+1].start() if i+1 < len(markers) else len(body)
            pt, offset = _point(body[m.end():end])
            page = max((p for at, p in ranges if at <= m.start()), default=0)
            events.append((pt, body[m.end()+offset:end], page))
            if pt:
                old = points.get(pt['id'])
                if old and (old['lat'], old['lon']) != (pt['lat'], pt['lon']):
                    conflicts.add(pt['id'])
                else:
                    points[pt['id']] = pt
        inherited = None
        for i in range(len(events)-1):
            a, row, page = events[i]
            b = events[i+1][0]
            legs = list(_TRACK.finditer(row))
            if not a or not b or len(legs) != 1 or 'NOTE REMARKS' in row:
                inherited = None
                unread.append({'route': route, 'page': page, 'reason': 'invalid-point-or-missing-unique-leg'})
                continue
            leg = legs[0]
            nm, track, back = float(leg[3]), int(leg[1]) if leg[1]!='-' else None, int(leg[2]) if leg[2]!='-' else None
            if a['id'] == b['id'] or not (0 < nm <= 2000 and (track is not None or back is not None) and all(t is None or t<=360 for t in (track,back))) or abs(_nm(a,b)-nm) > max(.25, nm*.02):
                inherited = None
                unread.append({'route': route, 'page': page, 'reason': 'unmatched-distance-or-track'})
                continue
            tail = row[leg.end():]
            band = _band(tail)
            # ENR 3.2 general note 3 permits omitted numeric values to inherit.
            # A partially printed/invalid level resets it; never borrow MNM FL.
            if band is not None or re.match(r'^\s*(?:FL|\d{3,5}\s*ft|UNL|SFC|GND)', tail):
                inherited = band
            lo, up = inherited if inherited is not None else (None, None)
            segments.append({'route': route, 'a': a, 'b': b, 'nm': nm, 'trk': track,
                             '_endPage':events[i+1][2],
                             'lower': lo, 'upper': up, 'page': page,
                             'incomplete': ['direction','availability']+(['vertical-limits'] if lo is None or up is None else [])})
    for name in conflicts:
        points.pop(name, None)
    kept = [s for s in segments if s['a']['id'] not in conflicts and s['b']['id'] not in conflicts]
    if native is not None:
        from aip_pdf_directions import enrich
        enrich(kept,native() if callable(native) else native,DIRECTION_LAYOUT)      # `native` may be a function: the positioned reading runs only when the document is known to give routes
    return list(points.values()), kept, {'routes': sorted(routes), 'unread': unread, 'notes': notes,
            'conflicting_points': sorted(conflicts), 'unjoined': len(unread)+len(segments)-len(kept)}


def convert(texts, deposit=None,*,native=None):
    info = identify(texts)
    if info['part'] != '3.2':
        raise Refusal('not-routes', f'ENR {info["part"]} : aucune route RNAV à lire dans cette partie')
    eff, dep = dates.dated(info, deposit or datetime.date.today())
    points, segments, stats = parse(texts, info,native)
    if not segments:
        raise Refusal('no-routes', 'aucun tronçon ENAV confirmé par deux points et sa distance imprimée')
    if len(points) > core.MAX_POINTS or len(segments) > core.MAX_SEGMENTS:
        raise Refusal('too-many-objects', 'trop de points ou de tronçons ENAV')
    g = core.to_geojson(NAME, SOURCE, points, segments, eff.isoformat(), extra=('nm','trk','page','incomplete'))
    g.update(amendment=dict(info['latest'], pages=info['pages']), deposited=dep.isoformat(),
             routes=sorted({s['route'] for s in segments}), skipped={'unjoined': stats['unjoined']}, reading=stats,
             editionVerified=False)
    return g, len(points), len(segments), info, (eff,dep)


def file_name(effective, deposit):
    return f'{NAME}_{dates._day(effective).strftime("%Y%m%d")}_{dates._day(deposit).strftime("%Y%m%d")}.geojson'


def sets_of(rels, today=None):
    # Reuse the existing personal PDF lifecycle, without treating retrieval as a
    # verified publisher edition. Raw evidence explicitly carries editionVerified.
    found = []
    for rel in rels:
        path = str(rel).replace(chr(92), '/')
        m = FILE.fullmatch(path.rsplit('/',1)[-1]) if path.startswith('zones/it/') else None
        if not m or not all(2000 <= int(x[:4]) <= 2100 for x in m.groups()):
            continue
        try:
            eff, dep = (datetime.date(int(x[:4]),int(x[4:6]),int(x[6:])) for x in m.groups())
            found.append(dict(status(eff,dep,today), name=str(rel)))
        except (ValueError,OverflowError):
            continue
    now = [s for s in found if s['state'] != 'future']
    later = [s for s in found if s['state'] == 'future']
    return {'inForce': max(now,key=lambda s:(s['effective'],s['deposited'])) if now else None,
            'next': min(later,key=lambda s:(s['effective'],s['deposited'])) if later else None}
