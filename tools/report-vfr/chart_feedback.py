"""Source-bound visual findings and sampled PDF-space differences for tuning."""
import math
import argparse,json
from pathlib import Path

KINDS={'accepted','aircraft_symbol','false_path','missing_path','displaced_path'}


def visible_paths(points,width,height):
    """Clip native polylines to the rendered page, retaining subpath breaks."""
    result=[];current=[]
    for a,b in zip(points,points[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1];lower,upper=0.0,1.0;outside=False
        for p,q in ((-dx,a[0]),(dx,width-a[0]),(-dy,a[1]),(dy,height-a[1])):
            if p==0:
                if q<0:outside=True;break
            else:
                fraction=q/p
                if p<0:lower=max(lower,fraction)
                else:upper=min(upper,fraction)
                if lower>upper:outside=True;break
        if outside:
            if len(current)>1:result.append(current)
            current=[];continue
        start=[a[0]+lower*dx,a[1]+lower*dy];end=[a[0]+upper*dx,a[1]+upper*dy]
        if math.dist(start,end)<1e-6:continue
        if current and math.dist(current[-1],start)>1e-5:
            if len(current)>1:result.append(current)
            current=[]
        if not current:current=[start]
        current.append(end)
    if len(current)>1:result.append(current)
    return result


def distance(point,line):
    def segment(a,b):
        denominator=sum((b[i]-a[i])**2 for i in (0,1))
        t=max(0,min(1,sum((point[i]-a[i])*(b[i]-a[i]) for i in (0,1))/denominator)) if denominator else 0
        return math.dist(point,[a[i]+t*(b[i]-a[i]) for i in (0,1)])
    return min(segment(a,b) for a,b in zip(line,line[1:]))


def difference(actual,expected):
    """Symmetric sampled vertex-to-polyline distances; PDF points, never metres."""
    def sample(line):
        return [line[round(i*(len(line)-1)/min(63,len(line)-1))] for i in range(min(64,len(line)))]
    values=[distance(p,expected) for p in sample(actual)]+[distance(p,actual) for p in sample(expected)]
    return {'unit':'pdf-point','method':'symmetric-sampled-vertex-to-polyline',
            'samples':len(values),'mean':round(sum(values)/len(values),4),'max':round(max(values),4)}


def normalise(base,payload):
    from chart_work import clean_pages
    if not isinstance(payload,dict) or payload.get('icao')!=base['ad']:raise ValueError('feedback airport differs')
    pages=clean_pages(base,payload)
    panels={(r['chartKind'],r['page']):r for r in pages}
    rows=payload.get('findings')
    if not isinstance(rows,list) or len(rows)>100:raise ValueError('feedback count outside bounds')
    cleaned=[];total_points=0;ids=set()
    for row in rows:
        if not isinstance(row,dict) or row.get('kind') not in KINDS:raise ValueError('unknown visual finding')
        kind=row.get('chartKind');chart=base['vac']['charts'].get(kind)
        if not chart or row.get('sourceSha256')!=chart['source']['sha256']:raise ValueError('stale visual source')
        page=next((p for p in chart.get('pages',[]) if type(row.get('page')) is int and p['pdfPage']==row['page']),None)
        if not page:raise ValueError('visual page absent')
        if row.get('detectorSignature')!=page.get('detectorSignature'):raise ValueError('stale visual detector')
        candidate=next((c for c in page.get('pixelCandidates',[]) if c['id']==row.get('candidate')),None)
        if row['kind']!='missing_path' and not candidate:raise ValueError('visual path absent')
        expected=row.get('expectedPdfXY',[])
        if not isinstance(expected,list) or len(expected)>200:raise ValueError('visual expected path outside bounds')
        for point in expected:
            if (not isinstance(point,list) or len(point)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in point)
                    or not 0<=point[0]<=page['widthPt'] or not 0<=point[1]<=page['heightPt']):raise ValueError('invalid visual point')
        if row['kind'] in ('missing_path','displaced_path') and len(expected)<2:raise ValueError('expected path needs two points')
        total_points+=len(expected)
        if total_points>10000:raise ValueError('too many visual reference points')
        note=row.get('note','')
        if not isinstance(note,str) or len(note)>1000:raise ValueError('visual note outside bounds')
        scope=row.get('scope','unassigned');purpose=row.get('purpose','unassigned')
        if scope not in ('plan','profile','unassigned') or purpose not in ('unassigned','initial','final','missed','hold','departure','arrival','circuit','entry','reporting','profile'):raise ValueError('invalid path scope or purpose')
        if purpose=='profile' and scope!='profile' or scope=='profile' and purpose not in ('profile','unassigned'):raise ValueError('vertical profile cannot be a geographic path')
        if purpose not in ('profile','unassigned') and scope!='plan':raise ValueError('geographic path requires a plan panel')
        panel=(panels.get((kind,page['pdfPage'])) or {}).get(scope)
        coordinates=None
        if scope!='unassigned':
            bounds=(panel or {}).get('boundsPdf')
            points=(candidate['pdfXY'] if candidate else [])+expected
            if not bounds or any(not bounds[0]<=p[0]<=bounds[2] or not bounds[1]<=p[1]<=bounds[3] for p in points):raise ValueError('path outside its declared panel')
            from chart_work import ready
            refs=panel.get('references')
            if ready(refs) and (scope=='plan' or panel.get('distanceReference') and panel.get('verticalDatum') and (panel['distanceReference']!='DME' or panel.get('station'))):
                def convert(points):
                    axes=[(refs[0],refs[1],0),(refs[2],refs[3],1)]
                    return [[a['value']+(p[n]-a['pdfXY'][n])*(b['value']-a['value'])/(b['pdfXY'][n]-a['pdfXY'][n]) for a,b,n in axes] for p in points]
                coordinates={'space':'WGS84 longitude/latitude' if scope=='plan' else 'profile distance/altitude',
                    'units':['degree','degree'] if scope=='plan' else ['NM','ft'],
                    'actual':convert(candidate['pdfXY']) if candidate else None,'expected':convert(expected)}
                if scope=='profile':coordinates.update(distanceReference=panel.get('distanceReference'),station=panel.get('station'),verticalDatum=panel.get('verticalDatum'))
        ident=(kind,page['pdfPage'],row['kind'],row.get('candidate'),tuple(tuple(p) for p in expected))
        if ident in ids:raise ValueError('duplicate visual finding')
        ids.add(ident)
        cleaned.append({'chartKind':kind,'page':page['pdfPage'],'sourceSha256':chart['source']['sha256'],
            'detectorSignature':page.get('detectorSignature'),'candidate':candidate['id'] if candidate else None,
            'kind':row['kind'],'scope':scope,'purpose':purpose,'coordinates':coordinates,'expectedPdfXY':expected,'actualPdfXY':candidate['pdfXY'] if candidate else None,
            'note':note,'difference':difference(candidate['pdfXY'],expected) if candidate and len(expected)>1 else None})
    counts={k:sum(r['kind']==k for r in cleaned) for k in sorted(KINDS)}
    return {'schema':1,'icao':base['ad'],'coordinateSpace':'PDF points, top-left','findings':cleaned,
            'pages':pages,
            'summary':{'counts':counts,'reviewedFindings':len(cleaned),'automaticCountryCoverage':False}}


def report(data):
    root=Path(data);rows=[]
    for path in sorted((root/'feedback').glob('*.json')):
        value=json.loads(path.read_text(encoding='utf-8'));base_path=root/'base'/(path.stem+'.json')
        stale=False;error=None
        try:
            base=json.loads(base_path.read_text(encoding='utf-8'));value=normalise(base,value)
        except (OSError,ValueError,KeyError,TypeError) as exc:stale=True;error=str(exc)
        rows.append({'icao':value.get('icao'),'stale':stale,'error':error,'summary':value.get('summary'),
                     'pages':value.get('pages',[]),'findings':value.get('findings',[])})
    return {'schema':1,'coordinateSpace':'PDF points, top-left','aerodromes':rows,
            'note':'Operator-reviewed differences only; not an automatic comparison with an unknown ground truth.'}


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--data',required=True);cli.add_argument('--out',required=True)
    args=cli.parse_args();value=report(args.data)
    target=Path(args.out);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({'aerodromes':len(value['aerodromes']),'stale':sum(r['stale'] for r in value['aerodromes']),'file':str(target)}))
