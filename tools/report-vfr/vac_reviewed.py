"""Pure reviewed VAC source reader.
READS: explicitly supplied published VAC/VACH PDF files and review parameters.
WRITES: none; returns JSON facts only.
PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No legacy/product input, preview output, network or host-clock input.
"""
import copy,math,re
from vac_source_contract import canonical,reader_parameters,source_metadata,reader_stamp
from vac_parser import VERSION,normalise,extract_points,sample_path,calibration_xy,make_vertex,make_direction_arrows,sync_routes

def checked_calibration(cal,require_bounds=False):
    if not isinstance(cal,dict):raise ValueError('reviewed VAC calibration')
    for axis,limit in (('longitude',180),('latitude',90)):
        v=cal.get(axis)
        if not isinstance(v,list) or len(v)!=4 or any(type(n) not in (int,float) or not -10000<=n<=10000 or not math.isfinite(n) for n in v) or v[0]==v[2] or any(not -limit<=v[i]<=limit for i in (1,3)):raise ValueError('reviewed VAC calibration axis')
    b=cal.get('mapBoundsPdf')
    if b is None and not require_bounds:return
    if not isinstance(b,list) or len(b)!=4 or any(type(n) not in (int,float) or not -10000<=n<=10000 or not math.isfinite(n) for n in b) or b[0]>=b[2] or b[1]>=b[3]:raise ValueError('reviewed VAC map bounds required')


def bounded_selection(seeds,code):
    if not isinstance(seeds,dict) or not isinstance(seeds.get('aerodromes'),dict):raise ValueError('reviewed VAC selection structure')
    selection=seeds['aerodromes'].get(code,{})
    pending=[(selection,0)];nodes=chars=0
    while pending:
        value,depth=pending.pop();nodes+=1
        if nodes>500000 or depth>16:raise ValueError('reviewed VAC selection structure bound')
        if isinstance(value,dict):
            if len(value)>2000 or any(not isinstance(k,str) or len(k)>128 for k in value):raise ValueError('reviewed VAC selection keys')
            pending.extend((v,depth+1) for v in value.values());chars+=sum(map(len,value))
        elif isinstance(value,(list,tuple)):
            if len(value)>20000:raise ValueError('reviewed VAC selection list bound')
            pending.extend((v,depth+1) for v in value)
        elif isinstance(value,str):
            if len(value)>200000:raise ValueError('reviewed VAC selection string bound')
            chars+=len(value)
        elif value is None or type(value)is bool:pass
        elif type(value) in (int,float):
            if not -10**12<=value<=10**12 or not math.isfinite(value):raise ValueError('reviewed VAC selection number')
        else:raise ValueError('reviewed VAC selection type')
        if chars>2000000:raise ValueError('reviewed VAC selection text bound')
    if not isinstance(selection,dict):raise ValueError('reviewed VAC selection kinds')
    for kind,seed in selection.items():
        if kind not in ('VAC','VACH') or not seed:continue
        if not isinstance(seed,dict) or not isinstance(seed.get('features'),list) or len(seed['features'])>250 or not isinstance(seed.get('calibrations'),dict) or len(seed['calibrations'])>2000:raise ValueError('reviewed VAC feature/page bound')
        for page,cal in seed['calibrations'].items():
            if not isinstance(page,str) or not re.fullmatch(r'[1-9][0-9]{0,3}',page) or int(page)>2000 or not isinstance(cal,dict):raise ValueError('reviewed VAC calibration page')
            checked_calibration(cal)
        for f in seed['features']:
            if not isinstance(f,dict) or not isinstance(f.get('vectorRefs'),list) or len(f['vectorRefs'])>512 or any(not isinstance(ref,str) or not re.fullmatch(r'[CL][0-9]{1,6}',ref) for ref in f['vectorRefs']):raise ValueError('reviewed VAC vector selection bound')
            if 'calibration' in f:checked_calibration(f['calibration'],True)
            paths=f.get('reviewedPaths',[])
            if not isinstance(paths,list) or len(paths)>128:raise ValueError('reviewed VAC continuation count bound')
            count=0
            for path in paths:
                if not isinstance(path,dict) or not isinstance(path.get('pdfXY'),list) or not 2<=len(path['pdfXY'])<=20000:raise ValueError('reviewed VAC continuation points')
                count+=len(path['pdfXY'])
                if count>60000:raise ValueError('reviewed VAC continuation sample bound')
    return canonical({'aerodromes':{code:selection}})


def refine_feature(feature,spec,model,cal,code,kind,page_no):
    from vac_track_geometry import simplify_sections
    entries=model.get('entryIndications',[]);entry_refs={ref for e in entries for ref in e['source']['fragments']}|{r['source']['fragment'] for r in model.get('pointReferences',[])}|{r['fragment'] for r in model.get('cartographicSymbols',[])}
    explicit=spec.get('kind') in ('entry','inclusion','circuit_entry','circuit_join','entry-indication')
    removed=[seg for seg in feature['segments'] if explicit or seg['id'] in entry_refs]
    if removed:
        feature['segments']=[seg for seg in feature['segments'] if seg not in removed]
        feature['directionArrows']=[]
    if not feature['segments']:return None
    if spec.get('joinOccludedSegments'):
        refs=set(spec['vectorRefs'])
        for trace in model.get('traces',[]):
            if not {ref.split(':')[0] for ref in trace['source']['fragments']}<=refs:continue
            for i,proof in enumerate(trace['reconstructions']):
                ident=feature['key']+'-mask-'+str(i)
                feature['segments'].append({'id':ident,'origin':'source-mask-continuation','proof':copy.deepcopy(proof),'vertices':[make_vertex(ident+'-'+str(j),xy,cal,'source-mask-continuation') for j,xy in enumerate(proof['sourceEndpoints'])]})
    feature['sha256']=model['sha256'];feature['page']=page_no
    feature['sourceSelection']={'sha256':model['sha256'],'page':page_no,'vectorRefs':copy.deepcopy(spec['vectorRefs'])}
    reduced=simplify_sections([[v['pdfXY'] for v in seg['vertices']] for seg in feature['segments']])
    feature['simplification']={k:v for k,v in reduced.items() if k!='sections'}
    if not reduced['drawable']:
        feature['segments']=[];feature['drawable']=False;feature['unread']=['characteristic-disconnected-budget'];return feature
    for seg,pts in zip(feature['segments'],reduced['sections']):
        native=seg['vertices'];seg['vertices']=[next(v for v in native if v['pdfXY']==xy) for xy in pts]
    feature['drawable']=True;feature['unread']=[] if reduced['withinTolerance'] else ['characteristic-approximation-over-tolerance']
    refs=set(spec['vectorRefs']);matched=[t for t in model.get('traces',[]) if {r.split(':')[0] for r in t['source']['fragments']}<=refs]
    types=sorted({typ for t in matched for typ in t['metadata']['aircraftTypes'] if typ!='all'})
    bases={t['metadata'].get('aircraftBasis','none') for t in matched if any(v!='all' for v in t['metadata']['aircraftTypes'])}
    basis='trace' if bases=={'trace'} else 'heading' if bases and bases<={'trace','heading'} else 'none'
    feature['aircraftTypes']=types or ['all'];feature['metadata']={'aircraftTypes':feature['aircraftTypes'],'aircraftScope':'explicit' if types else 'default-all','aircraftBasis':basis,'sourceTraceMetadata':[copy.deepcopy(t['metadata']) for t in matched]}
    return feature


def read(entry, seeds):
    import pdfplumber
    from pypdf import PdfReader
    entry=reader_parameters(entry);seeds=bounded_selection(seeds,entry['icao'])
    code=entry['icao']; out={'schema':2,'ad':code,'status':'candidate','label':'Extrait des cartes locales, à vérifier',
        'analysis':{'status':'interprété','scope':'partial','notes':[]},'source':None,'generatedAt':None,
        'points':[],'routes':[],'notes':[],'vac':{'schemaVersion':'1.0','parserVersion':VERSION,'sources':copy.deepcopy(entry['sources']),
        'charts':{},'entryIndications':[],'traceModels':{},'terrainElevationFt':None,'fatoElevationFt':None,'circuits':[], 'corrections':{'applied':0,'stale':[]}}}
    provenance=[];model_chars=0;feature_chars=0
    for kind,parameter_source in entry['sources'].items():
        source=source_metadata(parameter_source)
        source['supplements']=[source_metadata(extra) for extra in parameter_source.get('supplements',[])]
        provenance.extend([source,*source['supplements']])
        out['vac']['sources'][kind]=source
        seed=seeds['aerodromes'].get(code,{}).get(kind)
        if not seed: continue
        if source['sha256']!=seed['sourceSha256']:
            out['vac']['charts'][kind]={'status':'stale_review','reason':'Empreinte différente : relecture nécessaire','source':source}
            continue
        pdf=PdfReader(source['file']); pages=[normalise(p.extract_text() or '') for p in pdf.pages]
        after=source_metadata(parameter_source,pages)
        if after['sha256']!=source['sha256']:raise ValueError('reviewed VAC source changed during reading')
        source.update(cycle=after['cycle'],cycleStatus=after['cycleStatus'])
        found=extract_points(pages,code,kind)
        # VAC points retain the IDs of the existing schema, VACH IDs stay distinct.
        bycode={p['code']:p for p in out['points'] if p.get('chartKind','VAC')==kind}
        for p in found:
            if p['code'] not in bycode: out['points'].append(p)
        for p in seed.get('publishedPoints',[]):
            out['points']=[q for q in out['points'] if not(q['code']==p['code'] and q.get('chartKind','VAC')==kind)]
            out['points'].append({**p,'id':f'{code}:{kind}:{p["code"]}','chartKind':kind,'origin':'published','status':'transcribed_from_local_source'})
        if not out['source'] or kind=='VAC': out['source']=source
        alt=re.search(r'ALT\s+AD\s*:\s*(\d+)',pages[0])
        if alt: out['vac']['terrainElevationFt']=int(alt[1])
        fato=re.search(r'ALT\s+FATO\s*:\s*(\d+)',pages[0])
        if fato: out['vac']['fatoElevationFt']=int(fato[1])
        chart={'status':'reviewed_selection','source':source,'aircraft':'fixed' if kind=='VAC' else 'rotary',
            'displayColor':'#181818' if kind=='VAC' else '#009c48','pages':[],'notes':seed.get('notes',[])}
        out['vac']['charts'][kind]=chart
        for n,text in enumerate(pages,1):
            out['notes'].append({'chartKind':kind,'page':n,'title':f'{kind} · page {n}','text':text})
        from vac_named_references import read as read_reference_points, resolve as resolve_references
        try: point_source=read_reference_points(pages,sha256=source['sha256'],kind=kind)
        except ValueError: point_source=None
        with pdfplumber.open(source['file']) as doc:
            for page_no,cal in sorted(seed['calibrations'].items(),key=lambda item:int(item[0])):
                if int(page_no)>len(doc.pages):raise ValueError('reviewed VAC page absent from source')
                p=doc.pages[int(page_no)-1]
                page={'pdfPage':int(page_no),'widthPt':p.width,'heightPt':p.height,'calibration':cal,
                      'image':f'{kind}-{code}-{page_no}.png','features':[]}
                chart['pages'].append(page)
                from vac_auto import text_records,drawn_model
                from vac_track_words import read as read_words
                from vac_font_labels import read as read_labels,merge
                from vac_glider_glyphs import read as read_gliders
                from vac_aircraft_glyphs import read as read_aircraft
                raw=pdf.pages[int(page_no)-1];source_text,records=text_records(raw,p.height);number=int(page_no)
                model={'schema':1,'sha256':source['sha256'],'page':number,'chartKind':kind,'cycle':source['cycle'],'reader':{'name':'vac_parser.reviewed','version':VERSION,'schema':1},'traces':[],'entryIndications':[],'unread':['drawn-model-unread']}
                native=None;words=None
                try:
                    words=read_words(p,raw.get('/Resources',{}),sha256=source['sha256'],number=number)
                    font_detail=None
                    try:records=merge(records,read_labels(p,raw.get('/Resources',{}),sha256=source['sha256'],number=number))
                    except ValueError as error:font_detail=str(error)
                    native=[dict(o,ref=prefix+str(i)) for prefix,items in [('C',p.curves),('L',p.lines)] for i,o in enumerate(items)]
                    glyphs=[]
                    for detector in (read_gliders,read_aircraft):
                        try:glyphs.append(detector(native,sha256=source['sha256'],page=number,**({'bounds':cal.get('mapBoundsPdf',[0,0,p.width,p.height])} if detector is read_aircraft else {})))
                        except ValueError as error:glyphs.append({'sha256':source['sha256'],'page':number,'symbols':[],'detail':str(error)})
                    model=drawn_model(native,records,source_text,words,glyphs,sha256=source['sha256'],page=number,kind=kind,size=[p.width,p.height],bounds=cal.get('mapBoundsPdf'),classify_symbols=True)
                    model['reader']={'name':'vac_parser.reviewed','version':VERSION,'schema':1};model['cycle']=source['cycle']
                    if font_detail:model['unread'].append('runway-font-labels-unread');model['fontDetail']=font_detail
                    import json
                    model_chars+=len(json.dumps(model,ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if model_chars>16000000:raise ValueError('reviewed drawn model output bound')
                except ValueError as error:model={'schema':1,'sha256':source['sha256'],'page':number,'chartKind':kind,'cycle':source['cycle'],'reader':{'name':'vac_parser.reviewed','version':VERSION,'schema':1},'traces':[],'entryIndications':[],'unread':['drawn-model-unread'],'detail':str(error)}
                page['traceModel']=model;out['vac']['traceModels'].setdefault(kind,[]).append(model);out['vac']['entryIndications'].extend(copy.deepcopy(model['entryIndications']))
                import json
                specs=[s for s in seed['features'] if s['pdfPage']==number];cal_choices={}
                for spec in specs:
                    own=spec.get('calibration',cal);key=json.dumps(own,sort_keys=True,separators=(',',':'));cal_choices.setdefault(key,own)
                if len(cal_choices)>8:raise ValueError('reviewed VAC map count bound')
                models_by_key={};ids_by_key={}
                local_calibrations=len(cal_choices)>1 or any(spec.get('calibration',cal)!=cal for spec in specs)
                if local_calibrations:
                    if native is None or words is None:raise ValueError('reviewed VAC map source unread')
                    declared=[]
                    for key,own in cal_choices.items():
                        checked_calibration(own,True);ident='review-p'+str(number)+'-map'+str(len(declared));ids_by_key[key]=ident
                        declared.append({'id':ident,'sha256':source['sha256'],'page':number,'boundsPdf':own['mapBoundsPdf'],'calibration':own,'status':'reviewed_parameter','reason':None})
                    from vac_auto import map_panel_models
                    aggregate,local_models,_unused=map_panel_models({'maps':declared},native,records,words,source_text,sha256=source['sha256'],page=number,kind=kind,size=[p.width,p.height],code=code)
                    model_chars+=len(json.dumps([aggregate,local_models],ensure_ascii=False,allow_nan=False,separators=(',',':')))
                    if model_chars>16000000:raise ValueError('reviewed multi-map source bound')
                    if model['entryIndications']:del out['vac']['entryIndications'][-len(model['entryIndications']):]
                    out['vac']['traceModels'][kind].pop();out['vac']['traceModels'][kind].append(aggregate)
                    for m in [aggregate,*local_models]:
                        m['reader']={'name':'vac_parser.reviewed','version':VERSION,'schema':1};m['cycle']=source['cycle']
                        for row in [*m['traces'],*m['entryIndications']]:row['source']['cycle']=source['cycle']
                    out['vac']['entryIndications'].extend(copy.deepcopy(aggregate['entryIndications']))
                    for key,m in zip(cal_choices,local_models):models_by_key[key]=m
                    page.update(calibration=None,calibrations=declared,mapModels=local_models,traceModel=aggregate)
                for reference_model,reference_cal in ([(models_by_key[k],cal_choices[k]) for k in models_by_key] if models_by_key else [(model,cal)]):
                    refs=reference_model.get('pointReferences',[])
                    if refs and point_source is not None:
                        try: reference_model['pointReferences']=resolve_references(refs,point_source,reference_cal,sha256=source['sha256'],page=number,kind=kind)
                        except ValueError:
                            for ref in refs:ref['unread'].append('reference-resolution-unread')
                    elif refs:
                        for ref in refs:ref['unread'].append('reference-point-source-unread')
                model_chars+=sum(len(json.dumps(m.get('pointReferences',[]),ensure_ascii=False,allow_nan=False,separators=(',',':'))) for m in (list(models_by_key.values()) if models_by_key else [model]))
                if model_chars>16000000:raise ValueError('reviewed reference output bound')
                if models_by_key:aggregate['pointReferences']=[r for m in models_by_key.values() for r in m.get('pointReferences',[])]
                for spec in specs:
                    feature_cal=spec.get('calibration',cal);cal_key=json.dumps(feature_cal,sort_keys=True,separators=(',',':'));feature_model=models_by_key.get(cal_key,model)
                    if ids_by_key and feature_model.get('detail'):raise ValueError('reviewed map source unread')
                    feature={k:copy.deepcopy(v) for k,v in spec.items() if k not in ('vectorRefs','reviewedPaths','directionArrows')}
                    feature.update({'chartKind':kind,'id':f'{code}:{kind}:{spec["key"]}', 'sourceSha256':source['sha256'],
                                    'extractionMethod':'reviewed_pdf_vector_selection','accuracyM':None,'geometryPartial':True,'segments':[]})
                    for ref in spec['vectorRefs']:
                        objects=p.curves if ref[0]=='C' else p.lines
                        if int(ref[1:])>=len(objects):raise ValueError('reviewed VAC vector absent from source')
                        obj=objects[int(ref[1:])]
                        subpaths=sample_path(obj.get('path') or [('m',obj['pts'][0]),('l',obj['pts'][1])])
                        for si,path in enumerate(subpaths):
                            if ids_by_key and any(not feature_cal['mapBoundsPdf'][0]<=xy[0]<=feature_cal['mapBoundsPdf'][2] or not feature_cal['mapBoundsPdf'][1]<=xy[1]<=feature_cal['mapBoundsPdf'][3] for xy in path):raise ValueError('reviewed trace outside its own map')
                            if ref in spec.get('reverseVectorRefs',[]):path=list(reversed(path))
                            vertices=[]
                            for vi,xy in enumerate(path):
                                coord=calibration_xy(feature_cal,xy)
                                vertices.append({'id':f'{code}:{kind}:p{page_no}:{ref}:s{si}:v{vi}',
                                    'coordinates':coord,'sourceCoordinates':coord[:],'pdfXY':xy,
                                    'sourceVector':ref,'origin':'pdf_vector'})
                            feature['segments'].append({'id':ref+':'+str(si),'vertices':vertices,
                                'pdfStyle':{'stroke':obj.get('stroking_color'),'width':obj.get('linewidth'),'dash':obj.get('dash')}})
                    for path in spec.get('reviewedPaths',[]):
                        known=[v for segment in feature['segments']for v in segment['vertices']]
                        new_vertices=[]
                        for vi,xy in enumerate(path['pdfXY']):
                            if ids_by_key and not (feature_cal['mapBoundsPdf'][0]<=xy[0]<=feature_cal['mapBoundsPdf'][2] and feature_cal['mapBoundsPdf'][1]<=xy[1]<=feature_cal['mapBoundsPdf'][3]):raise ValueError('reviewed continuation outside its own map')
                            match=next((v for v in known if math.dist(v['pdfXY'],xy)<1e-6),None)
                            new_vertices.append(match or make_vertex(f'{code}:{kind}:p{page_no}:{path["key"]}:v{vi}',xy,feature_cal,'cartographic_continuation'))
                        feature['segments'].append({'id':path['key'],'origin':'cartographic_continuation','reason':path['reason'],
                            'vertices':new_vertices})
                    make_direction_arrows(feature,spec,p,feature_cal,code,kind,page_no)
                    refined=refine_feature(feature,spec,feature_model,feature_cal,code,kind,page_no)
                    if refined is None:
                        if spec.get('kind') in ('entry','inclusion','circuit_entry','circuit_join','entry-indication'):
                            out['vac']['entryIndications'].append({'kind':'entry-indication','drawable':False,'chartKind':kind,'hand':spec.get('hand'),'runways':spec.get('runways'),'source':{'sha256':source['sha256'],'page':number,'cycle':source['cycle'],'vectorRefs':spec['vectorRefs']},'metadata':{'reviewSelection':spec['key']}})
                    else:
                        import json
                        size=len(json.dumps(refined,ensure_ascii=False,allow_nan=False,separators=(',',':')));feature_chars+=size
                        if size>8000000 or feature_chars>16000000:raise ValueError('reviewed VAC feature output bound')
                        if ids_by_key:refined['mapId']=ids_by_key[cal_key];refined['calibrationId']=ids_by_key[cal_key]
                        if ids_by_key and any(not feature_cal['mapBoundsPdf'][0]<=v['pdfXY'][0]<=feature_cal['mapBoundsPdf'][2] or not feature_cal['mapBoundsPdf'][1]<=v['pdfXY'][1]<=feature_cal['mapBoundsPdf'][3] for seg in refined['segments'] for v in seg['vertices']):raise ValueError('reviewed trace outside its own map')
                        page['features'].append(refined)
        out['vac']['circuits'].extend([{**c,'chartKind':kind,'sourceSha256':source['sha256']} for c in seed.get('circuits',[])])
        out['vac'].setdefault('procedureSequences',[]).extend(copy.deepcopy(seed.get('procedureSequences',[])))
    out['vac']['pointReferences']=[r for models in out['vac']['traceModels'].values() for m in models for r in m.get('pointReferences',[])]
    out['readerStamp']=reader_stamp('vac_parser.reviewed',VERSION,provenance)
    sync_routes(out)
    return canonical(out)
