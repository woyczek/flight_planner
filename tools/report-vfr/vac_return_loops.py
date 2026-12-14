"""Pure directional return-loop observations with published heading references.
READS: current original's native page paths/arrows and positioned text labels.
WRITES: none; source facts for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, invented runway name, closing link or preference.
"""
import json,math,re
from vac_aircraft_glyphs import point,vec,dot,cross,unit
from vac_trace_geometry import FRAME
SCHEMA=1
MAX_CHECKS=50000
MAX_OBSERVATIONS=64
MAX_OUTPUT=2000000
Q=re.compile(r'((?:[0-2][0-9]{2}|3[0-5][0-9]|360))[°º]')

def read(traces,records):
 if not isinstance(traces,dict) or not isinstance(records,list) or len(records)>4096:raise ValueError('return loop input')
 sha,page=traces.get('sha256'),traces.get('page');fs,arrows=traces.get('fragments'),traces.get('arrows')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000 or not isinstance(fs,list) or len(fs)>512 or not isinstance(arrows,list) or len(arrows)>64:raise ValueError('return loop source/collection')
 frame,size,bounds=traces.get('frame'),traces.get('sizePt'),traces.get('boundsPdf')
 if frame!=FRAME or not isinstance(size,list) or len(size)!=2 or any(type(v) not in (int,float) or not 20<=v<=4000 for v in size):raise ValueError('return loop source frame')
 if bounds is not None and (not isinstance(bounds,list) or len(bounds)!=4 or not point(bounds[:2]) or not point(bounds[2:]) or bounds[0]>=bounds[2] or bounds[1]>=bounds[3]):raise ValueError('return loop source bounds')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'frame':frame,'sizePt':list(size),'boundsPdf':bounds,'observations':[],'unresolved':[],'stats':{'commands':0,'samples':0,'checks':0,'observations':0},'requiresReview':True,'unread':['runway-unassigned','conditions-unread','preference-unread','complete-hand-coverage-unread','georeferencing-unqualified']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('return loop work bound')
 headings=[]
 for r in records:
  check()
  if not isinstance(r,dict) or not isinstance(r.get('text'),str) or len(r['text'])>500 or not point([r.get('x'),r.get('y')]):raise ValueError('return loop label')
  match=Q.fullmatch(r['text'].strip())
  if match:headings.append({'value':int(match[1]),'text':r['text'].strip(),'pdfXY':[r['x'],r['y']]})
 if len(headings)>256:raise ValueError('return loop heading bound')
 prepared={}
 for f in fs:
  check()
  if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in prepared:raise ValueError('return loop path identity')
  pts,cs=f.get('pdfXY'),f.get('commands')
  if not isinstance(pts,list) or len(pts)<2 or not isinstance(cs,list) or not 2<=len(cs)<=512:raise ValueError('return loop path shape')
  out['stats']['commands']+=len(cs);out['stats']['samples']+=len(pts)
  if out['stats']['commands']>32768 or out['stats']['samples']>20000:raise ValueError('return loop payload bound')
  for c in cs:
   check()
   if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('return loop native command')
  vs=[]
  for p in pts:
   check()
   if not point(p):raise ValueError('return loop point')
  for a,b in zip(pts,pts[1:]):
   check()
   if math.dist(a,b)>.05:vs.append(vec(a,b))
  turns=[];signs=set()
  for a,b in zip(vs,vs[1:]):
   check();angle=math.degrees(math.atan2(cross(a,b),dot(a,b)));turns.append(angle)
   if abs(angle)>.5:signs.add(1 if angle>0 else -1)
  # The measured family is an OPEN complete return bend with two explicitly
  # opposed source traversals; a closed shape alone supplies nothing.
  prepared[f['id']]={'path':f,'turn':sum(turns),'eligible':not f.get('closed') and len(signs)==1 and 300<=abs(sum(turns))<=395,'arrows':[]}
 seen=set()
 for a in arrows:
  check()
  if not isinstance(a,dict) or not isinstance(a.get('objectRef'),str) or not re.fullmatch('[CL][0-9]{1,6}',a['objectRef']) or a['objectRef'] in seen or not isinstance(a.get('fragments'),list) or len(a['fragments'])>512 or any(not isinstance(fid,str) or fid not in prepared for fid in a['fragments']) or not point(a.get('axisPdf')) or not point(a.get('basePdfXY')) or not point(a.get('tipPdfXY')):raise ValueError('return loop arrow')
  seen.add(a['objectRef'])
  if a.get('ambiguous') or len(a['fragments'])!=1:continue
  q=prepared[a['fragments'][0]]
  if not q['eligible']:continue
  hits=[];pts=q['path']['pdfXY']
  for i,(p,z) in enumerate(zip(pts,pts[1:])):
   check();v=vec(p,z);n=dot(v,v);t=min(1,max(0,dot(vec(p,a['basePdfXY']),v)/n)) if n else 0;d=math.dist(a['basePdfXY'],[p[k]+v[k]*t for k in (0,1)]);u=unit(v)
   if u and d<=1.5 and abs(dot(u,a['axisPdf']))>=math.cos(math.radians(15)):hits.append((i,1 if dot(u,a['axisPdf'])>0 else -1))
  if not hits or len({sgn for _,sgn in hits})!=1 or max(i for i,_ in hits)-min(i for i,_ in hits)+1!=len(hits):continue
  near=[]
  for h in headings:
   check()
   if 2<=math.dist(h['pdfXY'],a['tipPdfXY'])<=45:near.append(h)
  if len(near)!=1:
   out['unresolved'].append({'arrowRef':a['objectRef'],'reason':'heading-unresolved'});continue
  q['arrows'].append({'source':a,'heading':near[0],'reverse':hits[0][1]<0})
 for fid,q in sorted(prepared.items()):
  check();aa=q['arrows']
  if len(aa)!=2 or aa[0]['reverse']==aa[1]['reverse'] or (aa[0]['heading']['value']-aa[1]['heading']['value'])%360!=180:
   if aa:out['unresolved'].append({'fragment':fid,'reason':'opposed-headings-unresolved'})
   continue
  for a in sorted(aa,key=lambda v:v['heading']['value']):
   check()
   if len(out['observations'])>=MAX_OBSERVATIONS:raise ValueError('return loop observation bound')
   signed=-q['turn'] if a['reverse'] else q['turn'];f=q['path']
   out['observations'].append({'heading':a['heading']['value'],'hand':'MD' if signed>0 else 'MG','runway':None,'status':'unassigned-source-heading','requiresReview':True,'sourceHeading':a['heading'],'sourceArrow':a['source'],'nativePath':{'fragment':fid,'commands':f['commands'],'pdfXY':f['pdfXY'],'reverse':a['reverse'],'closed':f['closed']},'signedTurnDegrees':signed,'geometryAdded':False})
 out['stats']['observations']=len(out['observations'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('return loop output bound')
 return out
