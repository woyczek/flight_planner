"""Pure indexed inline-point IndSub source variant.
READS: supplied original cover, GEN, datum, menu, register, ENR texts and parameters.
WRITES: none; returns source facts for data/sia/<zone>/<filename>.geojson assembly.
Shared HTML capture, source provenance, coordinates, direction and geometry kernels;
no country/host dispatch, network, base, preceding output or clock.
"""
import json,math,re
from html.parser import HTMLParser
from aip.common import Refusal,lines_of,MAX_NM
from aip.html_tables import Tables,PointRegistry,nm,feed_bounded,text_of
from aip.paired_cover import authority_statement
from aip.indsub_sections import source,inline_point,datum_contradiction
import aip_directions as directions
import eaip_annexe15 as core

MAX_MEMBER=8000000
MAX_TOTAL=64000000
MAX_MEMBERS=192
MAX_ROWS=100000
MAX_CELLS=100000
MAX_POINTS=20000
MAX_SEGMENTS=60000
MAX_OUTPUT=16000000
ROLES=('routes','routes2','routes3')
CODE=re.compile(r'[A-Z]{1,2}[0-9]{1,4}[A-Z]?')
TABLE=re.compile(r'ENR_3_([12])_([A-Z]{1,2}[0-9]{1,4}[A-Z]?)_IndSubTable')
DATE=re.compile(r'([0-9]{1,2}) ([A-Za-z]{3}) (20[0-9]{2})')
SYMBOL=re.compile(r"([0-9]{2})°([0-9]{2})'([0-9]{2}(?:[.][0-9]{1,6})?)(?:''|\"|″)([NS]) +([0-9]{3})°([0-9]{2})'([0-9]{2}(?:[.][0-9]{1,6})?)(?:''|\"|″)([EW])")
GEN_DATUM=re.compile(r'All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System *[-–—] *1984 \(WGS-84\) geodetic reference datum[.]')
C1='ROUTEDESIGNATOR(RCP)(RSP)NAMEOFSIGNIFICANTPOINTSCOORDINATES'
C2='ROUTEDESIGNATORNAMEOFSIGNIFICANTPOINTSCOORDINATES'
LAST='REMARKSCONTROLLINGUNITLOGONADDRESSFREQUENCY/SATVOICERCPANDRSP'
HEADERS={
 (C1,'TRACKMAGVORRDLDIST(NM)(COP)','UPPERLIMITLOWERLIMITMINIMUMFLIGHTALTITUDEAIRSPACECLASSIFICATION','LATERALLIMITS(NM)MOCA','DIRECTIONOFCRUISINGLEVELS',LAST):(7,1,2,None,False),
 (C2,'TRACKMAGREVTRACKMAGLENGTH(NM)','UPPERLIMITLOWERLIMITORMEAAIRSPACECLASS','LATERALLIMITS(NM)MOCA','DIRECTIONOFCRUISINGLEVELS','REMARKS'):(7,1,2,None,False),
 (C2,'WAYPOINTFORMATION(ANGLEANDDISTANCEINDICATION)ELEVATIONOFDMEANTENNA','TRACKMAGREVTRACKMAGLENGTH(NM)','UPPERLIMITLOWERLIMITAIRSPACECLASS','DIRECTIONOFCRUISINGLEVELS','PBNTYPE','REMARKS'):(8,2,3,6,False),
 (C1,'WAY-POINTVOR/DMEIDENTBRG&DISTELEVDMEANTENNA','GEODESICDIST(NM)','UPPERLIMITLOWERLIMITAIRSPACECLASSIFICATION','DIRECTIONOFCRUISINGLEVELSODDEVEN','NAVIGATIONACCURACYREQUIREMENT',LAST):(8,2,3,6,True)}

REFERENCE_TABLE=re.compile(r'ENR_3_([12])_([A-Z]{1,2}[0-9]{1,4}[A-Z]?)_{1,2}IndSubTable')
REFERENCE_HEADERS={
 (C2,'WAYPOINTFORMATION(ANGLEANDDISTANCEINDICATION)ELEVATIONOFDMEANTENNA','REFERENCETRACKMAGREVTRACKMAGLENGTH','UPPERLIMITLOWERLIMITAIRSPACECLASS','DIRECTIONOFCRUISINGLEVELS','RNP/RNAVTYPE&ACCURACY','REMARKS'):(8,2,3,6,False),
 (C2,'TRACKMAGREVTRACKMAGLENGTH','UPPERLIMITLOWERLIMITMEAAIRSPACECLASS','LATERALLIMITS(NM)MOCA','DIRECTIONOFCRUISINGLEVELS','REMARKS'):(7,1,2,None,False)}
RNAV_REFERENCE_TABLE=re.compile(r'ENR_3_([12])_([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?:_\(RNAV_?([1-9][0-9]?)\))?_{1,2}IndSubTable')
RNAV_TITLE=re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?)(?: *\(RNAV *([1-9][0-9]?)\))?')
RNAV_REFERENCE_HEADERS={**REFERENCE_HEADERS,
 (C2,'WAYPOINTFORMATION(ANGLEANDDISTANCEINDICATION)ELEVATIONOFDMEANTENNA','REFERENCETRACKMAGREVTRACKMAGLENGTH','UPPERLIMITLOWERLIMITAIRSPACECLASS','DIRECTIONOFCRUISINGLEVELS','NAVIGATIONACCURACYREQUIREMENT','REMARKS'):(8,2,3,6,False)}

def table_pattern(box):
 return RNAV_REFERENCE_TABLE if box.get('titleStyle')=='rnav-suffix'else REFERENCE_TABLE if box.get('headerStyle')=='reference-track'else TABLE

REFERENCE_DATUM=re.compile(r'All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System (?:(?:--|[-–—]) )?1984 \(WGS[- ]84\) geodetic reference datum[.]')
MAX_DATUM_CHAPTERS=8

def reference_datum_visible(source):
 from aip.notice_text import visible_notice
 rows=lines_of(visible_notice(source));kept=[]
 for i,line in enumerate(rows):
  # A printed GEN heading is not a contrary datum value. Only its exact,
  # immediately following WGS84 assertion qualifies this heading form.
  if line=='Datum'and i+1<len(rows)and re.fullmatch(r'The World Geodetic System *(?:--|[-–—]) *1984 \(WGS-84\) is used[.]',rows[i+1]):continue
  kept.append(line)
 return '\n'.join(kept)

def datum_texts(m):
 rows=m.get('datum');rows=[rows]if isinstance(rows,str)else rows
 if not isinstance(rows,list)or not 1<=len(rows)<=MAX_DATUM_CHAPTERS or any(not isinstance(s,str)for s in rows)or len(set(rows))!=len(rows):fail('bad-values','bounded distinct GEN datum chapters required')
 return rows

def flat(s):return ''.join(s.upper().split())
def fail(reason,text):raise Refusal(reason,text)
def values(row):
 out=[]
 for c in row['cells']:
  if len(c['parts'])>=1900:fail('too-many-objects','source cell fragment bound')
  t=' '.join(''.join(c['parts']).split())
  if len(t)>8192:fail('bad-values','source cell text bound')
  out.append(t)
 return out

class Capture(Tables):
 def handle_starttag(self,tag,attrs):
  if len(attrs)>24 or len({k for k,v in attrs})!=len(attrs):fail('bad-values','ambiguous source attributes')
  d=dict(attrs);classes=(d.get('class')or'').split();marked=tag in ('del','s','strike')or 'hidden'in d or any('deleted'in c.lower()or c=='sdParams'for c in classes)or bool(re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden|text-decoration\s*:\s*line-through)\b',d.get('style')or'',re.I))
  if marked:attrs=[(k,v)for k,v in attrs if k!='class']+[('class',' '.join(classes+['deleted']))]
  if tag in ('td','th')and self.row is not None and self.target and self.depth==self.target['depth']and len(self.row['cells'])>=64:fail('too-many-objects','source row cell bound')
  super().handle_starttag(tag,attrs)
  if marked and self.row is not None:
   if self.cell is not None:self.cell['unqualified']=True
   else:self.row['unqualified']=True
 def handle_data(self,t):
  if self.cell is not None:
   n=self.cell.get('capturedChars',0)+len(t)
   if n>8192 or len(self.cell['parts'])>=1900:fail('too-many-objects','source cell bound')
   self.cell['capturedChars']=n
  super().handle_data(t)

class Links(HTMLParser):
 VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
 def __init__(self,text):
  super().__init__(convert_charrefs=True);self.links=set();self.count=0;self.stack=[];feed_bounded(self,text);self.close()
  if self.stack:fail('bad-values','unfinished menu markup')
 def handle_starttag(self,tag,attrs):
  if len(attrs)>24 or len({k for k,v in attrs})!=len(attrs):fail('bad-values','menu attributes unread')
  d=dict(attrs);hidden=bool(self.stack and self.stack[-1][1])or any('deleted'in c.lower()for c in (d.get('class')or'').split())or tag in ('script','style')
  if tag not in self.VOID:
   self.stack.append((tag,hidden))
   if len(self.stack)>64:fail('too-many-objects','menu depth bound')
  if tag!='a':return
  link=d.get('href');self.count+=1
  if self.count>10000:fail('too-many-objects','menu link bound')
  if not hidden and isinstance(link,str)and len(link)<=240:self.links.add(link.split('#',1)[0])
 def handle_endtag(self,tag):
  if tag in self.VOID:return
  for i in range(len(self.stack)-1,-1,-1):
   if self.stack[i][0]==tag:
    del self.stack[i:];break


def members_of(m):
 if not isinstance(m,dict)or set(m)-{'cover','gen','datum','points','menu','register',*ROLES}or any(not isinstance(m.get(k),str)for k in ('cover','gen','points','menu')):fail('not-enr','original indexed member roles required')
 pages=[]
 for role in ROLES:
  if role not in m:continue
  rows=m[role]if isinstance(m[role],list)else[m[role]]
  if not 1<=len(rows)<=64 or any(not isinstance(s,str)for s in rows):fail('too-many-pages','route role text bound')
  pages.extend((role,i,s)for i,s in enumerate(rows))
 if not 1<=len(pages)<=MAX_MEMBERS or any(not isinstance(s,str)for s in m.values()if not isinstance(s,list)):fail('too-many-pages','indexed member bound')
 datums=datum_texts(m)
 try:sizes=[len(s.encode('utf-8'))for s in [v for k,v in m.items()if k not in (*ROLES,'datum')]+datums+[s for _,_,s in pages]]
 except UnicodeError:fail('bad-values','original UTF-8 required')
 if any(n>MAX_MEMBER for n in sizes)or sum(sizes)>MAX_TOTAL:fail('too-many-pages','indexed source byte bound')
 return pages

def issue(m,p):
 box=p['layout']
 from aip.notice_text import visible_notice
 shown=' '.join(visible_notice(m['cover']).split())if box.get('headerStyle')=='reference-track'else' '.join(lines_of(text_of(m['cover'])))
 def dt(label):
  found=re.findall(label+r' *: *([0-9]{1,2}) ([A-Za-z]{3}) (20[0-9]{2})',shown)
  if len(found)!=1 or box.get('headerStyle')=='reference-track'and len(re.findall(label+r' *:',shown))!=1:fail('no-amendment','one complete cover date required')
  d=core.date_of(found[0][0],found[0][1].upper(),found[0][2])
  if not d:fail('no-amendment','invalid cover date')
  return d
 effective,published=dt('Effective date'),dt('Publication date')
 if published>effective:fail('no-amendment','publication follows application')
 if box['coverStyle']in ('visible-airac','visible-hyphen-airac','visible-short-airac'):
  numbers=re.findall(r'\bAIRAC AIP AMDT ([0-9]{1,3})/([0-9]{2})(?![0-9])',shown)
  if box['coverStyle']in ('visible-hyphen-airac','visible-short-airac'):
   records=[s for s in lines_of(visible_notice(m['cover']))if s.startswith('AIRAC AMDT')];numbers=[]
   if not 1<=len(records)<=4:fail('no-amendment','bounded printed amendment records required')
   pattern=re.compile(r'AIRAC AMDT ([0-9]{1,3})-([0-9]{2})(?: *\()?')if box['coverStyle']=='visible-hyphen-airac'else re.compile(r'AIRAC AMDT ([0-9]{1,3})/([0-9]{2})(?: *\()?')
   for record in records:
    matched=pattern.fullmatch(record)
    if not matched:fail('no-amendment','unread printed AIRAC amendment')
    numbers.append(matched.groups())
  if not 1<=len(numbers)<=4 or len(set(numbers))!=1:fail('no-amendment','unambiguous printed AIRAC number required')
  number,year=numbers[0]
 else:
  if not isinstance(m.get('register'),str):fail('no-amendment','original register required')
  candidates=[];seen=set();count=0
  for t in Capture(m['register'],classes=('GEN_0_2_table',)).tables:
   rows=t['rows']
   if len(rows)<2 or values(rows[0])!=['AIRAC AIP AMENDMENT']or values(rows[1])!=['NR/Year','Publication date','Effective Date','Inserted by']:continue
   for row in rows[2:]:
    if row['deleted']:continue
    if row.get('unqualified')or any(c.get('unqualified')for c in row['cells']):fail('no-amendment','unqualified register row')
    count+=1
    if count>1024:fail('too-many-objects','register row bound')
    v=values(row);mnum=re.fullmatch(r'AIRAC AIP AMDT ([0-9]{1,3})/([0-9]{2})',v[0])if len(v)==4 else None;dates=[]
    for value in v[1:3]:
     match=DATE.fullmatch(value);dates.append(core.date_of(match[1],match[2].upper(),match[3])if match else None)
    if not mnum or len(dates)!=2 or not all(dates)or dates[0]>dates[1]or dates[1][2:4]!=mnum[2]or tuple(dates)in seen:fail('no-amendment','register row inconsistent')
    seen.add(tuple(dates));candidates.append((dates[1],dates[0],mnum[1],mnum[2]))
  if not candidates or max(candidates)[:2]!=(effective,published):fail('no-amendment','cover/register dates disagree')
  effective,published,number,year=max(candidates)
 if not 1<=int(number)<=999 or effective[2:4]!=year:fail('no-amendment','cover amendment year mismatch')
 return {'date':effective,'amdt':str(int(number))+'/'+effective[:4]}

def identify(m,p):
 if not isinstance(p,dict)or not isinstance(p.get('layout'),dict):fail('bad-values','indexed profile required')
 pages=members_of(m);box=p['layout'];bounds=box.get('bounds')
 if set(box)-{'routeLayout','coverStyle','parts','bounds','datum','datumRef','authorityStatement','headerStyle','titleStyle'}or box.get('routeLayout')!='indexed-inline'or box.get('coverStyle')not in ('visible-airac','registered-airac','visible-hyphen-airac','visible-short-airac')or box.get('datum')!='WGS84'or box.get('datumRef')!='GEN 2.1':fail('bad-values','closed indexed declaration required')
 if not isinstance(bounds,list)or len(bounds)!=4 or any(type(n)not in (int,float)or not -180<=n<=180 or not math.isfinite(n)for n in bounds)or not -90<=bounds[0]<bounds[1]<=90 or not bounds[2]<bounds[3]:fail('bad-values','indexed geographic bound')
 reference=box.get('headerStyle')=='reference-track'
 if box.get('headerStyle')not in (None,'reference-track')or reference!=(box['coverStyle']in ('visible-hyphen-airac','visible-short-airac'))or not reference and not isinstance(m.get('datum'),str):fail('bad-values','closed indexed header/cover pairing required')
 if box.get('titleStyle')not in (None,'rnav-suffix')or box.get('titleStyle')and not reference:fail('bad-values','closed indexed title style required')
 parts=box.get('parts')
 if not isinstance(parts,list)or not 1<=len(parts)<=2 or any(not isinstance(s,str)or s not in ('3.1','3.2')for s in parts)or len(set(parts))!=len(parts):fail('bad-values','closed indexed parts required')
 from aip.notice_text import visible_notice
 statement=authority_statement(box);owner=' '.join(visible_notice(m['gen']).split())if reference else' '.join(lines_of(text_of(m['gen'])));cover=' '.join(visible_notice(m['cover']).split())if reference else' '.join(lines_of(text_of(m['cover'])))
 if not statement or statement not in owner or any(not isinstance(p.get(k),str)or not 1<=len(p[k])<=80 or p[k].casefold()not in owner.casefold()for k in ('country','publisher'))or p['country'].casefold()not in cover.casefold():fail('not-enr','visible publishing authority required')
 latest=issue(m,p)
 for chapter in datum_texts(m):
  visible_datum=lines_of(visible_notice(chapter)if reference else text_of(chapter))
  if not any((REFERENCE_DATUM if reference else GEN_DATUM).fullmatch(s)for s in visible_datum):fail('bad-values','complete GEN WGS84 paragraph required')
 menu_names=Links(m['menu']).links;spec=p.get('members',{});menu=spec.get('menu')if isinstance(spec,dict)else None
 if not isinstance(spec,dict)or set(spec)!=set(m)or not isinstance(menu,str):fail('bad-values','explicit indexed member names required')
 for value in spec.values():
  names=value if isinstance(value,list)else[value]
  if not names or any(not isinstance(n,str)or len(n)>240 or not n or n.startswith('/')or '\\'in n or any(v in ('.','..','')for v in n.split('/'))or any(ord(c)<32 for c in n)for n in names):fail('bad-values','relative source member names required')
 prefix=menu.rsplit('/',1)[0]+'/'if isinstance(menu,str)and'/'in menu else''
 for role,idx,s in [('gen',0,m['gen']),('points',0,m['points'])]+[('datum',i,s)for i,s in enumerate(datum_texts(m))]+([('register',0,m['register'])]if box['coverStyle']=='registered-airac'else[])+pages:
  listed=spec.get(role);name=listed[idx]if isinstance(listed,list)and idx<len(listed)else listed if idx==0 else None
  if not isinstance(name,str)or not name.startswith(prefix)or name[len(prefix):]not in menu_names:fail('not-enr','member not explicitly linked by supplied menu')
  visible=reference_datum_visible(s)if reference and role=='datum'else visible_notice(s)if reference and role=='gen'else text_of(s)
  if datum_contradiction(visible)or re.search(r'\b(?:OSGB36|International 1909)\b',visible,re.I):fail('bad-values','unqualified source datum')
  heads=lines_of(visible)[:40];wanted='GEN 0.2'if role=='register'else'GEN 0.1'if role=='gen'else'GEN 2.1'if role=='datum'else'ENR 4.4'if role=='points'else None
  if wanted and not any(h==wanted or h.startswith(wanted+' ')for h in heads):fail('not-enr','indexed source section required')
  if wanted is None:
   published_parts={match[1]for t in Capture(s,classes=('ENR_3_1_table','ENR_3_2_table')).tables for c in (t['attrs'].get('class')or'').split()if(match:=table_pattern(box).fullmatch(c))}
   printed={part for part in ('3.1','3.2')if any(h=='ENR '+part or h.startswith('ENR '+part+' ')for h in heads)}
   if len(published_parts)!=1 or not published_parts<={part[-1]for part in parts}or printed and {p[-1]for p in printed}!=published_parts:fail('not-enr','indexed route section/class mismatch')
 return {'latest':latest,'pages':len(pages)+1}

def distance(value,bare):
 if bare:m=re.fullmatch(r'([0-9]{1,4}(?:[.][0-9]{1,2})?)',value);tracks=[]
 else:
  m=re.fullmatch(r'([0-9]{3}(?:[.][0-9]{1,2})?°|-)(?: *(?:/| +) *([0-9]{3}(?:[.][0-9]{1,2})?°|-))? +([0-9]{1,4}(?:[.][0-9]{1,2})?) NM',value)
  tracks=[float(v.rstrip('°'))for v in m.groups()[:2]if v and v!='-']if m else[]
 if not m:return None
 n=float(m[1]if bare else m[3])
 return (n,tracks)if 0<n<=MAX_NM and all(v<=360 for v in tracks)else None

def limits(value,minimum=False):
 token=r'(?:FL *[0-9]{2,3}|[0-9]{3,5} FT(?: AMSL| MSL)?|UNL|SFC|GND)';tail='(?: ('+token+'))?'if minimum else'';m=re.fullmatch('('+token+') ('+token+')'+tail+r'(?: Class: [A-G-])?',value)
 if not m or any(v in ('UNL','SFC','GND')or v.endswith(' FT')for v in m.groups()[:2]):return None,None,m[3]if m and minimum else None
 up,lo=core.level_ft(m[1]),core.level_ft(m[2]);return (lo,up,m[3]if minimum else None)if lo is not None and up is not None and 0<=lo<=up<=100000 else(None,None,None)

def reference_limits(value,minimum):
 token=r'(?:FL *[0-9]{2,3}|[0-9]{3,5} FT (?:AMSL|MSL)|UNL)'
 tail='(?: ('+token+'))?'if minimum else''
 m=re.fullmatch('('+token+') ('+token+')'+tail+r' (?:(?:CLASS|Class) [A-G]|\(Class [A-G](?:/[A-G]){0,6}\))',value)
 if not m or m[2]=='UNL':return None,None,None
 up=None if m[1]=='UNL'else core.level_ft(m[1]);lo=core.level_ft(m[2])
 if lo is None or not 0<=lo<=100000 or up is not None and not lo<=up<=100000:return None,None,None
 return lo,up,m[3]if minimum else None

def point(value,bounds):
 result=inline_point(value,bounds)
 if result:return result
 match=re.fullmatch(r"[▲△∆Δ]? *[A-Z][A-Z /-]{1,80} NDB '([A-Z0-9]{2,6})' ([0-9]{6}(?:[.][0-9]{1,6})?[NS]) +([0-9]{7}(?:[.][0-9]{1,6})?[EW])",value)
 return inline_point(match[1]+' '+match[2]+' '+match[3],bounds)if match else None

def read(m,p):
 identify(m,p);reference=p['layout'].get('headerStyle')=='reference-track';extended=p['layout'].get('titleStyle')=='rnav-suffix';pages=members_of(m);registry=PointRegistry();segments=[];budget=0;stats={k:0 for k in ('rows','cells','headers','routes','unread','deleted','distance_rejected','published_gaps','unsupported_tables')}
 def charge(v):
  nonlocal budget
  budget+=len(json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')))
  if budget>MAX_OUTPUT:fail('too-many-objects','indexed retained JSON bound')
 def tables(text,classes):
  for t in Capture(text,classes=classes).tables:
   stats['rows']+=len(t['rows']);stats['cells']+=sum(len(r['cells'])for r in t['rows'])
   if stats['rows']>MAX_ROWS or stats['cells']>MAX_CELLS:fail('too-many-objects','indexed rows/cells bound')
   yield t
 def remember(pt,evidence):
  if pt:
   if pt['id']not in registry.points and len(registry.points)>=MAX_POINTS:fail('too-many-objects','indexed point bound')
   pt['htmlSource']=evidence;charge(pt);registry.remember(pt)
 datum_sources=[source(m,'datum',i)for i in range(len(datum_texts(m)))]if reference else[]
 if reference:stats['datum_chapters']=len(datum_sources)
 origin=source(m,'points',0)
 for t in tables(m['points'],('ENR_4_4_table',)):
  rows=t['rows'];head=[flat(v)for v in values(rows[0])]if rows else[]
  if rows and (rows[0]['deleted']or rows[0].get('unqualified')or any(c.get('unqualified')for c in rows[0]['cells'])):stats['unread']+=len(rows);continue
  if head not in (['NAME-CODEDESIGNATOR','COORDINATES','ATSROUTEOROTHERROUTE'],['重要點NAME-CODEDESIGNATOR','坐標COORDINATES','航路ATSROUTEOROTHERROUTE','備註REMARKS'],*([['NAME-CODEDESIGNATOR','COORDINATES','ATSROUTEOROTHERROUTE','REMARKS']]if reference else[])):stats['unread']+=len(rows);continue
  stats['headers']+=1
  for ri,row in enumerate(rows[1:],1):
   v=values(row);bad=[i for i,c in enumerate(row['cells'])if c.get('unqualified')]
   if row['deleted']or row.get('unqualified')or any(i in bad for i in (0,1)):stats['deleted']+=1;continue
   if v==list(map(str,range(1,len(head)+1))):stats['headers']+=1;continue
   if len(v)!=len(head)or not re.fullmatch(r'[A-Z][A-Z0-9]{1,5}',v[0]):stats['unread']+=1;continue
   coordinate=v[1];match=SYMBOL.fullmatch(coordinate)
   if match:
    g=list(match.groups());coordinate=''.join(g[:4])+' '+''.join(g[4:])
   pt=point(v[0]+' '+coordinate,p['layout']['bounds'])
   if pt:pt['remarks']='; '.join(v[2:]);remember(pt,dict(origin,table=t['attrs'].get('id'),row=ri,raw=v,unqualifiedColumns=bad))
   else:stats['unread']+=1
 seen_routes=set()
 for role,mi,text in pages:
  origin=source(m,role,mi)
  for ti,t in enumerate(tables(text,('ENR_3_1_table','ENR_3_2_table'))):
   rows=t['rows'];ids={tuple(x.groups())for c in (t['attrs'].get('class')or'').split()if(x:=table_pattern(p['layout']).fullmatch(c))};h=(RNAV_REFERENCE_HEADERS if extended else REFERENCE_HEADERS if reference else HEADERS).get(tuple(flat(v)for v in values(rows[0])))if rows else None
   if len(ids)!=1 or not h or rows[0]['deleted']or any(c.get('unqualified')for c in rows[0]['cells']):stats['unsupported_tables']+=1;stats['unread']+=len(rows);continue
   identity=next(iter(ids));part,code=identity[:2];title_nav=identity[2]if extended else None
   if (part,code)in seen_routes:fail('bad-values','duplicate source route table')
   seen_routes.add((part,code));width,distcol,bandcol,navcol,bare=h;start=2 if bare else 3;expected=list(map(str,range(1,width)))
   if any(r['deleted']or r.get('unqualified')or any(c.get('unqualified')for c in r['cells'])for r in rows[:start]):stats['unread']+=len(rows);continue
   if len(rows)<=start or values(rows[start-1])!=expected or not bare and [flat(v)for v in values(rows[1])]!=['ODD','EVEN']:stats['unread']+=len(rows);continue
   expected_spans=[1]*len(rows[0]['cells']);expected_spans[4]=2
   downs=[1]*len(expected_spans)if bare else[1 if i==4 else 2 for i in range(len(expected_spans))]
   if any(c['attrs'].get('colspan','1')!=str(n)or c['attrs'].get('rowspan','1')!=str(d)for c,n,d in zip(rows[0]['cells'],expected_spans,downs)):stats['unread']+=len(rows);continue
   if any(c['attrs'].get('colspan','1')!=str(n)or c['attrs'].get('rowspan','1')!='1'for c,n in zip(rows[start-1]['cells'],expected_spans)):stats['unread']+=len(rows);continue
   header=False;previous=pending=None;point_row=None;notes=[]
   for ri,row in enumerate(rows[start:],start):
    v=values(row);bad=[i for i,c in enumerate(row['cells'])if c.get('unqualified')]
    if row['deleted']or row.get('unqualified'):stats['deleted']+=1;previous=pending=None;continue
    named=RNAV_TITLE.fullmatch(v[0])if extended and v else None
    if v and (v[0]==code if not extended else named is not None and named[1]==code and named[2]==title_nav):
     if 0 in bad:stats['unread']+=1;header=False;previous=pending=None;continue
     if header:stats['unread']+=1
     header=True;previous=pending=None;stats['routes']+=1;notes=v[1:];continue
    if not header:stats['unread']+=bool(v);continue
    if extended and v and CODE.fullmatch(v[0].split(' ',1)[0]):stats['unread']+=1;header=False;previous=pending=None;continue
    if len(v)!=width or any(c['attrs'].get('colspan','1')!='1'or c['attrs'].get('rowspan','1')!='1'for c in row['cells']):stats['unread']+=1;previous=pending=None;continue
    if v[0]:
     if CODE.fullmatch(v[0].split(' ',1)[0]if extended else v[0]):stats['unread']+=1;header=False;previous=pending=None;continue
     pt=point(v[0],p['layout']['bounds'])if 0 not in bad else None;remember(pt,dict(origin,table=ti,row=ri,raw=v))
     if previous and pt and pending:
      if previous['id']!=pt['id']and abs(nm(previous,pt)-pending['nm'])<=max(.25,.02*pending['nm']):
       if len(segments)>=MAX_SEGMENTS:fail('too-many-objects','indexed segment bound')
       s={'route':code,'a':previous,'b':pt,'page':None,**pending};s['htmlSource']['pointRows'].append(ri);charge(s);segments.append(s)
      else:stats['distance_rejected']+=1
     elif previous or pt is None:stats['unread']+=1
     previous,pending,point_row=pt,None,ri;continue
    if not any(v):
     if previous:stats['published_gaps']+=1
     previous=pending=None;continue
    if pending:stats['unread']+=1;previous=None
    pending=None
    if previous is None or row['attrs'].get('id')!=previous['id']+'_1':stats['unread']+=1;previous=None;continue
    measured=distance(v[distcol],bare)if distcol not in bad else None
    if measured is None:stats['published_gaps']+=1;previous=None;continue
    lo,up,minimum=(reference_limits if reference else limits)(v[bandcol],width==7)if bandcol not in bad else(None,None,None);flow=directions.columns([v[4],v[5]]if not {4,5}.intersection(bad)else['UNREAD','UNREAD'],{'mode':'arrows-by-series','columns':{'odd':0,'even':1}})
    if 'levelDirections'in flow:flow['levelDirections']={k:flow['levelDirections'][k]for k in sorted(flow['levelDirections'])}
    nav=re.fullmatch(r'\(?((?:RNAV|RNP) [1-9][0-9]?)\)?',v[navcol])if navcol is not None and navcol not in bad else None
    nav_spec=nav[1]if nav else None
    if extended and title_nav:
     if navcol is not None and navcol not in bad and v[navcol]in (title_nav,'('+title_nav+')'):nav_spec='RNAV '+title_nav
     if nav_spec!='RNAV '+title_nav:nav_spec=None
    pending={'nm':measured[0],'trk':None,'lower':lo,'upper':up,'navSpec':nav_spec,'magneticTrackObservations':measured[1],'minimumFlightAltitudeText':minimum,'remarks':v[-1],'incomplete':['member-edition-unverified','track-reference','availability','aircraft-eligibility','other-published-constraints']+(['vertical-limits']if lo is None or reference and up is None else[])+([]if flow.get('dir')else['direction'])+(['navigation-specification']if extended and navcol is not None and nav_spec is None else[]),**flow,'htmlSource':dict(origin,tableIndex=ti,row=ri,pointRows=[point_row],raw=v,unqualifiedColumns=bad,heading=values(rows[0]),routeRemarks=notes,editionBasis='supplied-cover-and-menu-only')}
    if reference and pending is not None:pending['htmlSource']['datumSources']=datum_sources
   if pending:stats['unread']+=1
 points,kept=registry.settle(segments);stats.update(conflicting_points=len(registry.conflicts),precision_reconciled=len(registry.reconciled),unjoined=stats['unread']+stats['distance_rejected']+stats['published_gaps']+len(segments)-len(kept));result={'points':points,'segments':kept,'extra':('nm','navSpec','magneticTrackObservations','minimumFlightAltitudeText','remarks','incomplete','htmlSource'),'stats':stats}
 if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:fail('too-many-objects','indexed result bound')
 return result
