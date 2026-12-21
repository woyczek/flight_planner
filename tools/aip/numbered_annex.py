"""Pure numbered alternating Annex tables, shared detached-reader adapter.
READS: supplied original HTML members (including the publisher edition index).
WRITES: none; returns source identity/cells for data/sia/<zone>/<filename>.geojson.
No IO, execution of source scripts, country dispatch or inferred permissions.
"""
import re
from datetime import date
from aip.common import Refusal, lines_of
from aip.html_tables import Tables, text_of, point_of
import eaip_annexe15 as core

MAX_CELL=4096
MAX_PARTS=1900
MAX_CONTEXT=16000
MAX_EDITIONS=64
MAX_MEMBER=8000000
MAX_TOTAL=64000000
MAX_JSON=16000000
TITLE=re.compile(r'([A-Z]{1,2}[0-9]{1,4}[A-Z]?) *\((?:RNAV|RNP) [0-9]{1,2}\)')
DATUM=re.compile(r'All published geographical coordinates indicating latitude and longitude are expressed in terms of the World Geodetic System *[-–—] *1984 \(WGS-84\) geodetic reference datum[.]')
RECORD=re.compile(r'\s*\{\s*pubDate: "([^"\r\n]{1,40})",\s*effDate: "(20[0-9]{2}-[0-9]{2}-[0-9]{2})T00:00:00Z",\s*effDateLabel: "([^"\r\n]{1,40})",\s*link: "([^"\r\n]{1,160})",\s*desc: "([^"\r\n]{1,512})"\s*\}\s*(?:,|$)')
ROUTE_HEADER=['Route Designator (RNP Type) Name of Significant Points Coordinates','Way-point IDENT of VOR/DME BRG & DIST ELEV DME Antenna','Geodesic DIST NM','Upper Limit Lower Limit Airspace classification','Direction of Cruising Levels','Navigation accuracy requirement','Remarks Controlling unit channel Logon address']
POINT_HEADER=['Name-code designator','Coordinates','ATS route or other route','Remark']

class Capture(Tables):
    def handle_starttag(self,tag,attrs):
        data=dict(attrs)
        if 'AmdtDeletedAIRAC' in data.get('class','').split():
            data['class']=data.get('class','')+' deleted';attrs=list(data.items())
        # Raw cell fragments are bounded before the shared capture can drop one.
        if self.cell is not None and len(self.cell['parts'])>=MAX_PARTS:
            raise Refusal('too-many-objects','numbered cell fragment bound')
        super().handle_starttag(tag,attrs)
    def handle_data(self,text):
        if self.cell is not None:
            if len(self.cell['parts'])>=MAX_PARTS or self.cell.get('_source_chars',0)+len(text)>MAX_CELL:
                raise Refusal('too-many-objects','numbered cell text bound')
            self.cell['_source_chars']=self.cell.get('_source_chars',0)+len(text)
        super().handle_data(text)

def cells(row):
    return [' '.join(''.join(c['parts']).split()) for c in row['cells']]

def shape(row,spans):
    return len(row['cells'])==len(spans) and all(c['attrs'].get('rowspan','1')=='1' and c['attrs'].get('colspan','1')==str(n) for c,n in zip(row['cells'],spans))

def tables(source,points=False):
    out=[]
    for table in Capture(source).tables:
        live=table['rows']
        header=POINT_HEADER if points else ROUTE_HEADER
        spans=[1]*4 if points else [2,1,1,1,2,1,1]
        if len(live)<2 or live[0]['deleted'] or live[1]['deleted'] or cells(live[0])!=header or not shape(live[0],spans) or cells(live[1])!=list(map(str,range(1,len(header)+1))) or not shape(live[1],spans):
            raise Refusal('not-routes','unrecognised numbered source table')
        # Keep the original table/row order; headers have no data role.
        out.append({**table,'rows':live[2:]})
    if not out:raise Refusal('no-routes','no numbered source table')
    return out

def kind(row):
    v=cells(row)
    if len(v)==1 and TITLE.fullmatch(v[0]) and shape(row,[9]):return '1'
    if len(v)==8 and shape(row,[2]+[1]*7):return '3' if not v[0] else '2'
    return None

def point(text,bounds):
    # A boundary qualifier is a source attribute, never part of the identifier.
    text=re.sub(r' \(FIR [Bb]oundary\)(?= [0-9]{6})',' (FIR BDRY)',text)
    positions=re.findall(r'[0-9]{6}(?:[.][0-9]+)?[NS] +[0-9]{7}(?:[.][0-9]+)?[EW]',text)
    if len(positions)!=1 or not text.endswith(positions[0]):return None
    if len(re.findall(r'\([A-Z0-9]{2,6}\)',text))>1:return None
    return point_of(text,bounds)

def band(text):
    m=re.fullmatch(r'(UNL|FL *[0-9]{2,3}|[0-9]{3,5} FT(?: AMSL| MSL)?) (FL *[0-9]{2,3}|[0-9]{3,5} FT(?: AMSL| MSL)?|SFC|GND) [Cc][Ll][Aa][Ss][Ss] [A-G](?:[+][A-G]){0,6}',text)
    if not m:return None,None
    up,lo=core.level_ft(m[1].upper()),core.level_ft(m[2].upper())
    if m[1]=='UNL' and lo is not None and 0<=lo<=100000:return lo,None
    return (lo,up) if lo is not None and up is not None and 0<=lo<=up<=100000 else (None,None)

def identify(members,profile):
    box=profile.get('layout',{})
    required=('cover','gen','datum','points','edition')
    routes=members.get('routes');routes=[routes] if isinstance(routes,str) else routes
    if not isinstance(routes,list) or not 1<=len(routes)<=63:raise Refusal('too-many-pages','numbered route member bound')
    texts=[members.get(k) for k in required]+routes
    if any(not isinstance(s,str) or len(s)>MAX_MEMBER for s in texts):raise Refusal('bad-values','numbered source text bound')
    try:sizes=[len(s.encode('utf-8')) for s in texts]
    except UnicodeError:raise Refusal('bad-values','numbered source encoding') from None
    if max(sizes)>MAX_MEMBER or sum(sizes)>MAX_TOTAL:raise Refusal('too-many-objects','numbered source byte bound')
    cover=' '.join(lines_of(text_of(members['cover'])))
    index=members['edition'];shown=' '.join(lines_of(text_of(index)))
    for key in ('country','publisher'):
        value=profile.get(key)
        if not isinstance(value,str) or not 1<=len(value)<=120 or value.casefold() not in cover.casefold() or value.casefold() not in shown.casefold():raise Refusal('not-enr','numbered source authority mismatch')
    amendments=list(re.finditer(r'\bAIRAC AIP AMDT\b',cover))
    if len(amendments)!=1:raise Refusal('no-amendment','numbered cover amendment ambiguity')
    m=re.compile(r'AIRAC AIP AMDT ([0-9]{1,3})/([0-9]{2})(?=$|[ :.,;])').match(cover,amendments[0].start())
    if not m or int(m[1])==0:raise Refusal('no-amendment','numbered cover amendment unread')
    starts=list(re.finditer(r'const amdtData = \[',index))
    if len(starts)!=1:raise Refusal('no-amendment','numbered edition list unread')
    start=starts[0].end();end=index.find('];',start)
    if end<0 or end-start>65536:raise Refusal('no-amendment','numbered edition list bound')
    body=index[start:end].strip();pos=0;editions=[];matched=[]
    while pos<len(body):
        if len(editions)>=MAX_EDITIONS:raise Refusal('too-many-objects','numbered edition count bound')
        record=RECORD.match(body,pos)
        if not record:raise Refusal('no-amendment','numbered edition record unread')
        editions.append(record);pos=record.end()
        desc=re.fullmatch(r'AIRAC AIP AMDT ([0-9]{1,3})-([0-9]{2})[.]?',record[5])
        if desc and int(desc[1])==int(m[1]) and desc[2]==m[2]:
            try:valid=date.fromisoformat(record[2])
            except ValueError:raise Refusal('no-amendment','numbered effective date invalid') from None
            label=re.fullmatch(r'([0-9]{1,2}) ([A-Z]{3}) (20[0-9]{2})',record[3])
            if not label or core.date_of(*label.groups())!=record[2] or str(valid.year)[-2:]!=m[2]:raise Refusal('no-amendment','numbered effective dates disagree')
            matched.append(record[2])
    if len(matched)!=1:raise Refusal('no-amendment','numbered edition ambiguous or absent')
    sections=[('GEN 0.1',members['gen']),('GEN 2.1',members['datum']),('ENR 4.4',members['points'])]+[('ENR 3.2',s) for s in routes]
    for expected,source in sections:
        heads=lines_of(text_of(source))[:8]
        if sum(bool(re.fullmatch(re.escape(expected)+r'(?: .*)?',h)) for h in heads)!=1:raise Refusal('not-enr','numbered source section mismatch')
    if box.get('parts')!=['3.2'] or box.get('datum')!='WGS84' or box.get('datumRef')!='GEN 2.1':raise Refusal('bad-values','numbered source declaration mismatch')
    datum=' '.join(lines_of(text_of(members['datum'])))
    start='3.1 Name/designation of system ';end=' 3.2 Parameters of the Projection '
    if datum.count(start)!=1 or datum.count(end)!=1:raise Refusal('bad-values','numbered datum section unread')
    section=datum.split(start,1)[1].split(end,1)[0]
    if not DATUM.fullmatch(section):raise Refusal('bad-values','numbered global WGS84 statement unread')
    all_text=' '.join(text_of(members[k]) for k in ('cover','gen','datum','points'))+' '+' '.join(text_of(t) for t in routes)
    if re.search(r'\b(?:ED50|Pulkovo|Potsdam|local datum|International 1909)\b',all_text,re.I):raise Refusal('bad-values','numbered foreign datum')
    for line in lines_of(all_text):
        if re.match(r'^Datum(?:\b|[:=,])',line,re.I) and not re.fullmatch(r'Datum *[:=,]? *(?:WGS84|WGS-84)[.]?',line,re.I):raise Refusal('bad-values','numbered named datum unread')
    for field in re.finditer(r'\bDatum *[:=,] *([^.;\n]{1,120})',all_text,re.I):
        if field[1].strip().upper() not in ('WGS84','WGS-84'):raise Refusal('bad-values','numbered datum field unread')
    return {'latest':{'date':matched[0],'amdt':m[1]+'/20'+m[2]},'pages':1+len(routes)}


def direction(values):
    import aip_directions as D
    raw=[values[4],values[5]];mapped=[]
    for text,series in zip(raw,('ODD','EVEN')):
        m=re.fullmatch(series+r' ([↑↓])',text)
        if text and not m:return {'directionUnread':['numbered-series-arrow-unread'],'directionEvidence':raw}
        mapped.append(m[1] if m else '')
    facts=D.columns(mapped,{'mode':'arrows-by-series','columns':{'odd':0,'even':1}})
    if 'dir' in facts:
        facts['directionEvidence']['columns']=[{'column':k,'text':v} for k,v in zip(('odd','even'),raw)]
    return facts
