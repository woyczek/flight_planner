"""Pure ruled RNAV transition and holding grids with printed coordinates.

The header/physical-cell family selects the reader. Names and ICAO identifiers
come from the page. Unmeasured chart paths and coordinate datum stay unknown.
"""
import copy
import re
from proc_native_grid import validate,text,flat,coordinate,physical_group,lattice,context_lines,geometry_check

_RW=r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?'
_NAME=re.compile(r'([A-Z]{2,6})\s+([0-9])\s*([A-Z])')
_HEADERS=[['PATHTERMINATOR','WAYPOINT',None,None,None,'COURSE/TRACK°MAG(°TRUE)','DISTNM','TURNDIRECTION','CONSTRAINTS',None,'NAVIGATIONSPECIFICATION','REMARKS'],
          [None,'IDENTIFIER','FLYOVER',None,'COORDINATES',None,None,None,'LEVEL','SPEED',None,None]]
_HOLD=['HOLDINGPOINT','INBOUNDTRACK°TRUE','INBOUNDTRACK°MAG','TURNDIRECTION','MAXIAS','MINIMUMHOLDINGALTITUDEFTMSL/FL','TIME','DISTNM','REMARKS']


def _name(value):
    m=_NAME.fullmatch(text(value))
    if not m:raise ValueError('unread transition designator')
    return m[1]+' '+m[2]+m[3]


def _level(value,minimum=False):
    s=flat(value)
    if not s:return None
    m=re.fullmatch(r'(A|FL)([0-9]{2,5})([+-]?)',s)
    if not m or (minimum and m[3]):raise ValueError('unread published level constraint')
    unit,num,sign=m.groups();num=int(num)
    if not 0<num<=(999 if unit=='FL' else 60000):raise ValueError('level bound')
    return {'type':'min' if minimum else {'+':'min','-':'max','':'at'}[sign],'value':num,'unit':'FL' if unit=='FL' else 'FT','published':value}


def _speed(value):
    s=flat(value)
    if not s:return None
    m=re.fullmatch(r'K([0-9]{2,3})([+-]?)',s)
    if not m or not 30<=int(m[1])<=600:raise ValueError('unread speed constraint')
    return {'type':{'+':'min','-':'max','':'at'}[m[2]],'kt':int(m[1]),'published':value}


def _number(value,lo,hi):
    if not re.fullmatch(r'[0-9]{1,3}(?:[.][0-9]{1,3})?',value) or not lo<=float(value)<=hi:raise ValueError('unread numeric cell')
    return float(value)


def _course(value):
    m=re.fullmatch(r'([0-9]{3})°\s*\(([0-9]{3}(?:[.][0-9]{1,3})?)°?\)',text(value))
    if not m:raise ValueError('unread MAG (True) course')
    return _number(m[1],0,360),_number(m[2],0,360)


def _transition(table,icao,runways):
    rows=table.get('rows') if isinstance(table,dict) else None
    if not isinstance(rows,list) or not 6<=len(rows)<=261 or any(not isinstance(row,list) or len(row)!=12 or any(v is not None and not isinstance(v,str) for v in row) for row in rows):raise ValueError('invalid transition cells')
    raw=[[flat(v) if v is not None else None for v in row] for row in rows]
    if len(rows)<6 or raw[3:5]!=_HEADERS:raise ValueError('unsupported transition grid headings')
    if raw[0]!=['DESIGNATOR',None,None,'ROUTE',None,None,None,None,None,'REMARKS',None,None]:raise ValueError('unsupported route summary headings')
    title=text(rows[2][0]);prefix='RNAV Transition Coding Table of '
    if not title.startswith(prefix) or any(v is not None for v in rows[2][1:]):raise ValueError('ambiguous transition caption')
    name=_name(title[len(prefix):]);summary=rows[1]
    if not isinstance(summary[0],str) or not summary[0].strip():raise ValueError('missing transition summary name')
    if _name(summary[0].splitlines()[0])!=name:raise ValueError('conflicting transition names')
    ids=[v.strip() for v in text(summary[3]).split(' - ')]
    if len(ids)<2 or any(not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',v) for v in ids):raise ValueError('unread printed route summary')
    owners=lattice(table);legs=[]
    for index,row in enumerate(rows[5:],5):
        if row[3] is not None:raise ValueError('unexpected physical flyover subdivision')
        cells,refs=physical_group(table,index,index+1,owners);cells=cells[0]
        if any(cells[c] is None for c in (0,1,2,4,5,6,7,8,9,10,11)):raise ValueError('unread transition cell')
        term,ident,fly=map(text,(cells[0],cells[1],cells[2]))
        if term not in ('IF','TF') or not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',ident) or fly not in ('no','yes'):raise ValueError('unsupported transition coding row')
        if (index==5)!=(term=='IF'):raise ValueError('missing or displaced first IF row')
        position=coordinate(cells[4]);mag=true=None;nm=None
        if term=='IF':
            if text(cells[5]) or text(cells[6]) or text(cells[7]):raise ValueError('unexpected IF path cells')
        else:mag,true=_course(cells[5]);nm=_number(text(cells[6]),.001,500)
        turn=text(cells[7]);nav=text(cells[10])
        if turn not in ('','left','right') or nav!='RNAV 1':raise ValueError('unread turn or navigation specification')
        legs.append(dict(seq=len(legs)+1,leg=term,id=ident,over=fly=='yes',**position,crs=mag,true=true,nm=nm,
                         turn={'left':'L','right':'R','':None}[turn],altitude=_level(cells[8]),speed=_speed(cells[9]),
                         navigationSpecification=nav,remarks=text(cells[11]),sourceCells=copy.deepcopy(row),sourceCellRefs=refs))
    if [p['id'] for p in legs]!=ids:raise ValueError('coding rows disagree with complete route summary')
    if len(set(ids))!=len(ids):raise ValueError('duplicate transition point identity')
    geometry=geometry_check(legs)
    return {'geometry':geometry,'status':'doubt' if geometry['failed'] else 'check','icao':icao,'kind':'STAR','name':name,'runways':[],'chartRunways':runways,'legs':legs,'pronunciation':summary[0],
            'summaryRemarks':text(summary[9]),'sourceGrid':copy.deepcopy(table),'complete':False,
            'unread':['per-transition-runway-assignment','coordinate-datum','chart-turn-geometry','operational-notes-interpretation']}


def _holding(table):
    rows=table['rows']
    if len(rows)<3 or [flat(v) for v in rows[1]]!=_HOLD:raise ValueError('unsupported holding headings')
    if any(v is not None for v in rows[0][1:]):raise ValueError('ambiguous holding title')
    holdings=[];seen=set()
    for row in rows[2:]:
        if any(v is None for v in row):raise ValueError('unread merged holding row')
        ident,true,mag,turn,speed,level,duration,distance,remarks=map(text,row)
        if not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',ident) or ident in seen:raise ValueError('ambiguous holding point')
        seen.add(ident)
        if not true.endswith('°') or not mag.endswith('°') or turn not in ('left','right'):raise ValueError('unread holding course or turn')
        crs,track=_number(mag[:-1],0,360),_number(true[:-1],0,360)
        match=re.fullmatch(r'([0-9]{1,2}(?:[.][0-9])?) MIN',duration)
        if not match or not 0<float(match[1])<=20:raise ValueError('unread holding time')
        limit=_speed(speed)
        if limit and limit['type']!='max':raise ValueError('maximum IAS conflicts with speed suffix')
        altitude=_level(level,minimum=True)
        if altitude is None:raise ValueError('minimum holding altitude absent')
        holdings.append({'id':ident,'crs':crs,'true':track,'turn':'L' if turn=='left' else 'R','maximumSpeed':limit,
                         'minimumAltitude':altitude,'timeMin':float(match[1]),'distanceNm':_number(distance,.001,100) if distance else None,
                         'remarks':remarks,'sourceCells':copy.deepcopy(row),'complete':False,'unread':['point-coordinates','holding-geometry']})
    return holdings


def audit(page):
    result={'procedures':[],'holdings':[],'holdingGrids':[],'warnings':[],'unreadTables':[],'complete':False}
    try:
        validate(page);lines=context_lines(page);text_context=' '.join(line['text'] for line in lines)
        identities=set(re.findall(r'\b([A-Z]{4})\s+AD\s+2\s+MAP\s+[0-9]{1,2}-[0-9]{1,2}[A-Z]?\b',text_context))
        if len(identities)!=1 or not any('RNAV ARRIVAL' in line['text'] for line in lines):raise ValueError('printed RNAV arrival identity unread')
        icao=next(iter(identities));runways=list(dict.fromkeys(re.findall(r'\bRWY\s*('+_RW+r')\b',text_context)))
        if not 1<=len(runways)<=8:raise ValueError('printed runway context unread')
        result['sourceContext']=copy.deepcopy(page['context'])
        for n,t in enumerate(page['tables']):
            content=' '.join(v for row in t['rows'] for v in row if v is not None)
            try:
                if 'RNAV Transition Coding Table of ' in content:
                    p=_transition(t,icao,runways);p['page']=page['page'];p['sourceTable']=n;result['procedures'].append(p)
                elif t['rows'][0][0]=='RNAV Holding':
                    holdings=_holding(t);result['holdingGrids'].append({'table':n,'grid':copy.deepcopy(t)})
                    for h in holdings:h.update(icao=icao,page=page['page'],sourceTable=n);result['holdings'].append(h)
                else:result['unreadTables'].append({'table':n,'reason':'other native grid family'})
            except (ValueError,TypeError,KeyError,OverflowError) as e:
                result['unreadTables'].append({'table':n,'reason':'unread transition or holding grid'});result['warnings'].append('table '+str(n)+': unread transition or holding grid')
        keys=[(p['name'],tuple(p['runways'])) for p in result['procedures']]
        if len(keys)!=len(set(keys)):raise ValueError('duplicate transition identities')
    except (ValueError,TypeError,KeyError,OverflowError) as e:
        result['procedures']=[];result['holdings']=[];result['holdingGrids']=[];result['warnings'].append('unread transition page')
    return result


def detect(rows):
    from proc_star_route_grid import text_rows
    try:rows=text_rows(rows)
    except ValueError:return False
    return any('RNAV Transition Coding Table of ' in row for row in rows)


def read(rows,*,native=None):
    """Author contract; holdings and raw coordinates remain chart evidence."""
    from proc_star_route_grid import text_rows
    from proc_reader_contract import Result
    rows=text_rows(rows);validate(native);budget=Result('STAR',1000000)
    if not detect(rows):return budget.finish()
    context=' '.join(rows+[line['text'] for line in context_lines(native)])
    from proc_named_rnp_annex import _TABLE_DATUM,_DOCUMENT_DATUM
    labels=rows+[line['text'] for line in context_lines(native)]+[v for t in native['tables'] for r in t['rows'] for v in r if isinstance(v,str)]
    datums={mapping[v] for v in labels for mapping in (_TABLE_DATUM,_DOCUMENT_DATUM) if v in mapping}
    # Explicit competing datum tokens cannot be resolved by table precedence.
    if len(datums)>1:raise ValueError('conflicting coordinate datum')
    known=datums=={'WGS84'}
    identities=set(re.findall(r'\b([A-Z]{4})\s+AD\s+2\s+MAP\s+[0-9]{1,2}-[0-9]{1,2}[A-Z]?\b',context))
    if len(identities)!=1:raise ValueError('unread transition identity')
    icao=next(iter(identities));runways=list(dict.fromkeys(re.findall(r'\bRWY\s*('+_RW+r')\b',context)))
    if not 1<=len(runways)<=8:raise ValueError('unread chart runways')
    seen=set()
    for number,table in enumerate(native['tables']):
        content=' '.join(v for row in table['rows'] for v in row if isinstance(v,str))
        if 'RNAV Transition Coding Table of ' not in content:
            budget.warn('table '+str(number)+': no transition read; holding evidence is not a procedure');continue
        names=re.findall(r'RNAV Transition Coding Table of ([A-Z]{2,6}\s+[0-9]\s*[A-Z])',content)
        name=_name(names[0]) if len(names)==1 else None
        if name in seen:raise ValueError('duplicate transition name')
        if name:seen.add(name)
        try:p=_transition(table,icao,runways)
        except (ValueError,TypeError,KeyError,OverflowError):
            budget.warn('table '+str(number)+': unread transition grid')
            if name:budget.refuse(name)
            continue
        legs=[]
        for v in p['legs']:
            alt=v['altitude'];speed=v['speed']
            legs.append({'id':v['id'],'leg':v['leg'],'lat':v['lat'] if known else None,'lon':v['lon'] if known else None,
                         'alt':{'type':alt['type'],'ft':alt['value']*(100 if alt['unit']=='FL' else 1)} if alt else None,
                         'kt':speed['kt'] if speed and speed['type']=='max' else None,'crs':v['crs'],'true':v['true'],'nm':v['nm'],'over':v['over'],'remark':v['remarks']})
        unread=['runways']+([] if known else ['positions'])
        if any(v['speed'] and v['speed']['type']!='max' for v in p['legs']):unread.append('cells');budget.warn(p['name']+': speed other than maximum remains unknown')
        budget.append('tables',{'title':p['name'],'kind':'STAR','name':p['name'],'runways':[],'transition':None,'legs':legs,
                               'partial':{'read':['coded-legs','printed-constraints'],'unread':unread},'chart_data':{'transitionGrid':table,'chartRunways':runways,'geometry':p['geometry']}})
    return budget.finish()
