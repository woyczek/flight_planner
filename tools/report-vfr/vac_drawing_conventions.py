"""Pure explicitly selected representative circuit stroke convention.
READS: one original's semantic paths/hand facts plus a closed convention parameter.
WRITES: none. PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No publisher/country dispatch, implicit selection, exclusivity or permission.
"""
from vac_trace_geometry import TRACK_WIDTH_MIN,TRACK_WIDTH_MAX
import json,re
from vac_trace_roles import pattern,legend_key
SCHEMA=1
CONVENTION='circuit-strokes-v1'
MAX_PATHS=1536
MAX_BINDINGS=128
MAX_CHECKS=50000
MAX_OUTPUT=500000
RW=re.compile(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?')
REF=re.compile(r'[CL][0-9]{1,6}(?::[0-9]{1,4})?')

def read(roles,circuits,*,convention=None):
 if convention not in (None,CONVENTION) or not isinstance(roles,dict) or not isinstance(circuits,list) or len(circuits)>32:raise ValueError('circuit convention input')
 sha,page,kind=roles.get('sha256'),roles.get('page'),roles.get('chartKind')
 if not isinstance(sha,str) or not re.fullmatch('[a-f0-9]{64}',sha) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH') or not isinstance(roles.get('rows'),list) or len(roles['rows'])>MAX_PATHS:raise ValueError('circuit convention source')
 out={'schema':SCHEMA,'sha256':sha,'page':page,'chartKind':kind,'convention':convention,'rows':[],'unresolved':[],'stats':{'paths':len(roles['rows']),'indications':len(circuits),'bindings':0,'checks':0},'requiresReview':True,'unread':['representative-or-shared-use-unqualified','operational-use-unqualified']}
 if convention is None:
  out['unread'].append('drawing-convention-not-selected')
  if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('circuit convention output bound')
  return out
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('circuit convention work bound')
 byref={}
 for r in roles['rows']:
  check()
  if not isinstance(r,dict) or not isinstance(r.get('fragment'),str) or not re.fullmatch('[CL][0-9]{1,6}:[0-9]{1,4}',r['fragment']) or r['fragment'] in byref or r.get('ink') not in ('black','green','purple') or not isinstance(r.get('source'),dict):raise ValueError('circuit convention fragment')
  byref[r['fragment']]=r
 seen=set()
 for row in circuits:
  check()
  if not isinstance(row,dict) or row.get('sha256')!=sha or row.get('page')!=page or row.get('chartKind')!=kind or not isinstance(row.get('runway'),str) or not RW.fullmatch(row['runway']) or row.get('hand') not in ('MG','MD') or not isinstance(row.get('source'),dict):raise ValueError('circuit convention hand')
  unread=row.get('unread',[])
  if not isinstance(unread,list) or len(unread)>64 or any(not isinstance(v,str) or len(v)>128 for v in unread):raise ValueError('circuit convention unread fields')
  if 'arrival-or-circuit-role-unqualified' in unread:continue
  refs=row['source'].get('turnRefs',[]) or [row['source'].get('turnRef')]
  if not isinstance(refs,list) or len(refs)>512:raise ValueError('circuit convention hand references')
  matches=set()
  for ref in refs:
   check()
   if ref is None:continue
   if not isinstance(ref,str) or not REF.fullmatch(ref):raise ValueError('circuit convention reference')
   if ':' in ref:
    if ref in byref:matches.add(ref)
   else:
    for key in byref:
     check()
     if key.split(':')[0]==ref:matches.add(key)
  for ref in sorted(matches):
   check();key=(row['runway'],row['hand'],ref)
   if key in seen:continue
   seen.add(key);r=byref[ref]
   if r['ink']!='black':continue
   f=r['source'].get('path')
   if not isinstance(f,dict) or f.get('id')!=ref:raise ValueError('circuit convention path')
   pat,width=f.get('strokePattern'),f.get('strokeWidthPt');style=pattern(pat,width);cycle=legend_key(pat,width)[0];family=None;rule=None
   if TRACK_WIDTH_MIN<=width<=TRACK_WIDTH_MAX:
    if style=='solid':family='powered-aircraft';rule='solid-representative'
    elif style=='dashed' and len(cycle)==2 and abs(cycle[0]-6)<=.25 and abs(cycle[1]-3)<=.25:family='glider';rule='long-dash-glider'
   if family is None:out['unresolved'].append({'runway':row['runway'],'hand':row['hand'],'fragment':ref,'reason':'unsupported-convention-pattern'});continue
   if r.get('family') not in ('unknown',family):out['unresolved'].append({'runway':row['runway'],'hand':row['hand'],'fragment':ref,'reason':'explicit-category-disagrees'});continue
   if len(out['rows'])>=MAX_BINDINGS:raise ValueError('circuit convention binding bound')
   out['rows'].append({'runway':row['runway'],'hand':row['hand'],'fragment':ref,'family':family,'rule':rule,'sharedUse':'unqualified','source':{'sha256':sha,'page':page,'chartKind':kind,'convention':convention,'strokePattern':{'array':list(pat['array']),'phase':pat['phase']},'strokeWidthPt':width},'requiresReview':True})
 out['stats']['bindings']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('circuit convention output bound')
 return out
