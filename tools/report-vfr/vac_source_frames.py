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


MAX_MAP_PANELS=8
MAX_PANEL_RECTS=64
MAX_PANEL_RECORDS=4608
MAX_PANEL_WORK=400000
MAX_PANEL_OUTPUT=2000000


def calibrate_panels(source,records,arp,*,sha256,number):
 """Independent original grids of disjoint drawn panels, not page-wide calage."""
 from vac_auto import ticks,graticule_controls,fit_axis
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(number)is not int or not 1<=number<=2000:raise ValueError('panel source identity')
 if not isinstance(records,list) or len(records)>MAX_PANEL_RECORDS:raise ValueError('panel source record bound')
 text_chars=0
 for rec in records:
  if not isinstance(rec,dict) or not isinstance(rec.get('text'),str) or not point([rec.get('x'),rec.get('y')]):raise ValueError('panel source text record')
  text_chars+=len(rec['text'])
  if len(rec['text'])>200000 or text_chars>2000000:raise ValueError('panel source text bound')
 raw=[*source.rects,*source.curves,*source.lines]
 if len(raw)>MAX_OBJECTS:raise ValueError('panel original object bound')
 work=commands=0;rects=[]
 def check(n=1):
  nonlocal work
  work+=n
  if work>MAX_PANEL_WORK:raise ValueError('panel work bound')
 def add(box,ref):
  check()
  if len(box)!=4 or any(type(v) not in (int,float) or not -10000<=v<=10000 or not math.isfinite(v) for v in box):raise ValueError('panel rectangle position')
  if box[2]-box[0]<80 or box[3]-box[1]<80:return
  if any(all(abs(a-b)<=1e-6 for a,b in zip(box,r['boundsPdf'])) for r in rects):return
  if len(rects)>=MAX_PANEL_RECTS:raise ValueError('panel rectangle bound')
  rects.append({'boundsPdf':list(box),'sourceRef':ref})
 for prefix,items in [('R',source.rects),('C',source.curves),('L',source.lines)]:
  for i,obj in enumerate(items):
   check();path=obj.get('path') or []
   if not isinstance(path,(tuple,list)):raise ValueError('panel original commands')
   commands+=len(path)
   if commands>MAX_COMMANDS:raise ValueError('panel original command bound')
   if not obj.get('stroke'):continue
   if prefix=='R':add([obj['x0'],obj['top'],obj['x1'],obj['bottom']],prefix+str(i));continue
   current=[];bad=False;part=0
   for c in path:
    check()
    if not isinstance(c,(list,tuple)) or not c:raise ValueError('panel source command')
    if c[0]=='m':current=[c[1]] if len(c)==2 and point(c[1]) else [];bad=not bool(current)
    elif c[0]=='l' and len(c)==2 and point(c[1]):current.append(c[1])
    elif c[0]=='h':
     if current and not bad:
      pts=current[:-1] if len(current)>1 and current[-1]==current[0] else current
      if len(pts)==4 and len({p[0] for p in pts})==2 and len({p[1] for p in pts})==2 and len({tuple(p) for p in pts})==4 and all((a[0]==b[0])!=(a[1]==b[1]) for a,b in zip(pts,pts[1:]+pts[:1])):
       add([min(p[0] for p in pts),min(p[1] for p in pts),max(p[0] for p in pts),max(p[1] for p in pts)],prefix+str(i)+':'+str(part))
     current=[];bad=False;part+=1
    else:bad=True
 v,h=ticks(source);maps=[]
 for r in rects:
  b=r['boundsPdf'];vv=[];hh=[]
  for tick in v:
   check()
   if b[0]<=tick['axis']<=b[2] and min(abs(e-y) for e in (tick['lo'],tick['hi']) for y in (b[1],b[3]))<=3:vv.append(tick)
  for tick in h:
   check()
   if b[1]<=tick['axis']<=b[3] and min(abs(e-x) for e in (tick['lo'],tick['hi']) for x in (b[0],b[2]))<=3:hh.append(tick)
  if len({round(t['axis'],1) for t in vv})<2 or len({round(t['axis'],1) for t in hh})<2:continue
  # Near-identical printed border rings are not two maps.
  near=[m for m in maps if all(abs(a-z)<=3 for a,z in zip(b,m['boundsPdf']))]
  if near:near[0]['borderRefs'].append(r['sourceRef']);continue
  if len(maps)>=MAX_MAP_PANELS:raise ValueError('map panel count bound')
  local=[]
  for rec in records:
   check()
   if not isinstance(rec,dict) or not isinstance(rec.get('text'),str) or len(rec['text'])>200000 or not point([rec.get('x'),rec.get('y')]):raise ValueError('panel source text record')
   if b[0]<=rec['x']<=b[2] and b[1]<=rec['y']<=b[3]:local.append(rec)
  cal=None;reason='panel-reference-unread'
  if arp is not None:
   if not point(arp) or not -180<=arp[0]<=180 or not -90<=arp[1]<=90:raise ValueError('panel source reference')
   lon,lat=graticule_controls(local,vv,hh,arp);x=fit_axis(lon,True);y=fit_axis(lat,False);reason='panel-grid-unread'
   if x and y:
    sx=(x['axis'][3]-x['axis'][1])/(x['axis'][2]-x['axis'][0]);sy=(y['axis'][3]-y['axis'][1])/(y['axis'][2]-y['axis'][0]);ratio=abs(sx*math.cos(math.radians(arp[1]))/sy)
    lon_edges=[x['axis'][1]+(pixel-x['axis'][0])*(x['axis'][3]-x['axis'][1])/(x['axis'][2]-x['axis'][0]) for pixel in (b[0],b[2])]
    lat_edges=[y['axis'][1]+(pixel-y['axis'][0])*(y['axis'][3]-y['axis'][1])/(y['axis'][2]-y['axis'][0]) for pixel in (b[1],b[3])]
    in_range=all(-180<=v<=180 for v in lon_edges) and all(-90<=v<=90 for v in lat_edges)
    if not in_range:reason='panel-geographic-range'
    if .5<ratio<2 and in_range:cal={'method':'source_panel_graticule_fit','longitude':x['axis'],'latitude':y['axis'],'mapBoundsPdf':b,'coordinateUnits':'PDF points, origin top-left','accuracyM':None,'reviewRequired':True,'residualPdfPt':max(x['residualPdfPt'],y['residualPdfPt']),'controls':{'longitude':x['controls'],'latitude':y['controls']}};reason=None
  maps.append({'id':'p'+str(number)+'-map'+str(len(maps)),'sha256':sha256,'page':number,'boundsPdf':b,'borderRefs':[r['sourceRef']],'calibration':cal,'status':'candidate' if cal else 'unread','reason':reason})
 unread=[]
 for i,a in enumerate(maps):
  for b in maps[i+1:]:
   check();aa,bb=a['boundsPdf'],b['boundsPdf']
   if min(aa[2],bb[2])>max(aa[0],bb[0]) and min(aa[3],bb[3])>max(aa[1],bb[1]):
    a.update(calibration=None,status='unread',reason='overlapping-map-panels');b.update(calibration=None,status='unread',reason='overlapping-map-panels');unread.append('overlapping-map-panels')
 result={'schema':1,'sha256':sha256,'page':number,'maps':maps,'unread':sorted(set(unread)),'stats':{'objects':len(raw),'commands':commands,'rectangles':len(rects),'panels':len(maps),'checks':work}}
 if len(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_PANEL_OUTPUT:raise ValueError('panel output bound')
 return result


def scope_native(objects,maps):
 """An original native object has one map only, or an explicit scope refusal."""
 if not isinstance(objects,list) or len(objects)>MAX_OBJECTS or not isinstance(maps,list) or len(maps)>MAX_MAP_PANELS:raise ValueError('panel scope bound')
 ids=set()
 for m in maps:
  if not isinstance(m,dict) or not isinstance(m.get('id'),str) or len(m['id'])>32 or m['id'] in ids or not isinstance(m.get('boundsPdf'),list) or len(m['boundsPdf'])!=4 or not point(m['boundsPdf'][:2]) or not point(m['boundsPdf'][2:]) or m['boundsPdf'][0]>=m['boundsPdf'][2] or m['boundsPdf'][1]>=m['boundsPdf'][3]:raise ValueError('panel scope identity')
  ids.add(m['id'])
 scoped={m['id']:[] for m in maps};rejected=[];outside=0
 for obj in objects:
  b=[obj.get(k) for k in ('x0','top','x1','bottom')]
  if any(type(v) not in (int,float) or not -10000<=v<=10000 or not math.isfinite(v) for v in b):raise ValueError('panel object bounds')
  owners=[m['id'] for m in maps if m['boundsPdf'][0]<=b[0]<=b[2]<=m['boundsPdf'][2] and m['boundsPdf'][1]<=b[1]<=b[3]<=m['boundsPdf'][3]]
  if len(owners)==1:scoped[owners[0]].append(obj)
  else:
   outside+=1
   width=obj.get('linewidth')
   if obj.get('stroke') and type(width) in (int,float) and .45<=width<=2.4:
    if len(rejected)>=512:raise ValueError('panel scope unread bound')
    rejected.append({'objectRef':obj['ref'],'reason':'ambiguous-panel-object' if owners else 'outside-or-crossing-map-panels'})
 return scoped,{'outsideOrAmbiguousObjects':outside,'unread':rejected}
