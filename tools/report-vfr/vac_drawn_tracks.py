"""Pure VAC/VACH drawn-track model: entry signs are metadata, not plots.
READS: same-original native tracks, words, pictograms and current table/reservation proofs.
WRITES: none; JSON for data/sia/vac/<ICAO>.json assembly.
No IO, prior product/base, source clock or country/airport dispatch.
"""
import copy,json,math,re
from vac_trace_geometry import FRAME
from vac_trace_roles import pattern,legend_key
from vac_track_geometry import Budget,point,unit,dot,distance,path_turn,chains,simplify,bbox
from vac_track_metadata import captions,masks,associate,observation

SCHEMA=1
MAX_FRAGMENTS=512
MAX_SOURCE_POINTS=60000
MAX_TRACES=250
MAX_ENTRIES=128
MAX_OUTPUT=8000000
MAX_INPUT_NODES=2000000
MAX_INPUT_CHARS=16000000
MAX_UNRESOLVED=512
_REF=re.compile(r'[CL][0-9]{1,6}:[0-9]{1,4}')


def _preflight(values):
    pending=[(values,0)];nodes=chars=0
    while pending:
        value,depth=pending.pop();nodes+=1
        if nodes>MAX_INPUT_NODES or depth>20:raise ValueError('VAC track input structure bound')
        if isinstance(value,dict):
            if len(value)>128 or any(not isinstance(k,str) or len(k)>128 for k in value):raise ValueError('VAC track input keys')
            chars+=sum(map(len,value));pending.extend((v,depth+1) for v in value.values())
        elif isinstance(value,(list,tuple)):
            if len(value)>60000:raise ValueError('VAC track input list bound')
            pending.extend((v,depth+1) for v in value)
        elif isinstance(value,str):
            if len(value)>200000:raise ValueError('VAC track input string bound')
            chars+=len(value)
        elif value is None or type(value)is bool:pass
        elif type(value) in (int,float):
            if not -10**12<=value<=10**12 or not math.isfinite(value):raise ValueError('VAC track finite input')
        else:raise ValueError('VAC track input type')
        if chars>MAX_INPUT_CHARS:raise ValueError('VAC track input text bound')
    return nodes,chars


def _glyphs(glyphs,sha,page):
    if not isinstance(glyphs,(list,tuple)) or len(glyphs)>2:raise ValueError('VAC track glyph reports')
    seen=set()
    for report in glyphs:
        if not isinstance(report,dict) or report.get('sha256')!=sha or report.get('page')!=page or not isinstance(report.get('symbols'),list) or len(report['symbols'])>32:raise ValueError('VAC track foreign glyph')
        for s in report['symbols']:
            if not isinstance(s,dict) or not isinstance(s.get('id'),str) or s['id'] in seen or s.get('aircraftKind') not in ('fixed-wing','rotorcraft','glider') or not point(s.get('tailPdf')) or not point(s.get('nosePdf')):raise ValueError('VAC track glyph identity')
            if not 1<=math.dist(s['tailPdf'],s['nosePdf'])<=100:raise ValueError('VAC track glyph axis')
            seen.add(s['id'])


def _collect(tracks,additional,sha,page,kind,budget):
    if not isinstance(tracks,dict) or set(tracks)!= {'black','green','purple'} or not isinstance(additional,(list,tuple)) or len(additional)>4:raise ValueError('VAC track source collections')
    sources=[(ink,report,'standard') for ink,report in sorted(tracks.items())]
    for value in additional:
        if not isinstance(value,dict) or set(value)!= {'ink','report','family'} or value['ink'] not in tracks or value['family'] not in ('thin-dash','short-dash'):raise ValueError('VAC track additional family')
        sources.append((value['ink'],value['report'],value['family']))
    fragments={};arrows={};total=0
    for ink,report,family in sources:
        if not isinstance(report,dict) or type(report.get('schema')) is not int or report['schema']!=1 or any(report.get(k)!=v for k,v in (('sha256',sha),('page',page),('chartKind',kind),('frame',FRAME))) or not isinstance(report.get('fragments'),list) or len(report['fragments'])>512 or not isinstance(report.get('arrows'),list) or len(report['arrows'])>64:raise ValueError('VAC track foreign native source')
        for f in report['fragments']:
            budget.charge()
            if not isinstance(f,dict) or not isinstance(f.get('id'),str) or not _REF.fullmatch(f['id']) or not isinstance(f.get('pdfXY'),list) or not 2<=len(f['pdfXY'])<=20000 or type(f.get('closed')) is not bool:raise ValueError('VAC track source fragment')
            points=f['pdfXY']
            if any(not point(p) for p in points):raise ValueError('VAC track source position')
            style=pattern(f.get('strokePattern'),f.get('strokeWidthPt'));cycle,width=legend_key(f['strokePattern'],f['strokeWidthPt']);key=(ink,f['id'])
            row={'id':f['id'],'ink':ink,'captureFamily':family,'points':copy.deepcopy(points),'closed':f['closed'],'style':style,'strokePattern':copy.deepcopy(f['strokePattern']),'strokeWidthPt':width,'styleKey':(ink,tuple(round(n,1) for n in cycle),round(width,2))}
            if key in fragments:
                before=fragments[key]
                if any(before[k]!=row[k] for k in ('points','closed','strokePattern','strokeWidthPt')):raise ValueError('VAC track duplicate source disagreement')
                continue
            total+=len(points)
            if len(fragments)>=MAX_FRAGMENTS or total>MAX_SOURCE_POINTS:raise ValueError('VAC track fragment/sample bound')
            fragments[key]=row
        for a in report['arrows']:
            budget.charge()
            if not isinstance(a,dict) or not isinstance(a.get('objectRef'),str) or not re.fullmatch(r'[CL][0-9]{1,6}',a['objectRef']) or not point(a.get('tipPdfXY')) or not point(a.get('axisPdf')) or not isinstance(a.get('fragments'),list) or len(a['fragments'])>512:raise ValueError('VAC track arrow source')
            if any(not isinstance(ref,str) or not _REF.fullmatch(ref) for ref in a['fragments']) or not isinstance(a.get('runways'),list) or len(a['runways'])>1 or any(not isinstance(r,str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',r) for r in a['runways']):raise ValueError('VAC track arrow labels')
            if not .99<=math.hypot(*a['axisPdf'])<=1.01:raise ValueError('VAC track arrow axis')
            key=(ink,a['objectRef'])
            if key in arrows:
                prior=arrows[key]
                if prior['tipPdfXY']!=a['tipPdfXY'] or prior['axisPdf']!=a['axisPdf']:raise ValueError('VAC track arrow disagreement')
                if prior['runways']!=a['runways']:raise ValueError('VAC track arrow runway disagreement')
                prior['fragments']=sorted(set(prior['fragments'])|set(a['fragments']))
            else:arrows[key]=copy.deepcopy(a)
    return [fragments[k] for k in sorted(fragments)],arrows


def _entry(chain,fragments,arrows,metadata,budget,allow_thin=False):
    parts=[fragments[i] for i,_ in chain['parts']];ink=parts[0]['ink']
    if ink=='purple' or metadata.get('phase')=='departure' or chain['closed'] or not allow_thin and any(p['captureFamily']=='thin-dash' for p in parts):return None
    refs={p['id'] for p in parts};found=[]
    for reverse in (False,True):
        points=list(reversed(chain['points'])) if reverse else chain['points'];total,counter,length=path_turn(points,budget)
        if not 15<=abs(total)<=125 or counter>12 or length>250:continue
        tangent=next((unit(a,points[-1]) for a in reversed(points[:-1]) if math.dist(a,points[-1])>.05),None)
        if tangent is None:continue
        for (color,_),a in arrows.items():
            budget.charge()
            if color!=ink or not refs.intersection(a['fragments']) or math.dist(a['tipPdfXY'],points[-1])>20 or dot(tangent,a['axisPdf'])<math.cos(math.radians(20)):continue
            found.append((reverse,total,a))
    if not found:return None
    if len(found)>1 and len({(r[1]>0,tuple(r[2].get('runways',[]))) for r in found})>1:
        return {'hand':None,'runways':[],'arrowRefs':sorted({a['objectRef'] for _,_,a in found}),'reason':'multiple-entry-directions'}
    reverse,total,arrow=found[0]
    return {'hand':('MD' if total>0 else 'MG') if abs(total)>=40 else None,'runways':copy.deepcopy(arrow.get('runways',[])),'arrowRefs':sorted({a['objectRef'] for _,_,a in found}),'signedTurnDegrees':total,'sourceOrientationReversed':reverse,'reason':None}


def _entry_runway_binding(entry,metadata,refs,turns,sha,page,kind,objects,budget):
    """Reuse a unique existing same-original, same-hand native turn proof."""
    if entry.get('runways') or not turns or entry.get('hand') not in ('MG','MD'):return
    proofs=[]
    for row in turns:
        budget.charge()
        if row.get('sha256')!=sha or row.get('page')!=page or row.get('chartKind')!=kind or row.get('hand')!=entry['hand']:continue
        source=row.get('source') or {};reported=set()
        for ref in [source.get('turnRef'),*source.get('turnRefs',[])]:
            budget.charge()
            if isinstance(ref,str):reported.add(ref)
        matched=[]
        for ref in refs:
            budget.charge();obj=ref.split(':')[0]
            if ref in reported or obj in reported and objects.get(obj,set())<=refs:matched.append(ref)
        if matched:
            ident=row.get('id');ident=ident if isinstance(ident,str) and len(ident)<=128 else None
            proofs.append({'kind':'same-source-turn','runway':row['runway'],'hand':row['hand'],'source':{'sha256':sha,'page':page,'chartKind':kind,'rowId':ident,'fragments':sorted(matched)},'requiresReview':True})
    runways=sorted({p['runway'] for p in proofs})
    if not runways:return
    metadata['runwayEvidence']=proofs
    if len(runways)==1:entry['runways']=runways;metadata['runways']=runways
    else:
        entry['runwayCandidates']=runways;metadata['unread'].append('runway-binding-ambiguous')


def _direction_signs(refs,ink,arrows,sha,page,budget):
    out=[]
    for (color,_),a in sorted(arrows.items()):
        budget.charge()
        if color==ink and refs.intersection(a['fragments']):out.append({'objectRef':a['objectRef'],'tipPdfXY':a['tipPdfXY'],'axisPdf':a['axisPdf'],'ambiguous':bool(a.get('ambiguous')),'source':{'sha256':sha,'page':page}})
    return out


def _legend_metadata(metadata,key,legend_types):
    assigned=legend_types.get(key,[])
    if not assigned:return
    choices={tuple(t) for t,_ in assigned}
    if len(choices)==1:
        types=list(next(iter(choices)))
        if metadata['aircraftScope']=='explicit' and metadata['aircraftTypes']!=types:metadata['unread'].append('aircraft-category-conflict')
        else:metadata.update(aircraftTypes=types,aircraftScope='explicit',aircraftBasis='trace')
        metadata['aircraftEvidence'].append({'kind':'source-stroke-legend','labels':[o for _,obs in assigned for o in obs]})
    else:metadata['unread'].append('stroke-legend-conflict')


def read(tracks,words,glyphs,*,sha256,page,kind,text,additional=(),turns=(),reader_version,cycle=None,auxiliary=None,native=None):
    nodes,chars=_preflight([tracks,words,glyphs,additional,turns,text]+([auxiliary] if auxiliary is not None else [])+([native] if native is not None else []))
    if not isinstance(sha256,str) or not re.fullmatch(r'[a-f0-9]{64}',sha256) or type(page)is not int or not 1<=page<=2000 or kind not in ('VAC','VACH') or type(reader_version)is not int or reader_version<1 or not isinstance(text,str) or len(text)>200000:raise ValueError('VAC drawn-track identity')
    if cycle is not None:
        from datetime import date
        if not isinstance(cycle,str) or date.fromisoformat(cycle).isoformat()!=cycle:raise ValueError('VAC drawn-track cycle')
    if not isinstance(turns,(list,tuple)) or len(turns)>32:raise ValueError('VAC drawn-track hand count')
    for row in turns:
        if not isinstance(row,dict) or row.get('hand') not in ('MG','MD') or row.get('sha256') not in (None,sha256) or row.get('page')!=page or row.get('chartKind')!=kind:raise ValueError('VAC drawn-track foreign hand')
        if not isinstance(row.get('runway'),str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LRC]?',row['runway']) or not isinstance(row.get('source',{}),dict) or not isinstance(row.get('source',{}).get('turnRefs',[]),list):raise ValueError('VAC drawn-track hand source')
    qualified={};used_auxiliary=set()
    if auxiliary is not None:
        if not isinstance(auxiliary,dict) or type(auxiliary.get('schema'))is not int or auxiliary.get('schema')!=1 or type(auxiliary.get('page'))is not int or any(auxiliary.get(k)!=v for k,v in (('sha256',sha256),('page',page),('chartKind',kind))) or not isinstance(auxiliary.get('rows'),list) or len(auxiliary['rows'])>32:raise ValueError('VAC auxiliary source report')
        for row in auxiliary['rows']:
            if not isinstance(row,dict) or set(row)!={'fragment','arrowRef','runway','hand','aircraftType','source'} or not isinstance(row['fragment'],str) or not _REF.fullmatch(row['fragment']) or row['fragment'] in qualified or not isinstance(row['arrowRef'],str) or not re.fullmatch('[CL][0-9]{1,6}',row['arrowRef']) or row['aircraftType']!='ultralight' or row['hand'] not in ('MG','MD') or not isinstance(row['runway'],str) or not re.fullmatch(r'(?:0[1-9]|[12][0-9]|3[0-6])[LR]',row['runway']):raise ValueError('VAC auxiliary entry identity')
            proof=row['source']
            if not isinstance(proof,dict) or proof.get('geometryAdded') is not False or type(proof.get('page'))is not int or any(proof.get(k)!=v for k,v in (('sha256',sha256),('page',page),('chartKind',kind),('role','entry-indication'),('geometryAdded',False))):raise ValueError('VAC auxiliary entry proof')
            pair=proof.get('tablePair');heading=proof.get('heading');drawing=proof.get('entryDrawing')
            if (not isinstance(pair,dict) or not isinstance(pair.get('rows'),list) or len(pair['rows'])!=2 or len([r for r in pair['rows'] if isinstance(r,dict) and r.get('runway')==row['runway']])!=1 or not isinstance(pair.get('reservation'),dict) or pair['reservation'].get('aircraftType')!='ultralight' or row['runway'] not in pair['reservation'].get('runways',[]) or not isinstance(heading,dict) or not isinstance(heading.get('text'),str) or not re.fullmatch('[0-3][0-9]{2}[°º]',heading['text']) or not point(heading.get('pdfXY')) or not isinstance(drawing,dict) or not isinstance(drawing.get('curve'),dict) or drawing['curve'].get('fragment')!=row['fragment'] or not isinstance(drawing.get('arrow'),dict) or drawing['arrow'].get('objectRef')!=row['arrowRef']):raise ValueError('VAC auxiliary proof content')
            qualified[row['fragment']]=row
    budget=Budget();_glyphs(glyphs,sha256,page);fragments,arrows=_collect(tracks,additional,sha256,page,kind,budget);cs,rejected=captions(words,sha256,page,budget);source_fragment_count=len(fragments);source_sample_count=sum(len(f['points']) for f in fragments);objects={}
    symbols=None
    if native is not None:
        try:
            from vac_cartographic_symbols import classify
        except ModuleNotFoundError as error:
            if error.name=='vac_cartographic_symbols':raise ValueError('cartographic-symbol-reader-unavailable') from None
            raise
        symbols=classify(fragments,arrows,cs,native,sha256=sha256,page=page,kind=kind,budget=budget)
    else:symbols={'references':[],'excluded':[],'stats':{'work':0}}
    replacements={x['fragment']:x for x in symbols.get('straightened',[])}
    for f in fragments:
        if f['id'] in replacements:
            proof=replacements[f['id']];f['points']=[proof['startPdf'],proof['endPdf']];f['symbolProof']=copy.deepcopy(proof)
    by_fragment={f['id']:f for f in fragments}
    for r in symbols['references']:
        f=by_fragment[r['source']['fragment']];r['source']['ink']=f['ink']
        # A reference has no TDP runway/hand/cote. Only its own source ink
        # establishes helicopter/departure here, never a VACH page heading.
        green=f['ink']=='green'
        r['metadata']={'aircraftTypes':['helicopter'] if green else ['all'],'aircraftScope':'explicit' if green else 'default-all','aircraftBasis':'trace' if green else 'none','phase':'departure' if f['ink']=='purple' else None,'hands':[],'runways':[],'altitudes':[]}

    excluded={s['fragment'] for s in symbols['excluded']}|{s['source']['fragment'] for s in symbols['references']}
    fragments=[f for f in fragments if f['id'] not in excluded]
    for f in fragments:objects.setdefault(f['id'].split(':')[0],set()).add(f['id'])
    legends=[];legend_types={};sample_ids=set()
    for i,f in enumerate(fragments):
        pts=f['points']
        if f['ink']!='black' or len(pts)!=2 or abs(pts[0][1]-pts[-1][1])>.25 or not 8<=math.dist(*pts)<=65:continue
        right=max(p[0] for p in pts);y=pts[0][1];matches=[]
        for c in cs:
            budget.charge();b=c['box']
            if not (0<=b[0]-right<=12 and b[1]-3<=y<=b[3]+3):continue
            o=observation(c,False)
            if o and o['aircraftTypes']:matches.append(o)
        if matches:
            types=sorted({t for o in matches for t in o['aircraftTypes']});key=f['styleKey'];legend_types.setdefault(key,[]).append((types,matches));sample_ids.add(i);legends.append({'source':{'sha256':sha256,'page':page,'fragment':f['id']},'aircraftTypes':types,'captions':matches})
    fragments=[f for i,f in enumerate(fragments) if i not in sample_ids]
    # A fork can share its arrow-end point with another entry. Classify each
    # native indication before topology can join the two into a false circuit.
    pre_entries=[];remaining=[];unqualified_marks=[]
    landing=bool(re.search(r'VISUAL\s+LANDING|ATTERRISSAGE\s+[AÀ]\s+VUE',text,re.I) or kind=='VACH')
    for i,f in enumerate(fragments):
        entry=None;metadata=None
        if landing:
            chain={'parts':[(i,False)],'points':f['points'],'closed':f['closed'],'joins':[]}
            metadata=associate(f['points'],cs,glyphs,f['ink'],kind,text,budget)
            entry=_entry(chain,fragments,arrows,metadata,budget,allow_thin=f['captureFamily']=='thin-dash' and sum(math.dist(a,z) for a,z in zip(f['points'],f['points'][1:]))<=65)
            if entry is not None and f['captureFamily']=='thin-dash' and f['id'] not in qualified:
                # Shape alone is not a runway/category proof. Keep the symbol
                # candidate apart from plots and do not manufacture a hand row.
                entry['hand']=None;entry['runways']=[];entry['reason']='entry-role-unqualified'
                metadata['unread'].append('entry-role-unqualified')
            if f['id'] in qualified and entry is not None:
                q=qualified[f['id']]
                if entry['hand']!=q['hand'] or q['arrowRef'] not in entry['arrowRefs'] or entry['runways'] and entry['runways']!=[q['runway']] or metadata['aircraftScope']=='explicit' and metadata['aircraftTypes']!=['ultralight']:entry=None
                else:
                    entry['runways']=[q['runway']];used_auxiliary.add(f['id'])
                    metadata.update(aircraftTypes=['ultralight'],aircraftScope='explicit',aircraftBasis='trace')
                    metadata['aircraftEvidence'].append({'kind':'published-reserved-strip','source':q['source']})
                    metadata['runwayEvidence']=[{'kind':'published-reserved-strip','runway':q['runway'],'hand':q['hand'],'source':q['source'],'requiresReview':True}]
                    metadata['unread'].extend(['conditions-unread','runway-base-crosscheck-pending','complete-circuit-unqualified'])
        if entry is None:
            total,counter,length=path_turn(f['points'],budget)
            if len(f['points'])<=4 and length<8 and abs(total)>60:
                unqualified_marks.append({'reason':'short-symbol-or-track-unqualified','sha256':sha256,'page':page,'fragment':f['id'],'pointsPdf':f['points']});continue
            remaining.append(f);continue
        if len(pre_entries)>=MAX_ENTRIES:raise ValueError('VAC entry-indication bound')
        _legend_metadata(metadata,f['styleKey'],legend_types)
        metadata['directionSigns']=_direction_signs({f['id']},f['ink'],arrows,sha256,page,budget)
        metadata.update(hands=[entry['hand']] if entry['hand'] else [],runways=entry['runways'])
        _entry_runway_binding(entry,metadata,{f['id']},turns,sha256,page,kind,objects,budget)
        source={'sha256':sha256,'page':page,'cycle':cycle,'fragments':[f['id']],'ink':f['ink'],'strokePatterns':[{'fragment':f['id'],'pattern':f['strokePattern'],'widthPdfPt':f['strokeWidthPt'],'captureFamily':f['captureFamily']}]}
        pre_entries.append({'kind':'entry-indication','drawable':False,**entry,'metadata':metadata,'chartKind':kind,'source':source})
    # A published fork has separate native paths meeting the terminal shaft.
    # Classify its short curved branches as metadata using a unique directed
    # junction to an already proven entry; never add a flight-geometry edge.
    by_id={f['id']:f for f in fragments}
    seeds=[(e,by_id[e['source']['fragments'][0]]) for e in pre_entries]
    still=[]
    for f in remaining:
        total,counter,length=path_turn(f['points'],budget)
        if f['closed'] or f['ink']=='purple' or not 40<=abs(total)<=125 or counter>12 or length>65:
            still.append(f);continue
        hits=[]
        for reverse in (False,True):
            points=list(reversed(f['points'])) if reverse else f['points'];tangent=unit(points[-2],points[-1])
            if tangent is None:continue
            for e,target in seeds:
                if target['ink']!=f['ink'] or target['styleKey']!=f['styleKey']:continue
                q=list(reversed(target['points'])) if e.get('sourceOrientationReversed') else target['points']
                for a,z in zip(q,q[1:]):
                    budget.charge();direction=unit(a,z)
                    if direction is not None and math.dist(a,z)>=4 and dot(tangent,direction)>=math.cos(math.radians(20)) and distance(points[-1],a,z)<=min(2,f['strokeWidthPt']+target['strokeWidthPt']/2):
                        hits.append((reverse,e,target));break
        choices={(rev,tuple(e['runways']),tuple(e['arrowRefs']),target['id']) for rev,e,target in hits}
        if len(choices)!=1:
            still.append(f);continue
        reverse,e,target=hits[0];signed=-total if reverse else total
        metadata=associate(f['points'],cs,glyphs,f['ink'],kind,text,budget)
        hand='MD' if signed>0 else 'MG';metadata.update(hands=[hand],runways=list(e['runways']))
        metadata['unread'].append('entry-branch-conditions-unread')
        if len(pre_entries)>=MAX_ENTRIES:raise ValueError('VAC entry-indication bound')
        pre_entries.append({'kind':'entry-indication','drawable':False,'hand':hand,'runways':list(e['runways']),'arrowRefs':list(e['arrowRefs']),'signedTurnDegrees':signed,'sourceOrientationReversed':reverse,'reason':None,'metadata':metadata,'chartKind':kind,'source':{'sha256':sha256,'page':page,'cycle':cycle,'fragments':[f['id']],'ink':f['ink'],'junctionTo':target['id'],'strokePatterns':[{'fragment':f['id'],'pattern':f['strokePattern'],'widthPdfPt':f['strokeWidthPt'],'captureFamily':f['captureFamily']}]}})
    fragments=still
    ms=masks(cs,glyphs,fragments,budget,native=native or (),sha256=sha256,page=page);paths,unresolved=chains(fragments,ms,budget)
    out={'schema':SCHEMA,'sha256':sha256,'page':page,'chartKind':kind,'cycle':cycle,'reader':{'name':'vac_auto','version':reader_version,'schema':SCHEMA},'traces':[],'entryIndications':pre_entries,'legends':legends,'unresolved':unresolved+unqualified_marks,'unread':[],'requiresReview':True,'stats':{'inputNodes':nodes,'inputCharacters':chars,'sourceFragments':source_fragment_count,'sourcePoints':source_sample_count,'sourceWords':len(words['words']),'unreadWords':len(rejected),'masks':len(ms),'traces':0,'entryIndications':0,'reconstructions':0,'work':0}}
    if native is not None:
        out['pointReferences']=symbols['references'];out['cartographicSymbols']=symbols['excluded'];out['stats']['cartographicChecks']=symbols['stats']['work']
    if symbols.get('straightened'):out['pointReferenceExtensions']=symbols['straightened']
    if symbols['excluded']:out['unread'].append('cartographic-box-unqualified')
    out['unresolved'].extend(rejected)
    native_refusals=set()
    reports=[(ink,report) for ink,report in tracks.items()]+[(e['ink'],e['report']) for e in additional]
    for ink,report in reports:
        refused=report.get('rejected',[])
        if not isinstance(refused,list) or len(refused)>512:raise ValueError('VAC native refusal bound')
        for row in refused:
            budget.charge()
            if not isinstance(row,dict) or not isinstance(row.get('objectRef'),str) or not isinstance(row.get('reason'),str):raise ValueError('VAC native refusal identity')
            key=(ink,row['objectRef'],row['reason'])
            if key not in native_refusals:
                if len(out['unresolved'])>=MAX_UNRESOLVED:raise ValueError('VAC track unresolved count bound')
                native_refusals.add(key);out['unresolved'].append({'reason':'native-fragment-unread','detail':row['reason'],'source':{'sha256':sha256,'page':page,'objectRef':row['objectRef'],'ink':ink}})
    if native_refusals:out['unread'].append('native-geometry-partial')
    for chain in paths:
        if len(chain['points'])>20000:raise ValueError('VAC joined trace sample bound')
        parts=[fragments[i] for i,_ in chain['parts']];ink=parts[0]['ink'];refs=[f['id'] for f in parts];metadata=associate(chain['points'],cs,glyphs,ink,kind,text,budget,competitors=[p['points'] for p in paths])
        _legend_metadata(metadata,parts[0]['styleKey'],legend_types)
        metadata['directionSigns']=_direction_signs(set(refs),ink,arrows,sha256,page,budget)
        hands=[];runways=set()
        for row in turns:
            budget.charge();source=row.get('source') or {};r=[source.get('turnRef'),*source.get('turnRefs',[])]
            if any(ref in r or ref.split(':')[0] in r for ref in refs):hands.append(row['hand']);runways.add(row['runway'])
        metadata.update(hands=sorted(set(hands)),runways=sorted(runways))
        source={'sha256':sha256,'page':page,'cycle':cycle,'fragments':refs,'ink':ink,**({'symbolReferences':[f['symbolProof'] for f in parts if 'symbolProof'in f]} if any('symbolProof'in f for f in parts) else {}),'strokePatterns':[{'fragment':f['id'],'pattern':f['strokePattern'],'widthPdfPt':f['strokeWidthPt'],'captureFamily':f['captureFamily']} for f in parts]}
        entry=_entry(chain,fragments,arrows,metadata,budget) if re.search(r'VISUAL\s+LANDING|ATTERRISSAGE\s+[AÀ]\s+VUE',text,re.I) or kind=='VACH' else None
        if entry is not None:
            _entry_runway_binding(entry,metadata,set(refs),turns,sha256,page,kind,objects,budget)
            if len(out['entryIndications'])>=MAX_ENTRIES:raise ValueError('VAC entry-indication bound')
            out['entryIndications'].append({'kind':'entry-indication','drawable':False,**entry,'metadata':metadata,'chartKind':kind,'source':source});continue
        if len(out['traces'])>=MAX_TRACES:raise ValueError('VAC drawn-trace count bound')
        reduced=simplify(chain['points'],budget);reconstructions=[j for j in chain['joins'] if j['reconstructed']];unread=list(metadata['unread'])
        if not reduced['withinTolerance']:unread.append('characteristic-approximation-over-tolerance')
        out['traces'].append({'id':'track-p'+str(page)+'-'+str(len(out['traces'])),'kind':'drawn-track','drawable':True,'pointsPdf':reduced['points'],'closed':chain['closed'],'geometryCompleteness':'complete' if chain['closed'] else 'partial','sourcePointCount':reduced['sourcePointCount'],'simplification':{k:v for k,v in reduced.items() if k not in ('points','sourceIndices')},'reconstructions':reconstructions,'metadata':metadata,'source':source,'requiresReview':True,'unread':sorted(set(unread))})
        out['stats']['reconstructions']+=len(reconstructions)
    for ref in sorted(set(qualified)-used_auxiliary):
        out['unresolved'].append({'reason':'auxiliary-entry-unread','fragment':ref,'source':qualified[ref]['source']})
    out['stats'].update(traces=len(out['traces']),entryIndications=len(out['entryIndications']),legendSamples=len(legends),nativeUnreadFragments=len(native_refusals),unresolved=len(out['unresolved']),work=budget.work)
    if len(out['unresolved'])>MAX_UNRESOLVED:raise ValueError('VAC track unresolved count bound')
    if len(json.dumps(out,ensure_ascii=False,allow_nan=False,separators=(',',':')))>MAX_OUTPUT:raise ValueError('VAC track output bound')
    return out
