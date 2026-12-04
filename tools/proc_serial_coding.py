"""Pure bounded serial-coding cell helpers shared by registered row layouts.

No file, network, process, State dispatch or geometry policy.
"""
import re
from proc_reader_contract import dump

MAX_ROWS=10000
MAX_CHARS=1000000
MAX_LEGS=256
MAX_OUTPUT_CHARS=1000000
_TERM={'IF','TF','CF','DF','CA','FM','VA','VM'}
_TRUE=re.compile(r'^\(\s*([0-9 .]{1,18})\s*\)\s*(?:([0-9]{1,3}(?:[.][0-9]{1,3})?)\s*(FT|M))?$',re.I)
_EMPTY=('-', '--')


def _rows(rows):
    if not isinstance(rows,(list,tuple)) or len(rows)>MAX_ROWS or any(not isinstance(r,str) for r in rows) or sum(map(len,rows))>MAX_CHARS:raise ValueError('invalid named coding page')
    return [' '.join(r.split()) for r in rows]


def _header(rows):
    lines=[''.join(r.upper().split()) for r in rows]
    return ('SERIALPATHWAYPOINTFLYCOURSEMAGNETICDISTANCETURNALTITUDEVPA/NAVIGATION' in lines
            and 'NUMBERTERMINATORIDENTIFIEROVER°M(°T)VARIATION(NM)DIRECTION(FT)TCHSPECIFICATION' in lines
            and (any(l in ('SPEEDLIMIT(KT)','SPEEDLIMIT(KT)/BANKANGLE') for l in lines)
                 or 'SPEED' in lines and 'LIMIT' in lines and any(l in ('(KT)','(KT)/BANKANGLE') for l in lines)))


def _number(s,lo,hi):
    if not re.fullmatch(r'[+-]?[0-9]{1,5}(?:[.][0-9]{1,4})?',s) or not lo<=float(s)<=hi:raise ValueError('unread numeric coding cell')
    return float(s)


def _altitude(s):
    if s in _EMPTY:return None
    m=re.fullmatch(r'([+@-]?)(FL[0-9]{2,3}|[0-9]{2,5})',s)
    if not m:raise ValueError('unread altitude cell')
    v=int(m[2][2:])*100 if m[2].startswith('FL') else int(m[2])
    if not 0<v<=100000:raise ValueError('altitude bound')
    return {'type':{'+':'min','-':'max','@':'at'}[m[1]],'ft':v} if m[1] else None


def _vertical(s,tail):
    if s in _EMPTY:
        if tail is not None:raise ValueError('TCH continuation without VPA')
        return None
    m=re.fullmatch(r'([+-]?[0-9](?:[.][0-9]{1,3})?)°/([0-9]{1,3}(?:[.][0-9]{1,3})?(?:FT|M)?)?',s,re.I)
    if not m:raise ValueError('unread VPA/TCH cell')
    angle=_number(m[1],-10,10)
    if m[2] and tail is not None:raise ValueError('duplicate TCH cell')
    height=m[2] or tail
    if height is None:raise ValueError('missing TCH continuation')
    h=re.fullmatch(r'([0-9]{1,3}(?:[.][0-9]{1,3})?)(FT|M)?',height,re.I)
    if not h:raise ValueError('unread TCH')
    return {'angle':angle,'tch':_number(h[1],0,200),'tchUnit':h[2].upper() if h[2] else None,
            'signedVpaInterpreted':False,'published':s,'continuation':tail}


def _table(rows,title, *, navigation='RNP APCH', first_terms=('IF',), warning=None):
    first=next((i for i,r in enumerate(rows) if re.match(r'^[0-9]',r)),len(rows))
    if not _header(rows[:first]):raise ValueError('missing or unsupported coding headings/units')
    legs=[];details=[];pending=None;stopped=False;started=False;cell_warnings=[]
    def finish():
        nonlocal pending
        if pending is None:return
        leg,raw,tail=pending
        detail={'seq':leg.pop('seq'),'sourceRows':raw,'magneticVariation':leg.pop('_variation'),'publishedAltitude':leg.pop('_altitude'),'publishedSpeed':leg.pop('_speed'),
                'vpaTch':_vertical(leg.pop('_vertical'),tail)}
        for field,key in [('altitude','alt'),('speed','kt')]:
            cell=detail['publishedAltitude' if field=='altitude' else 'publishedSpeed']
            if cell not in _EMPTY and leg[key] is None:
                message=title[1].upper()+' RWY '+title[2].upper()+': '+str(leg['id'])+' unread '+field+' cell: '+cell;cell_warnings.append(message)
                if warning is not None:warning(message)
        legs.append(leg);details.append(detail);pending=None
    for row in rows:
        if not row:continue
        compact=''.join(row.upper().split())
        if compact.startswith(('WAYPOINTHOLDING','WAYPOINTLIST','WAYPOINTSLIST','REMARK')):
            finish();stopped=True;continue
        if stopped:
            if re.match(r'^[0-9]{3} [A-Z]{2}(?: |$)',row):raise ValueError('coding resumes after a terminating section')
            continue
        match=_TRUE.fullmatch(row)
        if match:
            if pending is None or pending[0]['true'] is not None:raise ValueError('orphan or duplicate true-course continuation')
            value=''.join(match[1].split());pending[0]['true']=_number(value,0,360);pending[1].append(row)
            if match[2]:pending[2]=match[2]+match[3].upper()
            continue
        if not re.match(r'^[0-9]',row):
            if started:raise ValueError('unread row within coding body')
            continue
        started=True;finish()
        if len(legs)>=MAX_LEGS:raise ValueError('serial coding leg bound')
        suffix=' '+navigation
        if not row.endswith(suffix):raise ValueError('unread navigation specification')
        stripped=row[:-len(suffix)]
        parts=stripped.split()
        if len(parts)<11:raise ValueError('unread coding columns')
        serial,term,ident,fly,course,variation,nm,turn=parts[:8]
        alt=''.join(parts[8:-2]);speed,vertical=parts[-2:]
        if serial!=f'{(len(legs)+1)*10:03d}':raise ValueError('missing or reordered serial row')
        if term not in _TERM or not (re.fullmatch(r'[A-Z][A-Z0-9]{1,6}',ident) or ident=='-' and term in ('CA','VA','FM','VM')):raise ValueError('unread terminator or waypoint')
        if fly not in ('Y','N','-') or turn not in ('L','R','-'):raise ValueError('unread flyover or turn')
        crs=None if course=='-' else _number(course,0,360)
        distance=None if nm=='-' else _number(nm,.001,300)
        if variation!='-' and not re.fullmatch(r'[0-9]{1,2}(?:[.][0-9]{1,2})?(?:°?[EW])?',variation):raise ValueError('unread magnetic variation')
        limit=None
        if speed!='-':
            m=re.fullmatch(r'([-@+]?)([0-9]{2,3})',speed)
            if not m or not 30<=int(m[2])<=600:raise ValueError('unread speed cell')
            if m[1] in ('','-'):limit=int(m[2])
        p={'seq':len(legs)+1,'leg':term,'id':None if ident=='-' else ident,'lat':None,'lon':None,'alt':_altitude(alt),'kt':limit,'crs':crs,'true':None,'nm':distance,
           'over':True if fly=='Y' else False if fly=='N' else None,'turn':turn if turn!='-' else None,'remark':'','_variation':variation,'_altitude':alt,'_speed':speed,'_vertical':vertical}
        pending=[p,[row],None]
    finish()
    if not legs or legs[0]['leg'] not in first_terms:raise ValueError('missing initial coding row')
    if any(p['leg']=='IF' for p in legs[1:]):raise ValueError('displaced initial coding row')
    if any((p['id'] or '').startswith('RW') and p['id']!='RW'+title[2].upper() for p in legs):raise ValueError('runway point conflicts with published title')
    unread=['procedure-minima','coordinate-datum','holding-and-appendix-interpretation']
    if any(p['crs'] is not None and p['true'] is None for p in legs):unread.append('true-course-cells')
    if any(d['vpaTch'] for d in details):unread.append('signed-vertical-path-angle')
    if cell_warnings:unread.append('cells')
    result={'title':title[0],'kind':'APP','name':title[1].upper()+' RWY '+title[2].upper(),'runways':[title[2].upper()],
            'transition':title[3].upper() if title[3] else None,'legs':legs,
            'chart_data':{'codingCells':details,'sourceRows':list(rows),'cellWarnings':cell_warnings},
            'partial':{'read':['coded-legs','printed-course-distance-constraints'],'unread':unread}}
    if len(dump(result))>MAX_OUTPUT_CHARS:raise ValueError('serial coding output bound')
    return result
