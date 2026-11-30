"""Chart work queue and independent plan/profile calibrations (no PDF library)."""
import math

FAMILIES=('IAC','SID','STAR','VAC','VACH')


def family(kind,chart=None):
    chart=chart or {}
    value=chart.get('family') or chart.get('source',{}).get('family') or kind.split('-',1)[0]
    return value if value in FAMILIES else 'OTHER'


def _number(value,low,high):
    return type(value) in (int,float) and math.isfinite(value) and low<=value<=high


def _bounds(value,page):
    if not isinstance(value,list) or len(value)!=4 or not all(_number(x,0,4000) for x in value):raise ValueError('invalid panel bounds')
    x0,y0,x1,y1=value
    if not 0<=x0<x1<=page['widthPt'] or not 0<=y0<y1<=page['heightPt'] or min(x1-x0,y1-y0)<10:raise ValueError('panel outside PDF or too small')
    return list(value)


def _references(items,bounds,limits):
    if items is None:return None
    if not isinstance(items,list) or len(items)!=4:raise ValueError('four calibration references required')
    clean=[]
    for item,(low,high) in zip(items,limits):
        if item is None:
            clean.append(None);continue
        if not isinstance(item,dict) or item.get('value') is not None and not _number(item['value'],low,high):raise ValueError('invalid calibration value')
        xy=item.get('pdfXY')
        if xy is not None:
            if not isinstance(xy,list) or len(xy)!=2 or not all(_number(v,0,4000) for v in xy):raise ValueError('invalid calibration reference')
            if not bounds[0]<=xy[0]<=bounds[2] or not bounds[1]<=xy[1]<=bounds[3]:raise ValueError('reference outside its panel')
        clean.append({'pdfXY':list(xy) if xy else None,'value':item.get('value')})
    for first,axis in ((0,0),(2,1)):
        a,b=clean[first:first+2]
        if a and b and a['pdfXY'] and b['pdfXY'] and a['value'] is not None and b['value'] is not None:
            if abs(a['pdfXY'][axis]-b['pdfXY'][axis])<5 or a['value']==b['value']:raise ValueError('calibration references must span two distinct ticks')
    return clean


def ready(references):
    if not isinstance(references,list) or len(references)!=4 or not all(isinstance(r,dict) and isinstance(r.get('pdfXY'),list) and len(r['pdfXY'])==2 and all(_number(x,-4000,4000) for x in r['pdfXY']) and _number(r.get('value'),-100000,100000) for r in references):return False
    a,b,c,d=references
    return abs(a['pdfXY'][0]-b['pdfXY'][0])>=5 and abs(c['pdfXY'][1]-d['pdfXY'][1])>=5 and a['value']!=b['value'] and c['value']!=d['value']


def clean_pages(base,payload):
    rows=payload.get('pages',[])
    if not isinstance(rows,list) or len(rows)>200:raise ValueError('too many chart work pages')
    result=[];seen=set()
    for row in rows:
        if not isinstance(row,dict):raise ValueError('invalid chart work page')
        kind=row.get('chartKind');chart=base['vac']['charts'].get(kind)
        if not chart or row.get('sourceSha256')!=chart['source']['sha256']:raise ValueError('stale calibration source')
        page=next((p for p in chart.get('pages',[]) if type(row.get('page')) is int and p['pdfPage']==row['page']),None)
        if not page or row.get('detectorSignature')!=page.get('detectorSignature'):raise ValueError('stale calibration page or detector')
        key=(kind,row['page'])
        if key in seen:raise ValueError('duplicate chart work page')
        seen.add(key)
        plan=None;profile=None
        if row.get('plan') is not None:
            value=row['plan']
            if not isinstance(value,dict):raise ValueError('invalid plan')
            if value.get('present',True) is False:
                if value.get('boundsPdf') or value.get('references'):raise ValueError('absent plan cannot have calibration references')
                plan={'present':False}
            else:
                if value.get('present',True) is not True:raise ValueError('invalid plan presence')
                if value.get('boundsPdf') is None:
                    if value.get('references'):raise ValueError('plan references require bounds')
                    plan={'present':True}
                else:
                    bounds=_bounds(value.get('boundsPdf'),page)
                    refs=_references(value.get('references'),bounds,[(-180,180)]*2+[(-85,85)]*2)
                    plan={'boundsPdf':bounds,'references':refs}
        if row.get('profile') is not None:
            value=row['profile']
            if not isinstance(value,dict) or value.get('present') is not None and type(value.get('present')) is not bool:raise ValueError('invalid profile presence')
            profile={'present':value.get('present')}
            if value.get('boundsPdf') is not None:
                if value.get('present') is not True:raise ValueError('profile area requires an explicit present profile')
                bounds=_bounds(value['boundsPdf'],page)
                refs=_references(value.get('references'),bounds,[(0,2000)]*2+[(-1500,66000)]*2)
                reference=value.get('distanceReference')
                if reference not in ('DME','THR','DTHR','PATH',None):raise ValueError('invalid profile distance datum')
                station=value.get('station','')
                if not isinstance(station,str) or len(station)>8 or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789' for c in station):raise ValueError('invalid profile station')
                datum=value.get('verticalDatum')
                if datum not in ('AMSL','HGT',None):raise ValueError('invalid profile vertical datum')
                profile.update(boundsPdf=bounds,references=refs,distanceReference=reference,station=station,verticalDatum=datum)
        if plan and plan.get('boundsPdf') and profile and profile.get('boundsPdf'):
            a,b=plan['boundsPdf'],profile['boundsPdf']
            if min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1]):raise ValueError('plan and vertical profile must be separate panels')
        reviewed=row.get('reviewed',False)
        if type(reviewed) is not bool:raise ValueError('invalid chart review status')
        record={'chartKind':kind,'page':row['page'],'sourceSha256':row['sourceSha256'],
                'detectorSignature':page.get('detectorSignature'),'plan':plan,'profile':profile,'reviewed':reviewed}
        if reviewed and any(x!='trace-review' for x in needs(page,family(kind,chart),record)):raise ValueError('calibrate required panels before finishing chart review')
        result.append(record)
    return result


def needs(page,kind,record=None):
    record=record or {};todo=[]
    plan=record.get('plan') or {}
    if plan.get('present') is not False:
        if not plan.get('boundsPdf') and not page.get('calibration'):todo.append('plan-area')
        if not ready(plan.get('references')) and not page.get('calibration'):todo.append('plan-calibration')
    profile=record.get('profile') or {}
    if kind in ('IAC','SID','STAR') and profile.get('present') is None:todo.append('profile-presence')
    if profile.get('present'):
        if not profile.get('boundsPdf'):todo.append('profile-area')
        if not ready(profile.get('references')) or not profile.get('distanceReference') or not profile.get('verticalDatum') or profile.get('distanceReference')=='DME' and not profile.get('station'):todo.append('profile-calibration')
    if not record.get('reviewed'):todo.append('trace-review')
    return todo


def tasks(base,feedback=None):
    records={(r['chartKind'],r['page']):r for r in (feedback or {}).get('pages',[])}
    result=[]
    for kind,chart in base['vac']['charts'].items():
        for page in chart.get('pages',[]):
            record=records.get((kind,page['pdfPage']),{})
            if record.get('sourceSha256')!=chart['source']['sha256'] or record.get('detectorSignature')!=page.get('detectorSignature'):record={}
            result.append({'chartKind':kind,'page':page['pdfPage'],'family':family(kind,chart),
                'title':chart.get('source',{}).get('title') or chart.get('source',{}).get('name') or kind,
                'vectors':len(page.get('pixelCandidates',[])),'routes':len(page.get('features',[])),
                'sourceSha256':chart['source']['sha256'],'detectorSignature':page.get('detectorSignature'),
                'baseCalibrated':bool(page.get('calibration')),
                'needs':needs(page,family(kind,chart),record),'omitted':page.get('omitted',0)})
    return result


def inventory(data,value):
    """One compact index response; existing base metadata is a legacy fallback."""
    import json
    value=dict(value,aerodromes=[dict(e) for e in value['aerodromes']])
    for entry in value['aerodromes']:
        feedback_path=data/'feedback'/(entry['icao']+'.json')
        feedback=json.loads(feedback_path.read_text(encoding='utf-8')) if feedback_path.exists() else {}
        work=entry.get('work')
        if work is None:
            path=data/'base'/(entry['icao']+'.json')
            work=tasks(json.loads(path.read_text(encoding='utf-8')),feedback) if path.exists() else []
        else:
            records={(r['chartKind'],r['page']):r for r in feedback.get('pages',[])}
            work=[dict(t) for t in work]
            for task in work:
                record=records.get((task['chartKind'],task['page']),{})
                if any(record.get(k)!=task.get(k) for k in ('sourceSha256','detectorSignature')):record={}
                task['needs']=needs({'calibration':task.get('baseCalibrated')},task['family'],record)
        entry['work']=work
        entry['vectors']=sum(t['vectors'] for t in work)
        entry['routes']=sum(t['routes'] for t in work)
    return value
