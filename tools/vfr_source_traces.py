"""Pure source-vector to VFR-geometry component; no source acquisition or country rule.

A chart family supplies explicit trace selections and published point bindings.
This component never classifies an arbitrary line or joins points by proximity.
"""
import json
import math
import re
from vfr_circuit_vectors import _validate, _segments
from proc_geometry import bearing_nm
MAX_INPUT_CHARS=4000000
MAX_OUTPUT_CHARS=1000000
MAX_POINTS=300
MAX_ROUTES=400
MAX_GEOMETRY=2000
MAX_SELECTIONS=64
MAX_SAMPLES=20000
ANCHOR_PDF_PT=2
_CODE=re.compile(r'[A-Z0-9][A-Z0-9-]{0,23}$')
def _n(value,lo,hi):return type(value) in (int,float) and lo<=value<=hi and math.isfinite(value)
def _dump(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def read(native,point_bindings,selections,calibration):
    try:
        size=len(_dump([native,point_bindings,selections,calibration]))
    except (TypeError,ValueError,RecursionError):raise ValueError('invalid VFR trace input') from None
    if size>MAX_INPUT_CHARS:raise ValueError('VFR trace input bound')
    try:page_size,paths,labels=_validate(native)
    except (TypeError,KeyError,OverflowError):raise ValueError('invalid native VFR vectors') from None
    if not isinstance(point_bindings,list) or len(point_bindings)>MAX_POINTS:raise ValueError('VFR point bound or type')
    if not isinstance(selections,list) or len(selections)>MAX_SELECTIONS:raise ValueError('VFR trace selection bound or type')
    if not isinstance(calibration,dict) or calibration.get('datum')!='WGS84' or not isinstance(calibration.get('reference'),str) or not 1<=len(calibration['reference'])<=200:raise ValueError('qualified VFR calibration required')
    units=calibration.get('coordinateUnits')
    if units not in ('PDF points, origin bottom-left','PDF points, origin top-left'):raise ValueError('unsupported VFR calibration units')
    axes=[]
    for key,limit,dimension in [('longitude',180,page_size[0]),('latitude',90,page_size[1])]:
        axis=calibration.get(key)
        if not isinstance(axis,list) or len(axis)!=4 or not all(_n(axis[i],-limit,limit) if i in (1,3) else _n(axis[i],0,dimension) for i in range(4)) or axis[0]==axis[2] or axis[1]==axis[3]:raise ValueError('invalid VFR calibration axis')
        axes.append(axis)
    def projected(xy):
        xy=[xy[0],page_size[1]-xy[1]] if units.endswith('top-left') else xy
        result=[]
        for value,axis,limit in zip(xy,axes,(180,90)):
            if not min(axis[0],axis[2])<=value<=max(axis[0],axis[2]):raise ValueError('VFR trace outside calibration controls')
            v=axis[1]+(value-axis[0])*(axis[3]-axis[1])/(axis[2]-axis[0])
            if not _n(v,-limit,limit):raise ValueError('invalid VFR projected coordinate')
            result.append(v)
        return result
    out={'points':[],'routes':[],'warnings':[]};used=len(_dump(out));bindings=[];codes=set()
    def append(key,value):
        nonlocal used
        if key=='points' and len(out[key])>=MAX_POINTS:raise ValueError('VFR returned point bound')
        if key=='routes' and len(out[key])>=MAX_ROUTES:raise ValueError('VFR returned route bound')
        used+=len(_dump(value))+bool(out[key])
        if used>MAX_OUTPUT_CHARS:raise ValueError('VFR trace output bound')
        out[key].append(value)
    def warn(value):append('warnings',value)
    for point in point_bindings:
        if not isinstance(point,dict) or point.get('role')!='reporting_point' or point.get('origin')!='published':raise ValueError('published reporting point binding required')
        code=point.get('code');xy=point.get('pdfXY');coord=point.get('coordinates')
        if not isinstance(code,str) or not _CODE.fullmatch(code) or code=='AD' or code in codes:raise ValueError('ambiguous VFR reporting point identity')
        if not isinstance(xy,list) or len(xy)!=2 or not all(_n(xy[i],0,page_size[i]) for i in (0,1)):raise ValueError('invalid VFR point source position')
        if not isinstance(coord,list) or len(coord)!=2 or not _n(coord[0],-180,180) or not _n(coord[1],-90,90):raise ValueError('invalid published VFR point coordinates')
        estimate=projected(xy);_,nm=bearing_nm((coord[1],coord[0]),(estimate[1],estimate[0]))
        if nm>.25:raise ValueError('VFR calibration conflicts with published reporting point')
        codes.add(code);bindings.append((code,xy))
        append('points',{'code':code,'coordinates':coord[:],'role':'reporting_point','origin':'published'})
    by_id={path['object']:path for path in paths};seen=set();samples=0
    for selection in selections:
        if not isinstance(selection,dict) or set(selection)!={'object','reference','role'} or selection.get('role')!='published-vfr-trace':raise ValueError('invalid VFR selection shape')
        ident=selection['object'];reference=selection['reference']
        if type(ident) is not int or not 0<=ident<=1000000000 or ident in seen or ident not in by_id:raise ValueError('unknown or duplicate VFR trace object')
        if not isinstance(reference,str) or not 1<=len(reference)<=200:raise ValueError('VFR source selection reference required')
        seen.add(ident);path=by_id[ident]
        if not path['stroke']:raise ValueError('VFR selected object is not a stroked trace')
        for index,segment in enumerate(_segments(path['commands'],.25)):
            if len(segment)<2:warn('VFR trace object '+str(ident)+' has an empty subpath');continue
            if len(segment)>MAX_GEOMETRY:raise ValueError('VFR per-route geometry bound')
            samples+=len(segment)
            if samples>MAX_SAMPLES:raise ValueError('VFR total trace sample bound')
            coords=[projected(xy) for xy in segment];anchors=[]
            for xy in (segment[0],segment[-1]):
                matches=[code for code,point in bindings if math.dist(xy,point)<=ANCHOR_PDF_PT]
                if len(matches)>1:raise ValueError('ambiguous VFR trace endpoint')
                anchors.append(matches[0] if matches else None)
            if not any(anchors):warn('VFR trace object '+str(ident)+' subpath '+str(index)+' has no reporting point anchor');continue
            for end in (0,1):
                if anchors[end] is not None:continue
                code='VTX-'+str(ident)+'-'+str(index)+'-'+str(end)
                if len(code)>24 or code in codes:raise ValueError('VFR source vertex identity collision')
                codes.add(code);anchors[end]=code
                append('points',{'code':code,'coordinates':coords[0 if end==0 else -1],'role':'intermediate_waypoint','origin':'pdf_vector','accuracyM':None})
            append('routes',{'key':'VFR-TRACE-'+str(ident)+'-'+str(index),'pointCodes':anchors,'direction':'unknown','runways':None,'conditions':None,'geometry':{'type':'LineString','coordinates':coords},'geometryPartial':True,'geometryOmission':'georeferencing and operational interpretation require review','sourceText':reference})
    if not out['routes']:warn('no anchored VFR source trace read; points alone do not prove route coverage')
    if out['routes']:warn('VFR source traces are candidates; direction, altitudes, conditions and completeness remain unqualified')
    return out
