"""Pure graduated source panels, independent of geographic calibration.
READS: supplied original VAC native commands and visual-landing page text.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No original/product file IO, base, network, clock or guessed map coordinates.
"""
import json,math,re
from vac_trace_geometry import FRAME,rgb
SCHEMA=1
MAX_OBJECTS=6000
MAX_COMMANDS=250000
MAX_EDGES=128
MAX_TICKS=256
MAX_CHECKS=50000
MAX_FRAMES=32
MAX_OUTPUT=1000000
MAX_SOURCE_OUTPUT=2000000
EDGE_PAD_PT=1

def point(p):return isinstance(p,(tuple,list)) and len(p)==2 and all(type(v) in (int,float) and -10000<=v<=10000 for v in p)

def read(objects,text,*,sha256,page):
 if not isinstance(objects,list) or len(objects)>MAX_OBJECTS or not isinstance(text,str) or len(text)>200000:raise ValueError('source frame input bound')
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('source frame identity')
 out={'schema':SCHEMA,'sha256':sha256,'page':page,'frame':FRAME,'frames':[],'rejected':[],'stats':{'objects':len(objects),'commands':0,'edges':0,'ticks':0,'checks':0,'frames':0},'requiresReview':True,'unread':['geographic-calibration-unread','complete-page-scope-unqualified']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('source frame work bound')
 supported=bool(re.search(r'VISUAL\s+LANDING|ATTERRISSAGE\s+[AÀ]\s+VUE',text,re.I))
 seen=set();hs=[];vs=[];vt=[];ht=[]
 for obj in objects:
  check()
  if not isinstance(obj,dict) or not isinstance(obj.get('ref'),str) or not re.fullmatch('[CLR][0-9]{1,6}',obj['ref']) or obj['ref'] in seen:raise ValueError('source frame object identity')
  seen.add(obj['ref']);path=obj.get('path') or []
  if not isinstance(path,(list,tuple)):raise ValueError('source frame path type')
  out['stats']['commands']+=len(path)
  if out['stats']['commands']>MAX_COMMANDS:raise ValueError('source frame command bound')
  if not supported:continue
  color=rgb(obj.get('stroking_color'));width=obj.get('linewidth');dash=obj.get('dash')
  if not obj.get('stroke') or obj.get('fill') or color is None or type(width) not in (int,float) or not 0<width<=1.1 or dash and (not isinstance(dash,(list,tuple)) or len(dash)!=2 or dash[0]):continue
  black=max(color)<.08;blue=color[0]<.3 and .2<color[1]<.8 and color[2]>.6
  if not (black or blue) or not 2<=len(path)<=16:continue
  pairs=[];start=last=None;closed=False;bad=False
  for c in path:
   check()
   if closed or not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','h') or len(c)!={'m':2,'l':2,'h':1}[c[0]] or any(not point(p) for p in c[1:]):bad=True;break
   if c[0]=='m':
    if start is not None:bad=True;break
    start=last=list(c[1]);continue
   if last is None:bad=True;break
   end=start if c[0]=='h' else list(c[1]);pairs.append((last,end));last=end;closed=c[0]=='h'
  if bad:continue
  source={'ref':obj['ref'],'commands':[[c[0],*[list(p) for p in c[1:]]] for c in path],'widthPt':width}
  for a,b in pairs:
   dx,dy=abs(a[0]-b[0]),abs(a[1]-b[1]);axis='h' if dy<1e-6 else 'v' if dx<1e-6 else None
   if axis is None:continue
   row={'axis':a[1] if axis=='h' else a[0],'lo':min(a[0],b[0]) if axis=='h' else min(a[1],b[1]),'hi':max(a[0],b[0]) if axis=='h' else max(a[1],b[1]),'source':source}
   if black and 80<=row['hi']-row['lo']<=4000:
    dest=hs if axis=='h' else vs
    if len(dest)>=MAX_EDGES:raise ValueError('source frame edge bound')
    dest.append(row)
   elif blue and len(pairs)==1 and 8<=row['hi']-row['lo']<=14:
    dest=ht if axis=='h' else vt
    if len(dest)>=MAX_TICKS:raise ValueError('source frame tick bound')
    dest.append(row)
 out['stats']['edges']=len(hs)+len(vs);out['stats']['ticks']=len(vt)+len(ht)
 vt.sort(key=lambda t:(t['axis'],t['lo'],t['source']['ref']));ht.sort(key=lambda t:(t['axis'],t['lo'],t['source']['ref']))
 def graduation(edge,ticks):
  selected=[]
  for tick in ticks:
   check()
   if edge['lo']-EDGE_PAD_PT<=tick['axis']<=edge['hi']+EDGE_PAD_PT and min(abs(tick['lo']-edge['axis']),abs(tick['hi']-edge['axis']))<=EDGE_PAD_PT:
    if not selected or tick['axis']-selected[-1]['axis']>2:selected.append(tick)
  return selected
 eligible=[]
 for edge in hs:
  tick=graduation(edge,vt)
  if len(tick)>=2:eligible.append((edge,tick))
 candidates={}
 for i,(a,at) in enumerate(eligible):
  for b,bt in eligible[i+1:]:
   check()
   top,bottom=(a,b) if a['axis']<b['axis'] else (b,a)
   if bottom['axis']-top['axis']<80:continue
   sides=[]
   for edge in vs:
    check()
    if edge['lo']-EDGE_PAD_PT<=top['axis'] and edge['hi']+EDGE_PAD_PT>=bottom['axis']:sides.append(edge)
   for j,ea in enumerate(sides):
    for eb in sides[j+1:]:
     check();left,right=sorted((ea,eb),key=lambda e:e['axis'])
     if right['axis']-left['axis']<80 or any(abs(e['lo']-left['axis'])>EDGE_PAD_PT or abs(e['hi']-right['axis'])>EDGE_PAD_PT for e in (top,bottom)):continue
     lt=graduation({**left,'lo':top['axis'],'hi':bottom['axis']},ht);rt=graduation({**right,'lo':top['axis'],'hi':bottom['axis']},ht)
     if len(lt)<2 or len(rt)<2:continue
     bounds=(left['axis'],top['axis'],right['axis'],bottom['axis'])
     if bounds in candidates:continue
     if len(candidates)>=MAX_FRAMES:raise ValueError('source frame candidate bound')
     candidates[bounds]={'boundsPdf':list(bounds),'edges':{k:v['source'] for k,v in zip(('top','bottom','left','right'),(top,bottom,left,right))},'graduations':{'top':graduation(top,vt),'bottom':graduation(bottom,vt),'left':lt,'right':rt},'edgePadPt':EDGE_PAD_PT,'method':'native-edges-with-opposed-graduations','geographicCalibration':None}
 for bounds,f in sorted(candidates.items()):
  contains=False
  for other in candidates:
   check()
   if other!=bounds and all((bounds[k]<=other[k]+EDGE_PAD_PT if k<2 else bounds[k]>=other[k]-EDGE_PAD_PT) for k in range(4)) and any(abs(bounds[k]-other[k])>EDGE_PAD_PT for k in range(4)):contains=True
  if contains:out['rejected'].append({'boundsPdf':list(bounds),'reason':'contains-graduated-panel'})
  else:out['frames'].append(f)
 out['stats']['frames']=len(out['frames'])
 if not out['frames']:out['unread'].append('graduated-panel-unread')
 if len(out['frames'])>1:out['unread'].append('multiple-graduated-panels')
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('source frame output bound')
 return out
