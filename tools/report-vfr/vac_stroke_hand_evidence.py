"""Pure source paint/hand evidence, never a preferred-hand inference.
READS: current original's native paths/arrows and same-page runway table.
WRITES: none; source facts for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, source legend/default or operational preference.
"""
import json
from vac_published_turns import read as read_turns
SCHEMA=1
MAX_OUTPUT=1000000
MAX_CHECKS=20000

def read(traces,*,icao,kind,runway_table=None):
 source=read_turns(traces,icao=icao,kind=kind,runway_table=runway_table)
 out={'schema':SCHEMA,'sha256':source['sha256'],'page':source['page'],'rows':[],'unresolved':source['unresolved'],'stats':{'rows':0,'checks':source['stats']['checks']},'requiresReview':True,'unread':['stroke-meaning-unqualified','preference-unread','complete-hand-coverage-unread']}
 def check():
  out['stats']['checks']+=1
  if out['stats']['checks']>MAX_CHECKS:raise ValueError('stroke hand work bound')
 for row in source['rows']:
  check();refs=set(row['source']['turnRefs']);patterns={}
  for path in row['source']['paths']:
   check()
   if path['fragment'].split(':')[0] not in refs:continue
   p=path['strokePattern'];key=(tuple(p['array']),p['phase']);patterns[key]=p
  values=[patterns[k] for k in sorted(patterns)];types={bool(p['array']) for p in values};style='mixed' if len(types)>1 else 'dashed' if types=={True} else 'solid' if types=={False} else 'unread'
  out['rows'].append({'runway':row['runway'],'hand':row['hand'],'turnStyle':style,'patterns':values,'source':row['source'],'meaning':'unqualified','requiresReview':True})
 out['stats']['rows']=len(out['rows'])
 if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('stroke hand output bound')
 return out
