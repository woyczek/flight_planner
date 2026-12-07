"""Pure exact-anchor FNT source paths; no polygon, interpolation or permission."""
import datetime
import hashlib
import math
import re
from collections import Counter
from decimal import Decimal, localcontext
from aip_control_xml import scan
from aip45_source import SourceBudget
from aip_fact_encoding import encoded

MAX_BORDERS = 256
MAX_BOUNDARIES = 2000
MAX_VERTICES = 20000
MAX_PER_CHAIN = 4096
MAX_REFERENCES = 4096
MAX_PATH_INDICES = 100000
MAX_DISTANCE_CHECKS = 2000000
MAX_OUTPUT_CHARS = 16000000
MID = re.compile(r'^[0-9]{1,12}$')
CODE = re.compile(r'^[A-Z0-9]{2,32}$')
TYPE = re.compile(r'^[A-Z0-9]{1,32}$')
NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9 _./()\-]{0,127}$')
DMS = re.compile(r'^([0-9]{2,3})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,6})?)([NSEW])$')
EDITION = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:[.][0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})$')
REASONS = ('bad-identity','bad-coordinate','unsupported-datum','unsupported-field',
           'unsupported-instruction','bad-border-chain','ambiguous-border-chain',
           'duplicate-border','missing-border','invalid-border','bad-border-reference',
           'bad-volume-reference','duplicate-boundary','unmatched-anchor',
           'ambiguous-traversal','ambiguous-anchor','boundary-incomplete','resource-limit')
REVIEW = ['geometry-accuracy-unqualified','activity-unqualified','source-traversal-only']
VERTEX_FIELDS = {'codeType','geoLat','geoLong','codeDatum','valCrc','txtRmk','valGeoAccuracy','uomGeoAccuracy'}

class Rejection(ValueError):
    pass

def one(node, tag):
    values=node.findall(tag)
    if len(values)!=1:raise Rejection('bad-identity')
    return values[0]

def scalar(node, tag):
    values=node.findall(tag)
    if not values:return None
    if len(values)!=1 or values[0].attrib or len(values[0]):raise Rejection('unsupported-field')
    return (values[0].text or '').strip() or None

def clean(node, allowed):
    if node.attrib or {c.tag for c in node}-allowed:raise Rejection('unsupported-field')
    if (node.text or '').strip() or any((c.tail or '').strip() for c in node):raise Rejection('unsupported-field')

def mid(node):
    if set(node.attrib)!={'mid'} or not MID.fullmatch(node.get('mid','')):raise Rejection('bad-identity')
    return node.get('mid')

def border_uid(node):
    identifier=mid(node)
    if {c.tag for c in node}!={'txtName'} or (node.text or '').strip() or any((c.tail or '').strip() for c in node):raise Rejection('bad-identity')
    name=scalar(node,'txtName')
    if not name or not NAME.fullmatch(name) or node.find('txtName').text!=name:raise Rejection('bad-identity')
    return identifier,name

def ordinate(raw, latitude):
    m=DMS.fullmatch(raw or '')
    if not m or len(m[1])!=(2 if latitude else 3) or m[4] not in ('NS' if latitude else 'EW'):raise Rejection('bad-coordinate')
    degree,minute,seconds=int(m[1]),int(m[2]),Decimal(m[3]);maximum=90 if latitude else 180
    if degree>maximum or minute>=60 or seconds>=60 or degree==maximum and (minute or seconds):raise Rejection('bad-coordinate')
    value=(Decimal(degree*3600+minute*60)+seconds)/Decimal(3600)*(-1 if m[4] in 'SW' else 1)
    return (Decimal(raw[:-1]),m[4]),float(value)

def position(node):
    lat,lon,datum=(scalar(node,k) for k in ('geoLat','geoLong','codeDatum'))
    a,x=ordinate(lat,True);b,y=ordinate(lon,False)
    if datum!='WGE':raise Rejection('unsupported-datum')
    return {'latitudeDms':lat,'longitudeDms':lon,'datum':datum},(a,b),(x,y)

def distance(a,b):
    p,q=math.radians(a[0]),math.radians(b[0])
    h=math.sin((q-p)/2)**2+math.cos(p)*math.cos(q)*math.sin(math.radians(b[1]-a[1])/2)**2
    return 6880.13*math.asin(math.sqrt(max(0,min(1,h))))

def bounded_output(value):
    """Measure repeated references per occurrence, without a huge JSON string."""
    used=0
    def charge(n):
        nonlocal used
        used+=n
        if used>MAX_OUTPUT_CHARS:raise ValueError('frontier output bound')
    def walk(v):
        if isinstance(v,dict):
            charge(2+max(0,len(v)-1))
            for k,child in v.items():charge(len(encoded(k))+1);walk(child)
        elif isinstance(v,list):
            charge(2+max(0,len(v)-1))
            for child in v:walk(child)
        else:charge(len(encoded(v)))
    walk(value)
    return used

def read_bytes(body):
    """Bind the original-byte identity; XML has no PDF page number."""
    if not isinstance(body,bytes) or not 0<len(body)<=64000000:raise ValueError('frontier byte input bound')
    result=read(body.decode('utf-8-sig','strict'));result['source']['sha256']=hashlib.sha256(body).hexdigest();bounded_output(result);return result

def read(text):
    with localcontext() as context:
        context.prec=64
        return _read(text)

def _read(text):
    budget=SourceBudget();border_candidates=[];border_counts=Counter();abd_counts=Counter()
    stats={k:0 for k in ('members','border_occurrences','border_vertices','borders','border_rejected',
                         'boundaries','boundary_vertices','frontier_references','distance_checks',
                         'path_indices','resolved','rejected')}
    def collect(e):
        if e.tag=='Abd':
            for uid in e.findall('AbdUid'):
                if MID.fullmatch(uid.get('mid','')):abd_counts[uid.get('mid')]+=1
        if e.tag!='Gbr':return
        stats['border_occurrences']+=1
        if stats['border_occurrences']>MAX_BORDERS:raise ValueError('frontier border count bound')
        for uid in e.findall('GbrUid'):
            if MID.fullmatch(uid.get('mid','')):border_counts[uid.get('mid')]+=1
        original=budget.raw(e);identifier=e.find('GbrUid');identifier=identifier.get('mid') if identifier is not None else None
        record=None;reason=None;keys=[];coordinates=[]
        try:
            clean(e,{'GbrUid','codeType','Gbv','txtRmk'});scalar(e,'txtRmk')
            identifier,name=border_uid(one(e,'GbrUid'));kind=scalar(e,'codeType')
            if not kind or not TYPE.fullmatch(kind):raise Rejection('bad-identity')
            vertices=e.findall('Gbv');stats['border_vertices']+=len(vertices)
            if stats['border_vertices']>MAX_VERTICES:raise ValueError('frontier examined border vertex bound')
            if not 2<=len(vertices)<=MAX_PER_CHAIN:raise Rejection('resource-limit')
            points=[]
            for i,v in enumerate(vertices):
                clean(v,VERTEX_FIELDS)
                for field in VERTEX_FIELDS:scalar(v,field)
                instruction=scalar(v,'codeType');expected='END' if i==len(vertices)-1 else 'GRC'
                if instruction!=expected:raise Rejection('bad-border-chain')
                point,key,xy=position(v);points.append({'instruction':instruction,**point});keys.append(key);coordinates.append(xy)
            if keys[0]==keys[-1]:raise Rejection('ambiguous-border-chain')
            record={'mid':identifier,'name':name,'type':kind,'vertices':points,'source':original,'requiresReview':True,'unread':REVIEW.copy()+['border-type-uninterpreted']}
            if len(set(keys))!=len(keys):record['unread'].append('repeated-source-vertices')
            if e.find('txtRmk') is not None or any(v.find('txtRmk') is not None for v in vertices):record['unread'].append('remarks-uninterpreted')
        except Rejection as error:reason=str(error)
        border_candidates.append((identifier,record,reason,original,keys,coordinates))
    report=scan(text,collect);stats['members']=report['members'];attributes=report['attributes'];effective=attributes.get('effective')
    try:
        if not isinstance(effective,str) or not EDITION.fullmatch(effective) or int(effective[11:13])>23:raise ValueError()
        datetime.datetime.fromisoformat(effective)
    except (ValueError,TypeError):raise ValueError('invalid frontier source edition') from None
    borders=[];border_rejected=[];lookup={}
    for identifier,record,reason,original,keys,coordinates in border_candidates:
        if border_counts[identifier]>1:reason='duplicate-border'
        if reason:
            border_rejected.append({'mid':identifier,'reason':reason,'source':original});lookup[identifier]=(None,None,None)
        else:
            borders.append(record);index={}
            for i,key in enumerate(keys):index.setdefault(key,[]).append(i)
            lookup[identifier]=(record,index,coordinates)
    stats['borders']=len(borders);stats['border_rejected']=len(border_rejected)
    def anchor(key,xy,index,coordinates):
        if key in index:
            hits=index[key]
            return (hits[0] if len(hits)==1 else None),{'exactMatches':len(hits),'nearestVertexGapNm':0.0}
        nearest=None
        for other in coordinates:
            stats['distance_checks']+=1
            if stats['distance_checks']>MAX_DISTANCE_CHECKS:raise ValueError('frontier diagnostic comparison bound')
            gap=distance(xy,other);nearest=gap if nearest is None else min(nearest,gap)
        return None,{'exactMatches':0,'nearestVertexGapNm':nearest}
    resolved=[];rejected=[]
    def boundary(e):
        if e.tag!='Abd':return
        vertices=e.findall('Avx');selected=[i for i,v in enumerate(vertices) if (v.findtext('codeType') or '').strip().upper()=='FNT']
        if not selected:return
        stats['boundaries']+=1;stats['frontier_references']+=len(selected);stats['boundary_vertices']+=len(vertices)
        if stats['boundaries']>MAX_BOUNDARIES or stats['frontier_references']>MAX_REFERENCES or stats['boundary_vertices']>MAX_VERTICES:raise ValueError('frontier boundary work bound')
        original=budget.raw(e);holder=e.find('AbdUid');identifier=holder.get('mid') if holder is not None else None
        record={'id':identifier,'volume':None,'source':original,'frontiers':[],'requiresReview':True,'unread':REVIEW.copy()+['volume-reference-unresolved']};reason=None
        try:
            clean(e,{'AbdUid','Avx','txtRmk'});scalar(e,'txtRmk');holder=one(e,'AbdUid');identifier=mid(holder);record['id']=identifier
            if e.find('txtRmk') is not None or any(v.find('txtRmk') is not None for v in vertices):record['unread'].append('remarks-uninterpreted')
            if abd_counts[identifier]>1:raise Rejection('duplicate-boundary')
            if len(holder)!=1 or holder[0].tag!='AseUid' or (holder.text or '').strip() or (holder[0].tail or '').strip():raise Rejection('bad-volume-reference')
            uid=holder[0];volume_mid=mid(uid)
            if {c.tag for c in uid}!={'codeType','codeId'} or (uid.text or '').strip() or any((c.tail or '').strip() for c in uid):raise Rejection('bad-volume-reference')
            kind,code=scalar(uid,'codeType'),scalar(uid,'codeId')
            if not kind or not TYPE.fullmatch(kind) or not code or not CODE.fullmatch(code) or uid.find('codeId').text!=code:raise Rejection('bad-volume-reference')
            record['volume']={'mid':volume_mid,'type':kind,'code':code}
            if not 2<=len(vertices)<=MAX_PER_CHAIN:raise Rejection('resource-limit')
            positions=[]
            for v in vertices:
                clean(v,VERTEX_FIELDS|{'GbrUid','geoLatArc','geoLongArc'})
                for field in VERTEX_FIELDS|{'geoLatArc','geoLongArc'}:scalar(v,field)
                instruction=scalar(v,'codeType')
                if instruction not in ('GRC','FNT','CWA','CCA'):raise Rejection('unsupported-instruction')
                arcs=[scalar(v,'geoLatArc'),scalar(v,'geoLongArc')]
                if instruction in ('CWA','CCA'):
                    if not all(arcs):raise Rejection('unsupported-instruction')
                    ordinate(arcs[0],True);ordinate(arcs[1],False)
                    if 'arc-instructions-uninterpreted' not in record['unread']:record['unread'].append('arc-instructions-uninterpreted')
                elif any(x is not None for x in arcs):raise Rejection('unsupported-field')
                if instruction!='FNT' and v.findall('GbrUid'):raise Rejection('unsupported-field')
                positions.append(position(v))
            for i in selected:
                j=(i+1)%len(vertices);a,key_a,xy_a=positions[i];b,key_b,xy_b=positions[j]
                fact={'vertexIndex':i,'nextVertexIndex':j,'border':None,'start':a,'end':b,'path':None,'reason':None,'diagnostics':None}
                try:
                    border_mid,name=border_uid(one(vertices[i],'GbrUid'));fact['border']={'mid':border_mid,'name':name}
                    if border_counts[border_mid]>1:raise Rejection('duplicate-border')
                    if border_mid not in lookup:raise Rejection('missing-border')
                    definition,index,xy=lookup[border_mid]
                    if definition is None:raise Rejection('invalid-border')
                    if name!=definition['name']:raise Rejection('bad-border-reference')
                    first,diag_a=anchor(key_a,xy_a,index,xy);last,diag_b=anchor(key_b,xy_b,index,xy);fact['diagnostics']={'start':diag_a,'end':diag_b}
                    if first is None or last is None:raise Rejection('ambiguous-anchor' if diag_a['exactMatches']>1 or diag_b['exactMatches']>1 else 'unmatched-anchor')
                    if first==last:raise Rejection('ambiguous-traversal')
                    step=1 if last>first else -1;amount=abs(last-first)+1;stats['path_indices']+=amount
                    if stats['path_indices']>MAX_PATH_INDICES:raise ValueError('frontier path index bound')
                    fact['path']={'fromIndex':first,'toIndex':last,'orientation':'forward' if step==1 else 'reverse','indices':list(range(first,last+step,step))}
                except Rejection as error:fact['reason']=str(error);reason=reason or str(error)
                record['frontiers'].append(fact)
        except Rejection as error:reason=str(error)
        if reason:
            if reason not in REASONS:raise ValueError('unexpected frontier refusal')
            for fact in record['frontiers']:
                if fact['path'] is not None:fact['path']=None;fact['reason']='boundary-incomplete'
            rejected.append({'reason':reason,'boundary':record})
        else:resolved.append(record)
    scan(text,boundary)
    if not stats['boundaries']:raise ValueError('no frontier instructions')
    stats['resolved']=len(resolved);stats['rejected']=len(rejected)
    result={'schema':1,'source':{'attributes':attributes,'sha256':None},'borders':borders,'borderRejected':border_rejected,'resolved':resolved,'rejected':rejected,'stats':stats}
    bounded_output(result)
    return result
