"""Pure subsection IndSub variant; supplied original member texts only.
READS: cover/register, GEN, datum, route context, points, routes/routes2/routes3 texts and parameters.
WRITES: none; returns the common AeroDB package facts, never installs a base.
"""
import json
import re
from aip.common import Refusal, MAX_NM, lines_of
from aip.package import text_of as _text_of
from aip.html_tables import Tables, cells, grid, cell_text, point_of, nm, PointRegistry
import eaip_annexe15 as core

ROLES = ('routes', 'routes2', 'routes3')
MAX_MEMBERS = 192
MAX_MEMBER = 8000000
MAX_TOTAL = 64000000
MAX_ROWS = 100000
MAX_OUTPUT = 16000000
TABLE = re.compile(r'ENR_3_2_[12]_([A-Z]{1,2}[0-9]{1,4}[A-Z]?)_IndSubTable\Z')
HEADING = re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?: \(((?:RNAV|RNP) [A-Z0-9 .-]{1,40})\))?\Z')
POSITION = re.compile(r'\b[0-9]{6}(?:[.][0-9]+)?[NS]\s+[0-9]{7}(?:[.][0-9]+)?[EW]\b')
TRACK_DISTANCE = re.compile(r'([0-9]{3}°|-)\s+([0-9]{3}°|-)\s+([0-9]{1,4}(?:[.][0-9]{1,2})?)\Z')
BANDS = re.compile(r'(FL\s*[0-9]{2,3}|UNL)\s+(FL\s*[0-9]{2,3}|SFC|GND)(?:\s+\[[A-G]\])?\Z')
MINIMUM = re.compile(r'([0-9]{2,3})\s*([↓↑])\Z')
SHA = re.compile('[a-f0-9]{64}\\Z')


def visible(page):
    return _text_of(page.removeprefix('\ufeff'))


def fail(reason, message):
    raise Refusal(reason, message)


def members_of(members):
    if not isinstance(members, dict) or 'routes' not in members or set(members) - {'cover','gen','datum','context','points',*ROLES} or any(not isinstance(members.get(k),str) for k in ('cover','gen','datum','context','points')):
        fail('not-enr','bounded subsection member roles required')
    pages=[]
    for role in ROLES:
        if role not in members:
            continue
        rows=[members[role]] if isinstance(members[role],str) else members[role]
        if not isinstance(rows,list) or not 1<=len(rows)<=64 or any(not isinstance(s,str) for s in rows):
            fail('too-many-pages','at most 64 texts per route role')
        pages.extend((role,i,s) for i,s in enumerate(rows))
    if not 1<=len(pages)<=MAX_MEMBERS:
        fail('too-many-pages','route member bound')
    values=[members[k] for k in ('cover','gen','datum','context','points')]+[s for _,_,s in pages]
    try:
        sizes=[len(s.encode('utf-8')) for s in values]
    except UnicodeError:
        fail('bad-values','UTF-8 member text required')
    if any(n>MAX_MEMBER for n in sizes) or sum(sizes)>MAX_TOTAL:
        fail('too-many-pages','member byte bound')
    return pages


def values(row):
    if any(len(c['parts'])>=2000 or len(' '.join(''.join(c['parts']).split()))>400 for c in row['cells']):
        fail('bad-values','unread oversized source cell')
    return cells(row)


def datum_contradiction(text):
    if re.search(r'\b(?:ED50|Pulkovo|Potsdam|local datum)\b',text,re.I):
        return True
    for line in lines_of(text):
        if re.match(r'^Datum(?:\W|$)',line,re.I) and not re.fullmatch(r'Datum\s*[:=,]?\s*WGS-?84[.]?',line,re.I):
            return True
    return False


def identify(members, profile):
    pages=members_of(members)
    box=profile.get('layout') or {}
    if set(box)!={'routeLayout','coverStyle','parts','bounds'} or box.get('routeLayout')!='subsection-inline' or box.get('coverStyle')!='amendment-register' or box.get('parts')!=['3.2']:
        fail('bad-values','closed subsection declaration required')
    country,publisher=profile.get('country'),profile.get('publisher')
    owner=visible(members['gen'])
    if any(not isinstance(s,str) or not 1<=len(s)<=80 or s.casefold()not in owner.casefold() for s in (country,publisher)):
        fail('not-enr','printed country and publishing authority required')
    if not any(s.startswith('GEN 0.2 ') for s in lines_of(visible(members['cover']))[:10]):
        fail('not-enr','amendment register required')
    dates=[]
    for t in Tables(members['cover'],classes=('GEN_0_2_table',)).tables:
        header=False
        for row in t['rows']:
            if row['deleted']:
                continue
            v=values(row)
            if len(v)==4 and 'Publication date'in v[1] and 'Effective date'in v[2]:
                header=True
                continue
            if not header:
                continue
            m=re.fullmatch(r'AIRAC AMDT ([0-9]{1,3})/([0-9]{2})',v[0]) if len(v)==4 else None
            if not m:
                if any('AMDT'in c for c in v):
                    fail('no-amendment','unread register row')
                continue
            ds=[]
            for raw in v[1:3]:
                d=re.fullmatch(r'([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})',raw)
                iso=core.date_of(*d.groups()) if d else None
                if iso is None:
                    fail('no-amendment','unread register date')
                ds.append(iso)
            if int(m[1])==0 or ds[0]>ds[1] or ds[1][2:4]!=m[2]:
                fail('no-amendment','inconsistent amendment date')
            dates.append((ds[1],str(int(m[1]))+'/'+ds[1][:4]))
    if not dates or len({d for d,_ in dates})!=len(dates):
        fail('no-amendment','unambiguous register required')
    latest=max(dates)
    datum=' '.join(lines_of(visible(members['datum'])))
    if 'GEN 2.1'not in datum or datum_contradiction(visible(members['datum'])):
        fail('bad-values','source datum unqualified')
    general='Geographical coordinates published in AIP '+country+' are in general expressed in terms of the WGS-84 datum'
    if 'Datum: WGS84'not in datum and general not in datum:
        fail('bad-values','published GEN coordinate datum required')
    if not any(s.startswith('ENR 4.4 ') or s=='ENR 4.4' for s in lines_of(visible(members['points']))[:40]):
        fail('not-enr','ENR 4.4 required')
    if datum_contradiction(visible(members['points'])):
        fail('bad-values','contradictory point datum')
    for _,_,s in pages:
        if not any(s.startswith('ENR 3.2 ') or s=='ENR 3.2' for s in lines_of(visible(s))[:40]):
            fail('not-enr','source route section required')
        if datum_contradiction(visible(s)):
            fail('bad-values','contradictory route datum')
    return {'latest':{'date':latest[0],'amdt':latest[1]},'pages':1+len(pages)}


def source(members,role,index):
    origins=getattr(members,'origins',{})
    own=origins.get(role)
    own=own[index] if isinstance(own,list) and 0<=index<len(own) else own if index==0 and isinstance(own,dict) else None
    if not isinstance(own,dict) or set(own)!={'sha256','bytes'} or type(own['bytes'])is not int or not 1<=own['bytes']<=MAX_MEMBER or not isinstance(own.get('sha256'),str) or not SHA.fullmatch(own['sha256']):
        fail('bad-values','actual original member byte identity required')
    return {'memberRole':role,'memberIndex':index,'sha256':own['sha256']}


def inline_point(text,bounds):
    point=point_of(text,bounds)
    if point:
        return point
    quoted=re.fullmatch(r"[▲∆Δ△]?\s*[\w -]{1,80} (?:DVOR/DME|VOR/DME|DVOR|VOR|NDB|DME) ['’]([A-Z0-9]{2,6})['’]\s+([0-9]{6}(?:[.][0-9]+)?[NS]\s+[0-9]{7}(?:[.][0-9]+)?[EW])",text)
    return point_of(quoted[1]+' '+quoted[2],bounds) if quoted else None


def direction(v,labels):
    known={};floors={};evidence=[]
    for col,label in labels.items():
        raw=v[col]
        evidence.append({'column':col,'series':label,'text':raw})
        if raw in ('','-'):
            continue
        m=MINIMUM.fullmatch(raw)
        if not m or not 1<=int(m[1])<=999:
            return {'directionUnread':['unread-minimum-direction'],'directionEvidence':evidence}
        sign='F' if m[2]=='↓' else 'B'
        floor=int(m[1])*100
        if sign in floors and floor!=floors[sign]:
            return {'directionUnread':['series-dependent-minimum'],'directionEvidence':evidence}
        floors[sign]=floor
        known.setdefault(sign,[]).append(label)
    if not known:
        return {'directionUnread':['blank-direction-columns'],'directionEvidence':evidence}
    return {'dir':'FB' if set(known)=={'F','B'} else next(iter(known)),
            'levelDirections':{k:sorted(v)for k,v in known.items()},'directionFloors':floors,
            'directionEvidence':{'method':'published-minimum-FL-by-series','columns':evidence,'reference':'printed-route-point-order'}}


def read(members,profile):
    identify(members,profile)
    pages=members_of(members)
    bounds=(profile.get('layout')or {}).get('bounds')
    if not isinstance(bounds,list) or len(bounds)!=4 or any(type(n)is not int for n in bounds) or not -90<=bounds[0]<bounds[1]<=90 or not -180<=bounds[2]<bounds[3]<=180:
        fail('bad-values','source geographic bounds required')
    context=' '.join(lines_of(visible(members['context'])))
    if len(context)>16000 or not context.startswith('ENR 3.2 '):
        fail('bad-values','bounded source route context required')
    context_evidence=dict(source(members,'context',0),text=context,status='uninterpreted')
    registry=PointRegistry();segments=[];names=set();rows_seen=unread=missing_headers=0;charged=0
    def charge(x):
        nonlocal charged
        charged+=len(json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False))+1
        if charged>MAX_OUTPUT:
            fail('too-many-objects','retained source-fact bound')
    def remember(pt,evidence):
        if pt:
            pt['htmlSource']=evidence
            registry.remember(pt)
            if len(registry.points)+len(registry.conflicts)>core.MAX_POINTS:
                fail('too-many-objects','point bound')
    for t in Tables(members['points'],classes=('ENR_4_4_table',)).tables:
        for i,row in enumerate(t['rows']):
            if row['deleted']:
                continue
            v=values(row)
            if len(v)<2 or not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}\*{0,2}',v[0]):
                continue
            pt=point_of(v[0].rstrip('*')+' '+v[1],bounds)
            if pt:
                evidence=dict(source(members,'points',0),row=i,raw=v)
                charge(evidence);remember(pt,evidence)
            else:
                unread+=1
    for role,index,page in pages:
        origin=source(members,role,index)
        ts=Tables(page,classes=('ENR_3_2_1_table','ENR_3_2_2_table')).tables
        if not ts:
            missing_headers+=1
        for t in ts:
            ids={m[1] for c in t['attrs'].get('class','').split()if (m:=TABLE.fullmatch(c))}
            if len(ids)!=1:
                unread+=1
                continue
            route=ids.pop()
            if route in names:
                fail('not-routes','duplicate source route table')
            names.add(route)
            if len(t['rows'])>MAX_ROWS-rows_seen:
                fail('too-many-objects','aggregate source row bound')
            expanded=list(grid(t['rows']));labels={};head_count=0
            for j,(row,cols) in enumerate(expanded[:-1]):
                if row['deleted'] or len(cols)!=8:
                    continue
                v=[cell_text(c)for c in cols]
                if 'Length (NM)'not in v[2] or 'Track MAG'not in v[2] or 'Vertical limits'not in v[3] or cols[4]is not cols[5] or 'Direction of cruising levels'not in v[4]:
                    continue
                nextrow,nextcols=expanded[j+1]
                if nextrow['deleted'] or len(nextcols)!=8:
                    continue
                sub=[cell_text(c)for c in nextcols]
                if set(sub[4:6])=={'MNM FL ODD','MNM FL EVEN'}:
                    labels={k:sub[k].split()[-1].lower()for k in (4,5)};head_count+=1
            if head_count!=1:
                missing_headers+=1
                continue
            prev=pending=None;opened=False;route_spec='';route_heading=''
            for ordinal,row in enumerate(t['rows']):
                rows_seen+=1
                if rows_seen>MAX_ROWS:
                    fail('too-many-objects','aggregate source row bound')
                if row['deleted']:
                    continue
                v=values(row)
                h=HEADING.fullmatch(v[0]) if v else None
                if h:
                    if opened or h[1]!=route:
                        fail('not-routes','ambiguous route heading')
                    opened=True;route_spec=h[2]or '';route_heading=h[0]
                    continue
                if not opened:
                    continue
                if len(v)==8 and POSITION.search(v[0]):
                    pt=inline_point(v[0],bounds)
                    evidence=dict(origin,row=ordinal,raw=v)
                    remember(pt,evidence)
                    if prev and pt and pending:
                        if prev['id']!=pt['id'] and abs(nm(prev,pt)-pending['nm'])<=max(.25,pending['nm']*.02):
                            leg=dict(pending,route=route,a=prev,b=pt)
                            if len(segments)>=core.MAX_SEGMENTS:
                                fail('too-many-objects','segment bound')
                            charge(leg);segments.append(leg)
                        else:
                            unread+=1
                    elif prev or pt is None:
                        unread+=1
                    prev,pending=pt,None
                elif len(v)==8 and prev and row['attrs'].get('id')==prev['id']+'_1':
                    m=TRACK_DISTANCE.fullmatch(v[2]);b=BANDS.fullmatch(v[3])
                    pending=None
                    if not m or m[1]==m[2]=='-' or not 0<float(m[3])<=MAX_NM or any(int(q)>360 for q in re.findall(r'([0-9]{3})°',v[2])):
                        unread+=1
                        continue
                    lo,up=(core.level_ft(b[2]),core.level_ft(b[1])) if b else (None,None)
                    if lo is None or up is None or lo>up:
                        lo=up=None
                    facts=direction(v,labels)
                    pending=dict(nm=float(m[3]),magTracks=[int(q)for q in re.findall(r'([0-9]{3})°',v[2])],lower=lo,upper=up,navSpec=route_spec,navigationAccuracy=v[6],remarks=v[7],
                        routeContext=context_evidence,incomplete=['availability','other-published-constraints']+([] if facts.get('dir')else ['direction'])+([] if lo is not None else ['vertical-limits']),
                        htmlSource=dict(origin,row=ordinal,raw=v,heading=route_heading),**facts)
                else:
                    unread+=1;prev=pending=None
            if not opened:
                missing_headers+=1
            if pending:
                unread+=1
    points,kept=registry.settle(segments)
    result={'points':points,'segments':kept,'extra':('nm','magTracks','navSpec','navigationAccuracy','routeContext','remarks','incomplete','htmlSource'),
            'stats':{'routes':len(names),'unread':unread,'missing_headers':missing_headers,'conflicting_points':len(registry.conflicts),'precision_reconciled':len(registry.reconciled),'unjoined':len(segments)-len(kept),'rows':rows_seen}}
    if len(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False))>MAX_OUTPUT:
        fail('too-many-objects','result JSON bound')
    return result
