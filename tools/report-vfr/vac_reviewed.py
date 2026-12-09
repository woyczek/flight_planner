"""Pure reviewed VAC source reader.
READS: explicitly supplied published VAC/VACH PDF files and review parameters.
WRITES: none; returns JSON facts only.
PRODUCT FAMILY (assembler only): data/sia/vac/<ICAO>.json
No legacy/product input, preview output, network or host-clock input.
"""
import copy,math,re
from vac_source_contract import canonical,reader_parameters,source_metadata,reader_stamp
from vac_parser import VERSION,normalise,extract_points,sample_path,calibration_xy,make_vertex,stitch_occlusions,make_direction_arrows,sync_routes

def read(entry, seeds):
    import pdfplumber
    from pypdf import PdfReader
    entry=reader_parameters(entry);seeds=canonical(seeds)
    code=entry['icao']; out={'schema':2,'ad':code,'status':'candidate','label':'Extrait des cartes locales, à vérifier',
        'analysis':{'status':'interprété','scope':'partial','notes':[]},'source':None,'generatedAt':None,
        'points':[],'routes':[],'notes':[],'vac':{'schemaVersion':'1.0','parserVersion':VERSION,'sources':copy.deepcopy(entry['sources']),
        'charts':{},'terrainElevationFt':None,'fatoElevationFt':None,'circuits':[], 'corrections':{'applied':0,'stale':[]}}}
    provenance=[]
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
        with pdfplumber.open(source['file']) as doc:
            for page_no,cal in sorted(seed['calibrations'].items(),key=lambda item:int(item[0])):
                p=doc.pages[int(page_no)-1]
                page={'pdfPage':int(page_no),'widthPt':p.width,'heightPt':p.height,'calibration':cal,
                      'image':f'{kind}-{code}-{page_no}.png','features':[]}
                chart['pages'].append(page)
                for spec in [s for s in seed['features'] if s['pdfPage']==int(page_no)]:
                    feature={k:copy.deepcopy(v) for k,v in spec.items() if k not in ('vectorRefs','reviewedPaths','directionArrows')}
                    feature.update({'chartKind':kind,'id':f'{code}:{kind}:{spec["key"]}', 'sourceSha256':source['sha256'],
                                    'extractionMethod':'reviewed_pdf_vector_selection','accuracyM':None,'geometryPartial':True,'segments':[]})
                    for ref in spec['vectorRefs']:
                        obj=p.curves[int(ref[1:])] if ref[0]=='C' else p.lines[int(ref[1:])]
                        subpaths=sample_path(obj.get('path') or [('m',obj['pts'][0]),('l',obj['pts'][1])])
                        for si,path in enumerate(subpaths):
                            if ref in spec.get('reverseVectorRefs',[]):path=list(reversed(path))
                            vertices=[]
                            for vi,xy in enumerate(path):
                                coord=calibration_xy(cal,xy)
                                vertices.append({'id':f'{code}:{kind}:p{page_no}:{ref}:s{si}:v{vi}',
                                    'coordinates':coord,'sourceCoordinates':coord[:],'pdfXY':xy,
                                    'sourceVector':ref,'origin':'pdf_vector'})
                            feature['segments'].append({'id':ref+':'+str(si),'vertices':vertices,
                                'pdfStyle':{'stroke':obj.get('stroking_color'),'width':obj.get('linewidth'),'dash':obj.get('dash')}})
                    for path in spec.get('reviewedPaths',[]):
                        known=[v for segment in feature['segments']for v in segment['vertices']]
                        new_vertices=[]
                        for vi,xy in enumerate(path['pdfXY']):
                            match=next((v for v in known if math.dist(v['pdfXY'],xy)<1e-6),None)
                            new_vertices.append(match or make_vertex(f'{code}:{kind}:p{page_no}:{path["key"]}:v{vi}',xy,cal,'cartographic_continuation'))
                        feature['segments'].append({'id':path['key'],'origin':'cartographic_continuation','reason':path['reason'],
                            'vertices':new_vertices})
                    if spec.get('joinOccludedSegments'):stitch_occlusions(feature,cal)
                    make_direction_arrows(feature,spec,p,cal,code,kind,page_no)
                    page['features'].append(feature)
        out['vac']['circuits'].extend([{**c,'chartKind':kind,'sourceSha256':source['sha256']} for c in seed.get('circuits',[])])
        out['vac'].setdefault('procedureSequences',[]).extend(copy.deepcopy(seed.get('procedureSequences',[])))
    out['readerStamp']=reader_stamp('vac_parser.reviewed',VERSION,provenance)
    sync_routes(out)
    return canonical(out)
