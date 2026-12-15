"""Pure local native endpoint-turn observations on a named source runway axis.
READS: one original page's native paths/arrows/axis facts, never prior products.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No geometry stitching, inferred category, operational circuit or arrival role.
"""
import json,math,re
from vac_runway_axes import associate
SCHEMA=1
MAX_FRAGMENTS=512
MAX_COMMANDS=32768
MAX_SAMPLES=20000
MAX_CHECKS=100000
MAX_COUNTERTURN=2
MAX_ROWS=32
MAX_OUTPUT=1500000
REF=re.compile(r'[CL][0-9]{1,6}(?::[0-9]{1,4})?')
def point(p):return isinstance(p,(tuple,list)) and len(p)==2 and all(type(v) in (int,float) and -10000<=v<=10000 for v in p)
def vec(a,b):return [b[k]-a[k] for k in (0,1)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def unit(v):
 n=math.hypot(*v);return [x/n for x in v] if n>1e-8 else None

def read(traces,axes,*,icao,kind,existing=()):
 if not isinstance(icao,str) or not re.fullmatch('[A-Z]{4}',icao) or kind not in ('VAC','VACH') or not isinstance(traces,dict) or not isinstance(axes,dict):raise ValueError('endpoint turn inputs')
 sha,page=traces.get('sha256'),traces.get('page')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000 or any(axes.get(k)!=traces.get(k) for k in ('sha256','page')):raise ValueError('endpoint turn source')
 if not isinstance(traces.get('fragments'),list) or len(traces['fragments'])>MAX_FRAGMENTS or not isinstance(traces.get('arrows'),list) or len(traces['arrows'])>64 or not isinstance(axes.get('axes'),list) or len(axes['axes'])>64 or not isinstance(existing,(list,tuple)) or len(existing)>MAX_ROWS:raise ValueError('endpoint turn bound')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'rows':[],'unresolved':[],'stats':{'fragments':len(traces['fragments']),'commands':0,'samples':0,'arrows':len(traces['arrows']),'checks':0,'rows':0},'requiresReview':True,'unread':['arrival-or-circuit-role-unqualified','complete-geometry-unread','aircraft-family-unread']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('endpoint turn work bound')
 old=set()
 for r in existing:
  check()
  if not isinstance(r,dict) or r.get('sha256')!=sha or r.get('page')!=page or not isinstance(r.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',r['runway']) or r.get('hand') not in ('MG','MD'):raise ValueError('endpoint turn existing row')
  old.add((r['runway'],r['hand']))
 for a in axes['axes']:
  check()
  if not isinstance(a,dict) or not isinstance(a.get('runways'),list) or len(a['runways'])>2 or any(not isinstance(n,str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',n) for n in a['runways']) or not isinstance(a.get('diagramPdfXY'),list) or len(a['diagramPdfXY'])!=2 or any(not point(p) for p in a['diagramPdfXY']) or math.dist(*a['diagramPdfXY'])<1 or type(a.get('widthPt')) not in (int,float) or not 0<a['widthPt']<=100 or not isinstance(a.get('runwayEvidence'),list) or len(a['runwayEvidence'])>16:raise ValueError('endpoint turn axis')
 fragments={};ends={}
 for f in traces['fragments']:
  check()
  if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in fragments or not isinstance(f.get('commands'),list) or not 2<=len(f['commands'])<=512 or type(f.get('closed'))is not bool:raise ValueError('endpoint turn fragment')
  fragments[f['id']]=f;out['stats']['commands']+=len(f['commands'])
  if out['stats']['commands']>MAX_COMMANDS:raise ValueError('endpoint turn command bound')
  start=last=None;segments=[]
  for index,c in enumerate(f['commands']):
   check()
   if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('endpoint turn native command')
   if c[0]=='m':
    if start is not None:raise ValueError('endpoint turn multiple moves')
    last=start=list(c[1]);continue
   if last is None:raise ValueError('endpoint turn missing move')
   cs=[last,start] if c[0]=='h' else [last,*c[1:]] if c[0] in ('l','c') else [last,last,*c[1:]] if c[0]=='v' else [last,c[1],c[2],c[2]]
   segments.append((index,cs));last=list(cs[-1])
  if f['closed'] or last==start or any(c[0]=='h' for c in f['commands']):continue
  for reverse in (False,True):
   ordered=[(i,list(reversed(cs))) for i,cs in reversed(segments)] if reverse else segments
   tail=[];selected=[];shaft=0;total=0;positive=negative=0;previous=None;started=False;valid=True
   for index,cs in reversed(ordered):
    check();direction=unit(vec(cs[0],cs[-1]));chord=math.dist(cs[0],cs[-1]);stations=[dot(vec(cs[0],p),direction) for p in cs] if direction else [];straight=direction and all(abs(cross(direction,vec(cs[0],p)))<=.25 for p in cs) and stations==sorted(stations) and all(0<=q<=chord+1e-8 for q in stations)
    if straight:
     first=next((unit(vec(cs[0],p)) for p in cs[1:] if math.dist(p,cs[0])>1e-8),None);last=next((unit(vec(p,cs[-1])) for p in reversed(cs[:-1]) if math.dist(p,cs[-1])>1e-8),None)
     straight=first is not None and last is not None and dot(first,direction)>=math.cos(math.radians(5)) and dot(last,direction)>=math.cos(math.radians(5))
    if straight:
     if previous is not None and dot(direction,previous)<math.cos(math.radians(15)):valid=False;break
     if started:break
     previous=direction;shaft+=chord;tail.append(index)
     if len(tail)>3 or shaft>40:valid=False;break
     continue
    if len(cs)!=4:valid=False;break
    started=True;selected.append(index);pts=[]
    for i in range(17):
     check();out['stats']['samples']+=1
     if out['stats']['samples']>MAX_SAMPLES:raise ValueError('endpoint turn sample bound')
     t=i/16;pts.append([sum(math.comb(3,j)*(1-t)**(3-j)*t**j*cs[j][k] for j in range(4)) for k in (0,1)])
    begin=next((vec(cs[0],p) for p in cs[1:] if math.dist(p,cs[0])>1e-8),None);end=next((vec(p,cs[-1]) for p in reversed(cs[:-1]) if math.dist(p,cs[-1])>1e-8),None)
    vs=([begin] if begin else [])+[vec(a,b) for a,b in zip(pts,pts[1:]) if math.dist(a,b)>.000001]+([end] if end else [])
    for a,b in zip(vs,vs[1:]):
     check();angle=math.degrees(math.atan2(cross(a,b),dot(a,b)));total+=angle
     if angle>0:positive+=angle
     else:negative-=angle
    if not vs:valid=False;break
    if previous is not None:
     check();end_direction=unit(vs[-1]);junction=math.degrees(math.atan2(cross(end_direction,previous),dot(end_direction,previous)))
     if abs(junction)>15+1e-8:valid=False;break
     total+=junction
     if junction>0:positive+=junction
     else:negative-=junction
    previous=unit(vs[0])
   counter=negative if total>0 else positive
   if not valid or not selected or counter>MAX_COUNTERTURN+1e-8 or not 15-1e-8<=abs(total)<=125+1e-8:continue
   end=ordered[-1][1][-1];end_controls=ordered[-1][1];tangent=next((unit(vec(p,end)) for p in reversed(end_controls[:-1]) if math.dist(p,end)>1e-8),None)
   if tangent:ends[(f['id'],reverse)]={'end':end,'tangent':tangent,'hand':'MD' if total>0 else 'MG','turn':total,'counter':counter,'indices':sorted(selected),'shafts':sorted(tail)}
 # Each source arrow is checked against its own native painted fragment only.
 seen=set();arrows=[]
 for a in traces['arrows']:
  check()
  if not isinstance(a,dict) or not isinstance(a.get('objectRef'),str) or not REF.fullmatch(a['objectRef']) or a['objectRef'] in seen or not point(a.get('basePdfXY')) or not point(a.get('tipPdfXY')) or not point(a.get('axisPdf')) or not isinstance(a.get('fragments'),list) or len(a['fragments'])>512 or any(not isinstance(ref,str) or ref not in fragments for ref in a['fragments']):raise ValueError('endpoint turn arrow')
  direction=unit(vec(a['basePdfXY'],a['tipPdfXY']))
  if direction is None or abs(math.hypot(*a['axisPdf'])-1)>1e-6 or dot(direction,a['axisPdf'])<1-1e-6:raise ValueError('endpoint turn arrow axis')
  seen.add(a['objectRef']);arrows.append(a)
 associations=associate(arrows,axes)
 for a,association in zip(arrows,associations):
  check();axis=association['axis']
  if axis is None or a.get('ambiguous') or len(a['fragments'])!=1:continue
  if not any(isinstance(r,dict) and r.get('runway')==axis['runways'][0] and r.get('source') is not None for r in axis['runwayEvidence']):continue
  ref=a['fragments'][0];v=vec(a['basePdfXY'],a['tipPdfXY']);length=math.hypot(*v);u=unit(v);hits=[]
  if u is None or not 1<=length<=20:continue
  for reverse in (False,True):
   check();e=ends.get((ref,reverse))
   if e is None:continue
   d=vec(a['basePdfXY'],e['end']);station=dot(d,u)
   if 0<=station<=length and abs(cross(u,d))<=1.5 and dot(e['tangent'],a['axisPdf'])>=math.cos(math.radians(15)):hits.append((reverse,e))
  if len(hits)!=1:
   out['unresolved'].append({'arrowRef':a['objectRef'],'reason':'native-endpoint-turn-unread' if not hits else 'ambiguous-native-endpoint-turn'});continue
  reverse,e=hits[0];runway=axis['runways'][0]
  if (runway,e['hand']) in old:continue
  if len(out['rows'])+len(existing)>=MAX_ROWS:raise ValueError('endpoint turn row bound')
  f=fragments[ref];out['rows'].append({'id':f'{icao}:{runway}:{e["hand"]}:auto-endpoint-p{page}','runway':runway,'hand':e['hand'],'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'chartKind':kind,'page':page,'sha256':sha,'handMethod':'published_native_endpoint_turn','status':'check','requiresReview':True,'unread':['arrival-or-circuit-role-unqualified','aircraft-family-unread','conditions-unread','complete-geometry-unread','runway-base-crosscheck-pending'],'source':{'sha256':sha,'page':page,'arrowRef':a['objectRef'],'turnRef':ref.split(':')[0],'turnRefs':[ref],'turnPath':f['commands'],'turnCommandIndices':e['indices'],'shaftCommandIndices':e['shafts'],'reverse':reverse,'signedTurnDegrees':e['turn'],'counterTurnDegrees':e['counter'],'diagramAxisPdfXY':axis['diagramPdfXY'],'runwayEvidence':axis['runwayEvidence'],'geometryAdded':False}});old.add((runway,e['hand']))
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('endpoint turn output bound')
 return out
