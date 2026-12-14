"""Pure compound-outline glider pictograms from the current original page.
READS: explicitly supplied original native C/L/R PDF paths.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No IO, base, persisted reader product, clock or country-specific geometry.
"""
import json,math,re
from vac_trace_geometry import rgb
SCHEMA=1
MAX_OBJECTS=6000
MAX_COMMANDS=250000
MAX_CHECKS=100000
MAX_SHAPES=32
MAX_SYMBOLS=32
MAX_OUTPUT=1500000
MAX_SAMPLES=512

def point(p):return isinstance(p,(list,tuple)) and len(p)==2 and all(type(v) in (int,float) and -10000<=v<=10000 for v in p)

def read(objects,*,sha256,page):
 if not isinstance(objects,list) or len(objects)>MAX_OBJECTS or not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('glider glyph input/source')
 out={'schema':SCHEMA,'sha256':sha256,'page':page,'symbols':[],'rejected':[],'stats':{'objects':len(objects),'commands':0,'shapes':0,'samples':0,'checks':0,'symbols':0},'requiresReview':True,'unread':['glider-family-coverage-unqualified']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('glider glyph work bound')
 seen=set()
 for o in objects:
  check()
  if not isinstance(o,dict) or not isinstance(o.get('ref'),str) or not re.fullmatch('[CLR][0-9]{1,6}',o['ref']) or o['ref'] in seen:raise ValueError('glider glyph reference')
  seen.add(o['ref']);path=o.get('path') or []
  if not isinstance(path,(tuple,list)):raise ValueError('glider glyph path')
  out['stats']['commands']+=len(path)
  if out['stats']['commands']>MAX_COMMANDS:raise ValueError('glider glyph command bound')
  w=o.get('linewidth');stroke=rgb(o.get('stroking_color'));fill=rgb(o.get('non_stroking_color'))
  if not o.get('stroke') or not o.get('fill') or type(w) not in (int,float) or not .1<=w<=.35 or stroke is None or max(stroke)>=.08 or fill is None or not .25<=min(fill)<=max(fill)<=.9 or max(fill)-min(fill)>.02 or not 12<=len(path)<=128:continue
  pts=[];start=last=None;closed=False;bad=False
  def push(p):
   if len(pts)>=MAX_SAMPLES:raise ValueError('glider glyph sample bound')
   pts.append(list(p));out['stats']['samples']+=1
  for c in path:
   check()
   if closed or not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):bad=True;break
   if c[0]=='m':
    if start is not None:bad=True;break
    start=last=list(c[1]);push(last);continue
   if last is None:bad=True;break
   if c[0]=='h':closed=True;push(start);last=start;continue
   if c[0]=='l':push(c[1]);last=list(c[1]);continue
   a=last;b,d,e=(c[1],c[2],c[3]) if c[0]=='c' else (last,c[1],c[2]) if c[0]=='v' else (c[1],c[2],c[2])
   def cubic(a,b,d,e,depth=0):
    check();dx,dy=e[0]-a[0],e[1]-a[1];den=dx*dx+dy*dy
    def distance(p):
     t=min(1,max(0,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
     return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
    if max(distance(b),distance(d))<=.05:push(e);return
    if depth>=12:raise ValueError('glider glyph subdivision bound')
    def mid(x,y):return [(x[k]+y[k])/2 for k in (0,1)]
    ab,bd,de=mid(a,b),mid(b,d),mid(d,e);left,right=mid(ab,bd),mid(bd,de);m=mid(left,right);cubic(a,ab,left,m,depth+1);cubic(m,right,de,e,depth+1)
   cubic(a,b,d,e)
   last=list(e)
  if bad or not closed or len(pts)<12:out['rejected'].append({'objectRef':o['ref'],'reason':'compound-shape-unread'});continue
  unique=sorted(set(tuple(p) for p in pts));mean=[sum(p[k] for p in unique)/len(unique) for k in (0,1)];xx=sum((p[0]-mean[0])**2 for p in unique);yy=sum((p[1]-mean[1])**2 for p in unique);xy=sum((p[0]-mean[0])*(p[1]-mean[1]) for p in unique);angle=.5*math.atan2(2*xy,xx-yy);u=[math.cos(angle),math.sin(angle)];v=[-u[1],u[0]]
  polygon=[[sum(p[k]*u[k] for k in (0,1)),sum(p[k]*v[k] for k in (0,1))] for p in pts];lo=min(p[1] for p in polygon);hi=max(p[1] for p in polygon);length=hi-lo;span=max(p[0] for p in polygon)-min(p[0] for p in polygon)
  if not 12<=length<=30 or not 28<=span<=70 or not 2<=span/length<=3.8:continue
  if out['stats']['shapes']>=MAX_SHAPES:raise ValueError('glider glyph shape bound')
  out['stats']['shapes']+=1
  profile=[]
  for i in range(32):
   level=lo+(i+.5)*length/32;cuts=[]
   for a,b in zip(polygon,polygon[1:]):
    check()
    if min(a[1],b[1])<=level<max(a[1],b[1]):cuts.append(a[0]+(b[0]-a[0])*(level-a[1])/(b[1]-a[1]))
   if len(cuts)!=2:break
   cuts.sort();profile.append({'width':cuts[-1]-cuts[0],'center':sum(cuts)/2})
  if len(profile)!=32:continue
  proposals=[]
  for reverse in (False,True):
   rows=list(reversed(profile)) if reverse else profile
   tail=max(r['width'] for r in rows[:6]);waist=max(r['width'] for r in rows[8:15]);nose=max(r['width'] for r in rows[30:]);wing=max(range(32),key=lambda i:rows[i]['width']);center=rows[wing]['center']
   if not .2*length<=tail<=.5*length or waist>.16*length or nose>.16*length or not 17<=wing<=27 or rows[wing]['width']<2*length or any(abs(r['center']-center)>.12*length for r in rows if r['width']<=.5*length):continue
   tail_y=hi if reverse else lo;nose_y=lo if reverse else hi;tailp=[center*u[k]+tail_y*v[k] for k in (0,1)];nosep=[center*u[k]+nose_y*v[k] for k in (0,1)];direction=[(nosep[k]-tailp[k])/length for k in (0,1)];proposals.append({'tailPdf':tailp,'nosePdf':nosep,'directionPdf':direction,'profile':rows,'wingSpanPt':span,'bodyLengthPt':length})
  if len(proposals)!=1:continue
  if len(out['symbols'])>=MAX_SYMBOLS:raise ValueError('glider glyph symbol bound')
  out['symbols'].append({'id':o['ref'],'aircraftKind':'glider',**proposals[0],'footprintPdf':[min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)],'source':{'objectRef':o['ref'],'commands':path,'widthPt':w,'stroke':stroke,'fill':fill},'requiresReview':True})
 out['symbols'].sort(key=lambda s:s['id']);out['stats']['symbols']=len(out['symbols'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('glider glyph output bound')
 return out
