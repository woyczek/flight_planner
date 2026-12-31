"""Pure bounded visible publisher notice, with opaque inline logos excluded.
READS: supplied original notice HTML text.
WRITES: none; returns source text for data/sia/<zone>/<filename>.geojson assembly.
No IO, network, base, preceding output, image decode or source-byte replacement.
"""
import re
from aip.common import Refusal
from html.parser import HTMLParser
from aip.package import feed_bounded
MAX_NOTICE=524288
MAX_IMAGE=262144
IMAGE=re.compile(r'<img\s+src="data:image/(?:png|jpeg);base64,[A-Za-z0-9+/=\r\n]{1,'+str(MAX_IMAGE)+r'}"(?:\s+(?:alt|title|width|height)="[^"<>]{0,160}"){0,4}\s*/?>',re.I)

def visible_notice(source):
 if not isinstance(source,str):raise Refusal('bad-values','notice text required')
 try:size=len(source.encode('utf-8'))
 except UnicodeError:raise Refusal('bad-values','notice UTF-8 required')from None
 if not 1<=size<=MAX_NOTICE or source.count('<')>5000 or source.count('&')>5000:raise Refusal('too-many-objects','notice source bound')
 # Scan each character at most once before the HTML parser sees any attributes.
 parts=[];cursor=scan=0
 while True:
  start=source.find('<',scan)
  if start<0:break
  end=source.find('>',start+1)
  if end<0:break
  scan=end+1
  if end+1-start<=4096:continue
  tag=source[start:end+1]
  if not IMAGE.fullmatch(tag):raise Refusal('bad-values','oversized notice tag')
  parts.append(source[cursor:start]);parts.append(''.join(c if c in '\r\n'else' 'for c in tag));cursor=end+1
 parts.append(source[cursor:]);return visible_text(''.join(parts))


class NoticeText(HTMLParser):
 VOID={'area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'}
 def __init__(self):super().__init__(convert_charrefs=True);self.stack=[];self.parts=[]
 def handle_starttag(self,tag,attrs):
  if len(attrs)>24 or len({k for k,v in attrs})!=len(attrs):raise Refusal('bad-values','notice attributes unread')
  value=dict(attrs);hidden=bool(self.stack and self.stack[-1][1])or tag in ('script','style','del','s','strike')or 'hidden'in value or any('deleted'in v.lower()or v=='sdParams'for v in (value.get('class')or'').split())or bool(re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b',value.get('style')or'',re.I))
  self.parts.append('\n')
  if tag not in self.VOID:
   self.stack.append((tag,hidden))
   if len(self.stack)>64:raise Refusal('too-many-objects','notice depth bound')
 def handle_endtag(self,tag):
  self.parts.append('\n')
  if tag not in self.VOID:
   for i in range(len(self.stack)-1,-1,-1):
    if self.stack[i][0]==tag:del self.stack[i:];break
 def handle_data(self,text):
  if not self.stack or not self.stack[-1][1]:self.parts.append(text)

def visible_text(source):
 p=NoticeText();feed_bounded(p,source);p.close()
 if p.stack:raise Refusal('bad-values','unfinished notice markup')
 return ''.join(p.parts)
