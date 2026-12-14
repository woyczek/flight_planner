"""Pure published VAC/VACH stroke-role/category interpretation.
READS: current original's native traces, source words, pictograms and hand proofs.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No IO, persisted reader product, base, network, clock or user-highlight color.
"""
import json,math,re,unicodedata
from vac_trace_geometry import FRAME
SCHEMA=1
MAX_FRAGMENTS=1536
MAX_WORDS=4096
MAX_SAMPLES=60000
MAX_CHECKS=100000
MAX_OUTPUT=5000000
MAX_SOURCE_OUTPUT=10000000

def point(p):return isinstance(p,(list,tuple)) and len(p)==2 and all(type(v) in (int,float) and -10000<=v<=10000 for v in p)
def compact(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.upper()) if not c.isspace() and not unicodedata.combining(c))
LEGENDS={'ACFTREMORQUEURS':'towing','TOWINGACFT':'towing','PLANEURS':'glider','GLIDERS':'glider','AVIONSMOTEUR':'powered-aircraft','POWEREDACFT':'powered-aircraft','HELICOPTERES':'helicopter','HELICOPTERS':'helicopter'}

def source_words(page,resources,*,sha256,number):
 """Bounded native PDF adapter; source glyph recovery, no external document."""
 from vac_font_labels import decode,font_maps
 from pdfplumber.utils import extract_words
 chars,stats=decode(page.chars,font_maps(resources));words=[]
 for w in extract_words(chars,x_tolerance=2,y_tolerance=2):
  if len(words)>=MAX_WORDS or not isinstance(w.get('text'),str) or len(w['text'])>500:raise ValueError('trace role word bound')
  box=[w[k] for k in ('x0','top','x1','bottom')]
  if not point(box[:2]) or not point(box[2:]):raise ValueError('trace role word position')
  words.append({'text':w['text'],'box':box})
 return {'sha256':sha256,'page':number,'words':words,'stats':stats}

def pattern(p,width):
 if not isinstance(p,dict) or set(p)!= {'array','phase'} or not isinstance(p['array'],(list,tuple)) or len(p['array'])>16 or any(type(v) not in (int,float) or not 0<=v<=1000 for v in p['array']) or type(p['phase']) not in (int,float) or not 0<=p['phase']<=10000 or type(width) not in (int,float) or not 0<width<=100:raise ValueError('trace role pattern')
 a=list(p['array'])
 if not a:return 'solid'
 if not any(a):raise ValueError('trace role empty dash cycle')
 if len(a)%2:a*=2
 on,gaps=a[::2],a[1::2]
 if not all(g>0 for g in gaps):return 'unread'
 if max(on)==0 or min(on)>0 and max(on)<=1.5*min(on):return 'dashed'
 if len(on)%2==0 and max(on)>=3*width and min(on)<=1.5*width and max(on)>=3*min(on) and max(gaps)<=2*min(gaps):
  small=[v<=1.5*width for v in on]
  if all(small[i]!=small[(i+1)%len(small)] for i in range(len(small))):return 'dash-dot'
 return 'unread'

def legend_key(p,width):
 a=list(p['array'])
 if len(a)%2:a*=2
 if not a:return ((),width)
 for n in range(2,len(a)+1,2):
  if len(a)%n==0 and a==a[:n]*(len(a)//n):a=a[:n];break
 return (min(tuple(a[i:]+a[:i]) for i in range(0,len(a),2)),width)

def read(tracks,words,glyphs,*,sha256,page,kind,text,circuits=(),additional_black=None):
 if not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH') or not isinstance(text,str) or len(text)>200000:raise ValueError('trace role identity')
 if not re.search(r'VISUAL\s+(?:LANDING|APPROACH)|(?:ATTERRISSAGE|APPROCHE)\s+[AÀ]\s+VUE',text,re.I):raise ValueError('trace role unsupported drawing family')
 if not isinstance(tracks,dict) or set(tracks)!= {'black','green','purple'} or not isinstance(words,dict) or words.get('sha256')!=sha256 or words.get('page')!=page or not isinstance(words.get('words'),list) or len(words['words'])>MAX_WORDS or not isinstance(glyphs,(list,tuple)) or len(glyphs)>2 or not isinstance(circuits,(list,tuple)) or len(circuits)>32:raise ValueError('trace role inputs')
 pending=[([tracks,words,glyphs,circuits,additional_black],0)];nodes=chars=0
 while pending:
  value,depth=pending.pop();nodes+=1
  if nodes>600000 or depth>16:raise ValueError('trace role input structure bound')
  if isinstance(value,dict):
   if len(value)>64 or any(not isinstance(k,str) or len(k)>64 for k in value):raise ValueError('trace role input keys')
   chars+=sum(len(k) for k in value);pending.extend((v,depth+1) for v in value.values())
  elif isinstance(value,(list,tuple)):
   if len(value)>60000:raise ValueError('trace role input list bound')
   pending.extend((v,depth+1) for v in value)
  elif isinstance(value,str):
   if len(value)>500:raise ValueError('trace role input string bound')
   chars+=len(value)
  elif value is None or type(value)is bool:pass
  elif type(value) in (int,float):
   if not -10**12<=value<=10**12:raise ValueError('trace role input finite number')
  else:raise ValueError('trace role input type')
  if chars>8000000:raise ValueError('trace role input text bound')
 if additional_black is not None:
  if not isinstance(tracks['black'],dict) or not isinstance(tracks['black'].get('fragments'),list) or len(tracks['black']['fragments'])>512 or not isinstance(tracks['black'].get('arrows'),list) or len(tracks['black']['arrows'])>64:raise ValueError('trace role primary source')
  if not isinstance(additional_black,dict) or any(additional_black.get(k)!=tracks['black'].get(k) for k in ('sha256','page','chartKind','frame')) or not isinstance(additional_black.get('fragments'),list) or len(additional_black['fragments'])>512 or not isinstance(additional_black.get('arrows'),list) or len(additional_black['arrows'])>64:raise ValueError('trace role additional source')
  combined={};arrows={}
  for report in (tracks['black'],additional_black):
   for f in report.get('fragments',[]):
    if not isinstance(f,dict) or not isinstance(f.get('id'),str):raise ValueError('trace role additional fragment')
    if f['id'] in combined and any(f.get(k)!=combined[f['id']].get(k) for k in ('objectRef','subpath','commandRange','commands','pdfXY','closed','strokePattern','strokeWidthPt')):raise ValueError('trace role conflicting native fragment')
    combined.setdefault(f['id'],f)
   for a in report.get('arrows',[]):
    if not isinstance(a,dict) or not isinstance(a.get('objectRef'),str) or not isinstance(a.get('fragments'),list) or len(a['fragments'])>512 or any(not isinstance(v,str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',v) for v in a['fragments']):raise ValueError('trace role additional arrow')
    ref=a['objectRef'];arrows[ref]={**a,'fragments':sorted(set(a['fragments'])|set(arrows.get(ref,{}).get('fragments',[])))}
  tracks={**tracks,'black':{**tracks['black'],'fragments':list(combined.values()),'arrows':list(arrows.values())}}
 out={'schema':SCHEMA,'sha256':sha256,'page':page,'chartKind':kind,'frame':FRAME,'rows':[],'legends':[],'unresolved':[],'stats':{'fragments':0,'samples':0,'commands':0,'words':len(words['words']),'checks':0,'rows':0,'legendSamples':0},'requiresReview':True,'unread':['complete-chart-coverage-unread','operational-use-unqualified','runway-base-crosscheck-pending']}
 used_output=len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))
 def emit(key,value):
  nonlocal used_output
  used_output+=len(json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')))+1
  if used_output>MAX_OUTPUT:raise ValueError('trace role output bound')
  out[key].append(value)
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('trace role work bound')
 fragments=[];used=set();support=set()
 for ink,report in tracks.items():
  if not isinstance(report,dict) or report.get('sha256')!=sha256 or report.get('page')!=page or report.get('chartKind')!=kind or report.get('frame')!=FRAME or not isinstance(report.get('fragments'),list) or len(report['fragments'])>512 or not isinstance(report.get('arrows'),list) or len(report['arrows'])>64:raise ValueError('trace role foreign trace')
  for arrow in report['arrows']:
   check()
   if not isinstance(arrow,dict) or not isinstance(arrow.get('fragments'),list) or len(arrow['fragments'])>512:raise ValueError('trace role arrow')
   support.update((ink,r) for r in arrow['fragments'] if isinstance(r,str))
  for f in report['fragments']:
   check()
   if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',f['id']) or f['id'] in used or not isinstance(f.get('pdfXY'),list) or len(f['pdfXY'])<2 or any(not point(p) for p in f['pdfXY']) or not isinstance(f.get('commands'),list) or len(f['commands'])>512:raise ValueError('trace role fragment')
   if set(f)!= {'id','objectRef','subpath','commandRange','commands','pdfXY','closed','usage','runways','arrows','strokePattern','strokeWidthPt'} or f['objectRef']!=f['id'].split(':')[0] or type(f['closed'])is not bool or f['usage']!='unclassified' or type(f['subpath'])is not int or f['subpath']<0 or not isinstance(f['commandRange'],list) or len(f['commandRange'])!=2 or any(type(v)is not int or not 0<=v<=250000 for v in f['commandRange']) or not isinstance(f['runways'],list) or len(f['runways'])>64 or not isinstance(f['arrows'],list) or len(f['arrows'])>64:raise ValueError('trace role fragment fields')
   out['stats']['commands']+=len(f['commands'])
   if out['stats']['commands']>98304:raise ValueError('trace role command bound')
   for c in f['commands']:
    check()
    if not isinstance(c,(list,tuple)) or not c or c[0] not in ('m','l','c','v','y','h') or len(c)!={'m':2,'l':2,'c':4,'v':3,'y':3,'h':1}[c[0]] or any(not point(p) for p in c[1:]):raise ValueError('trace role command')
   used.add(f['id']);out['stats']['samples']+=len(f['pdfXY'])
   if out['stats']['samples']>MAX_SAMPLES:raise ValueError('trace role sample bound')
   fragments.append((ink,f,pattern(f.get('strokePattern'),f.get('strokeWidthPt'))))
 if len(fragments)>MAX_FRAGMENTS:raise ValueError('trace role fragment bound')
 out['stats']['fragments']=len(fragments)
 positive=set()
 for row in circuits:
  check()
  if not isinstance(row,dict) or row.get('sha256')!=sha256 or row.get('page')!=page or row.get('chartKind')!=kind:raise ValueError('trace role foreign circuit')
  s=row.get('source',{})
  if not isinstance(s,dict) or not isinstance(s.get('turnRefs',[]),list) or len(s.get('turnRefs',[]))>512 or not isinstance(s.get('paths',[]),list) or len(s.get('paths',[]))>512:raise ValueError('trace role circuit source')
  refs=[s.get('turnRef'),*s.get('turnRefs',[])]
  positive.update(r for r in refs if isinstance(r,str))
  for p in s.get('paths',[]):
   if isinstance(p,dict) and isinstance(p.get('fragment'),str):positive.add(p['fragment'])
 # Recover deliberately kerned source legend words by row, never by OCR repair.
 groups={}
 for w in words['words']:
  check();b=w.get('box') if isinstance(w,dict) else None
  if not isinstance(w,dict) or set(w)!= {'text','box'} or not isinstance(w.get('text'),str) or len(w['text'])>500 or not isinstance(b,list) or len(b)!=4 or not point(b[:2]) or not point(b[2:]) or b[0]>b[2] or b[1]>=b[3]:raise ValueError('trace role source word')
  groups.setdefault(round(b[3]*2),[]).append(w)
 candidates=[];vach=[]
 for line in groups.values():
  line=sorted(line,key=lambda w:(w['box'][0],w['text']));chunks=[]
  for w in line:
   check()
   if not chunks or w['box'][0]-chunks[-1][-1]['box'][2]>8 or len(chunks[-1])>=64:chunks.append([])
   chunks[-1].append(w)
  for chunk in chunks:
   check();value=compact(''.join(w['text'] for w in chunk));family=LEGENDS.get(value);box=[min(w['box'][0] for w in chunk),min(w['box'][1] for w in chunk),max(w['box'][2] for w in chunk),max(w['box'][3] for w in chunk)]
   if kind=='VACH' and box[1]<150 and any(s in value for s in ('VACH','HELISTATION','HELIPORT','HELICOPTER')):vach.append({'words':chunk,'box':box})
   if family:candidates.append({'family':family,'words':chunk,'box':box})
 if len(vach)>16:raise ValueError('trace role VACH heading bound')
 if len(candidates)>64:raise ValueError('trace role legend bound')
 samples={};legend_map={}
 for ink,f,style in fragments:
  check();pts=f['pdfXY'];cmd=f['commands']
  if ink!='black' or len(cmd)!=2 or cmd[0][0]!='m' or cmd[1][0]!='l' or abs(pts[0][1]-pts[-1][1])>.25 or not 8<=math.dist(pts[0],pts[-1])<=40 or (ink,f['id']) in support:continue
  left,right=sorted((pts[0][0],pts[-1][0]));y=(pts[0][1]+pts[-1][1])/2
  for label in candidates:
   check();b=label['box']
   if 0<=b[0]-right<=12 and b[1]-3<=y<=b[3]+3:
    key=legend_key(f['strokePattern'],f['strokeWidthPt']);legend_map.setdefault(key,[]).append(label);samples.setdefault((ink,f['id']),[]).append(label)
 for (ink,ref),labels in sorted(samples.items()):emit('legends',{'fragment':ref,'ink':ink,'labels':labels})
 out['stats']['legendSamples']=len(samples)
 prepared=[]
 for report in glyphs:
  if not isinstance(report,dict) or report.get('sha256')!=sha256 or report.get('page')!=page or not isinstance(report.get('symbols'),list) or len(report['symbols'])>32:raise ValueError('trace role foreign glyph')
  for s in report['symbols']:
   check()
   if not isinstance(s,dict) or s.get('aircraftKind') not in ('glider','fixed-wing','rotorcraft') or not isinstance(s.get('id'),str) or not point(s.get('tailPdf')) or not point(s.get('nosePdf')):raise ValueError('trace role glyph')
   a,b=s['tailPdf'],s['nosePdf'];length=math.dist(a,b)
   if length<1:raise ValueError('trace role glyph direction')
   prepared.append((s,[(b[k]-a[k])/length for k in (0,1)]))
 for ink,f,style in fragments:
  check();key=(ink,f['id'])
  if key in samples:continue
  proofs=[];families=set();pts=f['pdfXY']
  for s,u in prepared:
   hit=False
   for a,b in zip(pts,pts[1:]):
    check();v=[b[k]-a[k] for k in (0,1)];d=math.hypot(*v)
    if d<.01 or abs(sum(v[k]*u[k] for k in (0,1)))/d<math.cos(math.radians(15)):continue
    for p in (s['tailPdf'],s['nosePdf']):
     t=min(1,max(0,sum((p[k]-a[k])*v[k] for k in (0,1))/(d*d)))
     if math.dist(p,[a[k]+t*v[k] for k in (0,1)])<=3:hit=True
   if hit:families.add({'fixed-wing':'powered-aircraft','rotorcraft':'helicopter','glider':'glider'}[s['aircraftKind']]);proofs.append({'kind':'pictogram','symbol':s})
  legends=legend_map.get(legend_key(f['strokePattern'],f['strokeWidthPt']),[]) if ink=='black' else []
  for legend in legends:families.add(legend['family']);proofs.append({'kind':'legend','legend':legend})
  if 'towing' in families and 'powered-aircraft' in families:families.remove('powered-aircraft')
  is_circuit=f['id'] in positive or f['id'].split(':')[0] in positive
  aviation=key in support or is_circuit or bool(proofs)
  role='unknown';family='unknown';preferred=None;alternatives=[];unread=[]
  if aviation:
   if kind=='VACH' and not families:families.add('helicopter');proofs.append({'kind':'declared-vach-source','chartKind':kind,'headings':vach})
   if ink=='green':families.add('helicopter')
   family=next(iter(families)) if len(families)==1 else 'unknown'
   if len(families)>1:unread.append('aircraft-category-conflict')
   if ink=='purple':role='departure'
   elif ink=='green':role='circuit' if is_circuit else 'unknown'
   elif style=='solid':role='circuit'
   elif style=='dash-dot':role='category-specific'
   elif style=='dashed':
    if family=='glider':role='circuit'
    elif family in ('powered-aircraft','helicopter'):role='alternative-circuit';preferred=False
    elif family=='towing':role='category-specific'
    else:role='circuit';alternatives=['non-preferred-alternative','glider-circuit'];unread.append('dash-category-unread')
   if family=='unknown':unread.append('aircraft-category-unread')
   if role=='unknown':unread.append('trace-role-unread')
  else:unread.append('aviation-track-unqualified')
  if style=='unread':unread.append('stroke-pattern-unread')
  if preferred is None:unread.append('preference-unread')
  emit('rows',{'fragment':f['id'],'ink':ink,'style':style,'role':role,'family':family,'preferred':preferred,'alternatives':alternatives,'source':{'sha256':sha256,'page':page,'chartKind':kind,'path':f,'categoryEvidence':proofs,'aviationEvidence':{'arrow':key in support,'circuit':is_circuit}},'requiresReview':True,'unread':unread})
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('trace role output bound')
 return out
