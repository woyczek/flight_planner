"""Pure forward-pictogram attribution of an ALREADY read VAC turn.
READS: same-original native glyphs, role paths and source hand indications.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No IO, prior product/base, invented connector, permission or runway inference.
"""
import json,math,re
SCHEMA=1
MAX_SYMBOLS=64
MAX_PATHS=1536
MAX_COMMANDS=98304
MAX_SAMPLES=60000
MAX_CHECKS=250000
MAX_OUTPUT=1500000
KINDS={'fixed-wing':'powered-aircraft','glider':'glider','rotorcraft':'helicopter'}
REF=re.compile(r'[CL][0-9]{1,6}(?::[0-9]{1,4})?')
RW=re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
def point(p):return isinstance(p,(list,tuple)) and len(p)==2 and all(type(v) in (int,float) and -10000<=v<=10000 for v in p)
def vec(a,b):return [b[k]-a[k] for k in (0,1)]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def unit(v):
 n=math.hypot(*v);return [x/n for x in v] if n>.000001 else None

def read(glyphs,roles,circuits):
 if not isinstance(glyphs,(list,tuple)) or not 1<=len(glyphs)<=2 or not isinstance(roles,dict) or not isinstance(circuits,list) or len(circuits)>32:raise ValueError('forward category inputs')
 sha,page,kind=roles.get('sha256'),roles.get('page'),roles.get('chartKind')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH') or not isinstance(roles.get('rows'),list) or len(roles['rows'])>MAX_PATHS:raise ValueError('forward category source')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'chartKind':kind,'rows':[],'unresolved':[],'stats':{'symbols':0,'paths':0,'commands':0,'samples':0,'checks':0,'rows':0},'requiresReview':True,'unread':['complete-category-coverage-unread','operational-use-unqualified']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('forward category work bound')
 targets={}
 for row in circuits:
  check()
  if not isinstance(row,dict) or row.get('sha256')!=sha or row.get('page')!=page or row.get('chartKind')!=kind or not isinstance(row.get('runway'),str) or not RW.fullmatch(row['runway']) or row.get('hand') not in ('MG','MD') or not isinstance(row.get('source'),dict):raise ValueError('forward category hand')
  source=row['source'];refs=source.get('turnRefs',[]) or [source.get('turnRef')]
  if not isinstance(refs,list) or len(refs)>512:raise ValueError('forward category hand references')
  for ref in refs:
   check()
   if ref is None:continue
   if not isinstance(ref,str) or not REF.fullmatch(ref):raise ValueError('forward category hand reference')
   targets.setdefault(ref,[]).append((row['runway'],row['hand']))
 views=[];seen=set()
 for role in roles['rows']:
  check()
  if not isinstance(role,dict) or role.get('ink') not in ('black','green','purple') or not isinstance(role.get('fragment'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',role['fragment']) or role['fragment'] in seen or not isinstance(role.get('source'),dict):raise ValueError('forward category role')
  seen.add(role['fragment'])
  if role['ink']=='purple':continue
  f=role['source'].get('path');commands=f.get('commands') if isinstance(f,dict) else None;pts=f.get('pdfXY') if isinstance(f,dict) else None
  if not isinstance(f,dict) or f.get('id')!=role['fragment'] or not isinstance(commands,list) or not 2<=len(commands)<=512 or not isinstance(pts,list) or not 2<=len(pts)<=20000 or type(f.get('closed'))is not bool:raise ValueError('forward category path')
  out['stats']['paths']+=1;out['stats']['commands']+=len(commands);out['stats']['samples']+=len(pts)
  if out['stats']['commands']>MAX_COMMANDS or out['stats']['samples']>MAX_SAMPLES:raise ValueError('forward category path budget')
  last=start=None;first=ending=None
  for c in commands:
   check()
   if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('forward category command')
   op=c[0]
   if op=='m':
    if start is not None:raise ValueError('forward category multiple move')
    last=start=list(c[1]);continue
   if last is None:raise ValueError('forward category missing move')
   cs=[last,start] if op=='h' else [last,*c[1:]] if op in ('l','c') else [last,last,*c[1:]] if op=='v' else [last,c[1],c[2],c[2]]
   begin=next((unit(vec(cs[0],p)) for p in cs[1:] if math.dist(p,cs[0])>1e-8),None);end=next((unit(vec(p,cs[-1])) for p in reversed(cs[:-1]) if math.dist(p,cs[-1])>1e-8),None)
   if first is None:first=begin
   if end is not None:ending=end
   last=list(cs[-1])
  vectors=[]
  for i,p in enumerate(pts):
   check()
   if not point(p):raise ValueError('forward category sample')
   if i and math.dist(pts[i-1],p)>.05:vectors.append(vec(pts[i-1],p))
  if start!=list(pts[0]) or last!=list(pts[-1]):raise ValueError('forward category source disagreement')
  if f['closed'] or first is None or ending is None:continue
  turn=0;signs=set()
  for a,b in zip(vectors,vectors[1:]):
   check();angle=math.degrees(math.atan2(cross(a,b),dot(a,b)));turn+=angle
   if abs(angle)>.5:signs.add(1 if angle>0 else -1)
  if len(signs)>1 or not 55<=abs(turn)<=180:continue
  for reverse in (False,True):views.append({'fragment':f['id'],'ink':role['ink'],'reverse':reverse,'start':last if reverse else start,'tangent':[-x for x in ending] if reverse else first,'hand':'MG' if (turn<0)!=reverse else 'MD'})
 symbols=[];ids=set()
 for report in glyphs:
  if not isinstance(report,dict) or report.get('sha256')!=sha or report.get('page')!=page or not isinstance(report.get('symbols'),list) or len(report['symbols'])>32:raise ValueError('forward category glyph source')
  for s in report['symbols']:
   check();out['stats']['symbols']+=1
   if out['stats']['symbols']>MAX_SYMBOLS:raise ValueError('forward category symbol bound')
   if not isinstance(s,dict) or not isinstance(s.get('aircraftKind'),str) or s.get('aircraftKind') not in KINDS or not isinstance(s.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}',s['id']) or s['id'] in ids or not point(s.get('tailPdf')) or not point(s.get('nosePdf')):raise ValueError('forward category symbol')
   ids.add(s['id']);length=math.dist(s['tailPdf'],s['nosePdf'])
   if not 12<=length<=40:raise ValueError('forward category glyph length')
   symbols.append((s,length,unit(vec(s['tailPdf'],s['nosePdf']))))
 candidates=[]
 for s,length,u in symbols:
  hits=[];ink='green' if s['aircraftKind']=='rotorcraft' else 'black'
  for v in views:
   check();delta=vec(s['nosePdf'],v['start']);advance=dot(delta,u)
   if v['ink']==ink and -.2*length<=advance<=1.25*length and abs(cross(u,delta))<=3 and dot(v['tangent'],u)>=math.cos(math.radians(25)):hits.append(v)
  if len(hits)!=1:
   out['unresolved'].append({'symbolId':s['id'],'reason':'forward-turn-unread' if not hits else 'ambiguous-forward-turn'});continue
  v=hits[0];associated=sorted(set(targets.get(v['fragment'],[])+targets.get(v['fragment'].split(':')[0],[])))
  if len(associated)!=1 or associated[0][1]!=v['hand']:
   out['unresolved'].append({'symbolId':s['id'],'reason':'forward-runway-unread' if not associated else 'forward-hand-conflict'});continue
  candidates.append({'runway':associated[0][0],'hand':v['hand'],'family':KINDS[s['aircraftKind']],'fragment':v['fragment'],'symbolId':s['id'],'source':{'sha256':sha,'page':page,'chartKind':kind,'tailPdf':list(s['tailPdf']),'nosePdf':list(s['nosePdf']),'turnStartPdf':v['start'],'reverse':v['reverse'],'gapPdfPt':math.dist(s['nosePdf'],v['start']),'geometryAdded':False},'requiresReview':True})
 counts={}
 for row in candidates:
  check();counts[row['fragment']]=counts.get(row['fragment'],0)+1
 for row in candidates:
  check()
  if counts[row['fragment']]!=1:out['unresolved'].append({'symbolId':row['symbolId'],'reason':'ambiguous-forward-category'})
  else:out['rows'].append(row)
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('forward category output bound')
 return out
