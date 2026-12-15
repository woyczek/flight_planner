"""Pure native aircraft pictogram observations, never a runway/circuit permission.
READS: supplied native PDF vector objects from ONE published VAC page.
WRITES: none; returns source evidence for data/sia/vac/<ICAO>.json assembly.
No file, network, base, previous product, font/airport name or host clock.
"""
import itertools,json,math,re
from vac_trace_geometry import rgb
SCHEMA=1
MAX_OBJECTS=6000
MAX_COMMANDS=250000
MAX_SHAPES=128
MAX_CHECKS=50000
MAX_SYMBOLS=32
MAX_OUTPUT=1000000

def point(p):return isinstance(p,(list,tuple)) and len(p)==2 and all(type(x) in (int,float) and abs(x)<=10000 and math.isfinite(x) for x in p)
def vec(a,b):return [b[0]-a[0],b[1]-a[1]]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def unit(v):
 n=math.hypot(*v);return [x/n for x in v] if n>1e-8 else None
def green(c):return c is not None and c[0]<.2 and c[1]>.5 and c[2]<.35
def close(a,b,t=.05):return a is not None and b is not None and math.dist(a,b)<=t

def read(objects,*,sha256,page,bounds):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('aircraft glyph source')
 if not isinstance(objects,list) or len(objects)>MAX_OBJECTS:raise ValueError('aircraft glyph object bound')
 out={'schema':SCHEMA,'sha256':sha256,'page':page,'symbols':[],'rejected':[],'stats':{'objects':len(objects),'commands':0,'shapes':0,'checks':0,'symbols':0},'unread':['pictogram-family-coverage-unqualified'],'requiresReview':True}
 if bounds is None:out['unread'].append('map-frame-unread');return out
 if not isinstance(bounds,(list,tuple)) or len(bounds)!=4 or not point(bounds[:2]) or not point(bounds[2:]) or bounds[0]>=bounds[2] or bounds[1]>=bounds[3]:raise ValueError('aircraft glyph frame')
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('aircraft glyph comparison bound')
 def inside(p):return bounds[0]<=p[0]<=bounds[2] and bounds[1]<=p[1]<=bounds[3]
 shapes=[];seen=set()
 for o in objects:
  if not isinstance(o,dict) or not isinstance(o.get('ref'),str) or not re.fullmatch('[CLR][0-9]{1,6}',o['ref']) or o['ref'] in seen:raise ValueError('aircraft glyph object identity')
  seen.add(o['ref']);path=o.get('path') or []
  if not isinstance(path,(list,tuple)):raise ValueError('aircraft glyph path')
  out['stats']['commands']+=len(path)
  if out['stats']['commands']>MAX_COMMANDS:raise ValueError('aircraft glyph command bound')
  stroke=rgb(o.get('stroking_color'));fill=rgb(o.get('non_stroking_color'));w=o.get('linewidth')
  if not(o.get('fill') and fill is not None and (not o.get('stroke') or type(w) in (int,float) and .1<=w<=.35 and stroke is not None)):continue
  paint='grey' if (not o.get('stroke') or max(stroke)<.08) and .25<=min(fill)<=max(fill)<=.9 and max(fill)-min(fill)<.02 else 'green-solid' if o.get('stroke') and stroke is not None and green(stroke) and close(stroke,fill,.15) else 'green-outline' if o.get('stroke') and stroke is not None and green(stroke) and min(fill)>.95 else None
  if paint is None:continue
  if not o.get('stroke') and not any(isinstance(c,(tuple,list)) and c and c[0] in ('c','v','y') for c in path[:65]):continue
  if not 4<=len(path)<=64:out['rejected'].append({'objectRef':o['ref'],'reason':'pictogram-path-bound'});continue
  pts=[];start=last=None;closed=False;bad=False
  for c in path:
   check()
   if closed or not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):bad=True;break
   if c[0]=='m':
    if start is not None:bad=True;break
    start=last=list(c[1])
   elif start is None:bad=True;break
   elif c[0]=='h':closed=True;last=start
   else:last=list(c[-1])
   pts.extend(tuple(p) for p in c[1:])
  if bad or not pts or not(closed or last==start):out['rejected'].append({'objectRef':o['ref'],'reason':'pictogram-shape-unread'});continue
  pts=sorted(set(pts))
  if any(not inside(p) for p in pts):continue
  box=[min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)]
  if not 3<=max(box[2]-box[0],box[3]-box[1])<=45:continue
  if len(shapes)>=MAX_SHAPES:raise ValueError('aircraft glyph shape bound')
  mean=[sum(p[k] for p in pts)/len(pts) for k in (0,1)];xx=sum((p[0]-mean[0])**2 for p in pts);yy=sum((p[1]-mean[1])**2 for p in pts);xy=sum((p[0]-mean[0])*(p[1]-mean[1]) for p in pts);angle=.5*math.atan2(2*xy,xx-yy);u=[math.cos(angle),math.sin(angle)];v=[-u[1],u[0]];along=[dot(p,u) for p in pts];across=[dot(p,v) for p in pts];lo,hi=min(along),max(along);off=(min(across)+max(across))/2;a=[lo*u[k]+off*v[k] for k in (0,1)];b=[hi*u[k]+off*v[k] for k in (0,1)]
  if max(across)-min(across)<.1:continue
  shapes.append({'ref':o['ref'],'paint':paint,'a':a,'b':b,'axis':u,'length':hi-lo,'width':max(across)-min(across),'points':pts,'source':{'objectRef':o['ref'],'commands':[[c[0],*[list(p) for p in c[1:]]] for c in path],'linewidth':w if o.get('stroke') else None,'stroke':list(stroke) if o.get('stroke') else None,'fill':list(fill)}})
 out['stats']['shapes']=len(shapes)
 for body in shapes:
  check();length=body['length']
  if not 12<=length<=40 or not .6<=body['width']<=6 or length<4.5*body['width'] or body['paint'] not in ('grey','green-outline','green-solid'):continue
  proposals=[]
  for a,b in [(body['a'],body['b']),(body['b'],body['a'])]:
   u=unit(vec(a,b));bars=[]
   for s in shapes:
    check()
    if s is body:continue
    z=[(dot(vec(a,p),u),cross(u,vec(a,p))) for p in (s['a'],s['b'])];bars.append((s,z))
   tails=[];left=[];right=[]
   if body['paint']=='grey':
    for s,z in bars:
     check()
     if s['paint']!='grey' or not close(s['source']['fill'],body['source']['fill']) or abs(dot(s['axis'],u))>.2 or s['width']>.3*length:continue
     ss=sum(v[0] for v in z)/2;ys=sorted(v[1] for v in z)
     if -.15*length<=ss<=.25*length and ys[0]<=-.1*length and ys[1]>=.1*length and .3*length<=ys[1]-ys[0]<=.8*length:tails.append(s)
     if not .35*length<=ss<=.8*length or not .25*length<=s['length']<=.85*length:continue
     if 0<ys[0]<=.2*length and .4*length<=ys[1]<=length:right.append((s,ss,ys[1]))
     if -length<=ys[0]<=-.4*length and -.2*length<=ys[1]<0:left.append((s,ss,-ys[0]))
    if len(tails)==1 and len(left)<=8 and len(right)<=8:
     for l,rr in itertools.product(left,right):
      check()
      if abs(l[1]-rr[1])<=.12*length and abs(l[2]-rr[2])<=.15*length and tails[0]['length']<=.7*(l[2]+rr[2]):proposals.append(('fixed-wing',a,b,[body,l[0],rr[0],tails[0]]))
   else:
    blades=[]
    for s,z in bars:
     check()
     if s['paint']!='green-solid' or not close(s['source']['fill'],body['source']['stroke'],.15):continue
     ys=sorted(v[1] for v in z);ss=sum(v[0] for v in z)/2
     if abs(dot(s['axis'],u))<=.2 and -.1*length<=ss<=.3*length and ys[0]<=-.04*length and ys[1]>=.04*length and .1*length<=s['length']<=.35*length and s['width']<=.1*length:tails.append(s)
     if not .25*length<=s['length']<=.6*length or s['width']>.08*length:continue
     roots=[i for i,(station,lateral) in enumerate(z) if .45*length<=station<=.8*length and abs(lateral)<=.15*length]
     if len(roots)==1:
      i=roots[0];root=s['a'] if i==0 else s['b'];tip=s['b'] if i==0 else s['a'];blades.append((s,root,unit(vec(root,tip))))
    if len(tails)==1 and len(blades)<=8:
     for group in itertools.combinations(blades,3):
      good=True
      for x,y in itertools.combinations(group,2):
       check()
       if math.dist(x[1],y[1])>.12*length or not -.8<=dot(x[2],y[2])<=-.2:good=False
      if good:proposals.append(('rotorcraft',a,b,[body,tails[0],*[v[0] for v in group]]))
  if len(proposals)>1:out['rejected'].append({'objectRef':body['ref'],'reason':'ambiguous-pictogram-orientation'});continue
  if not proposals:continue
  if len(out['symbols'])>=MAX_SYMBOLS:raise ValueError('aircraft glyph symbol bound')
  kind,a,b,parts=proposals[0];pts=[p for s in parts for p in s['points']];out['symbols'].append({'id':body['ref'],'aircraftKind':kind,'tailPdf':a,'nosePdf':b,'directionPdf':unit(vec(a,b)),'footprintPdf':[min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)],'sourceShapes':[s['source'] for s in sorted(parts,key=lambda s:s['ref'])],'requiresReview':True})
 out['symbols'].sort(key=lambda s:s['id']);out['stats']['symbols']=len(out['symbols'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('aircraft glyph output bound')
 return out
