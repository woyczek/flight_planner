"""Pure heading-caption interruptions between native final-turn paths.
READS: same-original native paths/arrows, font glyph boxes and source strip axes.
WRITES: none; source facts for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, invented connector, nearest-path or default hand.
"""
from vac_trace_geometry import TRACK_WIDTH_MIN,TRACK_WIDTH_MAX
import json,math,re
from vac_aircraft_glyphs import point,vec,dot,cross,unit
from vac_runway_axes import associate
from vac_trace_geometry import FRAME
SCHEMA=1
MAX_CHECKS=50000
MAX_ROWS=32
MAX_OUTPUT=1500000
MAX_INPUT_NODES=600000
MAX_INPUT_CHARS=8000000
MAX_GAP_PT=24
CAPTION_PAD_PT=1
Q=re.compile(r'((?:[0-2][0-9]{2}|3[0-5][0-9]|360))[°º]')

def read(traces,axes,fonts,*,icao,kind,existing=()):
 nodes=chars=0;pending=[([traces,axes,fonts,existing],0)]
 while pending:
  value,depth=pending.pop();nodes+=1
  if nodes>MAX_INPUT_NODES or depth>16:raise ValueError('caption interruption input structure bound')
  if isinstance(value,dict):
   if len(value)>64 or any(not isinstance(k,str) or len(k)>64 for k in value):raise ValueError('caption interruption input keys')
   pending.extend((v,depth+1) for v in value.values());chars+=sum(len(k) for k in value)
  elif isinstance(value,(list,tuple)):
   if len(value)>32768:raise ValueError('caption interruption input list bound')
   pending.extend((v,depth+1) for v in value)
  elif isinstance(value,str):
   if len(value)>500:raise ValueError('caption interruption input string bound')
   chars+=len(value)
  elif value is None or type(value)is bool:pass
  elif type(value) in (int,float):
   if not -10**12<=value<=10**12:raise ValueError('caption interruption finite input')
  else:raise ValueError('caption interruption input type')
  if chars>MAX_INPUT_CHARS:raise ValueError('caption interruption input text bound')
 if not isinstance(traces,dict) or not isinstance(axes,dict) or not isinstance(fonts,dict) or not isinstance(icao,str) or not re.fullmatch('[A-Z]{4}',icao) or kind not in ('VAC','VACH'):raise ValueError('caption interruption input')
 sha,page=traces.get('sha256'),traces.get('page')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000 or any(v.get(k)!=traces.get(k) for v in (axes,fonts) for k in ('sha256','page')) or traces.get('frame')!=FRAME:raise ValueError('caption interruption source/frame')
 fs,arrows,aa,labels=traces.get('fragments'),traces.get('arrows'),axes.get('axes'),fonts.get('labels')
 if not isinstance(fs,list) or len(fs)>512 or not isinstance(arrows,list) or len(arrows)>64 or not isinstance(aa,list) or len(aa)>64 or not isinstance(labels,list) or len(labels)>256 or not isinstance(existing,(list,tuple)) or len(existing)>32:raise ValueError('caption interruption collection bound')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'frame':FRAME,'rows':[],'unresolved':[],'stats':{'inputNodes':nodes,'inputChars':chars,'commands':0,'samples':0,'checks':0,'rows':0},'requiresReview':True,'unread':['complete-hand-coverage-unread','conditions-unread','preference-unread','runway-base-crosscheck-pending']}
 def check(n=1):
  out['stats']['checks']+=n
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('caption interruption work bound')
 captions=[]
 for label in labels:
  check();b=label.get('box') if isinstance(label,dict) else None
  if not isinstance(label,dict) or label.get('sha256')!=sha or label.get('page')!=page or not isinstance(label.get('text'),str) or len(label['text'])>500 or not isinstance(b,list) or len(b)!=4 or not point(b[:2]) or not point(b[2:]) or b[0]>=b[2] or b[1]>=b[3]:raise ValueError('caption interruption glyph box')
  q=Q.fullmatch(label['text'])
  if q and label.get('method')=='explicit-font-differences' and b[2]-b[0]<=32 and b[3]-b[1]<=24:captions.append((int(q[1]),label))
 views=[];byid={};seen=set()
 for f in fs:
  check()
  if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in seen or not isinstance(f.get('objectRef'),str) or not re.fullmatch('[CL][0-9]{1,6}',f['objectRef']) or f['id'].split(':')[0]!=f['objectRef']:raise ValueError('caption interruption fragment')
  seen.add(f['id']);cs,pts,w,pattern=f.get('commands'),f.get('pdfXY'),f.get('strokeWidthPt'),f.get('strokePattern')
  if not isinstance(cs,list) or not 2<=len(cs)<=512 or not isinstance(pts,list) or len(pts)<2 or type(w) not in (int,float) or not TRACK_WIDTH_MIN<=w<=TRACK_WIDTH_MAX or not isinstance(pattern,dict) or set(pattern)!={'array','phase'} or not isinstance(pattern['array'],list) or len(pattern['array'])>16 or any(type(v) not in (int,float) or not 0<=v<=1000 for v in pattern['array']) or type(pattern['phase']) not in (int,float) or not 0<=pattern['phase']<=10000:raise ValueError('caption interruption geometry')
  out['stats']['commands']+=len(cs);out['stats']['samples']+=len(pts)
  if out['stats']['commands']>32768 or out['stats']['samples']>20000:raise ValueError('caption interruption payload bound')
  for p in pts:
   check()
   if not point(p):raise ValueError('caption interruption sample')
  start=last=None;first=final=None
  for c in cs:
   check()
   if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('caption interruption command')
   if c[0]=='m':
    if start is not None:raise ValueError('caption interruption extra move')
    start=last=list(c[1]);continue
   if last is None:raise ValueError('caption interruption missing move')
   controls=[last,start] if c[0]=='h' else [last,*c[1:]] if c[0] in ('l','c') else [last,last,*c[1:]] if c[0]=='v' else [last,c[1],c[2],c[2]]
   a=next((unit(vec(controls[0],p)) for p in controls[1:] if math.dist(p,controls[0])>1e-8),None);b=next((unit(vec(p,controls[-1])) for p in reversed(controls[:-1]) if math.dist(p,controls[-1])>1e-8),None)
   if first is None:first=a
   if b is not None:final=b
   last=list(controls[-1])
  if start!=pts[0] or last!=pts[-1]:raise ValueError('caption interruption sample disagreement')
  byid[f['id']]=f
  if f.get('closed') or pattern['array'] or first is None or final is None:continue
  vs=[];angles=[]
  for a,b in zip(pts,pts[1:]):
   check()
   if math.dist(a,b)>.05:vs.append(vec(a,b))
  for a,b in zip(vs,vs[1:]):
   check();angles.append(math.degrees(math.atan2(cross(a,b),dot(a,b))))
  total=sum(angles);signs={1 if x>0 else -1 for x in angles if abs(x)>.5}
  for reverse in (False,True):views.append({'f':f,'reverse':reverse,'start':last if reverse else start,'end':start if reverse else last,'startTangent':[-x for x in final] if reverse else first,'endTangent':[-x for x in first] if reverse else final,'turn':-total if reverse else total,'monotone':len(signs)<=1})
 arrow_ids=set()
 for arrow in arrows:
  check()
  if not isinstance(arrow,dict) or not isinstance(arrow.get('objectRef'),str) or not re.fullmatch('[CL][0-9]{1,6}',arrow['objectRef']) or arrow['objectRef'] in arrow_ids:raise ValueError('caption interruption arrow identity')
  arrow_ids.add(arrow['objectRef'])
 old=set()
 for r in existing:
  if not isinstance(r,dict) or r.get('sha256')!=sha or r.get('page')!=page or not isinstance(r.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',r['runway']) or r.get('hand') not in ('MG','MD'):raise ValueError('caption interruption existing source')
  old.add((r['runway'],r['hand']))
 for axis in aa:
  check();xy=axis.get('diagramPdfXY') if isinstance(axis,dict) else None;names=axis.get('runways') if isinstance(axis,dict) else None;w=axis.get('widthPt') if isinstance(axis,dict) else None;heading=axis.get('publishedHeading') if isinstance(axis,dict) else None
  if not isinstance(xy,list) or len(xy)!=2 or any(not point(p) for p in xy) or math.dist(*xy)<=0 or not isinstance(names,list) or len(names)>2 or any(not isinstance(n,str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',n) for n in names) or type(w) not in (int,float) or not 0<w<=100 or heading is not None and (type(heading)is not int or not 0<=heading<=360):raise ValueError('caption interruption axis values')
  headings=axis.get('headingEvidence',[]);evidence=axis.get('runwayEvidence',[])
  if not isinstance(headings,list) or len(headings)>2 or any(not isinstance(e,dict) or not isinstance(e.get('text'),str) for e in headings) or not isinstance(evidence,list) or len(evidence)>2 or any(not isinstance(e,dict) for e in evidence):raise ValueError('caption interruption axis evidence')
 # Charge an upper bound on the reused source-axis association's finite loops.
 check(len(arrows)*(len(aa)+1)+2*len(aa));associations=associate(arrows,{**axes,'axes':[a for a in aa if len(a['runways'])==1 and type(a.get('publishedHeading'))is int]});groups={}
 for arrow,association in zip(arrows,associations):
  check();axis=association['axis']
  if axis is None or arrow.get('ambiguous') or not isinstance(arrow.get('fragments'),list) or len(arrow['fragments'])!=1:continue
  if not any(isinstance(v,dict) and v.get('runway')==axis['runways'][0] and isinstance(v.get('source'),dict) and v['source'] for v in axis.get('runwayEvidence',[])):continue
  fid=arrow['fragments'][0]
  if not isinstance(fid,str) or fid not in byid:raise ValueError('caption interruption arrow source')
  shaft=byid[fid]
  if len(shaft['commands'])!=2 or shaft['commands'][1][0]!='l' or shaft['strokePattern']['array']:continue
  p,z=shaft['pdfXY'][0],shaft['pdfXY'][-1];u=unit(vec(p,z))
  if u is None:continue
  reverse=dot(u,arrow['axisPdf'])<0
  if reverse:p,z=z,p;u=[-x for x in u]
  if dot(u,arrow['axisPdf'])<math.cos(math.radians(15)):continue
  for v in views:
   check();f=v['f']
   if f is shaft or not v['monotone'] or not 55<=abs(v['turn'])<=125 or dot(v['endTangent'],u)<math.cos(math.radians(15)):continue
   d=vec(v['end'],p);gap=dot(d,u);lateral=abs(cross(u,d))
   if not 1<=gap<=MAX_GAP_PT or lateral>.5:continue
   masks=[]
   for heading,label in captions:
    check();b=label['box']
    if heading%360!=axis['publishedHeading']%360:continue
    if all(b[0]-CAPTION_PAD_PT<=pt[0]<=b[2]+CAPTION_PAD_PT and b[1]-CAPTION_PAD_PT<=pt[1]<=b[3]+CAPTION_PAD_PT for pt in (v['end'],p)):masks.append(label)
   if len(masks)!=1:
    if masks:out['unresolved'].append({'fragment':f['id'],'reason':'caption-box-ambiguous'})
    continue
   runway=axis['runways'][0];hand='MD' if v['turn']>0 else 'MG';key=(runway,hand)
   groups.setdefault(key,[]).append((v,shaft,reverse,arrow,axis,masks[0],gap,lateral))
 for (runway,hand),values in sorted(groups.items()):
  check()
  if (runway,hand) in old:continue
  if len(values)!=1:
   out['unresolved'].append({'runway':runway,'hand':hand,'reason':'caption-turn-ambiguous'});continue
  if len(out['rows'])+len(existing)>=MAX_ROWS:raise ValueError('caption interruption row bound')
  v,shaft,reverse,arrow,axis,label,gap,lateral=values[0];f=v['f'];paths=[{'fragment':x['id'],'commands':x['commands'],'pdfXY':x['pdfXY'],'reverse':rev,'strokePattern':x['strokePattern'],'strokeWidthPt':x['strokeWidthPt']} for x,rev in [(f,v['reverse']),(shaft,reverse)]]
  out['rows'].append({'id':f'{icao}:{runway}:{hand}:auto-caption-p{page}','runway':runway,'hand':hand,'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'chartKind':kind,'page':page,'sha256':sha,'handMethod':'published_caption_interruption','status':'check','requiresReview':True,'unread':['altitude-unassigned','conditions-unread','preference-unread','complete-hand-coverage-unread','circuit-geometry-unread','runway-base-crosscheck-pending'],
   'source':{'sha256':sha,'page':page,'turnRef':f['objectRef'],'arrowRef':arrow['objectRef'],'paths':paths,'sourceAxis':axis,'caption':label,'interruption':{'nativeEndPdf':v['end'],'shaftStartPdf':paths[1]['pdfXY'][-1] if reverse else paths[1]['pdfXY'][0],'gapPt':gap,'lateralPt':lateral,'paddingPt':CAPTION_PAD_PT,'geometryAdded':False},'geometryAdded':False}})
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('caption interruption output bound')
 return out
