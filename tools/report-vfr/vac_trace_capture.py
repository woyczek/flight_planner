"""Bounded source-only capture of strokes and their associated dart heads.
READS: native commands of an explicitly supplied original PDF page.
WRITES: none; evidence for data/sia/vac/<ICAO>.json assembly.
"""
import math
from vac_trace_geometry import read as native_read,arrow_shape,MAX_OBJECTS,MAX_SOURCE_COMMANDS,MAX_ARROWS
from vac_track_geometry import Budget,distance,unit,dot,bbox

MAX_CAPTURE_WORK=500000


def read(objects,labels,text,**parameters):
    if not isinstance(objects,list) or len(objects)>MAX_OBJECTS:raise ValueError('VAC capture object bound')
    commands=0
    for obj in objects:
        if not isinstance(obj,dict) or not isinstance(obj.get('path',[]),(list,tuple)):raise ValueError('VAC capture source object')
        commands+=len(obj.get('path',[]))
        if commands>MAX_SOURCE_COMMANDS:raise ValueError('VAC capture source command bound')
    # Keep every source ref in the decoder's validation, but suppress filled
    # symbol interpretation for the first pass. Their strokes remain unchanged.
    strokes=[dict(o,non_stroking_color=None) for o in objects]
    result=native_read(strokes,labels,text,**parameters)
    budget=Budget(MAX_CAPTURE_WORK);segments=[]
    for f in result['fragments']:
        for a,z in zip(f['pdfXY'],f['pdfXY'][1:]):segments.append((a,z,bbox([a,z])))
    retained=[];examined=0
    for obj in objects:
        budget.charge();dart=arrow_shape(obj,parameters.get('ink','black'))
        if dart is None:continue
        examined+=1;tip,base,axis=dart;hit=False
        for a,z,b in segments:
            budget.charge()
            if not (b[0]-2<=base[0]<=b[2]+2 and b[1]-2<=base[1]<=b[3]+2):continue
            v=unit(a,z)
            if v and min(distance(tip,a,z),distance(base,a,z))<=1.5 and abs(dot(v,axis))>=math.cos(math.radians(15)):hit=True;break
        if hit:
            if len(retained)>=MAX_ARROWS:raise ValueError('native trace arrow bound')
            retained.append(obj['ref'])
    keep=set(retained)
    if keep:result=native_read([o if o.get('ref') in keep else s for o,s in zip(objects,strokes)],labels,text,**parameters)
    result['captureStats']={'examinedDarts':examined,'associatedDarts':len(keep),'ignoredDarts':examined-len(keep),'work':budget.work}
    return result
