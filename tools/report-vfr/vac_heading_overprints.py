"""Pure heading-caption overprint groups for one supplied source page.
READS: current original's native positioned text records only.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No IO, prior product/base, clock, airport rule or substituted source position.
"""
import json,math,re
SCHEMA=1
MAX_RECORDS=4096
MAX_HEADINGS=256
MAX_CHECKS=100000
MAX_OUTPUT=3000000
RADIUS=.25
HEADING=re.compile(r'(?:[0-2][0-9]{2}|3[0-5][0-9]|360)[°º]')
def number(v):return type(v) in (int,float) and -10000<=v<=10000

def read(records,*,sha256,page):
 if not isinstance(records,list) or len(records)>MAX_RECORDS or not isinstance(sha256,str) or not re.fullmatch('[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000:raise ValueError('heading overprint inputs')
 out={'schema':SCHEMA,'sha256':sha256,'page':page,'records':[],'groups':[],'stats':{'records':len(records),'headings':0,'checks':0,'merged':0,'ambiguous':0},'requiresReview':True}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('heading overprint work bound')
 candidates=[];copies=[]
 for i,r in enumerate(records):
  check()
  if not isinstance(r,dict) or set(r)-{'text','x','y','upright','size','font','box','sha256','page','method'} or not isinstance(r.get('text'),str) or len(r['text'])>500 or not number(r.get('x')) or not number(r.get('y')):raise ValueError('heading overprint record')
  if 'upright' in r and type(r['upright'])is not bool or 'size' in r and not number(r['size']):raise ValueError('heading overprint text attributes')
  for key,limit in [('font',128),('method',64)]:
   if key in r and (not isinstance(r[key],str) or len(r[key])>limit):raise ValueError('heading overprint text attribute')
  if 'box' in r and (not isinstance(r['box'],(list,tuple)) or len(r['box'])!=4 or any(not number(v) for v in r['box'])):raise ValueError('heading overprint box')
  if 'sha256' in r and r['sha256']!=sha256 or 'page' in r and r['page']!=page:raise ValueError('heading overprint foreign record')
  copies.append({**r,**({'box':list(r['box'])} if 'box' in r else {})})
  if HEADING.fullmatch(r['text'].strip()):
   candidates.append(i)
   if len(candidates)>MAX_HEADINGS:raise ValueError('heading overprint heading bound')
 out['stats']['headings']=len(candidates);parent={i:i for i in candidates};edges=[]
 def root(i):
  while parent[i]!=i:i=parent[i]
  return i
 for at,i in enumerate(candidates):
  a=records[i]
  for j in candidates[at+1:]:
   check();b=records[j]
   if a['text'].strip()==b['text'].strip() and math.dist((a['x'],a['y']),(b['x'],b['y']))<=RADIUS:
    ri,rj=root(i),root(j)
    if ri!=rj:parent[max(ri,rj)]=min(ri,rj)
    edges.append((i,j))
 components={};counts={}
 for i in candidates:check();components.setdefault(root(i),[]).append(i)
 for i,j in edges:check();key=root(i);counts[key]=counts.get(key,0)+1
 removed=set()
 for key,indices in components.items():
  check()
  if len(indices)<2:continue
  # A non-transitive chain of near captions is not one overprint. Keep every one.
  complete=counts.get(key,0)==len(indices)*(len(indices)-1)//2
  canonical=min(indices,key=lambda i:(records[i]['x'],records[i]['y'],i)) if complete else None
  if complete:removed.update(i for i in indices if i!=canonical);out['stats']['merged']+=len(indices)-1
  else:out['stats']['ambiguous']+=len(indices)
  out['groups'].append({'text':records[indices[0]]['text'].strip(),'canonicalIndex':canonical,'memberIndices':indices,'sourceRecords':[copies[i] for i in indices],'status':'source-overprint' if complete else 'ambiguous-near-captions'})
 out['records']=[r for i,r in enumerate(copies) if i not in removed]
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('heading overprint output bound')
 return out
