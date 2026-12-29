"""Pure nine-column tabular SID/STAR coding, shared across declared publishers.
READS: supplied guarded native PDF grids, original sha256 and optional GEN/AD HTML bytes.
WRITES: none; source facts for proc/<cycle>/<ICAO>.json assembly, never installs.
No IO, country/host dispatch, base, preceding product, network or host clock.
"""
import copy
import hashlib
import re
from datetime import date
from proc_native_grid import validate, flat, text, coordinate, context_lines, geometry_check
from proc_reader_contract import Result, dump

READER={'name':'proc_tabular_coding_grid','version':1,'schema':1}
MAX_PAGES=8
MAX_TABLES=64
MAX_ROWS=4096
MAX_CELLS=32768
MAX_INPUT=4000000
MAX_REFERENCE=2000000
MAX_OUTPUT=8000000
MAX_LEGS=256
MAX_COORDINATES=4095
MAX_HEADER_Y=100
HEAD=('PATHTERM','WAYPOINTNAME','FLY-OVER','COURSE°M(°T)','DISTANCE(NM)','TURNDIRECTION','ALTITUDE','SPEEDLIMIT','NAVIGATIONSPEC')
FORMAL=('FORMALDESCRIPTION','ABBREVIATEDDESCRIPTION','PATHTERMINATOR','FLY-OVERREQUIRED')
ID=re.compile(r'[A-Z][A-Z0-9]{1,6}')
RUNWAY=r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?'
TITLE=re.compile(r'([A-Z][A-Z0-9]{1,6}) ([1-9][A-Z]) \((SID|STAR)\) RNAV GNSS RWY ('+RUNWAY+r'(?:/'+RUNWAY+r'){0,5}) - DESCRIPTIONS')
MONTHS=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')
EMPTY=('', '-', '—', '–')


def pages_of(pages):
 if not isinstance(pages,list)or not 1<=len(pages)<=MAX_PAGES:raise ValueError('tabular page bound')
 tables=rows=cells=chars=0;seen=set()
 for p in pages:
  if not isinstance(p,dict)or not isinstance(p.get('tables'),list)or len(p['tables'])>64 or not isinstance(p.get('context'),list)or len(p['context'])>10000:raise ValueError('tabular page shape')
  number=p.get('page')
  if type(number)is not int or not 1<=number<=2000 or number in seen:raise ValueError('tabular physical page')
  seen.add(number);tables+=len(p['tables'])
  if tables>MAX_TABLES:raise ValueError('tabular table bound')
  for w in p['context']:
   if not isinstance(w,dict)or not isinstance(w.get('text'),str)or len(w['text'])>4000:raise ValueError('tabular context bound')
   chars+=len(w['text'])
  for t in p['tables']:
   if not isinstance(t,dict)or not isinstance(t.get('rows'),list)or not 1<=len(t['rows'])<=4000:raise ValueError('tabular grid shape')
   rows+=len(t['rows'])
   if rows>MAX_ROWS:raise ValueError('tabular row bound')
   for row in t['rows']:
    if not isinstance(row,list)or not 1<=len(row)<=32:raise ValueError('tabular row shape')
    cells+=len(row)
    if cells>MAX_CELLS:raise ValueError('tabular cell bound')
    for value in row:
     if value is not None and(not isinstance(value,str)or len(value)>4000):raise ValueError('tabular cell text')
     chars+=len(value or '')
  if chars>MAX_INPUT:raise ValueError('tabular text bound')
 for p in pages:validate(p)
 if len(dump(pages))>MAX_INPUT:raise ValueError('tabular JSON input bound')
 return sorted(pages,key=lambda p:p['page'])


def cell(page,ti,ri,ci,sha):
 t=page['tables'][ti]
 return {'sha256':sha,'page':page['page'],'table':ti,'row':ri,'column':ci,'text':t['rows'][ri][ci],'box':copy.deepcopy(t['boxes'][ri][ci])}


def identity(page):
 lines=[v for v in context_lines(page)if v['box'][1]<MAX_HEADER_Y];titles=[(m,line)for line in lines if(m:=TITLE.fullmatch(text(line['text'])))];owners=set();dates=set()
 for line in lines:
  m=re.match(r'^AD-2-([A-Z]{4})-(SID|STAR)-[0-9]{1,3}(?:[.][0-9]{1,3})?(?= AIP|$)',text(line['text']))
  if m:owners.add((m[1],m[2]))
  m=re.fullmatch(r'([0-9]{2}) (JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) (20[0-9]{2})',text(line['text']))
  if m:
   try:dates.add(date(int(m[3]),MONTHS.index(m[2])+1,int(m[1])).isoformat())
   except ValueError:raise ValueError('tabular chart date')from None
 if len(titles)!=1 or len(owners)!=1 or len(dates)>1:raise ValueError('tabular chart identity')
 m,line=titles[0];owner=next(iter(owners))
 if owner[1]!=m[3]:raise ValueError('tabular kind conflict')
 runways=m[4].split('/')
 if len(set(runways))!=len(runways):raise ValueError('tabular repeated runway')
 return {'icao':owner[0],'kind':m[3],'name':m[1]+' '+m[2],'runways':runways,'cycle':next(iter(dates),None),'titleEvidence':copy.deepcopy(line)}


def references_of(reference,profile,identities):
 if reference is None:return {},set(),[],None
 if not isinstance(reference,dict)or set(reference)!={'gen','datum','ad'}or any(not isinstance(v,bytes)or not 1<=len(v)<=MAX_REFERENCE for v in reference.values()):raise ValueError('tabular source reference bound')
 if not isinstance(profile,dict)or not isinstance(profile.get('layout'),dict)or any(not isinstance(profile.get(k),str)or not 1<=len(profile[k])<=120 for k in ('country','publisher')):raise ValueError('tabular declared source identity')
 from aip.scoped_annex import Head
 from aip.html_tables import text_of
 from aip.paired_cover import datum
 from aip.common import Refusal
 from proc_html_cells import capture
 try:
  members={k:b.decode('utf-8-sig',errors='strict')for k,b in reference.items()};heads={k:Head(v)for k,v in members.items()};own=heads['gen'];issue=date.fromisoformat(own.values[0]).isoformat()if len(own.values)==1 else None
  if not issue or own.fields['DC.coverage']!=[profile['country']]or len(own.fields['DC.publisher'])!=1 or any(profile[k].casefold()not in ' '.join(text_of(members['gen']).split()).casefold()for k in ('country','publisher')):raise ValueError('source owner')
  for h in heads.values():
   if h.fields!=own.fields or len(h.values)!=1 or date.fromisoformat(h.values[0]).isoformat()>issue:raise ValueError('reference identity/date')
  if any(v['cycle']is None or v['cycle']>issue for v in identities.values()):raise ValueError('reference predates chart or chart undated')
  datum(members,profile,issue);ad=capture(reference['ad']);owners={m[1]for h in ad['headings']if(m:=re.match(r'^([A-Z]{4}) AD 2[.]',h['text']))}
  if owners!={next(iter(identities.values()))['icao']}:raise ValueError('AD owner')
 except(Refusal,UnicodeError,IndexError,TypeError,ValueError):raise ValueError('tabular references unread or mismatched')from None
 points={};invalid=set();observations=[];sha=hashlib.sha256(reference['ad']).hexdigest()
 for t in ad['tables']:
  if not re.fullmatch(r'[0-9]{1,2} COORDINATES OF SID/STAR WAYPOINTS \(WGS84 DATUM\)',t['heading']):continue
  rows=t['rows'];header=[flat(c['text'])for c in rows[0]]
  if len(header)not in (2,4)or header[:2]!=['NAME','COORDINATES']:continue
  if len(header)==4 and any(not re.fullmatch(r'RADIUS/DISTANCEFROM[A-Z0-9]{2,6}',v)for v in header[2:]):continue
  for ri,row in enumerate(rows[1:],1):
   if len(observations)>=MAX_COORDINATES:raise ValueError('tabular coordinate row bound')
   if len(row)!=len(header)or any(c['rowspan']!=1 or c['colspan']!=1 for c in row):raise ValueError('tabular coordinate physical row')
   name=text(row[0]['text']);record={'id':name,'position':None,'sha256':sha,'table':t['table'],'row':ri,'cells':copy.deepcopy(row[:2]),'cycle':heads['ad'].values[0]}
   try:
    if not ID.fullmatch(name):raise ValueError('point name')
    pos=coordinate(row[1]['text']);record['position']=pos
    if name in points and points[name]['position']!=pos:invalid.add(name)
    points.setdefault(name,record)
   except ValueError:invalid.add(name)
   observations.append(record)
 return points,invalid,observations,{'sources':[{'role':k,'sha256':hashlib.sha256(v).hexdigest(),'cycle':heads[k].values[0]}for k,v in sorted(reference.items())],'coordinateDatum':'WGS84'}


def numeric(value,lo,hi):
 if not re.fullmatch(r'[0-9]{1,3}(?:[.][0-9]{1,3})?',value)or not lo<=float(value)<=hi:raise ValueError('numeric cell')
 return float(value)


def altitude(value,formal,point):
 m=re.fullmatch(r'(A|FL)([0-9]{3})([+-])',value)
 if not m or not 0<int(m[2])<=999:raise ValueError('encoded altitude')
 ft=int(m[2])*100;relation='min'if m[3]=='+'else'max'
 if m[1]=='A':
  proof=re.fullmatch(r'To ([A-Z][A-Z0-9]{1,6})(?: on course [0-9]{3}°)? at or (above|below) ([0-9]{1,5}) *ft(?:, speed [0-9]{2,3}kts)?(?:, turn (?:left|right))?[.]',text(formal),re.I)
  if not proof or proof[1].upper()!=point or int(proof[3])!=ft or proof[2].lower()!=('above'if relation=='min'else'below'):raise ValueError('altitude unit not proved by formal row')
 return {'type':relation,'ft':ft}


def read(pages,*,sha256,reference=None,profile=None):
 if not isinstance(sha256,str)or not re.fullmatch(r'[a-f0-9]{64}',sha256):raise ValueError('tabular original sha256')
 pages=pages_of(pages);coding=[];identities={};unread=[]
 for p in pages:
  ts=[(ti,t)for ti,t in enumerate(p['tables'])if len(t['rows'][0])==9 and tuple(map(flat,t['rows'][0]))==HEAD]
  if len(ts)>1:raise ValueError('tabular ambiguous coding grids')
  if ts:
   identities[p['page']]=identity(p);coding.append((p,*ts[0]))
  for ti,t in enumerate(p['tables']):
   if not ts or ti!=ts[0][0]:unread.append({'page':p['page'],'table':ti,'rows':copy.deepcopy(t['rows']),'reason':'other-published-grid'})
 kinds={v['kind']for v in identities.values()};owners={v['icao']for v in identities.values()}
 if len(kinds)!=1 or len(owners)!=1:raise ValueError('tabular source kind/owner')
 result=Result(next(iter(kinds)),MAX_OUTPUT);points,invalid,observations,refs=references_of(reference,profile,identities)
 result.value['source']={'sha256':sha256,'reader':dict(READER),'pages':[{'page':p['page'],'cycle':identities.get(p['page'],{}).get('cycle')}for p in pages],'unreadTables':unread,'coordinateRows':observations,'references':refs};result.sync()
 if result.used>MAX_OUTPUT:raise ValueError('tabular output bound')
 names=[v['name']for v in identities.values()]
 for p,ti,t in coding:
  ident=identities[p['page']];name=ident['name'];legs=[];missing={'operational-applicability','other-published-grids','initial-path'};bad=names.count(name)>1
  formal=[(i,x)for i,x in enumerate(p['tables'])if len(x['rows'][0])==4 and tuple(map(flat,x['rows'][0]))==FORMAL];formal_rows=formal[0][1]['rows'][1:]if len(formal)==1 else[]
  for ri,row in enumerate(t['rows'][1:],1):
   if all(v==''for v in row):continue
   if len(legs)>=MAX_LEGS:raise ValueError('tabular leg bound')
   if any(v is None for v in row):bad=True;break
   term,point,fly,course,distance,turn,level,speed,nav=map(text,row)
   if term not in ('IF','CF','TF','DF','VA')or (point!='-'if term=='VA'else not ID.fullmatch(point))or not legs and term not in ('IF','CF','VA')or legs and term in ('IF','VA'):bad=True;break
   leg={'id':None if term=='VA'else point,'leg':term,'lat':None,'lon':None,'alt':None,'kt':None,'speedObservation':None,'crs':None,'true':None,'nm':None,'over':None,'turn':None,'navigationSpecification':None,'gapBefore':term in ('DF','VA'),'sourceCells':[cell(p,ti,ri,c,sha256)for c in range(9)],'coordinateEvidence':None}
   fr=formal_rows[ri-1]if ri<=len(formal_rows)else None
   if fr and(fr[0]is None or fr[1]is None or not re.match(r'^'+re.escape(point)+r'(?: |$)',text(fr[1]))or text(fr[2])!=term):fr=None
   def field(value,parse,assign,label):
    if value in EMPTY:return
    try:assign(parse(value))
    except ValueError:missing.add('cells');result.warn(name+': '+point+' unread-'+label)
   def course_value(v):
    m=re.fullmatch(r'([0-9]{3}(?:[.][0-9]{1,3})?)\(([0-9]{3}(?:[.][0-9]{1,3})?)\)',v)
    if not m:raise ValueError('course pair')
    return numeric(m[1],0,360),numeric(m[2],0,360)
   field(course,course_value,lambda v:leg.update(crs=v[0],true=v[1]),'course');field(distance,lambda v:numeric(v,.001,500),lambda v:leg.update(nm=v),'distance');field(level,lambda v:altitude(v,fr[0]if fr else'',point),lambda v:leg.update(alt=v),'altitude')
   def speed_value(v):
    m=re.fullmatch(r'K([0-9]{2,3})',v)
    if not m or not 30<=int(m[1])<=600:raise ValueError('speed unit')
    return {'kt':int(m[1]),'relation':None,'basis':'printed-speed-limit-column'}
   field(speed,speed_value,lambda v:leg.update(speedObservation=v),'speed')
   if leg['speedObservation']is not None:missing.add('speed-relation')
   if fly in ('Y','N'):leg['over']=fly=='Y'
   elif fly not in EMPTY:missing.add('cells');result.warn(name+': '+point+' unread-flyover')
   if fr and text(fr[3])in ('Y','N'):
    value=text(fr[3])=='Y'
    if leg['over']is not None and leg['over']!=value:bad=True;break
    leg['over']=value;leg['formalEvidence']=[cell(p,formal[0][0],ri,c,sha256)for c in range(4)]
   if turn in ('L','R'):leg['turn']=turn
   elif turn not in EMPTY:missing.add('cells');result.warn(name+': '+point+' unread-turn')
   if flat(nav)in ('RNAV1','RNP1'):leg['navigationSpecification']='RNAV 1'if flat(nav)=='RNAV1'else'RNP 1'
   else:missing.add('cells');result.warn(name+': '+point+' unread-navspec')
   if term=='IF'and(course not in EMPTY or distance not in EMPTY):bad=True;break
   if term in ('TF','CF')and any(leg[k]is None for k in ('crs','true','nm')):missing.add('cells')
   point_record=points.get(point)
   if point_record and point not in invalid:leg.update(lat=point_record['position']['lat'],lon=point_record['position']['lon'],coordinateEvidence=copy.deepcopy(point_record))
   elif term!='VA':missing.add('positions');result.warn(name+': '+point+' position-unread')
   if term in ('VA','DF'):missing.add('path-geometry')
   legs.append(leg)
  if bad or not legs:result.refuse(name);result.warn(name+': coding-row-unread');continue
  if ident['cycle']is None:missing.add('source-cycle')
  geometry=geometry_check(legs)
  result.append('tables',{'title':name,'name':name,'kind':ident['kind'],'icao':ident['icao'],'runways':ident['runways'],'transition':None,'legs':legs,'reader':dict(READER),'source':{'sha256':sha256,'page':p['page'],'cycle':ident['cycle'],'titleEvidence':ident['titleEvidence']},'status':'doubt','doubt':'geometry'if geometry['failed']else'unread','partial':{'read':['coded-legs','printed-fields'],'unread':sorted(missing)},'chart_data':{'geometry':geometry,'coordinateDatum':'WGS84'if refs else None}})
 return result.finish()
