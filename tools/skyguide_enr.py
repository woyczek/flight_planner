"""Swiss ENR 3.2 tables, through aerodb's existing personal PDF source path.

Source ownership, page order, page amendments and individual legs are printed
facts. ENR 3.3 is a restricted helicopter Low Flight Network, not a general airway
fallback. PDF decoding is exclusively pdf_guard's bounded child responsibility.
"""

DECLARATION = {'contract': 'legacy', 'note': 'Skyguide, Switzerland, ENR 3.2 (SOG-0742 lot A)'}
import datetime
import re

import aim_be_enr as dates
import eaip_annexe15 as core
from naviair_enr import _nm

NAME = 'skyguide_ch_enr'
ZONE = 'ch'
SOURCE = 'Skyguide AIP Switzerland, ENR 3.2'
FILE = re.compile(r'skyguide_ch_enr_(\d{8})_(\d{8})\.geojson\Z', re.A)
MAX_PAGES = 200
MAX_TEXT = 200000
KEEP_SETS = dates.KEEP_SETS
status = dates.status
Refusal = dates.Refusal
REASONS = dates.REASONS
_HEAD = re.compile(r'\bENR (3\.[123])\s*-\s*(\d{1,3})\b', re.A)
_ROUTE = re.compile(r'[A-Z]{1,2}\d{1,4}[A-Z]?\Z', re.A)
_POINT = re.compile(r'^[RC](?= |$)', re.M)
_POS = re.compile(r'(.+?)\s+(\d{2})\s+(\d{2})\s+(\d{2}(?:\.\d+)?)\s+([NS])\s+(\d{3})\s+(\d{2})\s+(\d{2}(?:\.\d+)?)\s+([EW])\Z', re.A)
_LEG = re.compile(r'^\s*(\d{3}°(?:\s+\d{3}°)?)\s+(\d{1,4}(?:\.\d{1,2})?) NM(?=\s|$)', re.A)
_LEVEL = r'(?:FL\s*\d{2,3}|\d{3,5}\s*ft|UNL|SFC|GND)'
_BAND = re.compile(r'^\s*('+_LEVEL+r')\s+('+_LEVEL+r')\s+MEA\s*=', re.A)
_PACKED_FL = re.compile(r'^\s*(FL\d{3})\s*(FL\d{3})(?=\s|$)',re.A)


def owns(texts):
    if not isinstance(texts, (list,tuple)) or not texts or not isinstance(texts[0],str):
        return False
    head = '\n'.join(texts[0].split('\n')[:6])
    return 'AIP SWITZERLAND' in head and 'SKYGUIDE,' in head


def identify(texts):
    if not owns(texts):
        raise Refusal('not-enr', 'titre AIP SWITZERLAND / SKYGUIDE introuvable')
    if len(texts) > MAX_PAGES or any(not isinstance(t,str) or len(t)>MAX_TEXT for t in texts):
        raise Refusal('too-many-pages', 'document Skyguide trop grand')
    amendments = []
    part = None
    for number,text in enumerate(texts,1):
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        h = _HEAD.search(' '.join(lines[:4]))
        if not owns([text]) or not h or part and h[1] != part or int(h[2]) != number:
            raise Refusal('not-enr', f'page {number} : pays, partie ou pagination suisse différent ou illisible')
        part = h[1]
        footer = ' '.join(lines[-10:])
        amdt = re.search(r'(?:REISSUE )?(AIRAC )?AMDT (\d{3}) (20\d{2})\b', footer)
        day = re.search(r'\b(\d{2}) ([A-Z]{3}) (20\d{2})\b',footer)
        iso = core.date_of(*day.groups()) if day else None
        if not amdt or not iso or iso[:4] != amdt[3]:
            raise Refusal('no-amendment', f'page {number} : date et amendement suisses illisibles')
        amendments.append({'page':number,'date':iso,'amdt':amdt[2]+'/'+amdt[3], 'airac':bool(amdt[1])})
    latest = max(amendments,key=lambda a:(a['date'],a['amdt']))
    return {'part':part,'pages':len(texts),'amendments':amendments,
            'latest':{k:latest[k] for k in ('date','amdt')}}


def _point(block):
    # The reporting symbol may occupy its own line; long beacon names wrap.
    # Keep it as an event even when its coordinates cannot be read.
    parts = block.split('\n')
    m = None
    offset = 0
    for i,line in enumerate(parts[:6]):
        offset += len(line)+1
        joined = ' '.join(' '.join(parts[:i+1]).split())      # white space reduced to single spaces BEFORE the pattern: a line of 200 000 spaces is a line of none (the pattern below is quadratic on a long run of spaces)
        if len(joined) > 400:      # a position line is never that long: not searched
            continue
        m = _POS.fullmatch(joined)
        if m:
            break
    if not m:
        return None,0
    g = m.groups()
    name = g[0]
    beacon = re.fullmatch(r'.+\b(?:DME|DVOR(?:/DME)?|VOR(?:/DME)?|VORTAC|NDB)\s*\(([A-Z]{2,4})\)',name)
    fix = re.fullmatch(r'([A-Z]{5})(?:\s+\((FIR|UIR|FIR/UIR) BDRY\))?',name)
    pid = beacon[1] if beacon else fix[1] if fix else None
    lat,lon = core.dms(''.join(g[1:5])),core.dms(''.join(g[5:9]))
    if not pid or lat is None or lon is None or not (44<=lat<=49 and 4<=lon<=12):
        return None,offset
    boundary = fix[2] if fix else None
    remarks = '; '.join(x+' BDRY' for x in boundary.split('/')) if boundary else ''
    return {'id':pid,'lat':lat,'lon':lon,'remarks':remarks},offset


def _band(tail):
    m = _BAND.match(tail) or _PACKED_FL.match(tail)
    if not m:
        return None,None
    up,lo = (core.level_ft(x.replace('ft','FT')) for x in m.groups())
    return (lo,up) if lo is not None and up is not None and lo<=up else (None,None)


def _named_level(row,label):
    m = re.search(r'\b'+label+r'\s*=\s*('+_LEVEL+r')(?=\s|$)',row,re.I|re.A)
    return core.level_ft(m[1].upper()) if m else None


DIRECTION_LAYOUT={'mode':'series-by-direction','point_x':[30,200],
                  'header_anchor':{'text':'F','reference':310.785,'y':[80,160]},
                  'columns':{'F':[290,329],'B':[329,368]}}
DIRECTION_NOTES={'trigger':r'bound.*only available (?:below|above)',
                 'pattern':r'From (?P<origin>[A-Z]{2,5}) to (?P<target>[A-Z]{2,5}) [a-z-]+bound only available below FL(?P<level>\d{2,3})',
                 'limit':'upper','exclusive':True}


def parse(texts,native=None):
    points = {}
    conflicts = set()
    segments = []
    unread = []
    routes = set()
    for page,text in enumerate(texts,1):
        lines = [l.strip() for l in text.split('\n') if l.strip()]
        starts = [i for i in range(len(lines)-1) if _ROUTE.fullmatch(lines[i]) and re.fullmatch(r'\((?:RNAV|RNP) \d+(?:\.\d+)?\)',lines[i+1])]
        if not starts:
            if page != 1 and 'THIS PAGE INTENTIONALLY LEFT BLANK' not in text:
                unread.append({'page':page,'reason':'route-heading-unread'})
            continue
        if len(starts) != 1:
            unread.append({'page':page,'reason':'ambiguous-route-heading'})
            continue
        route = lines[starts[0]]
        routes.add(route)
        body = '\n'.join(lines[starts[0]+2:])
        markers = list(_POINT.finditer(body))
        events = []
        for i,m in enumerate(markers):
            end = markers[i+1].start() if i+1<len(markers) else len(body)
            block = body[m.end():end]
            pt,offset = _point(block)
            events.append((pt,block[offset:]))
            if pt:
                old = points.get(pt['id'])
                if old and (old['lat'],old['lon']) != (pt['lat'],pt['lon']):
                    conflicts.add(pt['id'])
                elif not old or pt['remarks']:
                    points[pt['id']] = pt
        if len(events)<2:
            unread.append({'page':page,'route':route,'reason':'missing-points'})
        for i in range(len(events)-1):
            a,row = events[i]
            b = events[i+1][0]
            leg = _LEG.match(row)
            if not a or not b or not leg:
                unread.append({'page':page,'route':route,'reason':'invalid-point-or-leg'})
                continue
            tracks = [int(t) for t in re.findall(r'\d{3}',leg[1])]
            nm = float(leg[2])
            rounding = .5 if '.' not in leg[2] else .05
            if a['id']==b['id'] or any(t>360 for t in tracks) or not (0<nm<=2000) or abs(_nm(a,b)-nm)>max(.25,nm*.02,rounding):
                unread.append({'page':page,'route':route,'reason':'unmatched-distance-or-track'})
                continue
            lo,up = _band(row[leg.end():])
            segments.append({'route':route,'a':a,'b':b,'nm':nm,'lower':lo,'upper':up,
                             'page':page,'magTracks':tracks,
                             'mea':_named_level(row,'MEA'),'moca':_named_level(row,'MOCA'),
                             'incomplete':['direction','availability']+(['vertical-limits'] if lo is None or up is None else [])})
    for pid in conflicts:
        points.pop(pid,None)
    kept = [s for s in segments if s['a']['id'] not in conflicts and s['b']['id'] not in conflicts]
    if native is not None:
        from aip_pdf_directions import enrich
        enrich(kept,native() if callable(native) else native,DIRECTION_LAYOUT)      # `native` may be a function: the positioned reading runs only when the document is known to give routes
        from aip_directions import named_band_notes
        named_band_notes(kept,texts,DIRECTION_NOTES)
    return list(points.values()),kept,{'routes':sorted(routes),'unread':unread,'conflicting_points':sorted(conflicts),
                                    'unjoined':len(unread)+len(segments)-len(kept)}


def convert(texts,deposit=None,*,native=None):
    info = identify(texts)
    if info['part']!='3.2':
        raise Refusal('not-routes', f'ENR {info["part"]} : NIL ou réseau hélicoptère soumis à autorisation, hors des voies RNAV générales')
    if 'ENR 3.2 AREA NAVIGATION ROUTES' not in texts[0]:
        raise Refusal('not-enr','index ENR 3.2 suisse introuvable')
    eff,dep = dates.dated(info,deposit or datetime.date.today())
    points,segments,stats = parse(texts,native)
    if not segments:
        raise Refusal('no-routes','aucun tronçon suisse confirmé par ses deux points et sa distance imprimée')
    if len(points)>core.MAX_POINTS or len(segments)>core.MAX_SEGMENTS:
        raise Refusal('too-many-objects','trop de points ou de tronçons suisses')
    g = core.to_geojson(NAME,SOURCE,points,segments,eff.isoformat(),extra=('nm','page','magTracks','mea','moca','incomplete'))
    g.update(amendment=dict(info['latest'],pages=info['pages']),deposited=dep.isoformat(),
             routes=sorted({s['route'] for s in segments}),skipped={'unjoined':stats['unjoined']},reading=stats,editionVerified=False)
    return g,len(points),len(segments),info,(eff,dep)


def file_name(effective,deposit):
    return f'{NAME}_{dates._day(effective).strftime("%Y%m%d")}_{dates._day(deposit).strftime("%Y%m%d")}.geojson'


def sets_of(rels,today=None):
    found = []
    for rel in rels:
        path = str(rel).replace(chr(92),'/')
        m = FILE.fullmatch(path.rsplit('/',1)[-1]) if path.startswith('zones/ch/') else None
        if not m or not all(2000<=int(x[:4])<=2100 for x in m.groups()):
            continue
        try:
            eff,dep = (datetime.date(int(x[:4]),int(x[4:6]),int(x[6:])) for x in m.groups())
            found.append(dict(status(eff,dep,today),name=str(rel)))
        except (ValueError,OverflowError):
            continue
    now = [s for s in found if s['state']!='future']
    later = [s for s in found if s['state']=='future']
    return {'inForce':max(now,key=lambda s:(s['effective'],s['deposited'])) if now else None,
            'next':min(later,key=lambda s:(s['effective'],s['deposited'])) if later else None}
