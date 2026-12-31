"""Bounded original-HTML streaming adapter reusing the shared cell capture.
READS: supplied original HTML bytes only.
WRITES: none; source facts for proc/<cycle>/<ICAO>.json assembly.
No IO, network, base, preceding output, clock, country or host dispatch.
"""
import re
from proc_html_cells import preflight,MAX_TEXT
from proc_waypoint_html import SourceCapture
MAX_BYTES=8000000
MAX_MARKS=160000
CHUNK=262144
MAX_TAG=4096
MAX_LAYOUT_CELLS=4096
MAX_CAPTURE_TEXT=16000000

class StreamCapture(SourceCapture):
 def __init__(self):super().__init__();self.unreadText=0;self.layoutCells=0;self.unreadTextEvidence=[];self.textCharacters=0
 def handle_starttag(self,tag,attrs):
  if len(attrs)>24 or len({k for k,v in attrs})!=len(attrs):raise ValueError('stream HTML original attributes')
  if 'sdParams'in (dict(attrs).get('class')or'').split():attrs=[(k,v)for k,v in attrs if k!='hidden']+[('hidden',None)]
  layout_cell=tag in ('td','th') and self.stack and self.stack[-1].get('layoutOnly')
  saved=self.cells
  if layout_cell:
   if self.layoutCells>=MAX_LAYOUT_CELLS:raise ValueError('stream HTML layout cell bound')
   self.layoutCells+=1;self.cells=max(0,self.cells-1)
  super().handle_starttag(tag,attrs)
  if layout_cell:self.cells=saved
  if tag=='table' and 'CenteredTable'in (dict(attrs).get('class')or'').split():self.stack[-1]['layoutOnly']=True
 def handle_endtag(self,tag):
  bad=tag in ('h1','h2','h3','h4','h5','h6')and self.blocks and tuple(self.blocks[-1]['at'])in self.unqualified_text
  super().handle_endtag(tag)
  if bad:self.heading=''
 def handle_data(self,data):
  if 'script'in self.elements or 'style'in self.elements:return
  def append(block,key,kind):
   if block.get('unreadText'):return
   self.textCharacters+=len(data)
   if self.textCharacters>MAX_CAPTURE_TEXT:raise ValueError('stream HTML accumulated text bound')
   block['length']+=len(data)
   if block['length']>MAX_TEXT:
    block[key]=[];block['unreadText']=True;self.unreadText+=1
    self.unqualified_text.add(tuple(block['at']))
    if len(self.unreadTextEvidence)>=4096:raise ValueError('stream HTML unread evidence bound')
    self.unreadTextEvidence.append({'line':block['at'][0],'offset':block['at'][1],'kind':kind,'limit':MAX_TEXT})
    if self.stack and block is self.stack[-1].get('cell'):
     for t in self.stack:t['unqualified']=True
    return
   block[key].append(data)
  if self.divs and not self.divs[-1]['nested']:append(self.divs[-1],'text','block')
  for block in self.blocks:append(block,'text','block')
  if self.stack and 'cell'in self.stack[-1]:append(self.stack[-1]['cell'],'text','cell')

def capture(body):
 if not isinstance(body,bytes) or not 1<=len(body)<=MAX_BYTES:raise ValueError('stream HTML byte bound')
 s=body.decode('utf-8-sig',errors='strict')
 if '\x00'in s or s.count('<')>MAX_MARKS or s.count('&')>MAX_MARKS or re.search(r'<!\s*ENTITY',s,re.I):raise ValueError('stream HTML markup bound')
 p=StreamCapture();start=0;tag=None;quote=None
 for i,c in enumerate(s):
  if tag is None:
   if c=='<':tag=i
  else:
   if i-tag+1>MAX_TAG:raise ValueError('stream HTML tag bound')
   if quote:
    if c==quote:quote=None
   elif c in ('"',"'"):quote=c
   elif c=='<':raise ValueError('stream HTML unfinished tag')
   elif c=='>':tag=None
  if tag is None and i-start+1>=CHUNK:
   p.feed(preflight(s[start:i+1].encode('utf-8')));start=i+1
 if tag is not None:raise ValueError('stream HTML unfinished tag')
 if start<len(s):p.feed(preflight(s[start:].encode('utf-8')))
 p.close()
 if p.stack or p.elements or p.blocks:raise ValueError('stream HTML incomplete source')
 return {'tables':sorted(p.tables,key=lambda t:t['table']),'paragraphs':p.paragraphs,'metadata':p.metadata,'headings':p.headings,'unqualifiedText':p.unqualified_text,'unqualifiedMeta':p.unqualified_meta,'unreadText':p.unreadText,'layoutCells':p.layoutCells,'unreadTextEvidence':p.unreadTextEvidence,'textCharacters':p.textCharacters}
