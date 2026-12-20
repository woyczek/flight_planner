"""Find regional published FRA paths between explicitly unverified DCT bridges.
Only physical nodes receive proposed bridges. FRA I states cannot be entered or
left via these bridges: source E/X/A/D gateways remain mandatory.
"""
import collections,datetime as dt,math
from . import clock      # l'horloge du calcul : l'instant du vol, et ce que le graphe régional apprend du temps
from . import engine,planning,geo,graph_build   # SOG-0081 : imports relatifs ; SOG-0468 (3) : geo.R_NM

def project(p,a,b):
    # A planar longitude/latitude projection wrongly displaced the corridor by
    # >100 NM around Paris on a long Scandinavia–Spain flight.
    def bearing(x,y):
        la,lb=math.radians(x['lat']),math.radians(y['lat']);dl=math.radians(y['lon']-x['lon'])
        return math.atan2(math.sin(dl)*math.cos(lb),math.cos(la)*math.sin(lb)-math.sin(la)*math.cos(lb)*math.cos(dl))
    length=engine.nm(a,b)/geo.R_NM
    if length<1e-10:return 0,engine.nm(a,p)
    delta=engine.nm(a,p)/geo.R_NM;angle=bearing(a,p)-bearing(a,b)
    along=math.atan2(math.sin(delta)*math.cos(angle),math.cos(delta));t=along/length
    cross=abs(math.asin(max(-1,min(1,math.sin(delta)*math.sin(angle)))))*geo.R_NM
    return t,cross if 0<=t<=1 else engine.nm(p,a if t<0 else b)

def build(request,nav,rad,anchors,samples,required_area=None,prepare_only=False):
    if not request.get('enable_fra',True) or request.get('unable_rnav') or not nav.fra.book:return None
    when=clock.now()      # l'instant du vol, lu à l'horloge du calcul (route_engine/clock.py)
    dep,arr=request['dep'],request['arr'];fl=int(request['fl']);via=engine.via_points(request)
    cache_key=engine.json.dumps([dep,arr,fl,via,when.isoformat(),samples,{k:request.get(k) for k in ['objective','fra_preference','speed_kt','climb_fpm','descent_fpm','_fuel_model']}],sort_keys=True)
    if not hasattr(nav,'_fra_recovery_graph_cache'):nav._fra_recovery_graph_cache={}
    if cache_key not in nav._fra_recovery_graph_cache:
        last=next(reversed(nav._fra_graph_cache),None)      # le graphe de route libre le plus récemment servi, LUI seul : celui que le moteur gardait quand il n'en gardait qu'un (graph_build.KEEP)
        cached=nav._fra_graph_cache[last] if last is not None and last[:5]==(dep,arr,fl,True,tuple(via)) and last[5]==graph_build.when_key(when) else None
        recovery=clock.open_horizon()      # ce que CE graphe régional apprend du temps, gardé avec lui (clock.py) ; refermé plus bas
        if cached is not None:clock.replay(graph_build._horizons(nav,'_fra_graph_horizons').get(last))
        if cached is None:
            with clock.record() as horizon:
                cached=nav.fra.graph(nav.graph(None),dep,arr,fl,when,via,True)
            made=(dep,arr,fl,True,tuple(via),graph_build.when_key(when),'normal')
            nav._fra_graph_cache[made]=cached
            graph_build._horizons(nav,'_fra_graph_horizons')[made]=horizon
            while len(nav._fra_graph_cache)>graph_build.KEEP:      # un graphe retiré part avec son horizon
                old=next(iter(nav._fra_graph_cache));nav._fra_graph_cache.pop(old);graph_build._horizons(nav,'_fra_graph_horizons').pop(old,None)
        source=cached
        # Limit the regional graph to a corridor around every imposed portion.
        near_cache={};projection_cache={}
        latlo=min(nav.nodes[k]['lat'] for k in anchors)-3;lathi=max(nav.nodes[k]['lat'] for k in anchors)+3
        lonlo=min(nav.nodes[k]['lon'] for k in anchors)-5;lonhi=max(nav.nodes[k]['lon'] for k in anchors)+5
        def projected(key,a,b):
            p=nav.nodes[key];cache_key=(p['lat'],p['lon'],a,b)
            if cache_key not in projection_cache:projection_cache[cache_key]=project(p,nav.nodes[a],nav.nodes[b])
            return projection_cache[cache_key]
        def near(key,width=130):
            p=nav.nodes[key];cache_key=(p['lat'],p['lon'])
            if cache_key not in near_cache:
                near_cache[cache_key]=latlo<=p['lat']<=lathi and lonlo<=p['lon']<=lonhi and any(-.03<=t<=1.03 and distance<=width for a,b in zip(anchors,anchors[1:]) for t,distance in [projected(key,a,b)])
            return near_cache[cache_key]
        vertices={u for u in source if near(u)}|{v for es in source.values() for v,e in es if near(v)}
        g=engine.RoutingGraph({u:[(v,e) for v,e in es if v in vertices and isinstance(e.get('lower'),(int,float)) and isinstance(e.get('upper'),(int,float)) and e['lower']<=fl*100] for u,es in source.items() if u in vertices})
        # Source physical E/X gateways (and airway nodes) can receive proposed
        # bridges, but private |FRA| states and I-only physical points cannot.
        physical={k for k in vertices if '|' not in k}
        entry_areas=collections.defaultdict(set)
        for u,es in g.items():
            if '|' not in u:
                for v,e in es:
                    if e.get('kind')=='FRA_GATE' and '|FRA|' in v:entry_areas[u].add(e['fra_area'])
        physical.update(anchors);physical.update(samples)
        for k in physical:g.setdefault(k,[])
        def bridge(a,b):
            if a==b:return
            distance=engine.nm(nav.nodes[a],nav.nodes[b])
            if distance<.1:return
            g[a].append((b,dict(route='DCT',kind='DCT_PROPOSAL',nm=distance,lower=0,upper=fl*100)))
        for a,b in zip(anchors,anchors[1:]):
            distance=engine.nm(nav.nodes[a],nav.nodes[b]);layers=max(1,math.ceil(distance/120));buckets=collections.defaultdict(list)
            for key in physical:
                t,off=projected(key,a,b)
                if 0<t<1 and off<=100:buckets[min(layers-1,int(t*layers))].append((t,key))
            buckets[-1].append((0,a));buckets[layers].append((1,b))
            present=sorted(buckets)
            for i,bucket in enumerate(present[:-1]):
                targets=[item for next_bucket in present[i+1:i+3] for item in buckets[next_bucket]]
                for t,u in buckets[bucket]:
                    chosen=sorted(((engine.nm(nav.nodes[u],nav.nodes[v]),v) for t2,v in targets if t2>t),key=lambda item:item[0])[:7]
                    # Reserve links toward each nearby FRA entry, so dense airway
                    # nodes cannot crowd all FRA gateways out of the shortlist.
                    regional=collections.defaultdict(list)
                    for t2,v in targets:
                        if t2<=t:continue
                        for area in entry_areas.get(v,()):regional[area].append((engine.nm(nav.nodes[u],nav.nodes[v]),v))
                    for values in regional.values():chosen+=sorted(values)[:2]
                    for _,v in chosen:bridge(u,v)
            # Always retain a proposal along the explicit sample chain as a backbone.
            between=sorted((projected(k,a,b)[0],k) for k in samples if k not in [a,b] and 0<projected(k,a,b)[0]<1 and projected(k,a,b)[1]<100)
            chain=[a,*[k for t,k in between],b]
            for u,v in zip(chain,chain[1:]):bridge(u,v)
        blocks=rad.blocks(dep,arr,None);points={b['point'] for b in blocks if b['kind']=='point'}
        segments={(b['via'],b['start'],b['end']) for b in blocks if b['kind']=='segment' and b.get('lower_ft') is None}
        for u,es in list(g.items()):
            g[u]=[(v,dict(e,_cost=planning.edge_cost(e,request)*(4 if e.get('kind')=='DCT_PROPOSAL' else 1))) for v,e in es if nav.nodes[u]['id'] not in points and nav.nodes[v]['id'] not in points and (e['route'],nav.nodes[u]['id'],nav.nodes[v]['id']) not in segments]
        options=engine.profile_options(request)
        g.flight=dict(options,departure=engine.flight_profile.elevation(dep,nav.ads[dep].get('elev')),arrival=engine.flight_profile.elevation(arr,nav.ads[arr].get('elev')),ceiling=fl*100)
        clock.close_horizon(recovery)
        nav._fra_recovery_graph_cache={cache_key:g}
        nav._fra_recovery_horizons={cache_key:recovery}
        nav._fra_graph_cache.clear()
        graph_build._horizons(nav,'_fra_graph_horizons').clear()
        del source,cached
    else:clock.replay(getattr(nav,'_fra_recovery_horizons',{}).get(cache_key))      # le graphe régional gardé rejoue les heures jugées à sa construction
    prepared=nav._fra_recovery_graph_cache[cache_key]
    g=engine.RoutingGraph(prepared);g.flight=prepared.flight;g.required_fra_area=required_area
    if prepare_only:return g
    path=nav.constrained_path(g,anchors[0],anchors[-1],anchors[1:-1],require_fra=True,max_work=engine.RECOVERY_WORK)      # SOG-0571 : bornée en TRAVAIL (le budget d'états ne coupait pas : 16 000 états pouvaient prendre 111 s)
    if not path:return None
    # Group actual consecutive FRA edges; zero-distance E/X gates are not
    # displayed as legs, but were indispensable to the search above.
    clean=[(u,v,e) for u,v,e in path if e.get('kind')!='FRA_GATE'];groups=[]
    for edge in clean:
        u,v,e=edge;status='fra' if e.get('kind')=='FRA' else 'candidate' if e.get('kind')=='DCT_PROPOSAL' else 'base'
        key=(status,e.get('fra_area'))
        if groups and key==groups[-1][0] and status!='candidate' and nav.nodes[u]['id'] not in via:groups[-1][1].append(edge)
        else:groups.append((key,[edge]))
    pieces=[];records={(r['area'],r['row']):r for r in nav.fra.records}
    for (status,area),edges in groups:
        first,last=edges[0],edges[-1];piece=dict(start=nav.nodes[first[0]],end=nav.nodes[last[1]],status=status,fra_area=area,
            route=nav.format_path(nav.nodes[first[0]]['id'],edges,via),distance_nm=round(sum(e['nm'] for u,v,e in edges),1))
        if status=='fra':
            start_record=records[(area,first[2]['fra_rows'][0])];end_record=records[(area,last[2]['fra_rows'][-1])]
            enter='E' if 'E' in start_record['enroute'] else 'D' if 'D' in start_record['terminal'] and nav.fra.airport_match(start_record['dep'],dep) else 'I'
            leave='X' if 'X' in end_record['enroute'] else 'A' if 'A' in end_record['terminal'] and nav.fra.airport_match(end_record['arr'],arr) else 'I'
            piece.update(from_role=enter,to_role=leave,lower=max(e['lower'] for u,v,e in edges),upper=min(e['upper'] for u,v,e in edges),
                note='Liaison FRA issue des points publiés : entrée '+enter+', sortie '+leave+'. Volumes, NPZ et conditions complexes restent hors validation.')
        else:piece['note']='Airways présentes en base.' if status=='base' else 'Raccord DCT géométrique proposé, hors validation.'
        pieces.append(piece)
    return path,pieces


def windowed(request,nav,rad,anchors,base_path):
    """Retain regional FRA solutions even if a many-via global search times out.
    Private FRA states are kept throughout each window, so imposed I points do
    not become invented exits. The assembled flight is rechecked by the caller.
    """
    import time
    if not request.get('enable_fra',True) or request.get('unable_rnav') or not base_path:return None
    cache=getattr(nav,'_fra_recovery_graph_cache',{})
    if not cache:return None
    prepared=next(iter(cache.values()));entries=collections.defaultdict(set);exits=collections.defaultdict(set);membership=collections.defaultdict(set)
    for u,es in prepared.items():
        if '|FRA|' in u:membership[u.split('|FRA|')[0]].add(u.split('|FRA|')[1].rsplit('|',1)[0])
        for v,e in es:
            if e.get('kind')!='FRA_GATE':continue
            if '|FRA|' in v:entries[u].add(e['fra_area'])
            else:exits[v].add(e['fra_area'])
    candidates=[]
    for i,a in enumerate(anchors[:-1]):
        for j in range(i+1,len(anchors)):
            for area in entries[a]&exits[anchors[j]]:
                if all(area in membership[k] for k in anchors[i+1:j]):candidates.append((i,j,area))
    vertices=[base_path[0][0],*[b for a,b,e in base_path]];locations=[];cursor=0
    for anchor in anchors:
        try:cursor=vertices.index(anchor,cursor);locations.append(cursor)
        except ValueError:return None
    selected=[];begun=time.perf_counter();fl=int(request['fl'])
    def compose(windows):
        result=[];cursor=0
        for i,j,path in sorted(windows):
            result.extend(base_path[cursor:locations[i]]);result.extend(path);cursor=locations[j]
        result.extend(base_path[cursor:]);return result
    def feasible(path):
        legs=[dict(start=nav.nodes[u],end=nav.nodes[v],via=e['route'],kind=e.get('kind','AIRWAY'),nm=e['nm'],lower=e.get('lower'),upper=e.get('upper'),node_constraints=e.get('node_constraints'),planned_speed_kt=e.get('planned_speed_kt')) for u,v,e in path if e.get('kind')!='FRA_GATE']
        p=engine.flight_profile.build(legs,engine.flight_profile.elevation(request['dep'],nav.ads[request['dep']].get('elev')),engine.flight_profile.elevation(request['arr'],nav.ads[request['arr']].get('elev')),fl,**engine.profile_options(request),strategy='adapt')
        return p['feasible']
    for i,j,area in sorted(candidates,key=lambda c:c[1]-c[0],reverse=True):
        if len(selected)>=3:break      # SOG-0524 : plus de limite de 3 s : chaque recherche est bornée en états (la phase), le garde-fou de temps seul interrompt
        if any(i<oldj and j>oldi for oldi,oldj,path in selected):continue
        g=engine.RoutingGraph({u:[(v,e) for v,e in es if e.get('kind') in ['FRA','FRA_GATE'] and e.get('fra_area')==area] for u,es in prepared.items()})
        exit_caps=[min(e['upper'],fl*100) for u,es in g.items() for v,e in es if v==anchors[j] and e.get('kind')=='FRA_GATE']
        if not exit_caps:continue
        g.flight=dict(prepared.flight,arrival=max(exit_caps));g.required_fra_area=area
        initial=(prepared.flight['departure'],)*2 if i==0 else (0,fl*100)
        try:path=nav.constrained_path(g,anchors[i],anchors[j],anchors[i+1:j],require_fra=True,initial_band=initial,max_work=engine.RECOVERY_WORK)
        except ValueError:continue
        if path and feasible(compose([*selected,(i,j,path)])):selected.append((i,j,path))
    if not selected:return None
    result=compose(selected)
    # Use the same presentation grouping as a global solution, without rerunning
    # the expensive full-route search.
    clean=[(u,v,e) for u,v,e in result if e.get('kind')!='FRA_GATE'];pieces=[]
    records={(r['area'],r['row']):r for r in nav.fra.records}
    def roles(e):
        a=records[(e['fra_area'],e['fra_rows'][0])];b=records[(e['fra_area'],e['fra_rows'][-1])]
        return ('E' if 'E' in a['enroute'] else 'D' if 'D' in a['terminal'] and nav.fra.airport_match(a['dep'],request['dep']) else 'I',
            'X' if 'X' in b['enroute'] else 'A' if 'A' in b['terminal'] and nav.fra.airport_match(b['arr'],request['arr']) else 'I')
    for u,v,e in clean:
        status='fra' if e.get('kind')=='FRA' else 'candidate' if e.get('kind')=='DCT_PROPOSAL' else 'base'
        if pieces and status!='candidate' and pieces[-1]['status']==status and pieces[-1].get('fra_area')==e.get('fra_area'):
            piece=pieces[-1];piece['end']=nav.nodes[v];piece['distance_nm']=round(piece['distance_nm']+e['nm'],1);piece['route']+=' '+e['route']+' '+nav.nodes[v]['id']
            if status=='fra':piece['to_role']=roles(e)[1]
        else:pieces.append(dict(start=nav.nodes[u],end=nav.nodes[v],status=status,fra_area=e.get('fra_area'),route=nav.format_path(nav.nodes[u]['id'],[(u,v,e)]),distance_nm=round(e['nm'],1),
            from_role=e.get('from_role'),to_role=e.get('to_role'),note='Portion FRA régionale conservée ; le vol complet reste à contrôler.' if status=='fra' else 'Airway de base.' if status=='base' else 'Raccord DCT proposé.'))
        if status=='fra':pieces[-1]['from_role']=pieces[-1]['from_role'] if pieces[-1]['from_role'] in ['E','D'] else roles(e)[0];pieces[-1]['to_role']=roles(e)[1]
    return result,pieces


def upper_regions(request,nav,anchors,exclude=()):
    """Dedicated upper FRA regions close to the imposed great-circle corridor."""
    from . import fra   # SOG-0081 : import relatif
    when=clock.now()      # l'instant du vol, lu à l'horloge du calcul (route_engine/clock.py)
    fl=int(request['fl']);groups=collections.defaultdict(lambda:{'E':[],'X':[]})
    for record in nav.fra.records:
        if record['area'] in exclude or record['lower'] is None or record['lower']<30000 or not nav.fra.eligible(record,fl,when):continue
        for index,(a,b) in enumerate(zip(anchors,anchors[1:])):
            t,off=project(nav.nodes[record['key']],nav.nodes[a],nav.nodes[b])
            if not 0<t<1 or off>80:continue
            for role in ['E','X']:
                if role in record['enroute'] and fra.parity(record['flos'],fl,role):groups[record['area']][role].append((index,t,off))
    result=[]
    for area,roles in groups.items():
        pairs=[((e[2]+x[2])/2,e[0],x[1]-e[1]) for e in roles['E'] for x in roles['X'] if e[0]==x[0] and x[1]-e[1]>.005]
        if pairs:result.append((min(pair[0] for pair in pairs),area))
    return [area for _,area in sorted(result)]
