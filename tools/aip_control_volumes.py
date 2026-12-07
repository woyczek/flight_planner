"""Pure exact-code control-cell facts from retained AIXM 4.5 snapshots.

GRC sequences are source instructions, not certified control polygons. FNT,
arcs/rhumb lines, missing and ambiguous boundaries never become straight rings.
"""
import datetime
import hashlib
import re
from collections import Counter
from decimal import Decimal
from aip_control_xml import scan
from aip_fact_encoding import encoded
from aip45_source import SourceBudget

MAX_VOLUMES, MAX_BOUNDARIES, MAX_VERTICES, MAX_VERTICES_PER_BOUNDARY = 1000, 2000, 20000, 4096
MAX_OUTPUT_CHARS = 16000000
CODE = re.compile(r'^[A-Z0-9]{2,32}$')
MID = re.compile(r'^[0-9]{1,12}$')
DMS = re.compile(r'^([0-9]{2,3})([0-9]{2})([0-9]{2}(?:[.][0-9]{1,6})?)([NSEW])$')
NUMBER = re.compile(r'^[+-]?[0-9]{1,8}(?:[.][0-9]{1,6})?$')
REASONS = ('bad-identity','duplicate-identity','bad-values','bad-reference','missing-boundary','unresolved-boundary','unsupported-datum','bad-coordinate','unsupported-field','resource-limit')
EDITION = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:[.][0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})$')
META_FIELDS = ('txtName','txtLocalType','codeClass','codeDistVerLower','valDistVerLower','uomDistVerLower','codeDistVerUpper','valDistVerUpper','uomDistVerUpper','codeDistVerMnm','valDistVerMnm','uomDistVerMnm','txtRmk')

class Rejection(ValueError):pass

def one(parent,tag,required=True):
    values=parent.findall(tag)
    if len(values)>1 or required and len(values)!=1:raise Rejection('bad-values')
    return values[0] if values else None

def scalar(parent,tag):
    node=one(parent,tag,False)
    if node is None:return None
    if list(node) or node.attrib:raise Rejection('bad-values')
    return (node.text or '').strip() or None

def identity(uid):
    if uid is None or set(uid.attrib)!={'mid'} or not MID.fullmatch(uid.get('mid','')) or {c.tag for c in uid}-{'codeType','codeId'}:raise Rejection('bad-identity')
    if (uid.text or '').strip() or any((c.tail or '').strip() for c in uid):raise Rejection('bad-values')
    code=scalar(uid,'codeId');kind=scalar(uid,'codeType')
    if not code or not CODE.fullmatch(code) or not kind:raise Rejection('bad-identity')
    return uid.get('mid'),kind,code

def position(value,latitude):
    m=DMS.fullmatch(value or '')
    if not m or len(m[1])!=(2 if latitude else 3) or m[4] not in ('NS' if latitude else 'EW'):raise Rejection('bad-coordinate')
    degree,minute,second=int(m[1]),int(m[2]),Decimal(m[3]);maximum=90 if latitude else 180
    if degree>maximum or minute>=60 or second>=60 or degree==maximum and (minute or second):raise Rejection('bad-coordinate')
    return value

def limit(fields,side):
    value=fields['valDistVer'+side];unit=fields['uomDistVer'+side];reference=fields['codeDistVer'+side]
    feet=None;unread=None
    if value is not None:
        if not NUMBER.fullmatch(value) or unit not in ('FT','M','FL'):raise Rejection('bad-values')
        elif reference not in ('MSL','STD','ALT','HEI') or unit=='FL' and reference!='STD':raise Rejection('bad-values')
        else:
            feet=float(Decimal(value)*{'FT':Decimal(1),'M':Decimal('3.280839895013123'),'FL':Decimal(100)}[unit])
            if not -2000<=feet<=100000 or reference=='HEI' and feet<0:raise Rejection('bad-values')
            if reference=='HEI':unread='ground-relative-reference'
    return {'value':value,'unit':unit,'reference':reference,'feet':feet,'unread':unread}

def read(text):
    budget=SourceBudget();raw=budget.raw
    metadata={};metadata_counts=Counter();errors={};boundaries={};selected_sources={};stats={k:0 for k in ('members','selected','boundaries','vertices','volumes','rejected')}
    def meta(element):
        if element.tag!='Ase':return
        uid=element.find('AseUid');mid=uid.get('mid') if uid is not None else None
        if mid:metadata_counts[mid]+=1
        kind=uid.findtext('codeType') if uid is not None else None
        selected=any(u.findtext('codeType') in ('SECTOR','NPZ','FRA') for u in element.findall('AseUid')) or any(v.text in ('FRA','NPZ') for v in element.findall('txtLocalType'))
        if not selected:return
        stats['selected']+=1
        if stats['selected']>MAX_VOLUMES:raise ValueError('control volume count bound')
        key=mid or 'unread-'+str(stats['selected'])
        selected_sources.setdefault(key,[]).append(raw(element))
        try:
            ident=identity(one(element,'AseUid'))
            if ident[1] not in ('SECTOR','NPZ','FRA','RAS'):raise Rejection('bad-identity')
            if (element.text or '').strip() or any((c.tail or '').strip() for c in element):raise Rejection('bad-values')
            if element.attrib or {c.tag for c in element}-set(META_FIELDS)-{'AseUid','Att'}:raise Rejection('unsupported-field')
            fields={k:scalar(element,k) for k in META_FIELDS}
            low,high=limit(fields,'Lower'),limit(fields,'Upper')
            bases={'MSL':'ALT','ALT':'ALT','STD':'STD','HEI':'HEI'}
            if low['feet'] is not None and high['feet'] is not None and bases[low['reference']]==bases[high['reference']] and low['feet']>high['feet']:raise Rejection('bad-values')
            hours=[]
            for entry in element.findall('Att'):
                # Preserve published codes and complete source instructions; no H24 default or evaluator.
                code=scalar(entry,'codeWorkHr')
                if code is not None and code not in ('H24','HJ','HN','HX','HO','NOTAM','TIMSH'):raise Rejection('bad-values')
                hours.append(raw(entry))
            metadata[key]={'mid':ident[0],'type':ident[1],'code':ident[2],'name':fields['txtName'],'lower':low,'upper':high,'activitySource':hours,'sourceValues':fields,'source':raw(element),'boundaries':[],'requiresReview':True,'unread':['boundary-accuracy-unqualified','activity-unqualified']}
        except Rejection as error:
            errors[key]=str(error);metadata[key]={'mid':mid,'type':kind,'code':uid.findtext('codeId') if uid is not None else None,'source':raw(element),'boundaries':[],'requiresReview':True}
    report=scan(text,meta);stats['members']=report['members'];attributes=report['attributes'];effective=attributes.get('effective')
    try:
        if not isinstance(effective,str) or not EDITION.fullmatch(effective) or int(effective[11:13])>23:raise ValueError()
        datetime.datetime.fromisoformat(effective)
    except (ValueError,TypeError):raise ValueError('invalid control source edition') from None
    if not metadata:raise ValueError('no control volumes')
    abd_ids=Counter()
    code_counts=Counter(v.get('code') for v in metadata.values() if v.get('code'))
    def boundary(element):
        if element.tag!='Abd':return
        uid=element.find('AbdUid/AseUid');mid=uid.get('mid') if uid is not None else None
        abd_id=element.find('AbdUid')
        if abd_id is not None and MID.fullmatch(abd_id.get('mid','')):abd_ids[abd_id.get('mid')]+=1
        if mid not in metadata:return
        stats['boundaries']+=1
        if stats['boundaries']>MAX_BOUNDARIES:raise ValueError('control boundary count bound')
        item={'id':None,'reference':raw(uid),'vertices':[]}
        issue=None
        try:
            if (element.text or '').strip() or any((c.tail or '').strip() for c in element):raise Rejection('bad-values')
            if element.attrib or {c.tag for c in element}-{'AbdUid','Avx'}:raise Rejection('unsupported-field')
            holder=one(element,'AbdUid');item['id']=holder.get('mid')
            if set(holder.attrib)!={'mid'} or not MID.fullmatch(item['id'] or '') or len(holder)!=1:raise Rejection('bad-reference')
            identity_tuple=identity(one(holder,'AseUid'));target=metadata[mid]
            if identity_tuple!=(target.get('mid'),target.get('type'),target.get('code')):raise Rejection('bad-reference')
            vertices=element.findall('Avx')
            if not 3<=len(vertices)<=MAX_VERTICES_PER_BOUNDARY:raise Rejection('resource-limit' if len(vertices)>MAX_VERTICES_PER_BOUNDARY else 'missing-boundary')
            for vertex in vertices:
                stats['vertices']+=1
                if stats['vertices']>MAX_VERTICES:raise ValueError('control vertex count bound')
                if (vertex.text or '').strip() or any((c.tail or '').strip() for c in vertex):raise Rejection('bad-values')
                fact={'instruction':scalar(vertex,'codeType'),'latitudeDms':scalar(vertex,'geoLat'),'longitudeDms':scalar(vertex,'geoLong'),'datum':scalar(vertex,'codeDatum'),'source':raw(vertex)}
                item['vertices'].append(fact)
                try:
                    position(fact['latitudeDms'],True);position(fact['longitudeDms'],False)
                    if fact['datum']!='WGE':raise Rejection('unsupported-datum')
                    if fact['instruction']!='GRC':raise Rejection('unresolved-boundary')
                    if vertex.attrib or {c.tag for c in vertex}-{'codeType','geoLat','geoLong','codeDatum','valCrc'}:raise Rejection('unsupported-field')
                except Rejection as error:issue=issue or str(error)
        except Rejection as error:issue=issue or str(error)
        if issue:item['unresolvedSource']=raw(element)
        boundaries.setdefault(mid,[]).append((item,issue))
    scan(text,boundary)
    volumes=[];rejected=[]
    for key,volume in metadata.items():
        reason=errors.get(key)
        pieces=boundaries.get(key,[]);volume['boundaries']=[p for p,error in pieces]
        if metadata_counts[key]>1 or code_counts[volume.get('code')]>1:reason='duplicate-identity'
        elif not pieces:reason=reason or 'missing-boundary'
        else:
            for piece,error in pieces:
                if abd_ids[piece['id']]>1:reason=reason or 'duplicate-identity'
                reason=reason or error
        if reason:
            if reason not in REASONS:raise ValueError('unexpected control refusal')
            rejected.append({'reason':reason,'volume':volume,'occurrences':selected_sources[key]})
        else:
            if len(pieces)>1:volume['unread'].append('boundary-partition-unqualified')
            volumes.append(volume)
    stats['volumes']=len(volumes);stats['rejected']=len(rejected)
    result={'schema':1,'source':{'attributes':attributes,'inputTextSha256':hashlib.sha256(text.encode('utf-8')).hexdigest()},'volumes':volumes,'rejected':rejected,'stats':stats}
    if len(encoded(result))>MAX_OUTPUT_CHARS:raise ValueError('control output bound')
    return result
