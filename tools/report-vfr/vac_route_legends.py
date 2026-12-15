"""Pure explicit dash-dot arrival/departure legends on a source drawing.
READS: same-page native semantic path facts and positioned original words only.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No drawn connectors, aircraft inference, airport dispatch, base or previous output.
"""
import json,math,re,unicodedata
from vac_trace_roles import pattern,legend_key
SCHEMA=1
MAX_WORDS=4096
MAX_PATHS=1536
MAX_LABELS=64
MAX_CHECKS=100000
MAX_OUTPUT=1500000
LABEL=re.compile(r'(ARR|ARRIVAL|ARRIVEE|DEP|DEPARTURE|DEPART)(?:ACFT)?POINT([A-Z][A-Z0-9]{0,4})RWY((?:0[1-9]|[12][0-9]|3[0-6])[LRC]?)')
def point(p):return isinstance(p,(list,tuple)) and len(p)==2 and all(type(v) in (int,float) and -10000<=v<=10000 for v in p)
def compact(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.upper()) if not c.isspace() and not unicodedata.combining(c))

def read(roles,words):
 if not isinstance(roles,dict) or not isinstance(words,dict) or any(roles.get(k)!=words.get(k) for k in ('sha256','page')):raise ValueError('route legend source')
 sha,page,kind=roles.get('sha256'),roles.get('page'),roles.get('chartKind')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH') or not isinstance(roles.get('rows'),list) or len(roles['rows'])>MAX_PATHS or not isinstance(words.get('words'),list) or len(words['words'])>MAX_WORDS:raise ValueError('route legend input bound')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'chartKind':kind,'legends':[],'rows':[],'unresolved':[],'stats':{'words':len(words['words']),'paths':len(roles['rows']),'labels':0,'checks':0,'rows':0},'requiresReview':True,'unread':['complete-route-coverage-unqualified','operational-use-unqualified']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('route legend work bound')
 lines={}
 for w in words['words']:
  check()
  if not isinstance(w,dict) or set(w)!= {'text','box'} or not isinstance(w.get('text'),str) or len(w['text'])>500 or not isinstance(w.get('box'),list) or len(w['box'])!=4 or not point(w['box'][:2]) or not point(w['box'][2:]) or w['box'][0]>=w['box'][2] or w['box'][1]>=w['box'][3]:raise ValueError('route legend word')
  lines.setdefault(round(w['box'][3]*2),[]).append(w)
 labels=[]
 for line in lines.values():
  chunks=[]
  for w in sorted(line,key=lambda z:(z['box'][0],z['text'])):
   check()
   if not chunks or w['box'][0]-chunks[-1][-1]['box'][2]>8 or len(chunks[-1])>=64:chunks.append([])
   chunks[-1].append(w)
  for chunk in chunks:
   check();value=compact(''.join(z['text'] for z in chunk));m=LABEL.fullmatch(value)
   if m:
    if len(labels)>=MAX_LABELS:raise ValueError('route legend label bound')
    labels.append({'role':'arrival' if m[1].startswith('ARR') else 'departure','point':m[2],'runway':m[3],'words':[{'text':z['text'],'box':list(z['box'])} for z in chunk],'box':[min(z['box'][0] for z in chunk),min(z['box'][1] for z in chunk),max(z['box'][2] for z in chunk),max(z['box'][3] for z in chunk)]})
 out['stats']['labels']=len(labels);paths=[];seen=set();samples=set();bykey={}
 for r in roles['rows']:
  check()
  if not isinstance(r,dict) or not isinstance(r.get('fragment'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',r['fragment']) or r['fragment'] in seen or r.get('ink') not in ('black','green','purple') or not isinstance(r.get('source'),dict):raise ValueError('route legend path')
  seen.add(r['fragment'])
  if r['ink']!='black':continue
  f=r['source'].get('path');av=r['source'].get('aviationEvidence')
  if not isinstance(f,dict) or f.get('id')!=r['fragment']:raise ValueError('route legend native reference')
  pat=f.get('strokePattern');width=f.get('strokeWidthPt')
  if pattern(pat,width)!='dash-dot':continue
  key=legend_key(pat,width);paths.append((r,key));cs=f.get('commands')
  if not isinstance(cs,list) or len(cs)>512:raise ValueError('route legend command bound')
  if not isinstance(av,dict) or av.get('arrow')is not False or av.get('circuit')is not False or len(cs)!=2 or not isinstance(cs[0],(list,tuple)) or not isinstance(cs[1],(list,tuple)) or len(cs[0])!=2 or len(cs[1])!=2 or cs[0][0]!='m' or cs[1][0]!='l':continue
  a,b=cs[0][1],cs[1][1]
  if not point(a) or not point(b):raise ValueError('route legend sample position')
  if abs(a[1]-b[1])>.25 or not 8<=math.dist(a,b)<=100:continue
  left,right=sorted((a[0],b[0]));y=(a[1]+b[1])/2
  for label in labels:
   check();box=label['box']
   if 0<=box[1]-y<=20 and left<=(box[0]+box[2])/2<=right and box[2]-box[0]<=right-left+50:
    entry={'sampleFragment':r['fragment'],'sampleCommands':[[z[0],list(z[1])] for z in cs],'samplePattern':{'array':list(pat['array']),'phase':pat['phase']},'sampleWidthPt':width,'role':label['role'],'point':label['point'],'runway':label['runway'],'sourceWords':label['words']};index=len(out['legends']);out['legends'].append(entry);bykey.setdefault(key,[]).append(index);samples.add(r['fragment'])
 for r,key in paths:
  check()
  if r['fragment'] in samples:continue
  indices=bykey.get(key,[]);targets={(out['legends'][i]['role'],out['legends'][i]['point'],out['legends'][i]['runway']) for i in indices}
  if len(targets)>1:out['unresolved'].append({'fragment':r['fragment'],'reason':'conflicting-route-legends'});continue
  if not targets:continue
  role,p,rwy=next(iter(targets));out['rows'].append({'fragment':r['fragment'],'role':role,'family':'unknown','runways':[rwy],'point':p,'source':{'sha256':sha,'page':page,'chartKind':kind,'legendIndices':indices,'geometryAdded':False},'requiresReview':True})
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('route legend output bound')
 return out
