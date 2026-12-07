"""Bounded publisher PDF links from supplied AIP HTML; no download or geometry."""
import hashlib,re,urllib.parse
from html.parser import HTMLParser
from aip_fact_encoding import encoded

MAX_HTML=16*1024*1024
MAX_LINKS=20000
MAX_TEXT=16000
MAX_OUTPUT=16*1024*1024
MAX_URL=1600
KINDS=('SID','STAR','IAC','VAC','VACH','ADC','APDC','GMC','OTHER')
ICAO=re.compile(r'AD[_. -]?[24][_. -]([A-Z]{4})(?:[_. -]|$)',re.A)

MAX_MARKUP=100000
MAX_ENTITIES=100000
MAX_TAG_SPAN=32768

def preflight(page):
 """Linear scan before HTMLParser allocates attributes or scans broken tags."""
 if not isinstance(page,str) or len(page)>MAX_HTML or len(page.encode('utf-8'))>MAX_HTML:raise ValueError('chart input bound')
 if page.count('<')>MAX_MARKUP or page.count('&')>MAX_ENTITIES:raise ValueError('chart markup count bound')
 start=None;quote=None
 for i,c in enumerate(page):
  if start is None:
   if c=='<':start=i;quote=None
  else:
   if i-start+1>MAX_TAG_SPAN:raise ValueError('chart tag span bound')
   if c=='<' and quote is None:raise ValueError('nested unfinished chart tag')
   if quote:
    if c==quote:quote=None
   elif c in ('"',"'"):quote=c
   elif c=='>':start=None
 if start is not None:raise ValueError('unfinished chart markup')

def kinds(text):
 t=' '.join(text.upper().replace('_',' ').split());out=[]
 for name,pattern in (('VACH',r'\bVACH\b'),('SID',r'\bSID\b|STANDARD (?:INSTRUMENT )?DEPARTURE'),('STAR',r'\bSTAR\b|STANDARD (?:INSTRUMENT )?ARRIVAL'),('VAC',r'VISUAL APPROACH|\bVFR\b|\bVAC\b'),('IAC',r'INSTRUMENT APPROACH|\bIAC\b'),('APDC',r'PARKING|STATIONNEMENT|DOCKING|\bSTANDS?\b|\bAPDC\b'),('GMC',r'GROUND MOVEMENT|\bGMC\b|TAXIWAY'),('ADC',r'AERODROME CHART|\bADC\b')):
  if re.search(pattern,t):out.append('VACH' if name=='VAC' and ('HELIPORT' in t or 'VACH' in t) else name)
 return list(dict.fromkeys(out)) or ['OTHER']

def airport(url):
 m=ICAO.search(urllib.parse.unquote(urllib.parse.urlsplit(url).path));return m[1] if m else None

def https(url):
 if not isinstance(url,str) or len(url)>MAX_URL or any(ord(c)<32 for c in url):return False
 try:u=urllib.parse.urlsplit(url);return u.scheme=='https' and bool(u.hostname) and not u.username and not u.password and not u.query and u.port in (None,443)
 except ValueError:return False

class ChartSection(HTMLParser):
 """Use the explicit AD 2.24/4.24 block; unrelated nested tables stay outside."""
 def __init__(self,icao):
  super().__init__(convert_charrefs=False);self.ids={icao+'-AD-2.24',icao+'-AD-4.24','AD-2.24.'+icao,'AD-4.24.'+icao,'AD-2.24.eAIP.'+icao,'AD-4.24.eAIP.'+icao};self.parts=[];self.depth=0;self.tag=None;self.section=None;self.pending=None;self.icao=icao
 def handle_starttag(self,tag,attrs):
  ids=[v for k,v in attrs if k=='id'];matches=[v for v in ids if v in self.ids]
  for value in ids:
   m=re.fullmatch(r'AD [24] ([A-Z]{4}) [0-9]{1,3}_CHARTS_TABLE',value or '')
   if m and m[1]==self.icao:
    if self.section is not None or self.pending is not None:raise ValueError('ambiguous chart section')
    self.pending=value
  if self.pending is not None and tag=='table':
   self.section=self.pending;self.pending=None;self.tag='table';self.depth=1;self.parts.append(self.get_starttag_text());return
  if matches:
   if self.section is not None or len(ids)!=1:raise ValueError('ambiguous chart section')
   self.section=matches[0];self.tag=tag;self.depth=1;self.parts.append(self.get_starttag_text());return
  if self.depth:
   self.parts.append(self.get_starttag_text())
   if tag==self.tag:self.depth+=1
 def handle_endtag(self,tag):
  if self.depth:
   self.parts.append('</'+tag+'>')
   if tag==self.tag:self.depth-=1
 def handle_data(self,text):
  if self.depth:self.parts.append(text)
 def handle_entityref(self,name):
  if self.depth:self.parts.append('&'+name+';')
 def handle_charref(self,name):
  if self.depth:self.parts.append('&#'+name+';')

class Links(HTMLParser):
 def __init__(self,label_only=False):
  super().__init__(convert_charrefs=True);self.label_only=label_only;self.rows=[];self.row=None;self.anchor=None;self.text=[];self.text_size=0;self.cell=None;self.carry=[];self.rownum=0;self.ignored=0;self.links=0;self.suppress=0;self.groups=[];self.new_span=0
 def handle_starttag(self,tag,attrs):
  if len(attrs)>32:raise ValueError('chart attribute bound')
  a=dict(attrs)
  if tag in ('script','style'):self.suppress+=1
  if self.suppress:return
  if tag=='tr' and not self.label_only:
   if self.row is not None:raise ValueError('nested chart row')
   self.rownum+=1
   if self.rownum>20000:raise ValueError('chart row bound')
   context=[text for text,left in self.groups];context += [v for v,n in self.carry if not any(v in text for text in context)]
   self.groups=[(text,left-1) for text,left in self.groups if left>1];self.new_span=0
   self.row={'number':self.rownum,'parts':context,'links':[],'size':sum(map(len,context)),'cells':0};self.carry=[(v,n-1) for v,n in self.carry if n>1]
   if self.row['size']>MAX_TEXT:raise ValueError('chart carried text bound')
  if tag in ('td','th') and self.row is not None:
   if self.cell is not None:raise ValueError('nested chart cell')
   self.row['cells']+=1
   if self.row['cells']>64:raise ValueError('chart cell bound')
   span=a.get('rowspan','1') or '1'
   if not re.fullmatch(r'[0-9]{1,3}',span) or not 1<=int(span)<=100:raise ValueError('chart rowspan bound')
   self.cell={'parts':[],'span':int(span)};self.new_span=max(self.new_span,int(span))
  if tag=='a':
   if self.anchor is not None:raise ValueError('nested chart link')
   hrefs=[v for k,v in attrs if k=='href']
   if len(hrefs)>1:raise ValueError('duplicate chart href')
   self.links+=1
   if self.links>MAX_LINKS:raise ValueError('chart link count bound')
   self.anchor={'href':hrefs[0] if hrefs else '', 'parts':[],'size':0}
 def handle_data(self,text):
  if self.suppress:return
  if self.row is not None:
   self.row['parts'].append(text);self.row['size']+=len(text)
   if self.row['size']>MAX_TEXT:raise ValueError('chart row text bound')
  if self.cell is not None:self.cell['parts'].append(text)
  if self.anchor is not None:
   self.anchor['parts'].append(text);self.anchor['size']+=len(text)
   if self.anchor['size']>MAX_TEXT:raise ValueError('chart label bound')
 def handle_endtag(self,tag):
  if tag in ('script','style') and self.suppress:self.suppress-=1;return
  if self.suppress:return
  if tag=='a' and self.anchor is not None:
   link={'href':self.anchor['href'],'label':' '.join(' '.join(self.anchor['parts']).split())};self.anchor=None
   if self.row is not None:self.row['links'].append(link)
   else:self.rows.append({'number':None,'parts':[link['label']],'links':[link]})
  if tag in ('td','th') and self.cell is not None:
   text=' '.join(' '.join(self.cell['parts']).split())
   if self.cell['span']>1:self.carry.append((text,self.cell['span']-1))
   self.cell=None
  if tag=='tr' and self.row is not None:
   if self.new_span>1:self.groups.append((' '.join(' '.join(self.row['parts']).split()),self.new_span-1))
   self.rows.append(self.row);self.row=None
  if tag=='table':self.carry=[];self.groups=[]

def read_bytes(body,page_url):
 if not isinstance(body,bytes) or not 0<len(body)<=MAX_HTML:raise ValueError('chart byte input bound')
 result=read(body.decode('utf-8-sig','strict'),page_url);digest=hashlib.sha256(body).hexdigest();used=len(encoded(result).encode('utf-8'))
 for chart in result['charts']:
  used+=76
  if used>MAX_OUTPUT:raise ValueError('chart output bound')
  chart['source']['sha256']=digest
 return result

def read(page,page_url):
 if not isinstance(page,str) or len(page)>MAX_HTML or not https(page_url):raise ValueError('invalid chart index input')
 preflight(page)
 fragment=page;section=None;icao=airport(page_url)
 if icao:
  scope=ChartSection(icao);scope.feed(page);scope.close()
  if scope.depth or scope.pending is not None:raise ValueError('unfinished chart section')
  if scope.section is not None:fragment=''.join(scope.parts);section=scope.section
 parser=Links(label_only=bool(section and (section.startswith('AD-2.24.eAIP.') or section.startswith('AD-4.24.eAIP.'))));parser.feed(fragment);parser.close()
 if parser.row is not None or parser.anchor is not None:raise ValueError('unfinished chart index row or link')
 charts=[];rejected=[];other=0;used=0;host=urllib.parse.urlsplit(page_url).hostname
 def reject(href,reason,row):
  nonlocal used
  record={'href':href,'reason':reason,'row':row};used+=len(encoded(record).encode('utf-8'))+1
  if used>MAX_OUTPUT:raise ValueError('chart output bound')
  rejected.append(record)
 for row in parser.rows:
  title=' '.join(' '.join(row['parts']).split())
  for link in row['links']:
   href=link['href'] or ''
   if len(href)>MAX_URL:raise ValueError('chart URL bound')
   if any(ord(c)<32 for c in href):reject(href,'unsafe-link',row['number']);continue
   target=urllib.parse.urljoin(page_url,href.replace('\\','/'));u=urllib.parse.urlsplit(target)
   if not u.path.lower().endswith('.pdf'):
    if re.search(r'\.pdf|readFileAsPdf',href,re.I):reject(href,'unsupported-link',row['number'])
    else:other+=1
    continue
   if not https(target) or u.hostname!=host:
    reject(href,'outside-publisher',row['number']);continue
   if u.fragment and (not re.fullmatch(r'page=[1-9][0-9]{0,3}',u.fragment) or int(u.fragment[5:])>2000):
    reject(href,'unsupported-fragment',row['number']);continue
   target=urllib.parse.urlunsplit((u.scheme,u.netloc,urllib.parse.quote(u.path,safe='/%-._~'),u.query,u.fragment))
   if not https(target):reject(href,'oversized-url',row['number']);continue
   text=title or link['label'] or urllib.parse.unquote(u.path.rsplit('/',1)[-1])
   if len(text)>MAX_TEXT:raise ValueError('normalized chart label bound')
   source_airport=airport(page_url);chart_airport=airport(target);unread=[]
   if source_airport and chart_airport and source_airport!=chart_airport:unread.append('airport-association-conflict')
   record={'url':target,'label':text,'kinds':kinds(text),'icao':chart_airport or source_airport,'sourceIcao':source_airport,'source':{'url':page_url,'row':row['number'],'section':section},'stored':False,'requiresReview':True,'unread':unread+['current-status-unqualified']}
   used+=len(encoded(record).encode('utf-8'))+1
   if used>MAX_OUTPUT:raise ValueError('chart output bound')
   charts.append(record)
 result={'schema':1,'charts':charts,'rejected':rejected,'stats':{'links':parser.links,'charts':len(charts),'rejected':len(rejected),'otherLinks':other}}
 if len(encoded(result).encode('utf-8'))>MAX_OUTPUT:raise ValueError('chart output bound')
 return result
