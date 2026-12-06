"""Pure source records of three Annex-15 ENR 4.1 table layouts.

No coordinate-datum assumption, point/airway join, frequency tuning or IO.
All printed cells remain source evidence, never operating permissions.
"""
import re
import unicodedata
from collections import Counter
from aip.common import Refusal
from aip.html_tables import Tables, MAX_CELLS, MAX_PARTS
from aip_fact_encoding import encoded

MAX_CHARS, MAX_ROWS, MAX_CELL, MAX_OUTPUT_CHARS = 2000000, 2000, 4000, 16000000
KIND = r'(?:DVORDME|VORDME|DVOR|VOR|NDB|DME|TACAN|VORTAC)'
SERVICES = {'VOR':'VOR','DVOR':'DVOR','DME':'DME','NDB':'NDB','TACAN':'TACAN','VORTAC':'VORTAC','VOR-DME':'VORDME','VOR/DME':'VORDME','DVOR-DME':'DVORDME','DVOR/DME':'DVORDME'}
ROW_A = re.compile(r'^NAV-('+KIND+r')-([A-Z0-9]{2,5})$')
ROW_B = re.compile(r'^(?:NAV|SP)-([A-Z0-9]{2,5})-('+KIND+r')$')
COMPACT_LAT = r'[0-9]{6}(?:[.][0-9]{1,6})?[NS]'
COMPACT_LON = r'[0-9]{7}(?:[.][0-9]{1,6})?[EW]'
SYMBOL_LAT = r'[0-9]{2}°[0-9]{2}[\'′][0-9]{2}(?:[.][0-9]{1,6})?["″][NS]'
SYMBOL_LON = r'[0-9]{3}°[0-9]{2}[\'′][0-9]{2}(?:[.][0-9]{1,6})?["″][EW]'
PAIR = re.compile(r'^('+COMPACT_LAT+'|'+SYMBOL_LAT+r')\s*('+COMPACT_LON+'|'+SYMBOL_LON+r')(?:\s+(.*))?$')
HEADERS = {
 ('name of station/ mag var/ vor declination','id','frequency (ch)','hours of operation','co-ordinates','elev dme antenna','fra relevance','remark / usage'):
 ('name','id','frequencyText','hoursText','coordinates','elevationText','fraText','remarks'),
 ('name of station (vor/var)','id','frequency (ch)','hours of operation','geographical coordinates','elev dme antenna','remarks'):
 ('name','id','frequencyText','hoursText','coordinates','elevationText','remarks'),
 ('station','service','id','freq','hor','coordonnees coordinates','alt','situation','exploitant','observations'):
 ('name','service','id','frequencyText','hoursText','coordinates','elevationText','situation','operator','remarks')}


def normalized(value):
    return ' '.join(''.join(c for c in unicodedata.normalize('NFKD',value) if not unicodedata.combining(c)).casefold().split())


class SourceTables(Tables):
    def handle_starttag(self,tag,attrs):
        if tag in ('table','tr','td','th') and len({k for k,v in attrs})!=len(attrs):
            raise Refusal('bad-values','duplicate table attribute')
        if self.target and self.depth==self.target['depth']:
            if tag=='tr' and self.row is not None:raise Refusal('bad-values','nested source row')
            if tag in ('td','th') and self.row is not None and (self.cell is not None or len(self.row['cells'])>=MAX_CELLS):raise Refusal('bad-values','overlapping or excess cells')
        if self.cell is not None and len(self.cell['parts'])>=MAX_PARTS:raise Refusal('too-many-objects','source cell fragment bound')
        super().handle_starttag(tag,attrs)
    def handle_data(self,text):
        if self.cell is not None and len(self.cell['parts'])>=MAX_PARTS:raise Refusal('too-many-objects','source cell fragment bound')
        super().handle_data(text)


def source_cells(row):
    values=[' '.join(''.join(c['parts']).split()) for c in row['cells']]
    if any(len(v)>MAX_CELL or any(unicodedata.category(c) in ('Cc','Cf','Cs') for c in v) for v in values):raise Refusal('bad-values','source cell text bound')
    return values


def coordinates(text):
    match=PAIR.fullmatch(text)
    if not match:return None
    result=[]
    for value,width,maximum in ((match[1],2,90),(match[2],3,180)):
        value=value.translate(str.maketrans('','',"°'′\"″"));degree=int(value[:width]);minute=int(value[width:width+2]);second=float(value[width+2:-1])
        if degree>maximum or minute>=60 or second>=60 or degree==maximum and (minute or second):return None
        result.append(value)
    return {'latDms':result[0],'lonDms':result[1],'tail':match[3] or ''}


def read(page):
    if not isinstance(page,str) or not page or len(page)>MAX_CHARS:raise Refusal('too-many-pages','source HTML text bound')
    if not re.search(r'ENR(?:\s|-)+4[.]1\b',page[:20000],re.I):raise Refusal('not-enr','ENR 4.1 title required')
    stats={k:0 for k in ('tables','matched_tables','rows','records','rejected','deleted_rows','context_rows','conflicting_identities')}
    candidates=[];context=[];rejected=[]
    for table_number,table in enumerate(SourceTables(page).tables,1):
        stats['tables']+=1;rows=table['rows'];layout=None
        for row_number,row in enumerate(rows,1):
            stats['rows']+=1
            if stats['rows']>MAX_ROWS:raise Refusal('too-many-objects','source row bound')
            values=source_cells(row)
            if row['deleted']:stats['deleted_rows']+=1;continue
            header=tuple(normalized(v) for v in values)
            if header in HEADERS:
                current=HEADERS[header]
                if layout is not None and layout!=current:raise Refusal('not-enr','source table layout changed')
                if layout is None:stats['matched_tables']+=1
                layout=current;continue
            if layout is None:
                label=row['attrs'].get('id') or ''
                if ROW_A.fullmatch(label) or ROW_B.fullmatch(label):
                    rejected.append({'table':table_number,'row':row_number,'sourceId':label,'id':None,'reason':'missing-header','cells':values});continue
                if any(values):context.append({'table':table_number,'row':row_number,'cells':values});stats['context_rows']+=1
                continue
            if values==[str(i+1) for i in range(len(layout))]:continue
            if not any(values):continue
            label=row['attrs'].get('id') or '';a=ROW_A.fullmatch(label);b=ROW_B.fullmatch(label)
            kind,ident=a.groups() if a else (b[2],b[1]) if b else (None,None)
            reason=None
            if len(values)!=len(layout):reason='bad-columns'
            cells=dict(zip(layout,values))
            if ident is None or cells.get('id')!=ident:reason='bad-identity'
            if 'service' in cells and SERVICES.get(cells['service'])!=kind:reason='bad-identity'
            position=coordinates(cells.get('coordinates',''))
            if position is None:reason=reason or 'unread-coordinate'
            if reason:
                rejected.append({'table':table_number,'row':row_number,'sourceId':label,'id':ident,'reason':reason,'cells':values});continue
            candidates.append({'id':ident,'kind':kind,'coordinates':position,'source':{'table':table_number,'row':row_number,'sourceId':label},'cells':cells,'requiresReview':True,'unread':['datum-unqualified','frequency-uninterpreted','hours-uninterpreted','elevation-uninterpreted']})
    if not stats['matched_tables']:raise Refusal('not-enr','closed navaid header required')
    positions={}
    for r in candidates:positions.setdefault((r['id'],r['kind']),set()).add((r['coordinates']['latDms'],r['coordinates']['lonDms']))
    conflicts={k for k,v in positions.items() if len(v)>1};stats['conflicting_identities']=len(conflicts)
    records=[]
    for r in candidates:
        if (r['id'],r['kind']) in conflicts:rejected.append({'table':r['source']['table'],'row':r['source']['row'],'sourceId':r['source']['sourceId'],'id':r['id'],'reason':'conflicting-coordinate','cells':list(r['cells'].values())})
        else:records.append(r)
    stats['records']=len(records);stats['rejected']=len(rejected)
    result={'records':records,'rejected':rejected,'context':context,'stats':stats}
    if len(encoded(result))>MAX_OUTPUT_CHARS:raise Refusal('too-many-objects','source JSON output bound')
    return result
