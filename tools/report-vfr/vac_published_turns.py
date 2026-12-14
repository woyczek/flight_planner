"""Pure source final turns, retaining each printed stroke pattern.
READS: in-memory native path/arrow observations of ONE supplied original page.
WRITES: none; returns source facts for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, invented strip, source gap repair or default hand.
"""
import json,math,re
SCHEMA=1
MAX_ROWS=32
MAX_BENDS=256
MAX_CHECKS=20000
MAX_OUTPUT=500000
RW=re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')

def read(traces,*,icao,kind,existing=(),runway_table=None):
 if not isinstance(traces,dict) or not isinstance(icao,str) or not re.fullmatch('[A-Z]{4}',icao) or kind not in ('VAC','VACH'):raise ValueError('published turn input')
 sha,page=traces.get('sha256'),traces.get('page')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000:raise ValueError('published turn source')
 fragments,bends,arrows=traces.get('fragments'),traces.get('directedBends'),traces.get('arrows')
 if not isinstance(fragments,list) or len(fragments)>512 or not isinstance(bends,list) or len(bends)>MAX_BENDS or not isinstance(arrows,list) or len(arrows)>64 or not isinstance(existing,(list,tuple)) or len(existing)>MAX_ROWS:raise ValueError('published turn collection bound')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'rows':[],'unresolved':[],'stats':{'bends':len(bends),'checks':0,'rows':0},'requiresReview':True,'unread':['complete-hand-coverage-unread','conditions-unread','preference-unread','runway-base-crosscheck-pending']}
 def checked():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('published turn work bound')
 def point(p):return isinstance(p,(list,tuple)) and len(p)==2 and all(type(v) in (int,float) and abs(v)<=10000 and math.isfinite(v) for v in p)
 def ref(v):return isinstance(v,str) and re.fullmatch('[CL][0-9]{1,6}',v)
 by_fragment={};commands=0;samples=0
 for f in fragments:
  checked()
  if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in by_fragment or not ref(f.get('objectRef')):raise ValueError('published turn fragment')
  cs,pts=f.get('commands'),f.get('pdfXY');pattern=f.get('strokePattern')
  if not isinstance(cs,list) or not 2<=len(cs)<=512 or not isinstance(pts,list) or len(pts)<2 or not isinstance(pattern,dict) or set(pattern)!={'array','phase'} or not isinstance(pattern['array'],list) or len(pattern['array'])>16 or any(type(v) not in (int,float) or not 0<=v<=1000 for v in pattern['array']) or type(pattern['phase']) not in (int,float) or not 0<=pattern['phase']<=10000 or pattern['array'] and not any(pattern['array']):raise ValueError('published turn path/pattern')
  commands+=len(cs);samples+=len(pts)
  if commands>32768 or samples>20000:raise ValueError('published turn payload bound')
  for c in cs:
   checked()
   if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('published turn command')
  for p in pts:
   checked()
   if not point(p):raise ValueError('published turn sample')
  by_fragment[f['id']]=f
 by_arrow={}
 for a in arrows:
  checked()
  if not isinstance(a,dict) or not ref(a.get('objectRef')) or a['objectRef'] in by_arrow:raise ValueError('published turn arrow')
  by_arrow[a['objectRef']]=a
 old=set()
 for r in existing:
  if not isinstance(r,dict) or r.get('sha256')!=sha or r.get('page')!=page or not isinstance(r.get('runway'),str) or not RW.fullmatch(r['runway']) or r.get('hand') not in ('MG','MD'):raise ValueError('published turn existing source')
  old.add((r['runway'],r['hand']))
 parallel=set()
 if runway_table is not None:
  if not isinstance(runway_table,dict) or runway_table.get('sha256')!=sha or runway_table.get('page')!=page or not isinstance(runway_table.get('rows'),list) or len(runway_table['rows'])>64:raise ValueError('published turn foreign runway table')
  for row in runway_table['rows']:
   checked();name=row.get('runway') if isinstance(row,dict) else None
   if not isinstance(name,str) or not RW.fullmatch(name):raise ValueError('published turn table label')
   if len(name)>2:parallel.add(name[:2])
 # Existing positive rows are same-source observations, used only to detect an
 # explicitly lettered family, never to assign/correct a missing suffix.
 parallel.update(r['runway'][:2] for r in existing if len(r['runway'])>2)
 groups={};seen=set()
 for b in bends:
  checked()
  if not isinstance(b,dict) or b.get('sha256')!=sha or b.get('page')!=page or b.get('hand') not in ('MG','MD') or b.get('family') not in ('final-turn','return-bend','loop-fragment') or not isinstance(b.get('fragment'),str) or b['fragment'] not in by_fragment or not isinstance(b.get('arrowRef'),str) or b['arrowRef'] not in by_arrow or not isinstance(b.get('viaFragments'),list) or len(b['viaFragments'])>32 or any(not isinstance(v,str) or v not in by_fragment for v in b['viaFragments']):raise ValueError('published turn bend')
  key=(b['fragment'],b['arrowRef'],b['family'],b['hand'])
  if key in seen:raise ValueError('published turn duplicate bend')
  seen.add(key)
  if b['family']!='final-turn':continue
  arrow=by_arrow[b['arrowRef']];evidence=arrow.get('runwayEvidence');names=arrow.get('runways')
  if arrow.get('ambiguous') or not isinstance(names,list) or len(names)!=1 or not isinstance(names[0],str) or not RW.fullmatch(names[0]) or not isinstance(evidence,list) or len(evidence)!=1:
   out['unresolved'].append({'fragment':b['fragment'],'reason':'runway-arrow-unresolved'});continue
  e=evidence[0];name=names[0]
  if len(name)==2 and name in parallel:
   out['unresolved'].append({'fragment':b['fragment'],'reason':'parallel-runway-unread'});continue
  if not isinstance(e,dict) or e.get('runway')!=name or not point(e.get('labelPdfXY')) or not point(arrow.get('tipPdfXY')):raise ValueError('published turn runway evidence')
  heading=e.get('headingText');opposite=e.get('oppositeRunway')
  if heading is not None:
   q=re.fullmatch(r'([0-3][0-9]{2})[°º]',heading) if isinstance(heading,str) else None
   qualified=q and int(q[1])<=360 and abs((int(q[1])-int(name[:2])*10+180)%360-180)<=5 and point(e.get('headingPdfXY'))
  else:
   reciprocal=f'{(int(name[:2])+17)%36+1:02d}'+{'L':'R','R':'L','C':'C'}.get(name[2:],'')
   qualified=e.get('method')=='reciprocal-published-labels' and opposite==reciprocal and point(e.get('oppositePdfXY'))
  if not qualified:
   out['unresolved'].append({'fragment':b['fragment'],'reason':'runway-evidence-unread'});continue
  groups.setdefault((name,b['hand']),[]).append((b,arrow,e))
 for (runway,hand),items in sorted(groups.items()):
  checked()
  if (runway,hand) in old:continue
  if len(out['rows'])+len(existing)>=MAX_ROWS:raise ValueError('published turn row bound')
  paths=[];used=set()
  for b,a,e in items:
   for fid in [b['fragment'],*b['viaFragments']]:
    checked()
    if fid not in used:
     used.add(fid);f=by_fragment[fid];paths.append({'fragment':fid,'commands':f['commands'],'pdfXY':f['pdfXY'],'strokePattern':f['strokePattern']})
  b,a,e=items[0]
  out['rows'].append({'id':f'{icao}:{runway}:{hand}:auto-published-p{page}','runway':runway,'hand':hand,'altitudeFt':None,'heightFt':None,'altitudeReference':None,'heightReference':None,'chartKind':kind,'page':page,'sha256':sha,'handMethod':'published_final_turn_glyph','status':'check','requiresReview':True,'unread':['altitude-unassigned','conditions-unread','preference-unread','stroke-pattern-meaning-unread','circuit-geometry-unread','runway-base-crosscheck-pending'],
   'source':{'sha256':sha,'page':page,'turnRef':by_fragment[b['fragment']]['objectRef'],'turnRefs':sorted({by_fragment[x[0]['fragment']]['objectRef'] for x in items}),'arrowRef':a['objectRef'],'runwayEvidence':e,'paths':paths,'geometryAdded':False}})
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('published turn output bound')
 return out
