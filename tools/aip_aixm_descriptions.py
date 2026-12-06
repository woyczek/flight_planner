"""Pure AIXM route labels and point source descriptions; no joins or positions.

The shared scanner validates the entire message. Source code parts, nil reasons,
notes and accuracy context remain evidence, never operational route permission.
"""
import datetime
import re
import unicodedata
from collections import Counter
from aip_aixm_snapshot import scan, scalar, GML, XLINK, XSI
from aip_aixm_cells import UUID, cell, reference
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
REASONS = ('bad-identity', 'ambiguous-snapshot', 'bad-snapshot', 'bad-values', 'bad-reference', 'bad-note', 'unsupported-field', 'duplicate-uuid')
TIME = re.compile(r'^20[0-9]{2}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z?$')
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
    if not isinstance(value,str) or not TIME.fullmatch(value):return None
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
    budget=Budget(MAX_FACT_CHARS);candidates=[];stamps=set();seen=Counter()
    stats={key:0 for key in ('features','supported_features','unsupported_features','routes','points','rejected','notes_examined','translations_examined','scalar_slots_examined','location_parts_unread')}
    def tick(key,limit):
        stats[key]+=1
        if stats[key]>limit:raise ValueError('description cumulative bound')
    def source(owner,ns,key):
        tick('scalar_slots_examined',MAX_SCALARS)
        try:value=cell(owner,ns,key)
        except ValueError:raise _Bad('bad-values') from None
        nodes=owner.findall(ns+key)
        return {'present':bool(nodes),'nil':nodes[0].get(XSI+'nil','false') in ('true','1') if nodes else None,**value}
    def notes(owner,ns):
        values=owner.findall(ns+'annotation')
        if len(values)>MAX_NOTES_PER_OWNER:raise ValueError('description owner note bound')
        out=[]
        for holder in values:
            tick('notes_examined',MAX_NOTES);_complex(holder,{ns+'Note'})
            if len(holder)!=1:raise _Bad('bad-note')
            note=holder[0];_complex(note,{ns+'propertyName',ns+'purpose',ns+'translatedNote'})
            texts=[];translations=note.findall(ns+'translatedNote')
            if len(translations)>MAX_TRANSLATIONS_PER_NOTE:raise ValueError('description note translation bound')
            for wrapper in translations:
                tick('translations_examined',MAX_TRANSLATIONS);_complex(wrapper,{ns+'LinguisticNote'})
                if len(wrapper)!=1:raise _Bad('bad-note')
                item=wrapper[0];_complex(item,{ns+'lang',ns+'note'},(XML_LANG,'lang'))
                wording=_one(item,ns+'note')
                if list(wording) or set(wording.attrib)-{XML_LANG,'lang'}:raise _Bad('bad-note')
                languages={_text(v) for v in (wording.get('lang'),wording.get(XML_LANG),item.get('lang'),item.get(XML_LANG),source(item,ns,'lang')['value']) if v is not None}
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
            if len(places)!=1:raise _Bad('bad-values')
            holder=places[0];_complex(holder,{ns+'Point'})
            if len(holder)!=1:raise _Bad('bad-values')
            point=holder[0];_complex(point,{GML+'pos',ns+'horizontalAccuracy'},('srsName','srsDimension','axisLabels','uomLabels'))
            positions=point.findall(GML+'pos')
            if len(positions)>1:raise _Bad('bad-values')
            # This reader does not decode or qualify the position. The existing
            # point reader retains that job; context cannot supply a missing datum.
            stats['location_parts_unread']+=len(positions)
            location={'id':point.get(GML+'id'),'crs':_text(point.get('srsName'),256),'dimension':_text(point.get('srsDimension')),'axisLabels':_text(point.get('axisLabels')),'uomLabels':_text(point.get('uomLabels')),'horizontalAccuracy':source(point,ns,'horizontalAccuracy'),'positionRead':False}
        return scope,location
    def consume(ns,feature):
        if ns!=NS:raise ValueError('unsupported description namespace')
        kind=feature.tag[len(ns):] if feature.tag.startswith(ns) else ''
        identifiers=feature.findall(GML+'identifier')
        if len(identifiers)>MAX_IDENTIFIERS:raise ValueError('description identifier bound')
        uuids=[scalar(v).lower() for v in identifiers if scalar(v) and UUID.fullmatch(scalar(v))]
        for uuid in uuids:seen[uuid]+=1
        if kind not in FIELDS:stats['unsupported_features']+=1;return
        stats['supported_features']+=1;identity=uuids[0] if len(identifiers)==1 and len(uuids)==1 else None
        # Observe every stated supported-feature timestamp before any rejection.
        for part in feature.findall(ns+'timeSlice/'+ns+kind+'TimeSlice'):
            for entry in part.findall(GML+'validTime/'+GML+'TimeInstant/'+GML+'timePosition'):
                stamp=_time(scalar(entry))
                if stamp:stamps.add((stamp['value'],stamp['timezone']))
        if len(stamps)>1:raise ValueError('mixed description snapshots')
        fact=None;reason=None
        try:
            part,stamp=_context(feature,kind,ns)
            allowed={GML+'validTime',ns+'interpretation',ns+'featureLifetime',ns+'annotation'}|{ns+k for k in FIELDS[kind]}
            if kind=='DesignatedPoint':allowed|={ns+'location',ns+'airportHeliport'}
            _complex(part,allowed)
            fields={key:source(part,ns,key) for key in FIELDS[kind]}
            scope,location=point_context(part,ns) if kind=='DesignatedPoint' else (None,None)
            fact=budget.object({'id':feature.get(GML+'id'),'uuid':identity,'lifetime':_lifetime(part,ns),'sourceValues':fields,'notes':notes(part,ns),'scope':scope,'locationContext':location,'requiresReview':True})
        except _Bad as error:
            reason=str(error)
            if reason not in REASONS:raise
        candidates.append((kind,identity,uuids,fact,reason))
    stats['features']=scan(text,consume,max_chars=MAX_CHARS,max_nodes=MAX_NODES,max_depth=MAX_DEPTH,max_features=MAX_FEATURES)
    if not candidates:raise ValueError('no supported AIXM descriptions')
    routes=[];points=[];rejected=[]
    for kind,uuid,uuids,fact,reason in candidates:
        if any(seen[u]>1 for u in uuids):fact=None;reason='duplicate-uuid'
        if fact is None:rejected.append(budget.object({'feature':kind,'uuid':uuid,'uuidCandidates':uuids,'reason':reason}));stats['rejected']+=1
        elif kind=='Route':routes.append(fact);stats['routes']+=1
        else:points.append(fact);stats['points']+=1
    snapshot={'value':next(iter(stamps))[0],'timezone':next(iter(stamps))[1]} if stamps else None
    result=budget.finish(budget.object({'snapshot':snapshot,'routes':budget.array(routes),'points':budget.array(points),'rejected':budget.array(rejected),'stats':stats}))
    if len(encoded(result))>MAX_OUTPUT_CHARS:raise ValueError('description output bound')
    return result
