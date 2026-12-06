"""Pure AIXM route labels and point source descriptions; no joins or positions.

The shared scanner validates the entire message. Source code parts, nil reasons,
notes and accuracy context remain evidence, never operational route permission.
"""
import datetime
import math
import re
import unicodedata
from collections import Counter
from aip_aixm_snapshot import scan, scalar, GML, XLINK, XSI
from aip_aixm_cells import UUID, cell, reference, number
from aip_fact_budget import Budget, encoded

NS = '{http://www.aixm.aero/schema/5.1.1}'
MAX_CHARS, MAX_NODES, MAX_DEPTH, MAX_FEATURES = 32000000, 400000, 40, 20000
MAX_FACT_CHARS = MAX_OUTPUT_CHARS = 16000000
MAX_NOTES, MAX_TRANSLATIONS, MAX_SCALARS = 10000, 16000, 200000
MAX_NOTES_PER_OWNER, MAX_TRANSLATIONS_PER_NOTE = 64, 16
MAX_IDENTIFIERS = 4
ROUTE_FIELDS = ('designatorPrefix', 'designatorSecondLetter', 'designatorNumber', 'multipleIdentifier', 'locationDesignator', 'name', 'type', 'flightRule', 'internationalUse', 'militaryUse', 'militaryTrainingType')
POINT_FIELDS = ('designator', 'type', 'name')
FIELDS = {'Route': ROUTE_FIELDS, 'DesignatedPoint': POINT_FIELDS}
REASONS = ('bad-identity', 'ambiguous-snapshot', 'bad-snapshot', 'bad-values', 'bad-reference', 'bad-note', 'unsupported-field', 'duplicate-uuid', 'resource-limit', 'missing-position', 'unsupported-crs', 'bad-coordinate')
TIME = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z?$')
LANGUAGE = re.compile(r'^[A-Za-z]{3}$')
COORDINATE = re.compile(r'^[+-]?[0-9]{1,3}(?:[.][0-9]{1,12})?$')
CRS = ('urn:ogc:def:crs:EPSG::4326', 'EPSG:4326', 'http://www.opengis.net/def/crs/EPSG/0/4326')
IGNORED_ROUTE = ('availability', 'extension', 'routeFormed')
XML_LANG = '{http://www.w3.org/XML/1998/namespace}lang'

class _Bad(ValueError):
    pass


def _text(value, limit=128, multiline=False):
    if value is None:return None
    if not isinstance(value, str) or len(value)>limit or any(unicodedata.category(c) in ('Cf','Cs') or unicodedata.category(c)=='Cc' and not(multiline and c in '\n\r\t') for c in value):raise _Bad('bad-values')
    return value


def _complex(node, children=None, attrs=()):
    if set(node.attrib)-({GML+'id'}|set(attrs)) or children is not None and any(c.tag not in children for c in node):raise _Bad('unsupported-field')
    if (node.text or '').strip() or any((c.tail or '').strip() for c in node):raise _Bad('bad-values')


def _time(value):
    if not isinstance(value,str) or not TIME.fullmatch(value) or int(value[11:13])>23:return None
    try:datetime.datetime.fromisoformat(value.replace('Z','+00:00'))
    except ValueError:return None
    return {'value':value,'timezone':'Z' if value.endswith('Z') else None}


def _one(parent, tag):
    values=parent.findall(tag)
    if len(values)!=1:raise _Bad('bad-values')
    return values[0]


def _stamp(part):
    valid=_one(part,GML+'validTime');_complex(valid,{GML+'TimeInstant'})
    instant=_one(valid,GML+'TimeInstant');_complex(instant,{GML+'timePosition'})
    position=_one(instant,GML+'timePosition')
    if position.attrib:raise _Bad('bad-snapshot')
    value=_time(scalar(position))
    if value is None:raise _Bad('bad-snapshot')
    return value


def _context(feature, kind, ns):
    _complex(feature,{GML+'identifier',ns+'timeSlice'})
    ident=_one(feature,GML+'identifier')
    if set(ident.attrib)!={'codeSpace'} or ident.get('codeSpace')!='urn:uuid:' or not UUID.fullmatch(scalar(ident) or ''):raise _Bad('bad-identity')
    wrapper=_one(feature,ns+'timeSlice');_complex(wrapper,{ns+kind+'TimeSlice'})
    if len(wrapper)!=1:raise _Bad('ambiguous-snapshot')
    part=wrapper[0];_complex(part)
    if part.tag!=ns+kind+'TimeSlice':raise _Bad('ambiguous-snapshot')
    interpretation=_one(part,ns+'interpretation')
    if interpretation.attrib or scalar(interpretation)!='SNAPSHOT':raise _Bad('bad-snapshot')
    return part,_stamp(part)


def _lifetime(part,ns):
    holders=part.findall(ns+'featureLifetime')
    if not holders:return None
    if len(holders)!=1:raise _Bad('bad-values')
    holder=holders[0];_complex(holder,{GML+'TimePeriod'})
    if len(holder)!=1:raise _Bad('bad-values')
    period=holder[0];_complex(period,{GML+'beginPosition',GML+'endPosition'})
    out={}
    for key in ('beginPosition','endPosition'):
        item=_one(period,GML+key)
        if list(item) or set(item.attrib)-{'indeterminatePosition'}:raise _Bad('bad-values')
        value=(item.text or '').strip();qualifier=_text(item.get('indeterminatePosition'))
        if value and (_time(value) is None or qualifier is not None) or not value and qualifier is None:raise _Bad('bad-values')
        out[key]={'value':value or None,'indeterminate':qualifier}
    return out


def read(text):
    """Return source facts only; neither a route-code composer nor a base writer."""
    budget=Budget(MAX_FACT_CHARS);candidates=[];stamps=set();seen=Counter();accepted_stamps={}
    stats={key:0 for key in ('ignored_route_parts', 'features','supported_features','unsupported_features','routes','points','rejected','notes_examined','translations_examined','scalar_slots_examined','location_parts_unread')}
    def tick(key,limit):
        stats[key]+=1
        if stats[key]>limit:raise _Bad('resource-limit')
    def source(owner,ns,key):
        tick('scalar_slots_examined',MAX_SCALARS)
        try:value=cell(owner,ns,key)
        except ValueError:raise _Bad('bad-values') from None
        nodes=owner.findall(ns+key)
        return {'present':bool(nodes),'nil':nodes[0].get(XSI+'nil','false') in ('true','1') if nodes else None,**value}
    def notes(owner,ns):
        values=owner.findall(ns+'annotation')
        if len(values)>MAX_NOTES_PER_OWNER:raise _Bad('resource-limit')
        out=[]
        for holder in values:
            tick('notes_examined',MAX_NOTES);_complex(holder,{ns+'Note'})
            if len(holder)!=1:raise _Bad('bad-note')
            note=holder[0];_complex(note,{ns+'propertyName',ns+'purpose',ns+'translatedNote'})
            texts=[];translations=note.findall(ns+'translatedNote')
            if len(translations)>MAX_TRANSLATIONS_PER_NOTE:raise _Bad('resource-limit')
            for wrapper in translations:
                tick('translations_examined',MAX_TRANSLATIONS);_complex(wrapper,{ns+'LinguisticNote'})
                if len(wrapper)!=1:raise _Bad('bad-note')
                item=wrapper[0];_complex(item,{ns+'lang',ns+'note'},(XML_LANG,'lang'))
                wording=_one(item,ns+'note')
                if list(wording) or set(wording.attrib)-{XML_LANG,'lang'}:raise _Bad('bad-note')
                languages={_text(v) for v in (wording.get('lang'),wording.get(XML_LANG),item.get('lang'),item.get(XML_LANG),source(item,ns,'lang')['value']) if v is not None}
                if any(not LANGUAGE.fullmatch(v) for v in languages):raise _Bad('bad-note')
                languages={v.lower() for v in languages}
                if len(languages)>1:raise _Bad('bad-note')
                texts.append(budget.object({'id':item.get(GML+'id'),'lang':next(iter(languages),None),'text':_text(wording.text or '',4000,True)}))
            out.append(budget.object({'id':note.get(GML+'id'),'propertyName':source(note,ns,'propertyName'),'purpose':source(note,ns,'purpose'),'texts':budget.array(texts)}))
        return budget.array(out)
    def point_context(part,ns):
        links=part.findall(ns+'airportHeliport');scope=None
        if links:
            if len(links)!=1 or reference(links[0]) is None:raise _Bad('bad-reference')
            scope={'uuid':reference(links[0]),'title':_text(links[0].get(XLINK+'title'),256)}
        places=part.findall(ns+'location');location=None
        if places:
            if len(places)!=1:raise _Bad('missing-position')
            holder=places[0];_complex(holder,{ns+'Point'})
            if len(holder)!=1:raise _Bad('bad-values')
            point=holder[0];_complex(point,{GML+'pos',ns+'horizontalAccuracy'},('srsName','srsDimension','axisLabels','uomLabels'))
            positions=point.findall(GML+'pos')
            if len(positions)!=1:raise _Bad('missing-position')
            pos=positions[0]
            if list(pos) or set(pos.attrib)-{'srsName','srsDimension','axisLabels','uomLabels'}:raise _Bad('bad-coordinate')
            if any(e.get('srsDimension','2')!='2' or e.get('axisLabels') not in (None,'Lat Long','latitude longitude') or e.get('uomLabels') not in (None,'deg deg') for e in (point,pos)):raise _Bad('unsupported-crs')
            refs={e.get('srsName') for e in (point,pos) if e.get('srsName') is not None}
            if not refs or not refs.issubset(CRS):raise _Bad('unsupported-crs')
            values=(scalar(pos) or '').split()
            if len(values)!=2 or any(not COORDINATE.fullmatch(v) for v in values):raise _Bad('bad-coordinate')
            lat,lon=map(float,values)
            if not -90<=lat<=90 or not -180<=lon<=180:raise _Bad('bad-coordinate')
            # This reader does not decode or qualify the position. The existing
            # point reader retains that job; context cannot supply a missing datum.
            stats['location_parts_unread']+=len(positions)
            location={'id':point.get(GML+'id'),'crs':_text(point.get('srsName'),256),'dimension':_text(point.get('srsDimension')),'axisLabels':_text(point.get('axisLabels')),'uomLabels':_text(point.get('uomLabels')),'horizontalAccuracy':source(point,ns,'horizontalAccuracy'),'positionRead':False}
        if location is None:raise _Bad('missing-position')
        accuracy=location['horizontalAccuracy']
        if accuracy['value'] is not None:
            numeric=number(accuracy)
            if numeric is None or not math.isfinite(numeric) or not 0<=numeric<=100000 or accuracy['uom'] not in ('M','KM','FT'):raise _Bad('bad-values')
        return scope,location
    def consume(ns,feature):
        kind=feature.tag[len(ns):] if feature.tag.startswith(ns) else ''
        identifiers=feature.findall(GML+'identifier')
        uuids=[scalar(v).lower() for v in identifiers if scalar(v) and UUID.fullmatch(scalar(v))]
        for uuid in uuids:seen[uuid]+=1
        if kind not in FIELDS:stats['unsupported_features']+=1;return
        stats['supported_features']+=1;identity=uuids[0] if len(identifiers)==1 and len(uuids)==1 else None
        fact=None;reason=None
        try:
            if len(identifiers)>MAX_IDENTIFIERS:raise _Bad('resource-limit')
            part,stamp=_context(feature,kind,ns)
            allowed={GML+'validTime',ns+'interpretation',ns+'featureLifetime',ns+'annotation'}|{ns+k for k in FIELDS[kind]}
            if kind=='DesignatedPoint':allowed|={ns+'location',ns+'airportHeliport'}
            else:
                allowed|={ns+k for k in IGNORED_ROUTE}
                stats['ignored_route_parts']+=sum(len(part.findall(ns+k)) for k in IGNORED_ROUTE)
            _complex(part,allowed)
            fields={key:source(part,ns,key) for key in FIELDS[kind]}
            scope,location=point_context(part,ns) if kind=='DesignatedPoint' else (None,None)
            fact=budget.object({'id':feature.get(GML+'id'),'uuid':identity,'snapshot':stamp,'lifetime':_lifetime(part,ns),'sourceValues':fields,'notes':notes(part,ns),'scope':scope,'locationContext':location,'requiresReview':True})
        except _Bad as error:
            reason=str(error)
            if reason not in REASONS:raise
        if fact is not None:accepted_stamps[id(fact)]=stamp
        candidates.append((kind,identity,uuids[:MAX_IDENTIFIERS],fact,reason))
    stats['features']=scan(text,consume,max_chars=MAX_CHARS,max_nodes=MAX_NODES,max_depth=MAX_DEPTH,max_features=MAX_FEATURES)
    if not candidates:raise ValueError('no supported AIXM descriptions')
    routes=[];points=[];rejected=[]
    for kind,uuid,uuids,fact,reason in candidates:
        if any(seen[u]>1 for u in uuids):fact=None;reason='duplicate-uuid'
        if fact is None:rejected.append(budget.object({'feature':kind,'uuid':uuid,'uuidCandidates':uuids,'reason':reason}));stats['rejected']+=1
        elif kind=='Route':routes.append(fact);stats['routes']+=1
        else:points.append(fact);stats['points']+=1
    stamps=set()
    for kind,uuid,uuids,fact,reason in candidates:
        if fact is not None and not any(seen[u]>1 for u in uuids):
            stamp=accepted_stamps[id(fact)];stamps.add((stamp['value'],stamp['timezone']))
    snapshot={'value':next(iter(stamps))[0],'timezone':next(iter(stamps))[1]} if len(stamps)==1 else None
    result=budget.finish(budget.object({'snapshot':snapshot,'routes':budget.array(routes),'points':budget.array(points),'rejected':budget.array(rejected),'stats':stats}))
    if len(encoded(result))>MAX_OUTPUT_CHARS:raise ValueError('description output bound')
    return result
