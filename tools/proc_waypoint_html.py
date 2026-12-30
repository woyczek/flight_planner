"""Pure paragraph-titled waypoint HTML coding tables, shared structural reader.
READS: supplied original AD HTML bytes, GEN/ENR original bytes and declaration.
WRITES: none; returns source facts for proc/<cycle>/<ICAO>.json assembly.
No IO, network, base, preceding output, clock, country/host/file dispatch.
"""
import bisect,hashlib,json,math,re
from datetime import date
from proc_html_cells import Capture,preflight,lattice
from proc_rowspan_html import flat,number,source_cell
from proc_inline_native_grid import level
from proc_native_grid import geometry_check,coordinate
from proc_reader_contract import Result
from aip.published_columns import publisher_head
from aip.paired_cover import datum
from aip.common import Refusal
from aip.indsub_sections import datum_contradiction
from aip.package import text_of

READER={'name':'proc_waypoint_html','version':1,'schema':1}
MAX_ROUTES=128
MAX_LEGS=256
MAX_OUTPUT=16000000
MAX_REFERENCE=2000000
HEAD=('WAYPOINTID','P/T','FLYOVER','COURSE(°T)','TURNDIRECTION','ALTITUDE(FT)','DISTANCE(NM)','SPEEDLIMIT(KT)')
TITLE=re.compile(r'(?:[ivxlcdm]{1,8}\) )?([A-Z]{2,6} [1-9][A-Z]) \(((?:RNAV|RNP) [1-9][0-9]?) (SID|STAR) RWY (0[1-9]|[12][0-9]|3[0-6])(?:([LRC])| (L/R))?\)')
SID_SECTION=re.compile(r'[0-9]{1,2}(?:[.][0-9]{1,2}){1,4} Standard Instrument Departures \(SID\)')
STAR_SECTION=re.compile(r'[0-9]{1,2}(?:[.][0-9]{1,2}){1,4} Arrivals')
EMPTY=('', '-', '—', '–')
ID=re.compile(r'[A-Z][A-Z0-9]{1,5}')

class SourceCapture(Capture):
 def __init__(self):
  self.bad_depths=[];self.unqualified_text=set();self.unqualified_meta=False
  super().__init__()
 def handle_starttag(self,tag,attrs):
  value=dict(attrs);classes=(value.get('class')or'').lower().split();style=value.get('style')or''
  marked=tag in ('del','s','strike')or 'hidden'in value or any('deleted'in c for c in classes)or bool(re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden|text-decoration\s*:\s*line-through)\b',style,re.I))
  bad=marked or bool(self.bad_depths)
  super().handle_starttag(tag,attrs)
  if marked and self.elements and self.elements[-1]==tag:self.bad_depths.append(len(self.elements))
  if bad:
   for table in self.stack:table['unqualified']=True
   for block in self.blocks:self.unqualified_text.add(tuple(block['at']))
   if tag=='meta':self.unqualified_meta=True
 def handle_endtag(self,tag):
  super().handle_endtag(tag)
  self.bad_depths=[n for n in self.bad_depths if n<=len(self.elements)]

def capture_source(body):
 p=SourceCapture();p.feed(preflight(body));p.close()
 if p.stack or p.elements or p.blocks:raise ValueError('HTML incomplete source')
 return {'tables':sorted(p.tables,key=lambda t:t['table']),'paragraphs':p.paragraphs,'metadata':p.metadata,'headings':p.headings,'unqualifiedText':p.unqualified_text,'unqualifiedMeta':p.unqualified_meta}


def identity(body,profile,reference):
 if not isinstance(body,bytes)or not 1<=len(body)<=MAX_REFERENCE:raise ValueError('HTML original byte bound')
 if not isinstance(profile,dict)or not isinstance(reference,dict)or len(reference)!=3 or set(reference)!={'gen','datum','points'}or any(not isinstance(v,bytes)or not 1<=len(v)<=MAX_REFERENCE for v in reference.values()):raise ValueError('HTML original reference bound')
 bounds=(profile.get('layout')or{}).get('bounds')if isinstance(profile.get('layout'),dict)else None
 if not isinstance(bounds,list)or len(bounds)!=4 or any(type(n)not in (int,float)or not -180<=n<=180 or not math.isfinite(n)for n in bounds)or not -90<=bounds[0]<bounds[1]<=90 or not -180<=bounds[2]<bounds[3]<=180:raise ValueError('HTML source geographic bound')
 if any(not isinstance(profile.get(k),str)or not 1<=len(profile[k])<=120 for k in ('country','publisher')):raise ValueError('HTML publishing declaration')
 raw=capture_source(body)
 for role,original in reference.items():
  probe=capture_source(original)
  if probe['unqualifiedMeta']or role in ('gen','datum')and (probe['unqualifiedText']or any(t.get('unqualified')for t in probe['tables'])):raise ValueError('HTML unqualified reference markup')
 if raw['unqualifiedMeta']:raise ValueError('HTML unqualified source metadata')
 try:
  decoded={k:v.decode('utf-8-sig',errors='strict')for k,v in reference.items()};h=publisher_head(body.decode('utf-8-sig',errors='strict'))
  if len(h.values)!=1:raise ValueError('HTML source cycle')
  cycle=date.fromisoformat(h.values[0]).isoformat()
  if h.fields['DC.publisher']!=[profile['publisher']]:raise ValueError('HTML source publisher')
  for name,text in decoded.items():
   meta=publisher_head(text)
   if meta.fields!=h.fields or meta.values!=[cycle]:raise ValueError('HTML reference identity/cycle')
  datum(decoded,profile,cycle)
 except (Refusal,UnicodeError,TypeError,IndexError):raise ValueError('HTML source reference unread')from None
 for source in (body.decode('utf-8-sig'),decoded['points']):
  visible=text_of(source)
  if datum_contradiction(visible)or re.search(r'\bOSGB36\b',visible,re.I):raise ValueError('HTML contradictory coordinate datum')
 owners=set()
 for heading in raw['headings']:
  m=re.match(r'([A-Z]{4}) AD 2[.]',heading['text'])
  if m and tuple(heading['at'])not in raw['unqualifiedText']:owners.add(m[1])
 if len(owners)!=1:raise ValueError('HTML original aerodrome identity')
 return raw,next(iter(owners)),cycle

def read(body,*,kind,profile,reference):
 if kind not in ('SID','STAR'):raise ValueError('HTML requested coding kind')
 raw,icao,cycle=identity(body,profile,reference);sha=hashlib.sha256(body).hexdigest();result=Result(kind,MAX_OUTPUT)
 hashes={k:hashlib.sha256(v).hexdigest()for k,v in reference.items()};coord=capture_source(reference['points']);pool={};bad=set();unread_coordinates=0;coordinate_tables=0;charged=0
 if not any(re.match(r'ENR 4[.]4(?:$| )',h['text'])and tuple(h['at'])not in coord['unqualifiedText']for h in coord['headings']):raise ValueError('HTML supplied ENR point section required')
 def charge(value):
  nonlocal charged
  charged+=len(json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  if charged>MAX_OUTPUT:raise ValueError('HTML retained fact bound')
 for table in coord['tables']:
  rows=table['rows']
  if not rows:continue
  heading=tuple(flat(c['text'])for c in rows[0]);base=('NAME-CODEDESIGNATOR','CO-ORDINATES','ATSROUTEOROTHERROUTE')
  if heading not in (base,base+('REMARKS',),base+('REMARKS/FRAPOINTS(A)RRIVAL;(D)EPARTURE;(E)NTRY;(I)NTERMEDIATE;E(X)IT',)):continue
  if table.get('unqualified'):raise ValueError('HTML unqualified coordinate table')
  coordinate_tables+=1
  for ri,row in enumerate(rows[1:],1):
   if [c['text']for c in row]==[str(i+1)for i in range(len(heading))]:continue
   if len(row)!=len(heading)or any(c['rowspan']!=1 or c['colspan']!=1 for c in row):unread_coordinates+=1;continue
   name=row[0]['text'];bounds=profile['layout']['bounds']
   try:
    if not ID.fullmatch(name):raise ValueError('coordinate designator')
    p=coordinate(row[1]['text'])
    if not bounds[0]<=p['lat']<=bounds[1]or not bounds[2]<=p['lon']<=bounds[3]:raise ValueError('coordinate outside declared scope')
   except ValueError:unread_coordinates+=1;continue
   entry={'lat':p['lat'],'lon':p['lon'],'source':{'sha256':hashes['points'],'table':table['table'],'row':ri+1,'line':row[1]['at'][0],'offset':row[1]['at'][1],'text':row[1]['text'],'precisionSec':p['precisionSec'],'otherCells':[c['text']for c in row[2:]]}}
   if name in pool and (pool[name]['lat'],pool[name]['lon'])!=(p['lat'],p['lon']):bad.add(name)
   if name not in pool:charge(entry);pool[name]=entry
   if len(pool)>20000:raise ValueError('HTML source position bound')
 result.value['source']={'sha256':sha,'cycle':cycle,'reader':dict(READER),'references':[{'role':k,'sha256':hashes[k]}for k in sorted(hashes)],'coordinateTables':coordinate_tables,'coordinateUnread':unread_coordinates,'coordinateConflicts':len(bad),'unreadTables':[]};result.sync()
 if coordinate_tables==0:result.warn('coordinate-tables-unread')
 paras=sorted(raw['paragraphs'],key=lambda x:tuple(x['at']));positions=[p['at']for p in paras];headings=raw['headings'];heading_positions=[h['at']for h in headings];used=set();groups=[];candidates=0
 for table in raw['tables']:
  first=table['rows'][0]if table['rows']else[]
  if not first or flat(first[0]['text'])!='WAYPOINTID':continue
  pi=bisect.bisect_left(positions,table['at'])-1;para=paras[pi]if pi>=0 else None;m=TITLE.fullmatch(para['text'])if para else None
  if m and m[3]!=kind:continue
  candidates+=1
  if candidates>MAX_ROUTES:raise ValueError('HTML route bound')
  if len(table['rows'])-1>MAX_LEGS:raise ValueError('HTML route leg bound')
  name=m[1]if m else None
  try:
   if not m or pi in used or tuple(para['at'])in raw['unqualifiedText']or table.get('unqualified'):raise ValueError('unread independent route title')
   hi=bisect.bisect_left(heading_positions,table['at'])-1
   if hi<0 or tuple(headings[hi]['at'])in raw['unqualifiedText']:raise ValueError('unread coding section')
   heading=table['heading']
   if not (SID_SECTION if kind=='SID'else STAR_SECTION).fullmatch(heading):raise ValueError('coding kind/section conflict')
   used.add(pi);grid=lattice(table);heading=tuple(flat(c['cell']['text'])for c in grid[0])
   if heading not in (HEAD,HEAD+('NAVSPECIFICATION',)):raise ValueError('unread physical coding heading')
   if any(v['cell']['rowspan']!=1 or v['cell']['colspan']!=1 or v['owner']!=[ri,ci]for ri,row in enumerate(grid)for ci,v in enumerate(row)):raise ValueError('nonlocal coding cell')
   groups.append((table,grid,m,para))
  except ValueError:
   result.value['source']['unreadTables'].append({'table':table['table'],'reason':'coding-title-or-grid-unread'});result.warn('coding-title-or-grid-unread: '+str(table['table']))
   if name:result.refuse(name)
 result.sync();keys=[(m[1],m[4],m[5],m[6])for _,_,m,_ in groups]
 for gi,(table,grid,m,para)in enumerate(groups):
  name=m[1];rwy=m[4];runways=[rwy+'L',rwy+'R']if m[6]else[rwy+(m[5]or'')];legs=[];missing={'prose-applicability','horizontal-accuracy-unverified'};invalid=False
  if keys.count(keys[gi])>1:result.refuse(name);result.warn(name+': duplicate-route');continue
  for ri,row in enumerate(grid[1:],1):
   values=[v['cell']['text']for v in row];ident,term,fly,course,turn,alt,distance,speed=values[:8]
   if term not in ('IF','TF','CF','DF','CA','FM')or ident not in EMPTY and not ID.fullmatch(ident)or term not in ('CA','FM')and ident in EMPTY:invalid=True;break
   cells=[source_cell(table,v,sha)for v in row];leg={'id':None if ident in EMPTY else ident,'leg':term,'lat':None,'lon':None,'alt':None,'kt':None,'true':None,'crs':None,'nm':None,'turn':None,'over':None,'navigationSpecification':m[2],'sourceCells':cells,'coordinateEvidence':None}
   for value,parser,key in ((course,lambda v:number(v,0,360),'true'),(distance,lambda v:number(v,.001,500),'nm'),(alt,level,'alt')):
    if value not in EMPTY:
     try:leg[key]=parser(value)
     except ValueError:missing.add('cells');result.warn(name+': unread-'+key+':'+str(ri+1))
   if speed not in EMPTY:
    sm=re.fullmatch(r'([+@-])([0-9]{2,3})',speed)
    if not sm or sm[1]!='-'or not 30<=int(sm[2])<=600:missing.add('cells');result.warn(name+': unread-kt:'+str(ri+1))
    else:leg['kt']=int(sm[2])
   if fly in ('Y','N','Yes','No'):leg['over']=fly in ('Y','Yes')
   elif fly not in EMPTY:missing.add('cells');result.warn(name+': unread-over:'+str(ri+1))
   if turn in ('L','R','Left','Right'):leg['turn']={'Left':'L','Right':'R'}.get(turn,turn)
   elif turn not in EMPTY:missing.add('cells');result.warn(name+': unread-turn:'+str(ri+1))
   if len(values)==9 and values[8]not in EMPTY and values[8]!=m[2]:leg['navigationSpecification']=None;missing.add('navigation-specification-conflict');result.warn(name+': navigation-specification-conflict')
   if ident in pool and ident not in bad:leg.update(lat=pool[ident]['lat'],lon=pool[ident]['lon'],coordinateEvidence=pool[ident]['source'])
   else:missing.add('positions')
   if term=='IF'and any(v not in EMPTY for v in (course,distance)):invalid=True;break
   if term in ('TF','CF')and any(leg[k]is None for k in ('true','nm')):missing.add('cells')
   if term in ('CA','DF','FM'):missing.add('path-geometry')
   if term=='FM':leg['gapBefore']=True
   charge(leg);legs.append(leg)
  if invalid or not legs:
   result.value['source']['unreadTables'].append({'table':table['table'],'row':ri+1,'name':name,'reason':'coding-row-unread'});result.sync();result.refuse(name);result.warn(name+': coding-row-unread');continue
  geom=geometry_check(legs);result.append('tables',{'name':name,'title':para['text'],'kind':kind,'icao':icao,'runways':runways,'transition':None,'legs':legs,'reader':dict(READER),'source':{'sha256':sha,'cycle':cycle,'table':table['table'],'title':{'line':para['at'][0],'offset':para['at'][1]}},'status':'doubt','doubt':'geometry'if geom['failed']else'unread','partial':{'read':['coded-legs','source-cells','coordinate-observations'],'unread':sorted(missing)},'chart_data':{'geometry':geom,'coordinateDatum':'WGS84'}})
 if not groups:result.warn('coding-tables-unread')
 return result.finish()
