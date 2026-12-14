"""Read-only reader users and test scopes, derived from public declarations.
READS: frame/aerodb/sources/*.json and tools/proc_readers.py declarations only.
WRITES: stdout JSON; never a source profile, registry, product or stored base.
No source documents, AeroDB data, network, test runner or automatic integration.
"""
import argparse
import json
from aip import sources
from proc_readers import READERS

def derive(profiles,procedures):
 """Use validated declarations; layout is part of a procedure family identity."""
 rows={}
 def add(family,user):
  row=rows.setdefault(family,{'reader':family,'users':[],'cases':[],'fixtures':[]})
  row['users'].append(user);row['cases'].extend(user['cases']);row['fixtures'].extend(user['fixtures'])
 for identifier,p in sorted(profiles.items()):
  add(p['reader'],{'declaration':identifier,'scope':'enr','zones':[p['zone']],'country':p['country'],'cases':list(p.get('cases',[])),'fixtures':[],'settings':sorted((p.get('layout') or {}).keys())})
 for p in sorted(procedures,key=lambda p:p['id']):
  if p.get('reader') is None:continue
  for family in p.get('layouts') or (p['reader'],):
   key=p['reader']+'/'+family if p.get('layouts') else p['reader']
   add(key,{'declaration':p['id'],'scope':'procedure','zones':list(p.get('zones',[])),'country':p.get('state'),'cases':[],'fixtures':list(p.get('fixtures',[])),'settings':['layouts','kinds','zones','prefixes','source','licence','fixtures']})
 result=[]
 for key,row in sorted(rows.items()):
  row['cases']=sorted(set(row['cases']));row['fixtures']=sorted(set(row['fixtures']));row['users'].sort(key=lambda p:(p['scope'],p['declaration']));result.append(row)
 return {'schema':1,'readers':result}

def main(argv=None):
 parser=argparse.ArgumentParser(description='Read-only users and test scopes from the source declarations.')
 parser.add_argument('--reader',help='Exact reader/layout key; omitting it lists all declared families.')
 args=parser.parse_args(argv);problems=sources.problems();result=derive(sources.load(),READERS)
 if args.reader is not None:result['readers']=[r for r in result['readers'] if r['reader']==args.reader]
 result['problems']=problems
 print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
 return 2 if problems else 0

if __name__=='__main__':raise SystemExit(main())
