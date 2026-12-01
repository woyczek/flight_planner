"""Published ENR direction/level-series evidence, shared by layout families (the native-PDF families of Denmark, Italy and Switzerland; the HTML families come with their own lot).

F/B follow the printed route's first-to-second point order. Course angles never
establish traffic permission. Blank or unsupported evidence stays unknown.
"""
import re

ARROWS={'↓':'F','↑':'B','\uf0af':'F','\uf0ad':'B'}


def columns(values,layout):
    result={};evidence=[];unread=[]
    mode=layout.get('mode','arrows-by-series')
    for label,index in layout.get('columns',{}).items():
        if index>=len(values):return {}
        raw=' '.join(values[index].split());evidence.append({'column':label,'text':raw})
        text=re.sub(r'\(\d+\)','',raw).strip()
        if text in ('','-','NIL','None'):continue
        if mode=='arrows-by-series':
            signs={ARROWS[c] for c in text if c in ARROWS}
            rest=''.join(c for c in text if c not in ARROWS).strip()
            if not signs or rest:unread.append(raw);continue
            for sign in signs:result.setdefault(sign,set()).add(label.lower())
        elif mode=='series-by-direction':
            terms={s.lower() for s in re.findall(r'\b(?:Odd|Even)\b',text,re.I)}
            if not terms or re.sub(r'\b(?:Odd|Even)\b|[/,\s]','',text,flags=re.I):unread.append(raw);continue
            result.setdefault(label,set()).update(terms)
        else:raise ValueError('unknown ENR direction layout')
    if unread or not result:return {'directionUnread':unread or ['blank-direction-columns'],'directionEvidence':evidence}
    direction='FB' if set(result)=={'F','B'} else next(iter(result))
    return {'dir':direction,'levelDirections':{k:sorted(v) for k,v in result.items()},
            'directionEvidence':{'method':mode,'columns':evidence,'reference':'printed-route-point-order'}}


def html_cells(expanded,layout,previous=None):
    """The direction of ONE leg of an HTML table, from its cells laid out by column (`aip.html_tables.grid`): the published columns, or — when `continue_unbordered` — the direction of the leg before when the cells of the direction have no text and no top border (the page draws ONE arrow for several legs)."""
    from aip.html_tables import cell_text
    values=[cell_text(c) for c in expanded]
    facts=columns(values,layout)
    indices=list(layout.get('columns',{}).values())
    if (layout.get('continue_unbordered') and not facts.get('dir') and previous and previous.get('dir')
            and all(i<len(expanded) and expanded[i] is not None and not cell_text(expanded[i])
                    and re.search(r'border-top\s*:\s*0(?:px)?(?:\s+solid)?\s*;',(expanded[i]['attrs'].get('style') or '')[:400],re.I) for i in indices)):
        return {'dir':previous['dir'],'levelDirections':previous['levelDirections'],
                'directionEvidence':{'method':'explicit-unbroken-direction-column','reference':'printed-route-point-order',
                    'columns':previous['directionEvidence']['columns']}}
    return facts


def html_groups(rows,layout):
    """The direction of the legs that the page ITSELF groups: the visible arrows of the cells that carry the same published group (an attribute and a pattern of the layout), per route, read as one direction."""
    from aip.html_tables import cells,cell_text
    grouped={};scope=None
    for row,expanded in rows:
        if row['deleted']:continue
        if row['attrs'].get(layout['scope_attribute'])==layout['scope_value']:
            values=cells(row);match=re.fullmatch(layout['scope_pattern'],values[0]) if values else None
            scope=match[1] if match else None
        if scope is None:continue
        for label,index in layout['columns'].items():
            if index>=len(expanded) or expanded[index] is None:continue
            cell=expanded[index];group=cell['attrs'].get(layout['group_attribute']) or ''
            if not re.fullmatch(layout['group_pattern'],group):continue
            grouped.setdefault((scope,group),{}).setdefault(label,set()).add(cell_text(cell))
    facts={}
    for key,columns_text in grouped.items():
        values=['']*(max(layout['columns'].values())+1)
        for label,index in layout['columns'].items():values[index]=' '.join(sorted(columns_text.get(label,set())))
        value=columns(values,layout)
        if value.get('dir'):
            value['directionEvidence'].update(method='explicit-published-direction-group',group=key[1])
        facts[key]=value
    return facts


def apply(segment,facts):
    segment.update(facts)
    if facts.get('dir') in ('F','B','FB'):
        segment['incomplete']=[x for x in segment.get('incomplete',[]) if x!='direction']
    return segment


def audit(segments):
    from route_engine.directions import valid_metadata
    readable=lambda s:s.get('dir') in ('F','B','FB') and valid_metadata(s)
    known=sum(readable(s) for s in segments)
    return {'required':True,'complete':known==len(segments),'known':known,'unknown':len(segments)-known,
            'unread':[{'route':s['route'],'a':s['a']['id'],'b':s['b']['id'],'page':s.get('page')} for s in segments if not readable(s)]}


def named_band_notes(segments,texts,layout):
    """Bind a published directional limit to a unique contiguous named chain.

    The endpoint order supplies the restricted direction, including intermediate
    fixes. Compass words are retained as evidence, never converted to bearings.
    """
    for page,text in enumerate(texts,1):
        for line in text.splitlines():
            if len(line)>400 or not re.search(layout['trigger'],line,re.I):continue      # a printed note is a short line: a long one is never searched (bounded scan)
            match=re.fullmatch(layout['pattern'],line.strip(),re.I)
            scoped=[s for s in segments if s.get('page')==page]
            candidates=[]
            if match:
                origin,target=match['origin'],match['target']
                for route in {s['route'] for s in scoped}:
                    route_segments=[s for s in scoped if s['route']==route]
                    for direction,start,end in (('F','a','b'),('B','b','a')):
                        chain=[];current=origin
                        while current!=target and len(chain)<=len(route_segments):
                            following=[s for s in route_segments if s[start]['id']==current and s not in chain]
                            if len(following)!=1:break
                            edge=following[0];chain.append(edge);current=edge[end]['id']
                        if current==target and chain:candidates.append((direction,chain))
            if len(candidates)!=1:
                for segment in scoped:
                    segment.pop('dir',None);segment.pop('levelDirections',None)
                    segment['directionUnread']=['unresolved-directional-level-note']
                continue
            direction,chain=candidates[0]
            for segment in chain:
                value=int(match['level'])*100
                band=segment.setdefault('directionBands',{}).setdefault(direction,{})
                limit=layout['limit']
                band[limit]=min(band.get(limit,value),value) if limit=='upper' else max(band.get(limit,value),value)
                band[limit+'Exclusive']=layout.get('exclusive',True)
                segment.setdefault('directionEvidence',{}).setdefault('notes',[]).append({'page':page,'text':line.strip()})


def main(argv=None):
    """Read-only audit of explicit GeoJSON source files; no network or install."""
    import argparse,json
    from pathlib import Path
    from route_engine.directions import valid_metadata
    parser=argparse.ArgumentParser(description='Audit published ENR permissions in retained GeoJSON sources')
    parser.add_argument('files',nargs='+',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args(argv);reports=[]
    for path in args.files:
        if path.stat().st_size>32*1024*1024:parser.error('GeoJSON exceeds 32 MiB')
        value=json.loads(path.read_text(encoding='utf-8'))
        legs=[f['properties'] for f in value.get('features',[]) if f.get('properties',{}).get('sog')=='airway']
        known=sum(p.get('dir') in ('F','B','FB') and valid_metadata(p) for p in legs)
        nil=not legs and bool(value.get('routeSections')) and all(s.get('state')=='published-NIL' for s in value['routeSections'])
        reports.append({'file':str(path),'source':value.get('name'),'segments':len(legs),'known':known,
                        'unknown':len(legs)-known,'publishedNil':nil,'complete':known==len(legs) and (bool(legs) or nil)})
    report={'complete':all(r['complete'] for r in reports),'sources':reports}
    body=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(body,encoding='utf-8')
    print(body,end='')
    return 0 if report['complete'] else 1


if __name__=='__main__':raise SystemExit(main())
