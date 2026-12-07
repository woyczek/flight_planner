"""Pure AIXM 4.5 printed route legs and exact source endpoint resolution.

No computed distance substitutes for a printed NM value. No inferred direction,
conditional permission, source acquisition, file writer or engine adapter.
"""
import datetime
import hashlib
import math
import re
from collections import Counter
from decimal import Decimal, localcontext
from aip_control_xml import scan
from aip_fact_encoding import encoded,measure
from aip45_source import SourceBudget

MAX_PART_SEGMENTS = 256
MAX_DEFINITIONS, MAX_SEGMENTS, MAX_OUTPUT_CHARS = 20000, 5000, 16000000
MID = re.compile(r'^[0-9]{1,12}$')
ID = re.compile(r'^[A-Z0-9]{1,8}$')
ROUTE = re.compile(r'^[A-Z]{1,2}[0-9]{1,4}[A-Z]?$')
DMS = re.compile(r'^([0-9]{2,3})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,6})?)([NSEW])$')
NUMBER = re.compile(r'^[+-]?[0-9]{1,8}(?:[.][0-9]{1,6})?$')
EDITION = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:[.][0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})$')
KINDS = ('Dpn','Vor','Dme','Ndb')
FIELDS = ('codeType','codeRnp','codeLvl','valDistVerUpper','uomDistVerUpper','codeDistVerUpper','valDistVerLower','uomDistVerLower','codeDistVerLower','codeRepAtcStart','codeRepAtcEnd','valTrueTrack','valMagTrack','valReversTrueTrack','valReversMagTrack','valLen','uomDist','txtRmk','valWid','uomWid','codeTypePath','codeClassAcft','codeTypeFltRule')
REASONS = ('bad-identity','bad-reference','duplicate-definition','missing-definition','unsupported-datum','bad-coordinate','bad-values','unsupported-path','distance-mismatch','duplicate-segment','unsupported-field')

class Rejection(ValueError):pass

def one(parent,tag):
    found=parent.findall(tag)
    if len(found)!=1:raise Rejection('bad-identity')
    return found[0]

def value(parent,tag):
    found=parent.findall(tag)
    if not found:return None
    if len(found)!=1 or list(found[0]) or found[0].attrib:raise Rejection('bad-values')
    return (found[0].text or '').strip() or None

def mid(uid):
    if set(uid.attrib)!={'mid'} or not MID.fullmatch(uid.get('mid','')):raise Rejection('bad-identity')
    return uid.get('mid')

def coordinate(raw,latitude):
    m=DMS.fullmatch(raw or '')
    if not m or len(m[1])!=(2 if latitude else 3) or m[4] not in ('NS' if latitude else 'EW'):raise Rejection('bad-coordinate')
    degree,minute,seconds=int(m[1]),int(m[2]),Decimal(m[3]);maximum=90 if latitude else 180
    if degree>maximum or minute>=60 or seconds>=60 or degree==maximum and (minute or seconds):raise Rejection('bad-coordinate')
    exact=(Decimal(degree*3600+minute*60)+seconds)/Decimal(3600)*(-1 if m[4] in 'SW' else 1)
    displayed=exact.quantize(Decimal('0.000001'))
    return float(exact),(Decimal(raw[:-1]),m[4]),(float(displayed),displayed!=exact)

def point(uid,kind,datum):
    if {c.tag for c in uid}-{'codeId','geoLat','geoLong'}:raise Rejection('bad-identity')
    ident=value(uid,'codeId')
    if not ident or not ID.fullmatch(ident):raise Rejection('bad-identity')
    latitude=value(uid,'geoLat');longitude=value(uid,'geoLong');lat,keylat,show_lat=coordinate(latitude,True);lon,keylon,show_lon=coordinate(longitude,False)
    if datum!='WGE':raise Rejection('unsupported-datum')
    return {'kind':kind,'mid':mid(uid),'id':ident,'latitudeDms':latitude,'longitudeDms':longitude,'lat':show_lat[0],'lon':show_lon[0],'positionRounded':show_lat[1] or show_lon[1],'datum':'WGS84'},(ident,keylat,keylon),(lat,lon)

def distance(a,b):
    p,q=math.radians(a[0]),math.radians(b[0]);h=math.sin((q-p)/2)**2+math.cos(p)*math.cos(q)*math.sin(math.radians(b[1]-a[1])/2)**2
    return 3440.065*2*math.asin(math.sqrt(max(0,min(1,h))))

def vertical(fields,side):
    number,unit,reference=(fields[k+side] for k in ('valDistVer','uomDistVer','codeDistVer'));feet=None;unread=None
    if number is not None:
        if not NUMBER.fullmatch(number) or unit not in ('FT','M','FL'):unread='unread-value-or-unit'
        elif reference not in ('STD','MSL') or unit=='FL' and reference!='STD':unread='unqualified-reference'
        else:
            feet=float(Decimal(number)*{'FT':Decimal(1),'M':Decimal('3.280839895013123'),'FL':Decimal(100)}[unit])
            if not -2000<=feet<=100000:raise Rejection('bad-values')
    return {'value':number,'unit':unit,'reference':reference,'feet':feet,'unread':unread}

def read_bytes(body, *, offset=None, limit=MAX_PART_SEGMENTS):
    if not isinstance(body,bytes) or not 0<len(body)<=64000000:raise ValueError('route byte input bound')
    text=body.decode('utf-8-sig','strict')
    result=read(text) if offset is None else read_part(text,offset=offset,limit=limit)
    result['source']['sha256']=hashlib.sha256(body).hexdigest();measure(result,MAX_OUTPUT_CHARS);return result

def read(text):
    with localcontext() as context:
        context.prec=64
        return _read(text,None)

def read_part(text, *, offset=0, limit=MAX_PART_SEGMENTS):
    if type(offset)is not int or not 0<=offset<=MAX_SEGMENTS or type(limit)is not int or not 1<=limit<=MAX_PART_SEGMENTS:raise ValueError('invalid route part window')
    with localcontext() as context:
        context.prec=64
        return _read(text,(offset,limit))

def _read(text,window):
    budget=SourceBudget();source=budget.raw
    definitions={};counts=Counter();stats={k:0 for k in ('members','definitions','segment_occurrences','selected_segments','segments','rejected')}
    def collect(element):
        kind=element.tag
        if kind not in KINDS+('Rte',):return
        stats['definitions']+=1
        if stats['definitions']>MAX_DEFINITIONS:raise ValueError('route definition count bound')
        uids=element.findall(kind+'Uid');uid=uids[0] if len(uids)==1 else None;identifier=uid.get('mid') if uid is not None else None
        for occurrence in uids:
            if occurrence.get('mid'):counts[(kind,occurrence.get('mid'))]+=1
        if not identifier:return
        try:
            mid(uid)
            if kind=='Rte':
                name=value(uid,'txtDesig');location=value(uid,'txtLocDesig')
                if {c.tag for c in uid}-{'txtDesig','txtLocDesig'} or not name or not ROUTE.fullmatch(name):raise Rejection('bad-identity')
                record={'mid':identifier,'name':name,'location':location,'source':source(element)};match=(name,location);precise=None
            else:
                record,match,precise=point(uid,kind,value(element,'codeDatum'));record['source']=source(element)
            definitions[(kind,identifier)]=(record,match,precise,None)
        except Rejection as error:definitions[(kind,identifier)]=(None,None,None,str(error))
    report=scan(text,collect);stats['members']=report['members'];attributes=report['attributes'];effective=attributes.get('effective')
    try:
        if not isinstance(effective,str) or not EDITION.fullmatch(effective) or int(effective[11:13])>23:raise ValueError()
        datetime.datetime.fromisoformat(effective)
    except (ValueError,TypeError):raise ValueError('invalid route source edition') from None
    segments=[];rejected=[];segment_counts=Counter();candidates=[]
    def resolve(kind,identifier):
        if counts[(kind,identifier)]>1:raise Rejection('duplicate-definition')
        record=definitions.get((kind,identifier))
        if record is None:raise Rejection('missing-definition')
        if record[3]:raise Rejection(record[3])
        return record
    def endpoint(uid,ending):
        found=[c for c in uid if c.tag in {kind+'Uid'+ending for kind in KINDS}]
        if len(found)!=1:raise Rejection('bad-reference')
        reference=found[0];kind=reference.tag[:-len('Uid'+ending)];identifier=mid(reference);record,match,precise,error=resolve(kind,identifier)
        check,other,unused=point(reference,kind,'WGE')
        if match!=other:raise Rejection('bad-reference')
        return record,precise
    def leg(element):
        if element.tag!='Rsg':return
        stats['segment_occurrences']+=1
        if stats['segment_occurrences']>MAX_SEGMENTS:raise ValueError('route segment count bound')
        original=source(element);identifier=None;record=None;reason=None
        for occurrence in element.findall('RsgUid'):
            if MID.fullmatch(occurrence.get('mid','')):segment_counts[occurrence.get('mid')]+=1
        if window is not None and not window[0]<=stats['segment_occurrences']-1<window[0]+window[1]:return
        stats['selected_segments']+=1
        try:
            uid=one(element,'RsgUid');identifier=mid(uid)
            if element.attrib or {c.tag for c in element}-set(FIELDS)-{'RsgUid'}:raise Rejection('unsupported-field')
            if {c.tag for c in uid}-{'RteUid'}-{kind+'Uid'+ending for kind in KINDS for ending in ('Sta','End')}:raise Rejection('bad-reference')
            if (element.text or '').strip() or any((c.tail or '').strip() for c in element) or (uid.text or '').strip() or any((c.tail or '').strip() for c in uid):raise Rejection('bad-values')
            rte=one(uid,'RteUid')
            if {c.tag for c in rte}-{'txtDesig','txtLocDesig'}:raise Rejection('bad-reference')
            route,route_match,unused,error=resolve('Rte',mid(rte))
            if (value(rte,'txtDesig'),value(rte,'txtLocDesig'))!=route_match:raise Rejection('bad-reference')
            start,precise_start=endpoint(uid,'Sta');end,precise_end=endpoint(uid,'End');fields={k:value(element,k) for k in FIELDS}
            if fields['codeTypePath'] not in (None,'GRC'):raise Rejection('unsupported-path')
            printed=fields['valLen']
            if fields['uomDist']!='NM' or not printed or not NUMBER.fullmatch(printed) or not 0<float(printed)<=20000:raise Rejection('bad-values')
            nm=float(printed);computed=distance(precise_start,precise_end)
            if abs(computed-nm)>max(0.25,0.02*nm):raise Rejection('distance-mismatch')
            lower,upper=vertical(fields,'Lower'),vertical(fields,'Upper')
            if lower['feet'] is not None and upper['feet'] is not None and lower['feet']>upper['feet']:raise Rejection('bad-values')
            tracks={}
            for k in ('valTrueTrack','valMagTrack','valReversTrueTrack','valReversMagTrack'):
                v=fields[k]
                if v is not None and (not NUMBER.fullmatch(v) or not 0<=Decimal(v)<=360):raise Rejection('bad-values')
                tracks[k]=float(v) if v is not None else None
            record={'mid':identifier,'route':route,'a':start,'b':end,'nm':nm,'tracks':tracks,'lower':lower,'upper':upper,'direction':None,
                    'sourceValues':fields,'source':original,'requiresReview':True,'unread':['direction-unpublished','conditions-uninterpreted']}
        except Rejection as error:
            reason=str(error)
            if reason not in REASONS:raise
        candidates.append((identifier,record,reason,original))
    scan(text,leg)
    if not stats['segment_occurrences']:raise ValueError('no source route segments')
    if window is not None and window[0]>stats['segment_occurrences']:raise ValueError('route offset beyond source')
    for identifier,record,reason,original in candidates:
        if identifier is not None and segment_counts[identifier]>1:record=None;reason='duplicate-segment'
        if record is None:rejected.append({'mid':identifier,'reason':reason,'source':original})
        else:segments.append(record)
    stats['segments']=len(segments);stats['rejected']=len(rejected)
    result={'schema':1,'source':{'attributes':attributes,'sha256':None},'segments':segments,'rejected':rejected,'stats':stats}
    if window is not None:
        offset,maximum=window;following=offset+maximum
        result['part']={'offset':offset,'limit':maximum,'totalSegments':stats['segment_occurrences'],'nextOffset':following if following<stats['segment_occurrences'] else None}
    measure(result,MAX_OUTPUT_CHARS)
    return result
