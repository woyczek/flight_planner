"""Pure pictogram-directed source path observations, separate by aircraft kind.
READS: same-page native glyph, ink-path and named-strip source observations.
WRITES: none; returns source evidence for data/sia/vac/<ICAO>.json assembly.
No IO, base, old reading, invented connector or operational/default hand.
"""
import json,math,re
from vac_aircraft_glyphs import point,vec,dot,cross,unit
SCHEMA=1
MAX_FRAGMENTS=1024
MAX_COMMANDS=32768
MAX_SAMPLES=20000
MAX_CHECKS=50000
MAX_OBSERVATIONS=32
MAX_OUTPUT=1000000

def read(glyphs,tracks,axes):
 if not isinstance(glyphs,dict) or not isinstance(tracks,dict) or set(tracks)-{'black','green'} or not isinstance(axes,dict):raise ValueError('pictogram path input')
 sha,page=glyphs.get('sha256'),glyphs.get('page')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000:raise ValueError('pictogram path source')
 if axes.get('sha256')!=sha or axes.get('page')!=page or not isinstance(axes.get('axes'),list) or len(axes['axes'])>64:raise ValueError('pictogram path foreign axes')
 for axis in axes['axes']:
  if not isinstance(axis,dict) or not isinstance(axis.get('runways'),list) or len(axis['runways'])>2 or any(not isinstance(r,str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',r) for r in axis['runways']):raise ValueError('pictogram runway labels')
  xy=axis.get('diagramPdfXY');width=axis.get('widthPt')
  if not isinstance(xy,list) or len(xy)!=2 or any(not point(p) for p in xy) or type(width) not in (int,float) or not 0<width<=100:raise ValueError('pictogram runway geometry')
 symbols=glyphs.get('symbols')
 if not isinstance(symbols,list) or len(symbols)>32:raise ValueError('pictogram symbol bound')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'observations':[],'unresolved':[],'stats':{'fragments':0,'commands':0,'samples':0,'checks':0,'observations':0},'verdict':'doute','reason':'detecteur-en-echec','requiresReview':True}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('pictogram path comparison bound')
 views={}
 for ink,report in sorted(tracks.items()):
  if not isinstance(report,dict) or report.get('sha256')!=sha or report.get('page')!=page or not isinstance(report.get('fragments'),list):raise ValueError('pictogram path foreign tracks')
  found=[];ids=set()
  for f in report['fragments']:
   out['stats']['fragments']+=1
   if out['stats']['fragments']>MAX_FRAGMENTS:raise ValueError('pictogram fragment bound')
   if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in ids:raise ValueError('pictogram fragment identity')
   ids.add(f['id']);commands=f.get('commands');pts=f.get('pdfXY')
   if not isinstance(commands,list) or not 2<=len(commands)<=512 or not isinstance(pts,list) or len(pts)<2:raise ValueError('pictogram path shape')
   out['stats']['commands']+=len(commands);out['stats']['samples']+=len(pts)
   if out['stats']['commands']>MAX_COMMANDS or out['stats']['samples']>MAX_SAMPLES:raise ValueError('pictogram path payload bound')
   if any(not point(p) for p in pts):raise ValueError('pictogram path position')
   start=last=None;first_tangent=last_tangent=None
   for c in commands:
    check()
    if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('pictogram native command')
    op=c[0]
    if op=='m':
     if start is not None:raise ValueError('pictogram extra move')
     start=last=list(c[1]);continue
    if last is None:raise ValueError('pictogram missing move')
    controls=[last,start] if op=='h' else [last,*c[1:]] if op in ('l','c') else [last,last,*c[1:]] if op=='v' else [last,c[1],c[2],c[2]]
    beginning=next((unit(vec(controls[0],p)) for p in controls[1:] if math.dist(p,controls[0])>1e-8),None);ending=next((unit(vec(p,controls[-1])) for p in reversed(controls[:-1]) if math.dist(p,controls[-1])>1e-8),None)
    if first_tangent is None:first_tangent=beginning
    if ending is not None:last_tangent=ending
    last=list(controls[-1])
   if start!=pts[0] or last!=pts[-1]:raise ValueError('pictogram source sample disagreement')
   if f.get('closed') or first_tangent is None or last_tangent is None:continue
   vectors=[]
   for a,b in zip(pts,pts[1:]):
    check()
    if math.dist(a,b)>.05:vectors.append(vec(a,b))
   turn=0;signs=set()
   for a,b in zip(vectors,vectors[1:]):
    check();angle=math.degrees(math.atan2(cross(a,b),dot(a,b)));turn+=angle
    if abs(angle)>.5:signs.add(1 if angle>0 else -1)
   for reverse in (False,True):
    found.append({'fragment':f,'reverse':reverse,'start':last if reverse else start,'end':start if reverse else last,'startTangent':[-x for x in last_tangent] if reverse else first_tangent,'endTangent':[-x for x in first_tangent] if reverse else last_tangent,'turn':-turn if reverse else turn,'monotonic':len(signs)<=1})
  views[ink]=found
 seen=set()
 for symbol in symbols:
  if not isinstance(symbol,dict) or symbol.get('aircraftKind') not in ('fixed-wing','rotorcraft') or not isinstance(symbol.get('id'),str) or symbol['id'] in seen or not point(symbol.get('tailPdf')) or not point(symbol.get('nosePdf')):raise ValueError('pictogram symbol values')
  seen.add(symbol['id']);ink='black' if symbol['aircraftKind']=='fixed-wing' else 'green';tail,nose=symbol['tailPdf'],symbol['nosePdf'];length=math.dist(tail,nose);u=unit(vec(tail,nose))
  if not 12<=length<=40 or u is None:raise ValueError('pictogram source axis')
  incoming=[];outgoing=[]
  for v in views.get(ink,[]):
   check();before=vec(tail,v['end']);after=vec(nose,v['start'])
   if abs(dot(before,u))<=.2*length and abs(cross(u,before))<=.2*length and dot(v['endTangent'],u)>=math.cos(math.radians(20)):incoming.append(v)
   if abs(dot(after,u))<=.2*length and abs(cross(u,after))<=.2*length and dot(v['startTangent'],u)>=math.cos(math.radians(20)):outgoing.append(v)
  if len(incoming)!=1 or len(outgoing)!=1 or incoming[0]['fragment']['id']==outgoing[0]['fragment']['id']:
   out['unresolved'].append({'symbolId':symbol['id'],'aircraftKind':symbol['aircraftKind'],'reason':'pictogram-paths-unread' if len(incoming)<=1 and len(outgoing)<=1 else 'ambiguous-pictogram-paths'});continue
  before,after=incoming[0],outgoing[0];turn=after['turn']
  if not after['monotonic'] or not 55<=abs(turn)<=180 or abs(before['turn'])>10 and (not before['monotonic'] or before['turn']*turn<=0):
   out['unresolved'].append({'symbolId':symbol['id'],'aircraftKind':symbol['aircraftKind'],'reason':'pictogram-turn-unread'});continue
  matched=[]
  for axis in axes['axes']:
   check()
   if len(axis.get('runways',[]))!=1:continue
   a,b=axis['diagramPdfXY'];direction=unit(vec(a,b));delta=vec(a,after['end'])
   if direction and dot(direction,after['endTangent'])>=math.cos(math.radians(25)) and -50<=dot(delta,direction)<=10 and abs(cross(direction,delta))<=axis['widthPt']/2+3:matched.append(axis)
  if len(matched)!=1:
   out['unresolved'].append({'symbolId':symbol['id'],'aircraftKind':symbol['aircraftKind'],'reason':'pictogram-runway-unread' if not matched else 'ambiguous-pictogram-runway'});continue
  if len(out['observations'])>=MAX_OBSERVATIONS:raise ValueError('pictogram observation bound')
  axis=matched[0];out['observations'].append({'runway':axis['runways'][0],'aircraftKind':symbol['aircraftKind'],'hand':'MD' if turn>0 else 'MG','handMethod':'published_aircraft_pictogram','symbolId':symbol['id'],'ink':ink,'status':'check','requiresReview':True,'unread':['circuit-use-unqualified','complete-geometry-unread','conditions-unread','runway-base-crosscheck-pending'],
   'paths':[{'fragment':v['fragment']['id'],'reverse':v['reverse'],'commands':v['fragment']['commands'],'pdfXY':v['fragment']['pdfXY']} for v in (before,after)],'occlusion':{'kind':'pictogram','incomingEnd':before['end'],'outgoingStart':after['start'],'geometryAdded':False},'sourceAxis':axis})
 out['stats']['observations']=len(out['observations'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('pictogram path output bound')
 return out
