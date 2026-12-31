"""Pure visible short-year covers and four-column amendment registers.
READS: supplied original HTML members and declared country/publisher parameters.
WRITES: none; identity facts for data/sia/<zone>/<filename>.geojson assembly.
"""
import re
from aip.common import Refusal,lines_of
from aip.html_tables import BlockTables,text_of
from aip.scoped_annex import Head
import eaip_annexe15 as core
MAX_REGISTER_ROWS=1024

def issue(members,profile):
 box=profile['layout'];cover=members['cover'];gen=members['gen']
 owner=' '.join(lines_of(text_of(gen)))
 if any(not isinstance(profile.get(k),str) or not 1<=len(profile[k])<=120 or profile[k].casefold()not in owner.casefold() for k in ('country','publisher')):raise Refusal('not-enr','printed authority required')
 if box['coverStyle']=='effective-issue-table':
  lines=lines_of(text_of(cover))
  if lines.count('Currently Effective Issue')!=1 or lines.count('Next Issues')!=1 or profile['country'].casefold()not in ' '.join(lines).casefold():raise Refusal('no-amendment','one published effective-issue scope required')
  begin=lines.index('Currently Effective Issue')+1;end=lines.index('Next Issues');scope=lines[begin:end]
  if len(scope)!=6 or scope[:3]!=['eAIP Effective and Publication Dates','Effective date','Publication date']:raise Refusal('no-amendment','closed current-issue table required')
  ds=[]
  for raw in scope[3:5]:
   m=re.fullmatch(r'([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})',raw);d=core.date_of(*m.groups())if m else None
   if not d:raise Refusal('no-amendment','unread current-issue date')
   ds.append(d)
  n=re.fullmatch(r'(?:AIRAC )?AIP AMDT ([0-9]{1,3})/([0-9]{2})',scope[5])
  if not n or int(n[1])==0 or ds[1]>ds[0] or n[2]!=ds[0][2:4]:raise Refusal('no-amendment','inconsistent current-issue publication')
  return {'date':ds[0],'amdt':str(int(n[1]))+'/'+ds[0][:4]}
 if box['coverStyle']=='bare-airac':
  shown=' '.join(lines_of(text_of(cover)));dates=re.findall(r'Effective date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$| )',shown);published=re.findall(r'Publication date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$| )',shown);numbers=re.findall(r'(?<![A-Za-z])AIRAC ([0-9]{1,3})/(20[0-9]{2}) - EFF ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$| )',shown);bare=re.findall(r'(?<![A-Za-z])AIRAC ([0-9]{1,3})/(20[0-9]{2})(?=$| )',shown)
  if len(dates)!=1 or len(published)!=1 or len(numbers)!=1 or len(bare)!=1 or int(numbers[0][0])==0 or profile['country'].casefold()not in shown.casefold():raise Refusal('no-amendment','unambiguous bare AIRAC cover required')
  day=core.date_of(*dates[0]);publication=core.date_of(*published[0]);description=core.date_of(*numbers[0][2:])
  if not day or not publication or publication>day or description!=day or day[:4]!=numbers[0][1]:raise Refusal('no-amendment','bare AIRAC dates/year mismatch')
  return {'date':day,'amdt':str(int(numbers[0][0]))+'/'+day[:4]}
 if box['coverStyle']=='airac-short':
  shown=' '.join(lines_of(text_of(cover)));ds=re.findall(r'Effective date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$| )',shown);ns=re.findall(r'\bAIRAC AIP AMDT ([0-9]{1,3})/([0-9]{2})(?![0-9])',shown)
  if len(ds)!=1 or not 1<=len(ns)<=4 or len(set(ns))!=1 or int(ns[0][0])==0 or profile['country'].casefold()not in shown.casefold():raise Refusal('no-amendment','unambiguous short AIRAC cover required')
  d=core.date_of(*ds[0])
  if not d or ns[0][1]!=d[2:4]:raise Refusal('no-amendment','short AIRAC year mismatch')
  return {'date':d,'amdt':str(int(ns[0][0]))+'/'+d[:4]}
 if box['coverStyle']=='airac-full-year':
  shown=' '.join(lines_of(text_of(cover)))
  ds=re.findall(r'Effective date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$| )',shown);ns=re.findall(r'(?<![A-Za-z])AIRAC AMDT ([0-9]{1,3})/(20[0-9]{2})(?=$| )',shown)
  if len(ds)!=1 or len(ns)!=1 or int(ns[0][0])==0 or profile['country'].casefold()not in shown.casefold():raise Refusal('no-amendment','unambiguous AIRAC cover required')
  d=core.date_of(*ds[0])
  if not d or ns[0][1]!=d[:4]:raise Refusal('no-amendment','AIRAC year mismatch')
  return {'date':d,'amdt':str(int(ns[0][0]))+'/'+d[:4]}
 if box['coverStyle']=='visible-short-year':
  shown=' '.join(lines_of(text_of(cover)))
  if profile['country'].casefold()not in shown.casefold():raise Refusal('not-enr','cover country mismatch')
  dates=re.findall(r'Effective date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$|[ .])',shown)
  amdt=re.findall(r'(?<![A-Za-z])Amendment ([0-9]{1,3})/([0-9]{2})(?=$|[ (:.])',shown)
  if len(dates)!=1 or len(amdt)!=1 or int(amdt[0][0])==0:raise Refusal('no-amendment','unambiguous visible cover required')
  d=core.date_of(*dates[0])
  if not d or amdt[0][1]!=d[2:4]:raise Refusal('no-amendment','cover year mismatch')
  return {'date':d,'amdt':str(int(amdt[0][0]))+'/'+d[:4]}
 if box['coverStyle']!='amendment-register':raise Refusal('bad-values','closed publication identity required')
 head=Head(cover);own=Head(gen)
 if head.fields!=own.fields or head.values!=own.values or len(head.values)!=1:raise Refusal('no-amendment','register identity mismatch')
 if 'GEN 0.2'not in lines_of(text_of(cover))[:12]:raise Refusal('not-enr','GEN amendment register required')
 editions=[];rows=0;selected=0
 for table in BlockTables(cover).tables:
  visible=[r for r in table['rows']if not r['deleted']]
  if not visible:continue
  def cells(row):
   if any(len(c['parts'])>=2000 for c in row['cells']):raise Refusal('bad-values','register cell parts bound')
   values=[' '.join(''.join(c['parts']).split())for c in row['cells']]
   if any(len(v)>512 for v in values):raise Refusal('bad-values','register cell bound')
   return values
  if cells(visible[0])!=['NR/Year','Publication Date','Effective date','Inserted by']:continue
  selected+=1
  for row in visible[1:]:
   rows+=1
   if rows>MAX_REGISTER_ROWS:raise Refusal('too-many-objects','register row bound')
   v=cells(row)
   if len(v)!=4 or any(c['attrs'].get('rowspan','1')!='1' or c['attrs'].get('colspan','1')!='1'for c in row['cells']):raise Refusal('no-amendment','register physical row unread')
   n=re.fullmatch(r'([0-9]{1,3})/(20[0-9]{2})',v[0]);ds=[]
   for s in v[1:3]:
    m=re.fullmatch(r'([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})',s);d=core.date_of(*m.groups())if m else None
    if not d:raise Refusal('no-amendment','register date unread')
    ds.append(d)
   if not n or int(n[1])==0 or ds[0]>ds[1] or ds[1][:4]!=n[2]:raise Refusal('no-amendment','register row inconsistent')
   editions.append((ds[1],str(int(n[1]))+'/'+n[2]))
 if selected!=1 or not editions or len({d for d,n in editions})!=len(editions) or len({n for d,n in editions})!=len(editions):raise Refusal('no-amendment','register ambiguous or absent')
 latest=max(editions)
 if head.values!=[latest[0]]:raise Refusal('no-amendment','register and source effective dates disagree')
 return {'date':latest[0],'amdt':latest[1]}


def publication_issue(members,profile):
 """Printed publication/amendment tied to the GEN effective metadata."""
 from datetime import date
 from aip.scoped_annex import Head
 head=Head(members['gen'],blank_coverage=True)
 shown=' '.join(lines_of(text_of(members['cover'])))
 ds=re.findall(r'Publication date: ([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})(?=$| )',shown)
 ns=re.findall(r'Amendment : AIRAC Amendment ([0-9]{1,3})/(20[0-9]{2})(?=$| )',shown)
 if len(ds)!=1 or len(ns)!=1 or profile['country'].casefold()not in shown.casefold():raise Refusal('no-amendment','printed publication identity required')
 published=core.date_of(*ds[0]);n,y=ns[0]
 try:effective=date.fromisoformat(head.values[0]).isoformat()if len(head.values)==1 else None
 except (ValueError,TypeError):effective=None
 if not published or not effective or published>effective or int(n)==0 or y!=effective[:4] or head.amendment!={'EM.number':[n],'EM.year':[y]}:raise Refusal('no-amendment','publication and effective identity disagree')
 return {'date':effective,'amdt':str(int(n))+'/'+y}
