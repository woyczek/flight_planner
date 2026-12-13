"""Naviair Denmark ENR 3.2 PDF deposits, through aerodb's normal source path.

Only the country and headings printed inside the PDF establish ownership. EK is
also used by the Faroe Islands. Native extraction belongs to pdf_guard, not this
stdlib parser. Amendments/deposit dates follow the existing Belgian source rule.
Cruising-level arrows are not assertions of one-way traffic. A leg is emitted
only with its own printed track/distance and two consecutive, valid endpoints.
"""

DECLARATION = {'contract': 'legacy', 'note': 'Naviair, Denmark, ENR 3.2 (SOG-0742 lot A)'}
import datetime
import math
import re

import aim_be_enr as dates
import eaip_annexe15 as core

NAME = 'naviair_dk_enr'
ZONE = 'dk'
SOURCE = 'Naviair AIP Denmark, ENR 3.2'
FILE = re.compile(r'naviair_dk_enr_(\d{8})_(\d{8})\.geojson\Z', re.A)
MAX_PAGES = 200
KEEP_SETS = dates.KEEP_SETS
status = dates.status
MAX_TEXT = 200000
_HEAD = re.compile(r'ENR (3\.[123])\s*-\s*(\d{1,3})\Z', re.A)
_ROUTE = re.compile(r'[A-Z]{1,2}\d{1,4}[A-Z]?\Z', re.A)
_POS = re.compile(r'(\d{6}(?:\.\d{1,3})?[NS])\s+(\d{7}(?:\.\d{1,3})?[EW])\Z', re.A)
_TRACK = re.compile(r'(\d{3})°(?:\s*/\s*(\d{3})°?)?\s*(\d{1,4}(?:\.\d{1,2})?)(?=\s|$)', re.A)
_LEVEL = r'(?:FL\s*\d{2,3}|\d{3,5}\s*FT(?:\s*MSL)?|UNL|SFC|GND)'
_BAND = re.compile(r'^\s*('+_LEVEL+r')\s+('+_LEVEL+r')\s+(?:Class\s+)?([A-G])\b', re.A)
REASONS = dates.REASONS


class Refusal(ValueError):
    def __init__(self, reason, message):
        super().__init__(message)
        self.reason, self.message = reason, message


def owns(texts):
    if not isinstance(texts,(list,tuple)) or not texts or not isinstance(texts[0],str):return False
    head=[line.strip() for line in texts[0].splitlines()[:6]]
    return 'AIP DENMARK' in head and 'NAVIAIR' in head


def identify(texts):
    if not isinstance(texts, (list, tuple)) or not texts or not owns(texts):
        raise Refusal('not-enr', 'le document ne porte pas le titre AIP DENMARK / NAVIAIR')
    if len(texts)>MAX_PAGES or any(not isinstance(t,str) or len(t)>MAX_TEXT for t in texts):
        raise Refusal('too-many-pages', 'document Naviair trop grand')
    amendments=[];part=None
    for number,text in enumerate(texts,1):
        lines=[line.strip() for line in text.splitlines() if line.strip()]
        if not owns([text]):
            raise Refusal('not-enr', f'page {number} : autre pays ou en-tête illisible')
        head=next((m for line in lines[:8] if (m:=_HEAD.fullmatch(line))),None)
        if not head or part and head[1]!=part:
            raise Refusal('not-enr', f'page {number} : autre partie ENR ou en-tête illisible')
        part=head[1]
        if part!='3.2':
            return {'part':part,'pages':len(texts),'latest':None,'amendments':[]}
        if number==1 and not any('ENR 3.2 Area Navigation Routes' in line for line in lines[:12]):
            raise Refusal('not-enr', 'titre ENR 3.2 Area Navigation Routes introuvable')
        amdt=re.search(r'\b(AIRAC )?AMDT (\d{1,3})/(\d{2})\b',' '.join(lines[-8:]))
        day=re.search(r'\b(\d{2}) ([A-Z]{3}) (\d{2})\b',' '.join(lines[-8:]))
        iso=core.date_of(day[1],day[2],2000+int(day[3])) if day else None
        if not amdt or not iso:
            raise Refusal('no-amendment', f'page {number} : date et numéro d’amendement illisibles')
        amendments.append({'page':number,'amdt':f'{int(amdt[2]):03d}/{2000+int(amdt[3])}', 'airac':bool(amdt[1]),'date':iso})
    latest=max(amendments,key=lambda a:(a['date'],a['amdt']))
    return {'part':part,'pages':len(texts),'amendments':amendments,'latest':{k:latest[k] for k in ('amdt','date')}}


def _point(lines, index):
    m=_POS.fullmatch(lines[index]);name=lines[index-1] if index else ''
    beacon=re.fullmatch(r'\(([A-Z]{2,4})\)',name)
    if beacon and index>=2:
        name=lines[index-2]+' '+name
    b=re.fullmatch(r'.+\b(?:VOR(?:/DME)?|DVOR(?:/DME)?|NDB|DME)\s+\(([A-Z]{2,4})\)',name)
    f=re.fullmatch(r'([A-Z]{5})(?:\s+\(FIR BDRY\))?',name)
    pid=b[1] if b else f[1] if f else None
    lat,lon=(core.dms(m[1]),core.dms(m[2])) if m else (None,None)
    if not pid or lat is None or lon is None or not (54<=lat<=59 and 2<=lon<=17):
        return None
    return {'id':pid,'lat':lat,'lon':lon,'remarks':'FIR BDRY' if '(FIR BDRY)' in name else ''}


def _nm(a,b):
    p,q=math.radians(a['lat']),math.radians(b['lat'])
    v=math.sin((q-p)/2)**2+math.cos(p)*math.cos(q)*math.sin(math.radians(b['lon']-a['lon'])/2)**2
    return 3440.065*2*math.asin(min(1,math.sqrt(v)))


def _limits(tail):
    bands=[]
    while (m:=_BAND.match(tail)):
        up,lo=core.level_ft(m[1].replace(' MSL','')),core.level_ft(m[2].replace(' MSL',''))
        if up is None or lo is None or lo>up:return None,None,[]
        bands.append({'lower':lo,'upper':up,'class':m[3]});tail=tail[m.end():]
    # Multiple strata remain separate source facts, never a widened interval.
    return (bands[0]['lower'],bands[0]['upper'],bands) if len(bands)==1 else (None,None,bands)


DIRECTION_LAYOUT={'mode':'arrows-by-series','point_x':[65,165],'route_x':[35,165],
                  'header_anchor':{'text':'Odd','reference':329.041,'y':[70,150]},
                  'glyphs':[{'font':'Symbol','text':'\uf020\uf0af','arrow':'↓'}],
                  'columns':{'odd':[314,344],'even':[344,374]}}


def parse(texts,native=None):
    points={};conflicts=set();segments=[];routes=set();unread=[]
    for page,text in enumerate(texts,1):
        lines=[line.strip() for line in text.splitlines() if line.strip()]
        starts=[i for i in range(len(lines)-1) if _ROUTE.fullmatch(lines[i]) and re.fullmatch(r'\((?:RNAV|RNP) \d\)',lines[i+1])]
        for j,start in enumerate(starts):
            stop=starts[j+1] if j+1<len(starts) else len(lines)
            block=lines[start:stop];route=block[0];routes.add(route)
            pts=[_point(block,i) for i,line in enumerate(block) if _POS.fullmatch(line)]
            body='\n'.join(block);legs=list(_TRACK.finditer(body))
            for pt in pts:
                if pt:
                    previous=points.get(pt['id'])
                    if previous and (previous['lat'],previous['lon'])!=(pt['lat'],pt['lon']):conflicts.add(pt['id'])
                    elif previous and pt['remarks']:previous['remarks']=pt['remarks']
                    elif not previous:points[pt['id']]=pt
            if len(pts)<2 or len(legs)!=len(pts)-1 or not re.search(r'Total DIST:\s*[\d.]+ NM',body):
                unread.append({'page':page,'route':route,'reason':'point-leg-count-or-total-unread','points':len(pts),'legs':len(legs)})
                continue
            for i,leg in enumerate(legs):
                a,b=pts[i:i+2];nm=float(leg[3]);trk,back=int(leg[1]),int(leg[2]) if leg[2] else None
                if not a or not b or not (0<nm<=2000 and trk<=360 and (back is None or back<=360)) or abs(_nm(a,b)-nm)>max(.25,nm*.02):
                    unread.append({'page':page,'route':route,'leg':i,'reason':'invalid-or-unmatched-endpoints-distance'});continue
                end=legs[i+1].start() if i+1<len(legs) else len(body)
                lo,up,bands=_limits(body[leg.end():end])
                gaps=['direction','availability']+(['vertical-limits'] if lo is None or up is None else [])
                segments.append({'route':route,'a':a,'b':b,'lower':lo,'upper':up,'nm':nm,'trk':trk,'page':page,
                                 'bands':bands,'incomplete':gaps,'remarks':'Published ENR 3.2; availability remains unread.'})
    for name in conflicts:points.pop(name,None)
    kept=[s for s in segments if s['a']['id'] not in conflicts and s['b']['id'] not in conflicts]
    if native is not None:
        from aip_pdf_directions import enrich
        enrich(kept,native() if callable(native) else native,DIRECTION_LAYOUT)      # `native` may be a function: the positioned reading runs only when the document is known to give routes
    return list(points.values()),kept,{'routes':sorted(routes),'unread':unread,'conflicting_points':sorted(conflicts),'unjoined':len(unread)+len(segments)-len(kept)}


def convert(texts, deposit=None,*,native=None):
    info=identify(texts)
    if info['part']!='3.2':raise Refusal('not-routes', f'ENR {info["part"]} : cette partie ne donne pas les routes RNAV du Danemark')
    try:eff,dep=dates.dated(info,deposit or datetime.date.today())
    except dates.Refusal as e:raise Refusal(e.reason,e.message) from None
    points,segments,stats=parse(texts,native)
    if not segments:raise Refusal('no-routes','aucun tronçon Naviair confirmé par ses points, son relèvement et sa distance')
    if len(points)>core.MAX_POINTS or len(segments)>core.MAX_SEGMENTS:raise Refusal('too-many-objects','trop de points ou de tronçons')
    g=core.to_geojson(NAME,SOURCE,points,segments,eff.isoformat(),extra=('nm','trk','page','bands','incomplete','remarks'))
    # JSON has no infinity. The native band evidence follows the same rule as limits.
    for f in g['features']:
        for band in f['properties'].get('bands',[]):
            for k in ('lower','upper'):
                if band[k]==float('inf'):band[k]='UNL'
    g.update(amendment=dict(info['latest'],pages=info['pages']),deposited=dep.isoformat(),routes=sorted({s['route'] for s in segments}),
             skipped={'unjoined':stats['unjoined']},reading=stats)
    return g,len(points),len(segments),info,(eff,dep)


def file_name(effective, deposit):
    return f'{NAME}_{dates._day(effective).strftime("%Y%m%d")}_{dates._day(deposit).strftime("%Y%m%d")}.geojson'


def sets_of(rels, today=None):
    found=[]
    for rel in rels:
        path=str(rel).replace(chr(92),'/')
        m=FILE.fullmatch(path.rsplit('/',1)[-1]) if path.startswith('zones/dk/') else None
        if not m or not all(2000<=int(x[:4])<=2100 for x in m.groups()):continue
        try:
            eff,dep=(datetime.date(int(x[:4]),int(x[4:6]),int(x[6:])) for x in m.groups())
            found.append(dict(status(eff,dep,today),name=str(rel)))
        except (ValueError,OverflowError):continue
    now=[s for s in found if s['state']!='future'];future=[s for s in found if s['state']=='future']
    return {'inForce':max(now,key=lambda s:(s['effective'],s['deposited'])) if now else None,
            'next':min(future,key=lambda s:(s['effective'],s['deposited'])) if future else None}
