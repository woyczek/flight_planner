"""Pure physical Common-route coding grid, preserving RF source evidence.

The caller supplies the bounded grid. No IO, registration, status or arc drawing.
"""
import re
from proc_grid_cells import validate,dump
from proc_star_route_grid import text_rows,clean,_altitude
from proc_rnp_star_rows import _coordinate

MAX_INPUT_CHARS=4000000
MAX_OUTPUT_CHARS=1000000
MAX_TABLES=32
MAX_GRID_ROWS=2000
MAX_CELL=16000
MAX_LEGS=256
_POSITION=re.compile(r'^([NS]) ([0-9]{2}) ([0-9]{2}) ([0-9]{2}(?:[.][0-9]{1,4})?) ([EW]) ([0-9]{3}) ([0-9]{2}) ([0-9]{2}(?:[.][0-9]{1,4})?)$')
_NUMBER=re.compile(r'^[0-9]{1,3}(?:[.][0-9]{1,3})?$')
_NAME=re.compile(r'^([A-Z][A-Z0-9]{1,5} [1-9][A-Z])(?: [A-Z]+(?: [A-Z]+){1,6})?$')
_HEAD=('ROUTETYPE','PATHTERMINATOR','WAYPOINTIDENTIFIER','COORDINATES','FLYOVER','(TRUETRACK)MAGTRACK(°)','DISTANCE(NM)','TURNDIRECTION','ALTITUDE(FT)FLIGHTLEVEL','SPEEDLIMIT(KTIAS)','NAVSPECIFICATION','REMARK')

def detect(rows):
    try:rows=text_rows(rows)
    except ValueError:return False
    text=' '.join(rows).upper()
    return ('(SID)' in text or '(STAR)' in text) and all(t in text for t in ('COMMON','TERMINATOR','COORDINATES','SPECIFICATION')) and ('DEPARTURE' in text or 'ARRIVAL' in text)

def _position(cell):
    m=_POSITION.fullmatch(clean(cell))
    if not m:return None
    # Reuse the common bounded DMS range check; no coordinate repair.
    return _coordinate((None,None,m[2],m[3],m[4],m[1],m[6],m[7],m[8],m[5]))

def _course(cell):
    m=re.fullmatch(r'\(T([0-9]{3}(?:[.][0-9]{1,3})?)\) ([0-9]{3}(?:[.][0-9]{1,3})?)',cell)
    if not m or max(map(float,m.groups()))>360:return None
    return float(m[2]),float(m[1])

def _arc(cell,datum):
    m=re.fullmatch(r'ARC center: ([A-Z][A-Z0-9]{1,6}) (.+) ARC Radius: ([0-9]{1,3}(?:[.][0-9]{1,3})?) NM',clean(cell))
    if not m or not 0<float(m[3])<=100:return None
    try:pos=_position(m[2])
    except ValueError:return None
    if pos is None:return None
    return {'centre':{'id':m[1],'lat':pos[0] if datum else None,'lon':pos[1] if datum else None},'radiusNM':float(m[3])}

def read(rows,*,native=None):
    rows=text_rows(rows);out={'kind':None,'tables':[],'warnings':[]};used=len(dump(out))
    def append(key,value):
        nonlocal used
        if key not in out:used+=len(dump(key))+4;out[key]=[]
        used+=len(dump(value))+bool(out[key])
        if used>MAX_OUTPUT_CHARS:raise ValueError('coding grid output bound')
        out[key].append(value)
    def warn(value):append('warnings',value)
    if not detect(rows):warn('unsupported Common-route coding identity');return out
    kinds={'SID' if '(SID)' in r else 'STAR' for r in rows if '(SID)' in r or '(STAR)' in r}
    if len(kinds)!=1:raise ValueError('ambiguous coding kind')
    kind=next(iter(kinds));used+=len(dump(kind))-len('null');out['kind']=kind
    names={m[1] for r in rows if (m:=_NAME.fullmatch(r))}
    if len(names)!=1:raise ValueError('missing or ambiguous coding route identity')
    name=next(iter(names));runways={m[1] for r in rows if (m:=re.search(r'\bRWY +((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)\b',r))}
    if len(runways)!=1:raise ValueError('missing or ambiguous coding runway')
    tables=validate(native,columns=12,max_chars=MAX_INPUT_CHARS,max_tables=MAX_TABLES,max_rows=MAX_GRID_ROWS,max_cell=MAX_CELL)
    found=[]
    for t in tables:
        starts=[i for i,row in enumerate(t['rows']) if tuple(re.sub(r'COORDINATES\((?:WGS84|ED50)\)', 'COORDINATES', ''.join((v or '').upper().split())).replace('FLY-OVER','FLYOVER') for v in row)==_HEAD]
        if len(starts)>1:raise ValueError('repeated coding heading')
        if starts:found.append((t,starts[0]))
    if len(found)!=1:raise ValueError('missing or ambiguous coding physical heading')
    t,start=found[0];table_datum={'WGS84' if '(WGS84)' in (r[3] or '') else 'ED50' for r in t['rows'][:start+1] if '(WGS84)' in (r[3] or '') or '(ED50)' in (r[3] or '')}
    document_datum={r.replace('Datum ','') for r in rows if r in ('Datum WGS84','Datum ED50')}
    if len(table_datum)>1 or len(document_datum)>1:raise ValueError('conflicting coding datum')
    datum=next(iter(table_datum or document_datum),None)=='WGS84'
    if not datum:warn(name+': coordinate datum not established as WGS84; positions left unknown')
    legs=[];details=[];arcs=[];unread=False;bad=False;coordinates={};invalid=set()
    def cell_warning(ident,field,value):
        nonlocal unread
        unread=True;warn(name+': '+ident+' unread '+field+' cell: '+value)
    for row in t['rows'][start+1:]:
        if all(v is None or not clean(v) for v in row):continue
        if len(legs)>=MAX_LEGS:raise ValueError('coding leg bound')
        if any(v is None for v in row):bad=True;warn(name+': missing physical coding cell');break
        values=list(map(clean,row));route,term,ident,coord,fly,course,distance,turn,alt,speed,nav,remark=values
        if route!='Common' or term not in ('IF','CF','TF','RF') or not re.fullmatch(r'[A-Z][A-Z0-9]{1,6}',ident) or not legs and term not in ('IF','CF') or legs and term=='IF':bad=True;warn(name+': unread or unsupported branch/terminator identity');break
        pos=None
        try:pos=_position(coord)
        except ValueError:pass
        if pos is None and coord not in ('','-'):invalid.add(ident);cell_warning(ident,'coordinates',coord)
        if pos is not None:
            if ident in coordinates and coordinates[ident]!=pos:invalid.add(ident)
            coordinates[ident]=pos
        crs=true=nm=kt=altitude=None
        if course not in ('','-'):
            pair=_course(course)
            if pair:crs,true=pair
            else:cell_warning(ident,'course',course)
        if distance not in ('','-'):
            if _NUMBER.fullmatch(distance) and 0<float(distance)<=300:nm=float(distance)
            else:cell_warning(ident,'distance',distance)
        if alt not in ('','-'):
            # This column has no minimum qualifier: a relation must be printed.
            if re.fullmatch(r'(?:[+@-](?:FL *)?[0-9]{2,5}|(?:FL *)?[0-9]{2,5}[+-])',alt):altitude=_altitude(alt)
            if altitude is None:cell_warning(ident,'altitude',alt)
        if speed not in ('','-'):
            m=re.fullmatch(r'([0-9]{2,3})-',speed)
            if m and 30<=int(m[1])<=600:kt=int(m[1])
            else:cell_warning(ident,'speed',speed)
        if fly not in ('Y','N','-',''):cell_warning(ident,'flyover',fly)
        if turn not in ('L','R','-',''):cell_warning(ident,'turn',turn)
        if nav!='RNP 1' and not re.fullmatch(r'RNP 1,? RF-leg required',nav):cell_warning(ident,'navigation specification',nav)
        if term=='RF':
            arc=_arc(remark,datum)
            if arc:
                ctr=arc['centre'];position=(ctr['lat'],ctr['lon'])
                if datum:
                    if ctr['id'] in coordinates and coordinates[ctr['id']]!=position:invalid.add(ctr['id'])
                    coordinates[ctr['id']]=position
                arcs.append({'point':ident,'turn':turn if turn in ('L','R') else None,**arc})
            else:cell_warning(ident,'arc',remark)
        legs.append({'id':ident,'leg':term,'lat':pos[0] if datum and pos else None,'lon':pos[1] if datum and pos else None,'alt':altitude,'kt':kt,'crs':crs,'true':true,'nm':nm,'turn':turn if turn in ('L','R') else None,'over':True if fly=='Y' else False if fly=='N' else None,'remark':remark if remark not in ('','-') else ''})
        details.append(values)
    if bad or len(legs)<2:
        warn(name+': route refused; unread coding branch or counts');append('refused',name);return out
    if invalid:
        for p in legs:
            if p['id'] in invalid:p['lat']=p['lon']=None
        for arc in arcs:
            if arc['centre']['id'] in invalid:arc['centre']['lat']=arc['centre']['lon']=None
        for ident in sorted(invalid):cell_warning(ident,'conflicting/invalid coordinate identity',ident)
    unread_labels=['rf-arc-interpretation'] if any(p['leg']=='RF' for p in legs) else []
    if unread:unread_labels.append('cells')
    if any(p['lat'] is None for p in legs):unread_labels.append('positions')
    warn(name+': coding data retained; departure/arrival prose and applicability not interpreted')
    append('tables',{'title':name,'kind':kind,'name':name,'runways':sorted(runways),'transition':None,'legs':legs,'partial':{'read':['coded-legs','inline-coordinates','printed-constraints'],'unread':unread_labels+['prose-applicability']},'chart_data':{'codingCells':details,'rfArcs':arcs}})
    return out
