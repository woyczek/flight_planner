"""Pure source binding of small reserved strips and thin dashed entry signs.
READS: supplied original PDF page primitives, positioned text and original text pages.
WRITES: none; source facts for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, invented threshold, clock, country or object-ID dispatch.
"""
import json,math,re
from vac_runway_axes import black,point,unit,vec,dot,cross
from vac_trace_geometry import arrow_shape,FRAME
from vac_track_geometry import path_turn
MAX_OBJECTS=6000
MAX_COMMANDS=250000
MAX_RECORDS=4096
MAX_CHECKS=100000
MAX_ROWS=32
MAX_OUTPUT=500000
MAX_CONTEXT_PAGES=2000
MAX_CONTEXT_PAGE_CHARS=200000
MAX_CONTEXT_CHARS=4000000
RW=r'(?:0[1-9]|[12][0-9]|3[0-6])[LR]'
RESERVATION=re.compile(r'^RWY ('+RW+r')/('+RW+r') strip reserved for authorized ULM[.](.{0,400})$')
QROW=re.compile(r'([0-3][0-9]{2})(?: ([0-9]{2,4}) x ([0-9]{1,3}) (?:Non revêtue|Unpaved))?')

def reciprocal(a,b):return b==f'{(int(a[:2])+17)%36+1:02d}'+{'L':'R','R':'L'}[a[2]]

def context(texts,*,sha256):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or not isinstance(texts,list) or not 1<=len(texts)<=MAX_CONTEXT_PAGES:raise ValueError('auxiliary source context')
 if any(not isinstance(t,str) or len(t)>MAX_CONTEXT_PAGE_CHARS for t in texts) or sum(map(len,texts))>MAX_CONTEXT_CHARS:raise ValueError('auxiliary source text bound')
 rows=[];unread=0
 for page,text in enumerate(texts,1):
  for line in text.splitlines():
   if len(line)>500:
    if 'ULM' in line:raise ValueError('auxiliary reservation text bound')
    continue
   m=RESERVATION.fullmatch(' '.join(line.split()))
   if m and reciprocal(m[1],m[2]):
    if len(rows)>=MAX_ROWS:raise ValueError('auxiliary reservation bound')
    rows.append({'runways':[m[1],m[2]],'aircraftType':'ultralight','source':{'sha256':sha256,'page':page,'text':line}})
   elif 'ULM' in line:unread+=1
 return {'schema':1,'sha256':sha256,'reservations':rows,'unreadLines':unread}

def read(objects,records,traces,context,*,bounds,sha256,page,kind):
 if not isinstance(context,dict) or type(context.get('schema'))is not int or context.get('schema')!=1 or context.get('sha256')!=sha256 or not isinstance(context.get('reservations'),list) or len(context['reservations'])>MAX_ROWS:raise ValueError('auxiliary foreign context')
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH'):raise ValueError('auxiliary source identity')
 if not isinstance(objects,list) or len(objects)>MAX_OBJECTS or not isinstance(records,list) or len(records)>MAX_RECORDS:raise ValueError('auxiliary input bound')
 out={'schema':1,'sha256':sha256,'page':page,'chartKind':kind,'rows':[],'unresolved':[],'stats':{'checks':0,'commands':0,'strips':0,'rows':0},'requiresReview':True}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('auxiliary work bound')
 class Work:
  def charge(self,n=1):
   for _ in range(n):check()
 work=Work()
 def finish():
  out['stats']['rows']=len(out['rows'])
  if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('auxiliary output bound')
  return out
 if bounds is None or not context['reservations']:return finish()
 if not isinstance(bounds,(list,tuple)) or len(bounds)!=4 or not point(bounds[:2]) or not point(bounds[2:]) or bounds[0]>=bounds[2] or bounds[1]>=bounds[3]:raise ValueError('auxiliary frame')
 def inside(p):return bounds[0]<=p[0]<=bounds[2] and bounds[1]<=p[1]<=bounds[3]
 clean=[]
 for r in records:
  check()
  if not isinstance(r,dict) or not isinstance(r.get('text'),str) or len(r['text'])>500 or not point([r.get('x'),r.get('y')]):raise ValueError('auxiliary source record')
  clean.append({'text':' '.join(r['text'].split()),'pdfXY':[r['x'],r['y']]})
 headers=[]
 for a in clean:
  if a['text']!='RWY':continue
  for b in clean:
   check()
   if b['text']=='QFU' and abs(a['pdfXY'][1]-b['pdfXY'][1])<=3 and 10<=b['pdfXY'][0]-a['pdfXY'][0]<=100:headers.append((a,b))
 if len(headers)!=1:
  out['unresolved'].append('auxiliary-table-header-unread');return finish()
 r,q=headers[0];rx,ry=r['pdfXY'];qx,qy=q['pdfXY'];pairs=[]
 dimensions_header=[h for h in clean if (h['text'] in ('Dimensions','Dimension') and qx+10<=h['pdfXY'][0]<=qx+100 and abs(h['pdfXY'][1]-ry)<=10) or (h['text']=='RWY QFU Dimensions' and abs(h['pdfXY'][0]-rx)<=3 and abs(h['pdfXY'][1]-ry)<=3)]
 if not 1<=len(dimensions_header)<=4:
  out['unresolved'].append('auxiliary-dimensions-header-unread');return finish()
 for reservation in context['reservations']:
  if (not isinstance(reservation,dict) or reservation.get('aircraftType')!='ultralight' or not isinstance(reservation.get('runways'),list) or len(reservation['runways'])!=2 or any(not isinstance(n,str) or not re.fullmatch(RW,n) for n in reservation['runways']) or not reciprocal(*reservation['runways']) or not isinstance(reservation.get('source'),dict) or reservation['source'].get('sha256')!=sha256 or type(reservation['source'].get('page'))is not int or not 1<=reservation['source']['page']<=2000 or not isinstance(reservation['source'].get('text'),str) or len(reservation['source']['text'])>500):raise ValueError('auxiliary reservation identity')
  declaration=RESERVATION.fullmatch(' '.join(reservation['source']['text'].split()))
  if not declaration or [declaration[1],declaration[2]]!=reservation['runways']:raise ValueError('auxiliary reservation content disagreement')
  rows=[];dimensions=[]
  for name in reservation['runways']:
   labels=[a for a in clean if a['text']==name and rx-8<=a['pdfXY'][0]<=rx+8 and ry+5<=a['pdfXY'][1]<=ry+220];matches=[]
   for a in labels:
    for b in clean:
     check();m=QROW.fullmatch(b['text'])
     if m and qx-3<=b['pdfXY'][0]<=qx+8 and abs(a['pdfXY'][1]-b['pdfXY'][1])<=3 and int(m[1])<=360 and abs((int(m[1])-int(name[:2])*10+180)%360-180)<=5:
      matches.append({'runway':name,'qfu':int(m[1]),'runwayCell':a,'qfuCell':b})
      if m[2] and 0<int(m[3])<int(m[2]):dimensions.append([int(m[2]),int(m[3])])
   if len(matches)==1:rows.append(matches[0])
  if len(rows)==2 and (rows[0]['qfu']-rows[1]['qfu'])%360==180 and len({tuple(d) for d in dimensions})==1:pairs.append({'rows':rows,'dimensions':dimensions[0],'reservation':reservation,'headers':{'runway':r,'qfu':q,'dimensions':dimensions_header}})
 if not pairs:
  out['unresolved'].append('auxiliary-table-pair-unread');return finish()
 strips=[];seen=set();source_objects={}
 for o in objects:
  check()
  if not isinstance(o,dict) or not isinstance(o.get('ref'),str) or not re.fullmatch('[CLR][0-9]{1,6}',o['ref']) or o['ref'] in seen:raise ValueError('auxiliary object identity')
  seen.add(o['ref']);source_objects[o['ref']]=o;path=o.get('path') or []
  if not isinstance(path,(list,tuple)):raise ValueError('auxiliary source path')
  out['stats']['commands']+=len(path)
  if out['stats']['commands']>MAX_COMMANDS:raise ValueError('auxiliary command bound')
  w=o.get('linewidth')
  if not (o.get('stroke') and o.get('fill') and black(o.get('stroking_color')) and type(w) in (int,float) and .25<=w<=.65 and 5<=len(path)<=6):continue
  if [c[0] if isinstance(c,(list,tuple)) and c else None for c in path] not in (['m','l','l','l','l'],['m','l','l','l','h'],['m','l','l','l','l','h']):continue
  closing=path[4]
  if any(len(c)!=2 or not point(c[1]) for c in path[:4]) or closing[0]=='l' and (len(closing)!=2 or not point(closing[1]) or math.dist(closing[1],path[0][1])>.01) or closing[0]=='h' and len(closing)!=1 or len(path)==6 and len(path[5])!=1:continue
  pts=[list(c[1]) for c in path[:4]]
  if not all(inside(p) for p in pts):continue
  edges=[vec(pts[i],pts[(i+1)%4]) for i in range(4)];lengths=[math.hypot(*e) for e in edges]
  if min(lengths)<.8 or max(lengths)>60 or min(lengths)>4 or max(lengths)<12:continue
  if any(abs(dot(unit(edges[i]),unit(edges[(i+1)%4])))>math.sin(math.radians(2)) for i in range(4)):continue
  signs=[cross(edges[i],edges[(i+1)%4]) for i in range(4)]
  if not (all(v>0 for v in signs) or all(v<0 for v in signs)):continue
  k=lengths.index(max(lengths));length=(lengths[k]+lengths[(k+2)%4])/2;width=(lengths[(k+1)%4]+lengths[(k+3)%4])/2
  if not 8<=length/width<=30 or abs(lengths[k]-lengths[(k+2)%4])>.25 or abs(lengths[(k+1)%4]-lengths[(k+3)%4])>.25:continue
  ends=[[(pts[(k+3)%4][j]+pts[k][j])/2 for j in (0,1)],[(pts[(k+1)%4][j]+pts[(k+2)%4][j])/2 for j in (0,1)]]
  strips.append({'ref':o['ref'],'ends':ends,'aspect':length/width,'commands':path})
  if len(strips)>32:raise ValueError('auxiliary strip bound')
 unique={}
 for pair in pairs:
  key=(tuple(sorted((r['runway'],r['qfu']) for r in pair['rows'])),tuple(pair['dimensions']))
  if key in unique:unique[key]['reservationSources'].append(pair['reservation']['source'])
  else:pair['reservationSources']=[pair['reservation']['source']];unique[key]=pair
 pairs=list(unique.values())
 out['stats']['strips']=len(strips);axes=[]
 def corridor(p,a,b):
  u=unit(vec(a,b));delta=vec(a,p)
  return -60<=dot(delta,u)<=5 and abs(cross(u,delta))<=3
 headings=[r for r in clean if re.fullmatch('[0-3][0-9]{2}[°º]',r['text']) and inside(r['pdfXY'])]
 if len(headings)>256:raise ValueError('auxiliary heading bound')
 for strip in strips:
  for pair in pairs:
   check()
   if abs(strip['aspect']/(pair['dimensions'][0]/pair['dimensions'][1])-1)>.05:continue
   choices=[]
   for index,a in enumerate(strip['ends']):
    b=strip['ends'][1-index];matches=[]
    for row in pair['rows']:
     for h in headings:
      check()
      if int(h['text'][:3])==row['qfu'] and corridor(h['pdfXY'],a,b):matches.append((row,h))
    choices.append(matches)
   if any(len(c)!=1 for c in choices) or choices[0][0][0]['runway']==choices[1][0][0]['runway']:continue
   for i,c in enumerate(choices):axes.append({'strip':strip,'pair':pair,'row':c[0][0],'heading':c[0][1],'end':strip['ends'][i],'opposite':strip['ends'][1-i]})
 if not isinstance(traces,dict) or type(traces.get('schema'))is not int or traces.get('schema')!=1 or traces.get('frame')!=FRAME or type(traces.get('page'))is not int or traces.get('sha256')!=sha256 or traces.get('page')!=page or traces.get('chartKind')!=kind or not isinstance(traces.get('fragments'),list) or len(traces['fragments'])>512 or not isinstance(traces.get('arrows'),list) or len(traces['arrows'])>64 or not isinstance(traces.get('directedBends'),list) or len(traces['directedBends'])>256:raise ValueError('auxiliary foreign thin capture')
 fragments={};arrows={};used=set();samples=commands=0
 for f in traces['fragments']:
  check()
  if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in fragments or not isinstance(f.get('commands'),list) or not 2<=len(f['commands'])<=512 or type(f.get('closed'))is not bool or f.get('objectRef')!=f['id'].split(':')[0] or not isinstance(f.get('pdfXY'),list):raise ValueError('auxiliary thin fragment')
  commands+=len(f['commands']);samples+=len(f['pdfXY'])
  if commands>32768 or samples>20000:raise ValueError('auxiliary thin payload bound')
  for c in f['commands']:
   check()
   if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('auxiliary thin command')
  for p in f['pdfXY']:
   check()
   if not point(p):raise ValueError('auxiliary thin sample')
  fragments[f['id']]=f
 for a in traces['arrows']:
  check()
  if not isinstance(a,dict) or not isinstance(a.get('objectRef'),str) or not re.fullmatch('[CL][0-9]{1,6}',a['objectRef']) or a['objectRef'] in arrows or type(a.get('ambiguous'))is not bool or not point(a.get('tipPdfXY')) or not point(a.get('axisPdf')) or not .99<=math.hypot(*a['axisPdf'])<=1.01 or not isinstance(a.get('fragments'),list) or len(a['fragments'])>512 or any(not isinstance(ref,str) or ref not in fragments for ref in a['fragments']):raise ValueError('auxiliary thin arrow')
  arrows[a['objectRef']]=a
 for bend in traces['directedBends']:
  check()
  if not isinstance(bend,dict) or bend.get('sha256')!=sha256 or bend.get('page')!=page or not isinstance(bend.get('fragment'),str) or not isinstance(bend.get('arrowRef'),str):raise ValueError('auxiliary bend identity')
  if type(bend.get('signedTurnDegrees')) not in (int,float) or not math.isfinite(bend['signedTurnDegrees']):raise ValueError('auxiliary turn value')
  f=fragments.get(bend['fragment']);arrow=arrows.get(bend['arrowRef'])
  if bend.get('family')!='final-turn' or bend.get('hand') not in ('MG','MD') or not f or not arrow or arrow.get('ambiguous') or arrow.get('fragments')!=[f['id']]:continue
  pattern=f.get('strokePattern');width=f.get('strokeWidthPt')
  if not isinstance(pattern,dict) or not isinstance(pattern.get('array'),list) or len(pattern['array'])!=2 or any(type(n) not in (int,float) or not math.isfinite(n) for n in pattern['array']) or abs(pattern['array'][0]-4)>.1 or abs(pattern['array'][1]-2)>.1 or type(width) not in (int,float) or not .45<=width<=.65:continue
  if [c[0] for c in f['commands']]!=['m','l','c','l'] or f.get('closed') or not 55<=abs(bend.get('signedTurnDegrees',0))<=125:continue
  if not all(inside(p) for p in f['pdfXY']):continue
  original=source_objects.get(f['objectRef']);original_arrow=source_objects.get(arrow['objectRef'])
  if original is None or [[c[0],*[list(p) for p in c[1:]]] for c in original['path']]!=f['commands']:raise ValueError('auxiliary curve does not match original')
  native_arrow=arrow_shape(original_arrow,'black') if original_arrow is not None else None
  if native_arrow is None or math.dist(native_arrow[0],arrow['tipPdfXY'])>1e-6 or math.dist(native_arrow[2],arrow['axisPdf'])>1e-6:raise ValueError('auxiliary arrow does not match original')
  hands=set()
  for points in (f['pdfXY'],list(reversed(f['pdfXY']))):
   total,counter,length=path_turn(points,work)
   tangent=unit(vec(points[-2],points[-1])) if len(points)>1 else None
   if tangent and 55<=abs(total)<=125 and counter<=12 and length<=250 and math.dist(arrow['tipPdfXY'],points[-1])<=20 and dot(tangent,arrow['axisPdf'])>=math.cos(math.radians(20)):hands.add('MD' if total>0 else 'MG')
  if hands!={bend['hand']}:raise ValueError('auxiliary hand contradicts native curve')
  candidates=[]
  for axis in axes:
   check();u=unit(vec(axis['end'],axis['opposite']))
   if corridor(arrow['tipPdfXY'],axis['end'],axis['opposite']) and dot(u,arrow['axisPdf'])>=math.cos(math.radians(15)):candidates.append(axis)
  if len(candidates)!=1:
   out['unresolved'].append({'fragment':f['id'],'reason':'auxiliary-strip-association-unresolved'});continue
  if f['id'] in used:raise ValueError('auxiliary duplicate entry')
  used.add(f['id']);axis=candidates[0]
  if len(out['rows'])>=MAX_ROWS:raise ValueError('auxiliary entry bound')
  out['rows'].append({'fragment':f['id'],'arrowRef':arrow['objectRef'],'runway':axis['row']['runway'],'hand':bend['hand'],'aircraftType':'ultralight','source':{'sha256':sha256,'page':page,'chartKind':kind,'strip':axis['strip'],'tablePair':axis['pair'],'heading':axis['heading'],'role':'entry-indication','geometryAdded':False,'entryDrawing':{'curve':{'fragment':f['id'],'commands':f['commands'],'pdfXY':f['pdfXY'],'strokePattern':f['strokePattern'],'strokeWidthPt':f['strokeWidthPt']},'arrow':{'objectRef':arrow['objectRef'],'tipPdfXY':arrow['tipPdfXY'],'axisPdf':arrow['axisPdf']}}}})
 return finish()
