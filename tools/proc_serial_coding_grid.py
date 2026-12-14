"""Pure eleven-column serial SID/STAR coding and same-original coordinate grids.
READS: supplied guarded native PDF page grids and the original sha256 parameter.
WRITES: none; returns JSON facts for proc/<cycle>/<ICAO>.json assembly.
No file, previous output, other reader product, AeroDB, network or host clock.
"""
import copy
import re
from datetime import date
from proc_native_grid import validate, flat, text, coordinate, context_lines, geometry_check
from proc_reader_contract import Result, dump

READER={'name':'proc_serial_coding_grid','version':1,'schema':1}
MAX_PAGES=8
MAX_TABLES=64
MAX_ROWS=4096
MAX_CELLS=32768
MAX_CONTEXT=10000
MAX_INPUT=8000000
MAX_OUTPUT=8000000
MAX_ROUTES=128
MAX_LEGS=256
HEAD=('SERIALNUMBER','PATHDESCRIPTOR','WAYPOINTIDENTIFIER','FLY-OVER','COURSE/TRACK°M(°T)','MAGNETICVARIATION','DISTANCE(NM)/TIME','TURNDIRECTION','ALTITUDE(FT)/FLIGHTLEVEL','SPEED(KT)','NAVIGATIONSPECIFICATION')
NAME=re.compile(r'([A-Z][A-Z0-9]{1,6}) +([1-9]) *([A-Z])')
ID=re.compile(r'[A-Z][A-Z0-9]{1,6}')
MONTHS=('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC')
EMPTY=('', '-', '—', '–')

def _preflight(pages):
 if not isinstance(pages,list) or not 1<=len(pages)<=MAX_PAGES:raise ValueError('serial page bound')
 totals=[0,0,0,0,0];seen=set()
 for p in pages:
  if not isinstance(p,dict) or not isinstance(p.get('tables'),list) or not isinstance(p.get('context'),list):raise ValueError('serial page shape')
  number=p.get('page')
  if type(number)is not int or not 1<=number<=2000 or number in seen:raise ValueError('serial physical page')
  seen.add(number);totals[0]+=len(p['tables']);totals[3]+=len(p['context'])
  if totals[0]>MAX_TABLES or totals[3]>MAX_CONTEXT:raise ValueError('serial table/context bound')
  for w in p['context']:
   if not isinstance(w,dict) or not isinstance(w.get('text'),str) or len(w['text'])>4000:raise ValueError('serial context shape')
   totals[4]+=len(w['text'])
  for t in p['tables']:
   if not isinstance(t,dict) or not isinstance(t.get('rows'),list):raise ValueError('serial table shape')
   totals[1]+=len(t['rows'])
   if totals[1]>MAX_ROWS:raise ValueError('serial row bound')
   for row in t['rows']:
    if not isinstance(row,list) or not 1<=len(row)<=32:raise ValueError('serial row shape')
    totals[2]+=len(row)
    if totals[2]>MAX_CELLS:raise ValueError('serial cell bound')
    for value in row:
     if value is not None and (not isinstance(value,str) or len(value)>4000):raise ValueError('serial cell text')
     totals[4]+=len(value or '')
     if totals[4]>MAX_INPUT:raise ValueError('serial text bound')
 for p in pages:validate(p)
 if sum(len(dump(p)) for p in pages)>MAX_INPUT:raise ValueError('serial JSON input bound')
 return sorted(pages,key=lambda p:p['page'])

def _metadata(pages):
 identities=set();kinds=set();runways=set();cycles={};datums=set()
 for p in pages:
  page_headers=[]
  lines=[v['text'] for v in context_lines(p)];joined=' '.join(lines)
  dates=set()
  if re.search(r'\bAIRAC\s+AMDT\b',joined):
   for day,month,year in re.findall(r'\b([0-9]{2}) +(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC) +([0-9]{4})\b',joined):
    try:dates.add(date(int(year),MONTHS.index(month)+1,int(day)).isoformat())
    except ValueError:raise ValueError('serial source cycle') from None
  if len(dates)>1:raise ValueError('serial ambiguous cycle')
  cycles[p['page']]=next(iter(dates),None)
  for line in lines:
   if re.match(r'^Datum\b',line,re.I):
    m=re.fullmatch(r'Datum *:? *(WGS-?84|ED50)',line,re.I)
    if not m:raise ValueError('serial datum')
    datums.add('WGS84' if m[1].upper().replace('-','')=='WGS84' else 'ED50')
  for t in p['tables']:
   if len(t['rows'][0])!=1:continue
   title=flat(t['rows'][0][0]);found=[]
   for kind,word in [('SID','DEPARTURE'),('STAR','ARRIVAL')]:
    if 'STANDARD'+word+'CHART' in title and 'INSTRUMENT('+kind+')-ICAO' in title:found.append(kind)
   if not found:continue
   owner=re.fullmatch(r'[^()\n]{1,120}\(([A-Z]{4})\)',text(t['rows'][0][0].splitlines()[0]))
   if not owner:raise ValueError('serial chart owner')
   page_headers.extend(found);kinds.update(found);identities.add(owner[1]);runways.update(re.findall(r'\bRWY\s*((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)(?![A-Z0-9])',text(t['rows'][0][0])))
  interpreted=any(len(t['rows'][0])==11 or len(t['rows'][0])==4 and flat(t['rows'][0][0]).startswith('WAYPOINTCOORDINATES') for t in p['tables'])
  if interpreted and len(set(page_headers))!=1:raise ValueError('serial page identity')
 if len(kinds)!=1 or len(identities)!=1 or len(runways)!=1:raise ValueError('serial chart identity')
 if len(datums)>1:raise ValueError('serial conflicting datum')
 return next(iter(kinds)),next(iter(identities)),sorted(runways),cycles,datums

def _number(value,lo,hi):
 if not re.fullmatch(r'[0-9]{1,3}(?:[.][0-9]{1,3})?',value) or not lo<=float(value)<=hi:raise ValueError('serial numeric cell')
 return float(value)

def _level(value):
 parts=value.replace(' ','').split('/');levels={}
 for part in parts:
  m=re.fullmatch(r'([+-])(FL)?([0-9]{1,5})',part)
  if not m:raise ValueError('serial level cell')
  v=int(m[3])*(100 if m[2] else 1)
  if not 0<v<=100000 or m[1] in levels:raise ValueError('serial level cell')
  levels[m[1]]=v
 if len(levels)==1:
  key=next(iter(levels));return {'type':{'+':'min','-':'max'}[key],'ft':levels[key]}
 if len(levels)!=2 or levels['+']>levels['-']:raise ValueError('serial level window')
 return {'type':'between','ft':levels['+'],'ft2':levels['-']}

def _source(p,t,row,col,sha):
 return {'sha256':sha,'page':p['page'],'table':t,'row':row,'column':col,'text':p['tables'][t]['rows'][row][col],'box':copy.deepcopy(p['tables'][t]['boxes'][row][col])}

def read(pages,*,sha256):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256):raise ValueError('serial source identity')
 pages=_preflight(pages);kind,icao,runways,cycles,datums=_metadata(pages);result=Result(kind,MAX_OUTPUT)
 result.value['source']={'sha256':sha256,'pages':[{'page':p['page'],'cycle':cycles[p['page']]} for p in pages],'reader':dict(READER)};result.sync()
 points={};invalid=set();coordinates=[];groups=[];unread=[]
 for p in pages:
  for ti,t in enumerate(p['tables']):
   rows=t['rows'];cols=len(rows[0]);title=flat(rows[0][0])
   if cols==4 and title.startswith('WAYPOINTCOORDINATES'):
    if title not in ('WAYPOINTCOORDINATES','WAYPOINTCOORDINATES(WGS84)','WAYPOINTCOORDINATES(ED50)'):raise ValueError('serial coordinate datum')
    if '(WGS84)' in title:datums.add('WGS84')
    if '(ED50)' in title:datums.add('ED50')
    if len(rows)<2 or tuple(map(flat,rows[1]))!=('FIX/POINTS','COORDINATES','FIX/POINTS','COORDINATES'):raise ValueError('serial coordinate heading')
    for ri,row in enumerate(rows[2:],2):
     for ci in (0,2):
      ident,value=row[ci:ci+2]
      if ident==value=='':continue
      ident=text(ident);record={'id':ident,'position':None,'source':[_source(p,ti,ri,ci,sha256),_source(p,ti,ri,ci+1,sha256)],'cycle':cycles[p['page']]}
      try:
       if not ID.fullmatch(ident) or value is None:raise ValueError('serial coordinate identity')
       pos=coordinate(value);record['position']=pos
       if ident in points and (points[ident]['position']['lat'],points[ident]['position']['lon'])!=(pos['lat'],pos['lon']):invalid.add(ident)
       points.setdefault(ident,record)
      except ValueError:
       invalid.add(ident);result.warn('coordinate-unread: '+ident)
      coordinates.append(record)
   elif cols==11:
    starts=[]
    for ri,row in enumerate(rows):
     if row[0] is not None and all(v is None for v in row[1:]):
      m=NAME.fullmatch(text(row[0]));starts.append((ri,m[1]+' '+m[2]+m[3] if m else None))
    if not starts:unread.append({'page':p['page'],'table':ti,'firstRow':0,'rows':len(rows),'reason':'unrecognized-grid'});continue
    if starts[0][0]:unread.append({'page':p['page'],'table':ti,'firstRow':0,'rows':starts[0][0],'reason':'orphan-coding-rows'})
    for (first,name),(end,next_name) in zip(starts,starts[1:]+[(len(rows),None)]):
     if name is None:
      unread.append({'page':p['page'],'table':ti,'firstRow':first,'rows':end-first,'reason':'unrecognized-route-title'});continue
     if len(groups)>=MAX_ROUTES:raise ValueError('serial route bound')
     groups.append((p,ti,first,end,name,end<len(rows) and next_name is None))
   else:unread.append({'page':p['page'],'table':ti,'firstRow':0,'rows':len(rows),'reason':'source-envelope' if cols==1 else 'other-grid'})
 if len(datums)>1:raise ValueError('serial conflicting datum')
 datum=next(iter(datums),None);names=[g[4] for g in groups]
 result.value['source'].update(coordinateRows=copy.deepcopy(coordinates),unreadTables=copy.deepcopy(unread));result.sync()
 if result.used>MAX_OUTPUT:raise ValueError('serial output bound')
 for p,ti,first,end,name,blocked in groups:
  rows=p['tables'][ti]['rows'];bad=False;missing=set();legs=[]
  if blocked or names.count(name)>1 or first+2>=end or tuple(map(flat,rows[first+1]))!=HEAD:
   result.warn(name+': route-identity-or-heading-unread');result.refuse(name);continue
  for ri in range(first+2,end):
   row=rows[ri]
   if all(v=='' for v in row):continue
   if len(legs)>=MAX_LEGS:raise ValueError('serial leg bound')
   if any(v is None for v in row):bad=True;break
   seq,term,ident,fly,course,variation,distance,turn,level,speed,nav=map(text,row)
   if not re.fullmatch('[0-9]{3}',seq) or int(seq)!=len(legs)+1 or term not in ('IF','TF','CF') or (not legs)!=(term=='IF') or not ID.fullmatch(ident):bad=True;break
   cells=[_source(p,ti,ri,i,sha256) for i in range(11)]
   leg={'id':ident,'leg':term,'lat':None,'lon':None,'alt':None,'kt':None,'speed':None,'crs':None,'true':None,'nm':None,'over':None,'turn':None,'magneticVariation':None,'magneticVariationMagnitude':None,'navigationSpecification':None,'sourceCells':cells,'coordinateEvidence':None}
   def field(col,parse,assign):
    value=text(row[col])
    if value in EMPTY:return
    try:assign(parse(value))
    except ValueError:missing.add('cells');result.warn(name+': '+ident+' unread-cell-'+str(col))
   if term=='IF' and (course not in EMPTY or distance not in EMPTY):bad=True;break
   def course_value(value):
    m=re.fullmatch(r'([0-9]{3}(?:[.][0-9]{1,3})?)\(([0-9]{3}(?:[.][0-9]{1,3})?)\)',value)
    if not m:raise ValueError('serial course cell')
    return _number(m[1],0,360),_number(m[2],0,360)
   field(4,course_value,lambda v:leg.update(crs=v[0],true=v[1]));field(6,lambda v:_number(v,.001,500),lambda v:leg.update(nm=v));field(8,_level,lambda v:leg.update(alt=v))
   def speed_value(value):
    m=re.fullmatch(r'([+-])([0-9]{2,3})',value)
    if not m or not 30<=int(m[2])<=600:raise ValueError('serial speed cell')
    return {'type':{'+':'min','-':'max'}[m[1]],'kt':int(m[2])}
   field(9,speed_value,lambda v:leg.update(kt=v['kt'] if v['type']=='max' else None,speed=v))
   if variation not in EMPTY:
    try:leg['magneticVariationMagnitude']=_number(variation,0,30);missing.add('magnetic-variation-direction')
    except ValueError:missing.add('cells');result.warn(name+': '+ident+' unread-cell-5')
   if fly in ('Y','N'):leg['over']=fly=='Y'
   elif fly not in EMPTY:missing.add('cells');result.warn(name+': '+ident+' unread-cell-3')
   if turn in ('L','R'):leg['turn']=turn
   elif turn not in EMPTY:missing.add('cells');result.warn(name+': '+ident+' unread-cell-7')
   if flat(nav) in ('RNAV1','RNP1'):leg['navigationSpecification']='RNAV 1' if flat(nav)=='RNAV1' else 'RNP 1'
   else:missing.add('cells');result.warn(name+': '+ident+' unread-cell-10')
   if term!='IF' and any(leg[k] is None for k in ('crs','true','nm')):missing.add('cells')
   point=points.get(ident)
   if point and ident not in invalid:
    leg['coordinateEvidence']=copy.deepcopy(point)
    if cycles[p['page']] and point['cycle'] and cycles[p['page']]!=point['cycle']:missing.add('source-cycle-conflict')
    elif datum=='WGS84':leg.update(lat=point['position']['lat'],lon=point['position']['lon'])
   if leg['lat'] is None:missing.add('positions')
   legs.append(leg)
  if bad or len(legs)<2:
   result.warn(name+': coding-row-unread');result.refuse(name);continue
  if datum!='WGS84':missing.add('coordinate-datum')
  geometry=geometry_check(legs);missing.update(('prose-applicability','flyover-legend'))
  result.append('tables',{'title':name,'name':name,'kind':kind,'icao':icao,'runways':list(runways),'transition':None,'legs':legs,'status':'doubt','doubt':'geometry' if geometry['failed'] else 'unread','reader':dict(READER),'source':{'sha256':sha256,'page':p['page'],'cycle':cycles[p['page']]},'partial':{'read':['coded-legs','printed-constraints','coordinate-observations'],'unread':sorted(missing)},'chart_data':{'geometry':geometry,'coordinateDatum':datum}})
 if not groups:result.warn('serial-coding-grids-unread')
 return result.finish()
