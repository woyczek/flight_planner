"""Pure source diagram axes from measured black runway-strip glyphs.
READS: native commands/labels and RWY/QFU cells of the SAME supplied VAC page.
WRITES: none; returns source evidence for data/sia/vac/<ICAO>.json assembly.
Diagram endpoints are not published thresholds. No base, file, network or clock.
"""
import json,math,re
MAX_OBJECTS=6000
MAX_COMMANDS=250000
MAX_CANDIDATES=64
MAX_STRIPS=32
MAX_CHECKS=50000
MAX_OUTPUT=128000
_RW=re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
_Q=re.compile(r'((?:[0-2][0-9]{2}|3[0-5][0-9]|360))[°º]')
_REF=re.compile(r'[CLR][0-9]{1,6}')

def point(p):return isinstance(p,(list,tuple)) and len(p)==2 and all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in p)
def vec(a,b):return [b[0]-a[0],b[1]-a[1]]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def unit(v):
 n=math.hypot(*v)
 return [v[0]/n,v[1]/n] if n>1e-6 else None
def black(c):
 if type(c) in (int,float):c=[c]
 if not isinstance(c,(list,tuple)) or len(c) not in (1,3,4) or any(type(v) not in (int,float) or not 0<=v<=1 for v in c):return False
 if len(c)==4:c=[(1-c[i])*(1-c[3]) for i in range(3)]
 return max(c)<.08

def read(objects,records,*,bounds,sha256,page,table=None):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('runway axis identity')
 if not isinstance(objects,list) or len(objects)>MAX_OBJECTS or not isinstance(records,list) or len(records)>4096:raise ValueError('runway axis input bound')
 stats={'objects':len(objects),'commands':0,'candidates':0,'strips':0,'axes':0,'unresolved':0,'checks':0};out={'schema':1,'sha256':sha256,'page':page,'strips':[],'axes':[],'unread':[],'stats':stats,'requiresReview':True}
 def check():
  stats['checks']+=1
  if stats['checks']>MAX_CHECKS:raise ValueError('runway axis work bound')
 def evidence(r):return {'text':r['text'].strip(),'pdfXY':[r['x'],r['y']],'sha256':sha256,'page':page}
 if bounds is None:out['unread']=['map-frame-unread'];return out
 if not isinstance(bounds,(list,tuple)) or len(bounds)!=4 or not point(bounds[:2]) or not point(bounds[2:]) or bounds[0]>=bounds[2] or bounds[1]>=bounds[3]:raise ValueError('runway axis map frame')
 def inside(p):return bounds[0]<=p[0]<=bounds[2] and bounds[1]<=p[1]<=bounds[3]
 def caption(p,a,b):
  direction=unit(vec(a,b));delta=vec(a,p)
  return direction is not None and -100<=dot(delta,direction)<=10 and abs(cross(delta,direction))<=15
 labels=[];headings=[]
 for r in records:
  if not isinstance(r,dict) or not isinstance(r.get('text'),str) or len(r['text'])>500 or not point([r.get('x'),r.get('y')]):raise ValueError('runway axis label')
  if not inside([r['x'],r['y']]):continue
  q=_Q.fullmatch(r['text'].strip())
  if q:headings.append((int(q[1]),r))
  if _RW.fullmatch(r['text'].strip()):labels.append(r)
 if len(headings)>256 or len(labels)>256:raise ValueError('runway axis label candidate bound')
 table_rows=[];bad_headings=set()
 if table is not None:
  if not isinstance(table,dict) or table.get('sha256')!=sha256 or table.get('page')!=page or not isinstance(table.get('rows'),list) or len(table['rows'])>16:raise ValueError('runway axis foreign table')
  for r in table['rows']:
   if not isinstance(r,dict) or not isinstance(r.get('runway'),str) or not _RW.fullmatch(r['runway']) or type(r.get('qfuValue'))is not int or not 0<=r['qfuValue']<=360:raise ValueError('runway axis table row')
   if abs((r['qfuValue']-int(r['runway'][:2])*10+180)%360-180)>5:bad_headings.add(r['qfuValue']);out['unread'].append('runway-qfu-inconsistent');continue
   source=r.get('source');retained=None
   if source is not None:
    if not isinstance(source,dict):raise ValueError('runway axis table provenance')
    retained={}
    for key in ('runway','qfu'):
     cells=source.get(key)
     if not isinstance(cells,list) or not 1<=len(cells)<=8:raise ValueError('runway axis table cell bound')
     retained[key]=[]
     for cell in cells:
      if not isinstance(cell,dict) or not isinstance(cell.get('text'),str) or len(cell['text'])>500 or not point(cell.get('pdfXY')) or cell.get('sha256')!=sha256 or cell.get('page')!=page:raise ValueError('runway axis table cell source')
      retained[key].append({k:cell[k] for k in ('text','pdfXY','sha256','page')})
    printed=''.join(c['text'] for c in retained['qfu']).rstrip('°º')
    if ''.join(c['text'] for c in retained['runway'])!=r['runway'] or not re.fullmatch('[0-9]{3}',printed) or int(printed)!=r['qfuValue']:raise ValueError('runway axis inconsistent table cells')
   table_rows.append({'runway':r['runway'],'qfuValue':r['qfuValue'],'source':retained})
 seen=set();strips=[]
 for o in objects:
  if not isinstance(o,dict) or not isinstance(o.get('ref'),str) or not _REF.fullmatch(o['ref']) or o['ref'] in seen:raise ValueError('runway axis object identity')
  seen.add(o['ref']);path=o.get('path') or []
  if not isinstance(path,(list,tuple)):raise ValueError('runway axis path type')
  stats['commands']+=len(path)
  if stats['commands']>MAX_COMMANDS:raise ValueError('runway axis command bound')
  width=o.get('linewidth');wide=o.get('stroke') and not o.get('fill') and type(width) in (int,float) and 2<=width<=8 and black(o.get('stroking_color'))
  filled=o.get('fill') and black(o.get('non_stroking_color'))
  if not (wide or filled) or not 2<=len(path)<=32:continue
  # PDF dash affects stroked outlines only; it cannot perforate a filled area.
  if wide and o.get('dash') and (not isinstance(o['dash'],(tuple,list)) or o['dash'][0]):continue
  pts=[];edges=[];start=last=None;closed=False;bad=False
  for c in path:
   check()
   if closed:bad=True;break
   if not isinstance(c,(tuple,list)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):bad=True;break
   op=c[0]
   if op=='m':
    if start is not None:bad=True;break
    start=last=list(c[1]);pts.append(last);continue
   if last is None:bad=True;break
   end=start if op=='h' else list(c[-1]);u=unit(vec(last,end));controls=list(c[1:]);pts.extend(controls)
   if u and all(abs(cross(vec(last,p),u))<=.25 for p in controls):edges.append((last,end))
   if op=='h':closed=True
   last=end
  if bad or not pts or any(not inside(p) for p in pts) or filled and not(closed or last==start):continue
  if not edges:continue
  a,b=max(edges,key=lambda v:math.dist(*v));u=unit(vec(a,b));length=math.dist(a,b)
  if not 20<=length<=250:continue
  if wide:
   if any(abs(cross(vec(a,p),u))>.25 for p in pts):continue
   projections=[dot(vec(a,p),u) for p in pts];lo,hi=min(projections),max(projections);w=width;offset=0
  else:
   projections=[dot(vec(a,p),u) for p in pts];sides=[cross(u,vec(a,p)) for p in pts];lo,hi=min(projections),max(projections);w=max(sides)-min(sides);offset=(max(sides)+min(sides))/2
   if not .8<=w<=12 or hi-lo<8*w or sum(math.dist(x,y)>=.65*(hi-lo) and abs(dot(unit(vec(x,y)) or [0,0],u))>=math.cos(math.radians(2)) for x,y in edges)<2:continue
  if not 20<=hi-lo<=250:continue
  ends=[[a[0]+u[0]*t-u[1]*offset,a[1]+u[1]*t+u[0]*offset] for t in (lo,hi)]
  stats['candidates']+=1
  if stats['candidates']>MAX_CANDIDATES:raise ValueError('runway strip candidate bound')
  existing=[]
  for old in strips:
   check()
   if abs(old['widthPt']-w)<=.25 and min(max(math.dist(ends[i],old['diagramPdfXY'][i]) for i in (0,1)),max(math.dist(ends[i],old['diagramPdfXY'][1-i]) for i in (0,1)))<=.75:existing.append(old)
  source={'ref':o['ref'],'commands':[[c[0],*[list(p) for p in c[1:]]] for c in path]}
  if len(existing)==1:existing[0]['source'].append(source);continue
  if len(strips)>=MAX_STRIPS:raise ValueError('runway strip output bound')
  strips.append({'diagramPdfXY':ends,'widthPt':w,'method':'wide-straight-stroke' if wide else 'filled-strip','source':[source]})
 out['strips']=strips;stats['strips']=len(strips)
 for strip in strips:
  ends=strip['diagramPdfXY'];u=unit(vec(*ends));near=[[],[]];extended=[[],[]]
  for value,r in headings:
   p=[r['x'],r['y']]
   for i in (0,1):
    check()
    if math.dist(p,ends[i])<=45 and abs(cross(vec(ends[i],p),u))<=15:near[i].append((value,r))
    if caption(p,ends[i],ends[1-i]):extended[i].append((value,r))
  pairs=[]
  # The existing immediate-caption family has precedence. A new remote caption
  # must not erase a uniquely read local pair on a short parallel runway strip.
  for group in (near,extended):
   for a in group[0]:
    for b in group[1]:
     check()
     if (a[0]-b[0])%360==180:pairs.append((a,b))
   if pairs:break
  if len(pairs)!=1:strip['unread']='heading-association-unresolved';stats['unresolved']+=1;continue
  for index,(heading,r) in enumerate(pairs[0]):
   a,b=ends[index],ends[1-index];opposite=pairs[0][1-index][0];names=[v['runway'] for v in table_rows if v['qfuValue']==heading];method='source-table';runway_evidence=[{'runway':v['runway'],'source':v['source']} for v in table_rows if v['qfuValue']==heading]
   # Parallel runway names in a table do not identify this drawn strip.
   # An incomplete table must not turn a main runway into the only suffix read.
   if len({v['runway'] for v in table_rows if v['qfuValue'] in (heading,opposite)})>2 and not(len(strips)==2 and len(names)==2 and all(n.endswith(('L','R')) for n in names)):names=[];runway_evidence=[]
   if not names and heading not in bad_headings:
    found=[]
    for label in labels:
     check();name=label['text'].strip()
     if caption([label['x'],label['y']],a,b) and abs((heading-int(name[:2])*10+180)%360-180)<=5:
      reciprocal=f'{(int(name[:2])+17)%36+1:02d}'+{'L':'R','R':'L','C':'C'}.get(name[2:],'')
      matches=[]
      for z in labels:
       check()
       if z['text'].strip()==reciprocal and caption([z['x'],z['y']],b,a):matches.append(z)
      if len(matches)==1:found.append(name);runway_evidence.append({'runway':name,'source':{'runway':[evidence(label)],'opposite':[evidence(matches[0])]}})
    names=found;method='map-designators'
   out['axes'].append({'runways':sorted(names),'candidateRunways':sorted(names),'publishedHeading':heading,'diagramPdfXY':[a,b],'widthPt':strip['widthPt'],'stripRefs':[x['ref'] for x in strip['source']],'headingEvidence':[evidence(r),evidence(pairs[0][1-index][1])],'association':method,'runwayEvidence':runway_evidence,'sha256':sha256,'page':page,'requiresReview':True,'unread':['diagram-axis-unqualified','qfu-reference-unqualified','conditions-unread']})
 # Resolve only the published L/R pair, only with two clearly separated axes.
 for heading in sorted({a['publishedHeading'] for a in out['axes']}):
  group=[a for a in out['axes'] if a['publishedHeading']==heading and a['candidateRunways']]
  sets={tuple(a['candidateRunways']) for a in group}
  if len(group)==2 and len(sets)==1:
   names=next(iter(sets));a,b=group;u=unit(vec(*a['diagramPdfXY']));v=unit(vec(*b['diagramPdfXY']));ca=[sum(p[k] for p in a['diagramPdfXY'])/2 for k in (0,1)];cb=[sum(p[k] for p in b['diagramPdfXY'])/2 for k in (0,1)];d=vec(ca,cb);separation=cross(u,d)
   if len(names)==2 and {n[-1] for n in names}=={'L','R'} and len({n[:2] for n in names})==1 and dot(u,v)>=math.cos(math.radians(5)) and 2*max(a['widthPt'],b['widthPt'])<=abs(separation)<=50 and abs(dot(u,d))<=20:
    for axis,side in [(a,'L' if separation>0 else 'R'),(b,'R' if separation>0 else 'L')]:axis['runways']=[next(n for n in names if n.endswith(side))];axis['association']='published-parallel-designators'
  for axis in group:
   if len(axis['runways'])!=1 or sum(axis['runways']==other['runways'] for other in group)!=1:axis['runways']=[];axis['unread'].append('runway-axis-ambiguous')
 stats['axes']=len(out['axes'])
 if not out['axes']:out['unread'].append('runway-axis-unresolved')
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('runway axis output bound')
 return out

def associate(arrows,report):
 """Unique source axis only; no closest-axis guess or aircraft permission."""
 if not isinstance(arrows,list) or len(arrows)>64 or not isinstance(report,dict) or not isinstance(report.get('axes'),list) or len(report['axes'])>64:raise ValueError('runway arrow input bound')
 prepared=[]
 for axis in report['axes']:
  if len(axis['runways'])!=1:continue
  a,b=axis['diagramPdfXY'];u=unit(vec(a,b));upstream=50;evidence=axis.get('headingEvidence',[])
  if not isinstance(evidence,list) or len(evidence)>2:raise ValueError('runway arrow caption bound')
  # The two original captions are examined once per axis, never per arrow.
  for e in evidence:
   q=_Q.fullmatch(e.get('text',''))
   if q and int(q[1])==axis.get('publishedHeading') and point(e.get('pdfXY')) and e.get('sha256')==report.get('sha256') and e.get('page')==report.get('page'):
    station=dot(vec(a,e['pdfXY']),u)
    if -100<=station<=10 and abs(cross(vec(a,e['pdfXY']),u))<=15:upstream=max(upstream,min(120,-station+20))
  prepared.append((axis,a,u,upstream))
 out=[]
 for arrow in arrows:
  tip=arrow.get('tipPdfXY');direction=arrow.get('axisPdf')
  if not point(tip) or not point(direction) or not isinstance(arrow.get('objectRef'),str):raise ValueError('runway arrow values')
  matches=[]
  for axis,a,u,upstream in prepared:
   v=vec(a,tip)
   if dot(u,direction)>=math.cos(math.radians(20)) and -upstream<=dot(v,u)<=10 and abs(cross(u,v))<=axis['widthPt']/2+2:matches.append(axis)
  out.append({'arrowRef':arrow['objectRef'],'axis':matches[0] if len(matches)==1 else None,'reason':None if len(matches)==1 else 'runway-arrow-ambiguous' if matches else 'runway-arrow-unresolved'})
 return out
