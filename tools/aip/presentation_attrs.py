"""Pure source presentation-attribute handling, never original-byte rewriting.
READS: supplied original HTML text and parser attributes.
WRITES: none; returns source capture for data/sia/<zone>/<filename>.geojson assembly.
Only td/th align/valign are presentation; IDs, spans, classes and metadata are not.
"""
import re
from aip.common import Refusal

def cell_attributes(tag,attrs):
 if len(attrs)>24:raise Refusal('bad-values','source attribute count bound')
 return [(k,v)for k,v in attrs if tag not in ('td','th')or k not in ('align','valign')]

def capture(source,*,visible_only=False):
 from proc_html_cells import Capture,preflight
 class PresentationCapture(Capture):
  def __init__(self):self.bad_depths=[];self.unqualified=set();super().__init__()
  def handle_starttag(self,tag,attrs):
   value=dict(attrs);marked=tag in ('del','s','strike')or 'hidden'in value or any('deleted'in v.lower()for v in (value.get('class')or'').split())
   if visible_only:marked=marked or bool({'sdParams'}.intersection((value.get('class')or'').split()))or bool(re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b',value.get('style')or'',re.I))
   super().handle_starttag(tag,cell_attributes(tag,attrs))
   if marked and self.elements and self.elements[-1]==tag:self.bad_depths.append(len(self.elements))
   if self.bad_depths:
    for block in self.blocks:self.unqualified.add(tuple(block['at']))
    for table in self.stack:
     if 'cell'in table:self.unqualified.add(tuple(table['cell']['at']))
  def handle_data(self,text):
   if not self.bad_depths:super().handle_data(text)
  def handle_endtag(self,tag):
   super().handle_endtag(tag);self.bad_depths=[n for n in self.bad_depths if n<=len(self.elements)]
 p=PresentationCapture();p.feed(preflight(source.encode('utf-8')));p.close()
 if p.elements or p.stack or p.blocks:raise Refusal('bad-values','unfinished presentation source')
 # A contaminated block cannot qualify a datum; intact blocks remain usable.
 for table in p.tables:
  for row in table['rows']:
   for cell in row:
    if tuple(cell['at'])in p.unqualified:cell['text']=''
 return {'headings':[h for h in p.headings if tuple(h['at'])not in p.unqualified],'paragraphs':[h for h in p.paragraphs if tuple(h['at'])not in p.unqualified],'tables':sorted(p.tables,key=lambda t:t['table']),'metadata':p.metadata}
