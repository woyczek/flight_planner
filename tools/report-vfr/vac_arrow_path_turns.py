"""Pure source turns with an arrow inside a native open curved path.
READS: same-original native source paths/arrows and positioned runway axes.
WRITES: none; source facts for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, invented connector or preferred/default hand.
"""
from vac_trace_geometry import TRACK_WIDTH_MIN,TRACK_WIDTH_MAX
import json,math,re
from vac_aircraft_glyphs import point,vec,dot,cross,unit
SCHEMA=1
MAX_CHECKS=50000
MAX_ROWS=32
MAX_OUTPUT=1500000

def read(traces,axes,*,icao,kind,existing=()):
 if not isinstance(traces,dict) or not isinstance(axes,dict) or not isinstance(icao,str) or not re.fullmatch('[A-Z]{4}',icao) or kind not in ('VAC','VACH'):raise ValueError('arrow path input')
 sha,page=traces.get('sha256'),traces.get('page')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000 or any(axes.get(k)!=traces.get(k) for k in ('sha256','page')):raise ValueError('arrow path source')
 fs,arrows,aa=traces.get('fragments'),traces.get('arrows'),axes.get('axes')
 if not isinstance(fs,list) or len(fs)>512 or not isinstance(arrows,list) or len(arrows)>64 or not isinstance(aa,list) or len(aa)>64 or not isinstance(existing,(list,tuple)) or len(existing)>32:raise ValueError('arrow path collection bound')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'rows':[],'unresolved':[],'stats':{'commands':0,'samples':0,'checks':0,'rows':0},'requiresReview':True,'unread':['complete-hand-coverage-unread','conditions-unread','preference-unread','runway-base-crosscheck-pending']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('arrow path work bound')
 def distance(p,a,b):
  v=vec(a,b);n=dot(v,v);t=min(1,max(0,dot(vec(a,p),v)/n)) if n else 0
  return math.dist(p,[a[k]+v[k]*t for k in (0,1)]),t
 prepared={}
 for f in fs:
  check()
  if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in prepared:raise ValueError('arrow path fragment identity')
  pts,cs,w=f.get('pdfXY'),f.get('commands'),f.get('strokeWidthPt');pattern=f.get('strokePattern')
  if not isinstance(pts,list) or len(pts)<2 or not isinstance(cs,list) or not 2<=len(cs)<=512 or type(w) not in (int,float) or not TRACK_WIDTH_MIN<=w<=TRACK_WIDTH_MAX or not isinstance(pattern,dict) or set(pattern)!={'array','phase'} or not isinstance(pattern['array'],list) or len(pattern['array'])>16 or any(type(v) not in (int,float) or not 0<=v<=1000 for v in pattern['array']) or type(pattern['phase']) not in (int,float) or not 0<=pattern['phase']<=10000:raise ValueError('arrow path source geometry')
  out['stats']['samples']+=len(pts);out['stats']['commands']+=len(cs)
  if out['stats']['samples']>20000 or out['stats']['commands']>32768:raise ValueError('arrow path payload bound')
  for p in pts:
   check()
   if not point(p):raise ValueError('arrow path sample')
  start=last=None;first_tangent=last_tangent=None;last_command_start=None
  for c in cs:
   check()
   if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('arrow path native command')
   if c[0]=='m':
    if start is not None:raise ValueError('arrow path extra move')
    start=last=list(c[1]);continue
   if last is None:raise ValueError('arrow path missing move')
   last_command_start=last
   controls=[last,start] if c[0]=='h' else [last,*c[1:]] if c[0] in ('l','c') else [last,last,*c[1:]] if c[0]=='v' else [last,c[1],c[2],c[2]]
   v=next((unit(vec(controls[0],p)) for p in controls[1:] if math.dist(p,controls[0])>1e-8),None);z=next((unit(vec(p,controls[-1])) for p in reversed(controls[:-1]) if math.dist(p,controls[-1])>1e-8),None)
   if first_tangent is None:first_tangent=v
   if z is not None:last_tangent=z
   last=list(controls[-1])
  if start!=pts[0] or last!=pts[-1]:raise ValueError('arrow path source samples disagree')
  turns=[];signs=set();vectors=[]
  for a,b in zip(pts,pts[1:]):
   check()
   if math.dist(a,b)>.05:vectors.append(vec(a,b))
  for a,b in zip(vectors,vectors[1:]):
   check();angle=math.degrees(math.atan2(cross(a,b),dot(a,b)));turns.append(angle)
   if abs(angle)>.5:signs.add(1 if angle>0 else -1)
  prepared[f['id']]={'fragment':f,'turn':sum(turns),'monotone':len(signs)<=1,'startTangent':first_tangent,'endTangent':last_tangent,'lastCommandStart':last_command_start,'arrows':[]}
 seen_arrows=set()
 for arrow in arrows:
  check()
  if not isinstance(arrow,dict) or not isinstance(arrow.get('objectRef'),str) or not re.fullmatch('[CL][0-9]{1,6}',arrow['objectRef']) or arrow['objectRef'] in seen_arrows or not isinstance(arrow.get('fragments'),list) or len(arrow['fragments'])>512 or any(not isinstance(fid,str) or fid not in prepared for fid in arrow['fragments']) or not point(arrow.get('axisPdf')) or not point(arrow.get('tipPdfXY')) or not point(arrow.get('basePdfXY')):raise ValueError('arrow path indication')
  seen_arrows.add(arrow['objectRef'])
  if arrow.get('ambiguous') or len(arrow['fragments'])!=1:
   out['unresolved'].append({'arrowRef':arrow['objectRef'],'reason':'arrow-path-ambiguous'});continue
  q=prepared[arrow['fragments'][0]];hits=[];pts=q['fragment']['pdfXY']
  for i,(a,b) in enumerate(zip(pts,pts[1:])):
   check();u=unit(vec(a,b));d,t=distance(arrow['basePdfXY'],a,b)
   if u and d<=1.5 and abs(dot(u,arrow['axisPdf']))>=math.cos(math.radians(15)):hits.append((i,1 if dot(u,arrow['axisPdf'])>0 else -1))
  if hits and len({v for _,v in hits})==1 and max(i for i,_ in hits)-min(i for i,_ in hits)+1==len(hits):q['arrows'].append({'ref':arrow['objectRef'],'reverse':hits[0][1]<0,'pdfXY':arrow['tipPdfXY']})
 oriented=[]
 for q in prepared.values():
  check();dirs={x['reverse'] for x in q['arrows']};f=q['fragment']
  if len(dirs)!=1 or f.get('closed') or not q['monotone']:continue
  reverse=next(iter(dirs));pts=list(reversed(f['pdfXY'])) if reverse else f['pdfXY'];u=q['startTangent'] if reverse else q['endTangent']
  oriented.append({'q':q,'reverse':reverse,'pts':pts,'turn':-q['turn'] if reverse else q['turn'],'endTangent':[-x for x in u] if reverse and u else u})
 old=set()
 for r in existing:
  if not isinstance(r,dict) or r.get('sha256')!=sha or r.get('page')!=page or not isinstance(r.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',r['runway']) or r.get('hand') not in ('MG','MD'):raise ValueError('arrow path existing source')
  old.add((r['runway'],r['hand']))
 valid_axes=[]
 for axis in aa:
  check();xy=axis.get('diagramPdfXY') if isinstance(axis,dict) else None;names=axis.get('runways') if isinstance(axis,dict) else None;w=axis.get('widthPt') if isinstance(axis,dict) else None
  if not isinstance(xy,list) or len(xy)!=2 or any(not point(p) for p in xy) or not isinstance(names,list) or len(names)>2 or any(not isinstance(n,str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',n) for n in names) or type(w) not in (int,float) or not 0<w<=100:raise ValueError('arrow path runway axis')
  if len(names)==1:valid_axes.append(axis)
 used=set()
 for v in oriented:
  check();f=v['q']['fragment'];matches=[]
  if not 55<=abs(v['turn'])<=270 or v['endTangent'] is None:continue
  for axis in valid_axes:
   check();a,b=axis['diagramPdfXY'];u=unit(vec(a,b));d=vec(a,v['pts'][-1])
   if u and dot(u,v['endTangent'])>=math.cos(math.radians(25)) and -50<=dot(d,u)<=10 and abs(cross(u,d))<=axis['widthPt']/2+3:matches.append(axis)
  if len(matches)!=1:
   out['unresolved'].append({'fragment':f['id'],'reason':'runway-axis-unresolved'});continue
  axis=matches[0];prior=[]
  # Only an actual native initial LINE admits ink-overlap evidence. Cubic
  # starts, near misses, masked gaps and closest endpoints never supply it.
  cs=f['commands'];line=None
  if not v['reverse'] and len(cs)>1 and cs[1][0]=='l':line=[cs[0][1],cs[1][1]]
  elif v['reverse'] and cs[-1][0]=='l':line=[cs[-1][1],v['q']['lastCommandStart']]
  if line:
   a,b=line;u=unit(vec(a,b));length=math.dist(a,b)
   for z in oriented:
    check()
    if z is v or z['endTangent'] is None or z['turn']*v['turn']<=0:continue
    residual,t=distance(z['pts'][-1],a,b);station=t*length
    if u and 0<station<=min(length,3) and residual<=min(.25,(f['strokeWidthPt']+z['q']['fragment']['strokeWidthPt'])/4) and dot(u,z['endTangent'])>=math.cos(math.radians(5)):prior.append((z,residual,station))
  if len(prior)>1:
   out['unresolved'].append({'fragment':f['id'],'reason':'ink-overlap-ambiguous'});continue
  chain=[v];overlaps=[]
  if prior:
   z,residual,station=prior[0];chain=[z,v];overlaps=[{'from':z['q']['fragment']['id'],'to':f['id'],'sourceEndPdf':z['pts'][-1],'lineCommand':len(cs)-1 if v['reverse'] else 1,'stationPt':station,'residualPt':residual,'geometryAdded':False}]
  total=sum(x['turn'] for x in chain)
  if not 55<=abs(total)<=270:continue
  runway=axis['runways'][0];hand='MD' if total>0 else 'MG';key=(runway,hand)
  if key in old:continue
  if key in used:
   out['unresolved'].append({'fragment':f['id'],'reason':'multiple-runway-paths'});continue
  if len(out['rows'])+len(existing)>=MAX_ROWS:raise ValueError('arrow path row bound')
  used.add(key);paths=[{'fragment':x['q']['fragment']['id'],'commands':x['q']['fragment']['commands'],'pdfXY':x['q']['fragment']['pdfXY'],'reverse':x['reverse'],'strokeWidthPt':x['q']['fragment']['strokeWidthPt'],'strokePattern':x['q']['fragment']['strokePattern']} for x in chain]
  out['rows'].append({'id':f'{icao}:{runway}:{hand}:auto-arrow-path-p{page}','runway':runway,'hand':hand,'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'chartKind':kind,'page':page,'sha256':sha,'handMethod':'published_arrow_path','status':'check','requiresReview':True,'unread':['altitude-unassigned','conditions-unread','preference-unread','complete-hand-coverage-unread','circuit-geometry-unread','runway-base-crosscheck-pending'],
   'source':{'sha256':sha,'page':page,'turnRef':f['objectRef'],'paths':paths,'arrowRefs':[a for x in chain for a in x['q']['arrows']],'sourceAxis':axis,'overlaps':overlaps,'geometryAdded':False}})
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('arrow path output bound')
 return out
