"""La construction du graphe d'une demande (Nav.routing_graph, sorti de engine.py qui avait atteint sa taille plafond) : le réseau au niveau
demandé, la route libre, les procédures, les raccords des terrains, les liaisons, le coût des arêtes, puis les bandes des règles RAD. Le corps est
celui de engine.py, inchangé ; les noms du moteur (garde-fous, formules, RoutingGraph) sont lus dans SON module au moment de l'appel
(type(nav).__module__ : le lanceur, ou engine.py lancé seul), si bien qu'un essai qui les remplace dans engine les voit ici aussi."""
import collections
import json
import sys

from . import below_airways, clock      # l'horloge du calcul : chaque graphe gardé garde aussi ce que sa construction a appris du temps

KEEP=2      # les graphes gardés d'une demande à la suivante (la base et la route libre) : celui de la route de tête et celui du niveau des alternatives
COST_ONLY=('objective','fra_preference','_fuel_model')      # les champs que seul le coût des arêtes lit (planning.edge_cost) : les changer garde la structure du graphe


def build(self,*args,**kwargs):
    """Nav.routing_graph : _build, la pile des horizons de l'horloge remise si une exception passe (une construction interrompue n'en laisse
    aucun ouvert)."""
    frames=clock.mark()
    try:
        return _build(self,*args,**kwargs)
    finally:
        clock.restore(frames)


def when_key(when):
    """L'instant d'une clé de cache : entier, secondes comprises. Un horizon rejoué porte des durées relatives à l'instant qui l'a fait :
    à la minute, une demande de la même minute plus tard rejouerait une borne trop loin (lecture d'AeroDB, 20/12)."""
    return when.isoformat(timespec='seconds')


def _horizons(self,name):
    """Le dictionnaire des horizons d'un cache du Nav (même clé que le cache) ; vidé avec lui (Nav.release_graph_caches)."""
    return self.__dict__.setdefault(name,{})


def _build(self,dep,arr,fl,radius,blocks=(),profile_options=None,allow_steps=False,via=(),when=None,enable_fra=True,terminal=None):
    E=sys.modules[type(self).__module__]      # le module du moteur de CE Nav, lu à l'appel
    DEADLINE,SEARCH_CAP_S,interrupted,RoutingGraph,nm,planning,flight_profile,dt=E.DEADLINE,E.SEARCH_CAP_S,E.interrupted,E.RoutingGraph,E.nm,E.planning,E.flight_profile,E.dt
    terminal=terminal or {}
    strict=bool(terminal.get('_level_lock'))      # SOG-0532 : niveau constant (le défaut ; des paliers seulement si l'utilisateur les demande) : le graphe garde TOUTES les voies, la recherche exclut celles dont l'étendue ne contient pas le niveau (sauf montée et descente, avec marge)
    cost_fields={k:terminal.get(k) for k in ['objective','fra_preference','unable_rnav','use_procedures','dep_runway','arr_runway','terminal_speed_kt','speed_kt','climb_fpm','descent_fpm','_fuel_model','search_density','_rad_avoid','_no_dep_restrict','_no_fra_cap']}      # climb_fpm et descent_fpm : lus par terminal_gates (revue de Sécurisation) : deux demandes de montées différentes ne partagent pas un graphe
    cache_key=json.dumps([dep,arr,fl,radius,blocks,profile_options,allow_steps,strict,via,str(when),enable_fra,cost_fields,sorted((getattr(self,'fra_floors',None) or {}).items())],sort_keys=True)
    if not hasattr(self,'_routing_cache'):self._routing_cache=collections.OrderedDict()
    if cache_key in self._routing_cache:
        self.graph_seconds=0.0
        clock.replay(_horizons(self,'_routing_horizons').get(cache_key))      # le graphe gardé rejoue les heures que sa construction a jugées
        return self._routing_cache[cache_key]
    whole=clock.open_horizon()      # ce que la construction de CE graphe apprend du temps (gardé avec lui, plus bas)
    import time
    if not hasattr(self,'_routing_base'):self._routing_base=collections.OrderedDict()
    base_key=json.dumps([dep,arr,fl,radius,profile_options,allow_steps,strict,via,str(when),enable_fra,{k:v for k,v in cost_fields.items() if k not in ('_rad_avoid',)+COST_ONLY},sorted((getattr(self,'fra_floors',None) or {}).items())],sort_keys=True)      # SOG-0468 (1) : le graphe SANS les règles RAD (la construction, 1 à 3 s) ne dépend ni des interdictions ni des évitements : une reprise RAD ne le refait pas, elle n'applique que ses règles
    base=self._routing_base.get(base_key)
    if base is not None:
        self._routing_base.move_to_end(base_key)      # le plus récemment servi part en dernier
        clock.replay(_horizons(self,'_base_horizons').get(base_key))
    else:base_horizon=clock.open_horizon()
    if base is None:
        E.halt()      # l'arrêt demandé : avant de construire un graphe
        if DEADLINE is not None and time.perf_counter()>DEADLINE:raise interrupted(round(SEARCH_CAP_S))      # SOG-0524 : plus de graphe écarté « faute de temps » (la réponse dépendait de la charge du poste) : seul le garde-fou de temps interrompt

    built=time.perf_counter()
    point_rules=collections.defaultdict(list);segment_rules=collections.defaultdict(list);procedure_rules=collections.defaultdict(list)
    chain_blocks=[]
    for rule in blocks:
        if rule['kind']!='segment' or rule['via']=='DCT':continue
        if not hasattr(self,'_rad_chain_cache'):self._rad_chain_cache={}
        chain_key=(rule['via'],rule['start'],rule['end'])
        if chain_key not in self._rad_chain_cache:
            route_graph=self.graph(None,rule['via']);paths=[]
            for a in self.ids.get(rule['start'],[]):
                for b in self.ids.get(rule['end'],[]):
                    path=self.path(route_graph,a,b)
                    if path:paths.append(path)
            self._rad_chain_cache[chain_key]=min(paths,key=lambda path:sum(e['nm'] for a,b,e in path)) if paths else []
        for a,b,e in self._rad_chain_cache[chain_key]:chain_blocks.append(dict(rule,start=self.nodes[a]['id'],end=self.nodes[b]['id']))
    for rule in [*blocks,*chain_blocks,*terminal.get('_rad_avoid',[])]:
        if rule['kind']=='compel':continue      # SOG-0354 L5 (4) défaut 4 : « passer par X à côté de Y » : lu par la route libre (graph.rad_compel), pas un blocage du graphe
        if rule['kind']=='point':point_rules[rule['point']].append(rule)
        elif rule['kind']=='procedure':procedure_rules[rule['procedure_id']].append(rule)
        else:segment_rules[(rule['via'],rule['start'],rule['end'])].append(rule)
    def relevant_rules(a,b,e):
        return point_rules.get(a,[])+point_rules.get(b,[])+segment_rules.get((e['route'],a,b),[])+procedure_rules.get(e.get('procedure_id'),[])
    if base is None:
        self.__dict__.get('_routing_costed',{}).clear()      # le coût d'un ancien graphe ne reste pas pendant qu'on construit le nouveau
        if dep==arr: raise ValueError('Choisir deux aérodromes différents.')
        if dep not in self.ads or arr not in self.ads: raise ValueError('Aérodrome absent d’AeroDB : '+(dep if dep not in self.ads else arr))
        a,b=self.resolve(dep),self.resolve(arr); g=self.graph(None if (allow_steps or strict) else fl)
        terminal=terminal or {}
        when=when or dt.datetime.combine(self.date,dt.time(12))
        fra_disc=[]      # SOG-0610 : les entrées et sorties de route libre écartées pour leur seule orientation de niveau (rendues avec la route : `fra_causes`)
        if enable_fra and getattr(self,'fra',None) and self.fra.book:
            key=(dep,arr,fl,allow_steps,tuple(via),when_key(when),terminal.get('search_density','normal'))
            if key not in self._fra_graph_cache:
                with clock.record() as horizon:
                    self._fra_graph_cache[key]=self.fra.graph(g,dep,arr,fl,when,via,allow_steps,terminal.get('search_density','normal'))
                _horizons(self,'_fra_graph_horizons')[key]=horizon
                if not hasattr(self,'_fra_discards'):self._fra_discards={}
                self._fra_discards[key]=list(self.fra.discards)
                while len(self._fra_graph_cache)>KEEP:
                    old=next(iter(self._fra_graph_cache));self._fra_graph_cache.pop(old);self._fra_discards.pop(old,None)
                    _horizons(self,'_fra_graph_horizons').pop(old,None)
            else:
                self._fra_graph_cache[key]=self._fra_graph_cache.pop(key)      # le plus récemment servi part en dernier
                clock.replay(_horizons(self,'_fra_graph_horizons').get(key))
            fra_disc=list(getattr(self,'_fra_discards',{}).get(key,[]))
            g=dict(self._fra_graph_cache[key])      # chaque liste est refaite plus bas (filtre de niveau) avant tout ajout : le dictionnaire seul est copié
        if terminal.get('unable_rnav'):
            rejected=0;unknown=0
            for u in list(g):
                permitted=[]
                for v,e in g[u]:
                    if e.get('kind') in ['FRA','FRA_GATE']:continue
                    info=planning.rnav_edge(self,u,v,e)
                    if info['required'] is False:permitted.append((v,e))
                    elif info['required'] is True:rejected+=1
                    else:unknown+=1
                g[u]=permitted
            if not any(g.values()):raise ValueError(f'Unable RNAV : aucun segment IFR conventionnel confirmé dans ce réseau. {rejected} sens de segments exigent RNAV ; {unknown} ont une exigence inconnue. Aucun DCT de substitution n’a été inventé.')
        floors=None if terminal.get('_no_fra_cap') else getattr(self,'fra_floors',None)      # SOG-0576 (lot C) : `_no_fra_cap` = le repli (aucune route avec les plafonds ramenés aux planchers : refaite UNE fois sans eux) ; SOG-0401 (lot 3) : une voie de la Suisse ou de l'Italie n'existe pas au-dessus du plancher de la route libre (RAD, annexe 3B) : son plafond est ramené à ce plancher (une voie « basse » : évitée, jamais interdite) ; la recherche ne la vole plus à FL350
        capped_any=False
        if floors:
            for u in list(g):
                capped=None
                for k,(other,e) in enumerate(g[u]):
                    f=floors.get(e.get('zone'))
                    if f and e.get('route')!='DCT' and not e.get('procedure_id') and e.get('kind') not in ('FRA','FRA_GATE') and isinstance(e.get('upper'),(int,float)) and e['upper']>f*100:
                        if capped is None:capped=list(g[u])
                        capped[k]=(other,dict(e,upper=f*100,fra_floor_cap=f));capped_any=True
                if capped is not None:g[u]=capped
        incoming=collections.defaultdict(list);top=fl*100      # le filtre de niveau et les arêtes entrantes en un passage (le même ordre)
        for key in list(g):
            kept=g[key]=[(other,e) for other,e in g[key] if isinstance(e.get('lower'),(int,float)) and isinstance(e.get('upper'),(int,float)) and e['lower']<=top and e['upper']>=e['lower']]
            if not kept: del g[key]
            for v,e in kept: incoming[v].append((key,e))
        terminal=terminal or {}; used_procs={}
        if terminal.get('use_procedures',False) and getattr(self,'procedures',None):
            for ad,kind,rwy in [(dep,'SID',terminal.get('dep_runway','')),(arr,'STAR',terminal.get('arr_runway',''))]:
                used_procs[ad]=self.procedures.add_graph(g,ad,kind,rwy,float(terminal.get('terminal_speed_kt',220)),terminal.get('unable_rnav',False),fl*100)
        # DCT fallback is explicit when no complete, connected procedure is available.
        restricted=False
        for airport,isdep in [(a,True),(b,False)]:
            if used_procs.get(dep if isdep else arr):continue
            near=sorted((nm(self.nodes[airport],self.nodes[k]),k) for k in set(g)|set(incoming) if k not in [a,b] and '|FRA|' not in k)
            near=[(d,k) for d,k in near if d<=radius]
            gates,unreachable=self.terminal_gates(airport,isdep,dep if isdep else arr,g,incoming,terminal,radius,{k for d,k in near},self.nodes[b if isdep else a])   # SOG-0161
            near=[(d,k) for d,k in near if k not in unreachable]+gates
            limit_dep=getattr(self,'departure_limit',None)
            if isdep and limit_dep is not None and not terminal.get('_no_dep_restrict'):      # SOG-0547 : limite de raccord de départ CONNUE (RAD) : à 0 NM la route doit commencer au dernier point d'une SID (dct_limits.check) ; les raccords DCT ne vont QU'aux derniers points des SID lues (en partie comprises, volables au niveau) présents dans le graphe et, si la limite N n'est pas nulle, aux points à N NM au plus, jamais à un point plus loin (le plus proche qui n'est le dernier d'aucune SID, au-delà de N, est refusé) ; aucun de ces points : les raccords d'avant ; une recherche sans route avec eux est refaite avec ceux d'avant (`generate`)
                present=set(g)|{v for es in g.values() for v,_ in es}
                ends=set()
                if terminal.get('use_procedures',False) and getattr(self,'procedures',None):ends={k for k in self.procedures.end_points(dep,'SID',terminal.get('dep_runway',''),terminal.get('unable_rnav',False),fl*100) if k in present and k in self.nodes and k!=airport}
                allowed=ends|({k for d,k in near if d<=limit_dep} if limit_dep else set())
                if allowed:near=[(nm(self.nodes[airport],self.nodes[k]),k) for k in sorted(allowed)];restricted=True
            fallback=False
            if not near:      # SOG-0474 : la base n'a PAS le réseau de cet État (la Bosnie : ni point ni voie) : jamais une route perdue ; le dernier point connu, dans la partie principale du réseau à ce niveau, et UN direct jusqu'au terrain, DIT
                far=self.no_network_anchor(airport,isdep,g,incoming,fl,a,b)
                if far is None:below_airways.raise_if_below(self,fl,near=airport,radius=radius,dist=nm)      # O3 : des voies à ce rayon commencent au-dessus du niveau : `below-airways`
                if far is None: raise ValueError(f'Aucun point du réseau au FL{fl:03d} à moins de {radius:g} NM de {self.nodes[airport]["id"]}. Couverture ou niveau insuffisant.')
                near,fallback=[far],True
            for d,k in near:
                ids=(self.nodes[airport]['id'],self.nodes[k]['id']) if isdep else (self.nodes[k]['id'],self.nodes[airport]['id'])
                e=dict(route='DCT',nm=d,connector=True,**({'no_network':True} if fallback else {}))
                if isdep: g.setdefault(airport,[]).append((k,e))
                else: g.setdefault(k,[]).append((airport,e))
        flight0=dict(profile_options or {},departure=flight_profile.elevation(dep,self.ads[dep].get('elev')),arrival=flight_profile.elevation(arr,self.ads[arr].get('elev')),ceiling=fl*100,strict=strict) if strict and profile_options else None
        link=self.bridge_gap(g,a,b,fl,allow_steps,flight0)      # SOG-0476 : l'arrivée n'est PAS atteignable depuis le départ AU NIVEAU DEMANDÉ (un réseau isolé ou plafonné : l'Islande, à 452 NM de celui du Royaume-Uni, ses voies s'arrêtent à FL285) : jamais une route perdue ; UN direct entre les deux parties, dit
        if restricted and link:return self.routing_graph(dep,arr,fl,radius,blocks,profile_options,allow_steps,via,when,enable_fra,dict(terminal,_no_dep_restrict=True))      # SOG-0547 : l'arrivée n'est pas atteignable depuis les derniers points des SID : ce n'est pas une route (un direct de liaison de 200 NM n'en est pas une) ; le graphe est refait avec les raccords d'avant
        if capped_any and link:return self.routing_graph(dep,arr,fl,radius,blocks,profile_options,allow_steps,via,when,enable_fra,dict(terminal,_no_fra_cap=True))      # SOG-0576 (lot C) : l'arrivée n'est pas atteignable AVEC les plafonds des voies de la route libre ramenés aux planchers : le graphe est refait sans eux (un direct de liaison n'est pas la route d'une voie qui existe, enfreinte ; si le réseau n'est pas lié non plus sans eux, c'est le même graphe qu'avant)
        if link:
            gap,u,v=link
            g.setdefault(u,[]).append((v,dict(route='DCT',nm=gap,connector=True,no_network='gap')))
        # An imposed AD is an overflight waypoint, never a landing. Only this
        # explicit simulation connector is added; its altitude stays airborne.
        for ident in via:
            if ident not in self.ads or ident in [dep,arr]:continue
            if terminal.get('unable_rnav'):continue
            waypoint=self.resolve(ident)
            for key in set(g)|{v for es in g.values() for v,_ in es}:
                if key==waypoint or '|PROC|' in key or '|FRA|' in key or key in [a,b]:continue
                distance=nm(self.nodes[waypoint],self.nodes[key])
                if not .1<distance<=radius:continue
                edge=dict(route='DCT',kind='VIA_AD',nm=distance,connector=True,overflight=ident,lower=0,upper=fl*100)
                g.setdefault(waypoint,[]).append((key,edge))
                g.setdefault(key,[]).append((waypoint,edge))
        base=(g,used_procs,a,b,restricted,capped_any,fra_disc)
        clock.close_horizon(base_horizon)
        self._routing_base[base_key]=base
        _horizons(self,'_base_horizons')[base_key]=base_horizon
        while len(self._routing_base)>KEEP:_horizons(self,'_base_horizons').pop(self._routing_base.popitem(last=False)[0],None)
    g,used_procs,a,b,restricted,capped_any,fra_disc=base
    costed=self.__dict__.setdefault('_routing_costed',{})      # le coût des arêtes, pour CE graphe et ces champs de coût : une retouche de coût seul garde la structure
    cost_key=json.dumps([cost_fields.get(k) for k in COST_ONLY],sort_keys=True)
    if costed.get('base') is not g or costed.get('key')!=cost_key:
        costed.clear();cost=planning.edge_coster(terminal)
        costed.update(base=g,key=cost_key,graph={u:[(v,{**e,'_cost':cost(e)}) for v,e in es] for u,es in g.items()})
    g=costed['graph']
    # Apply RAD after SID/STAR and all connectors have been inserted. A rule
    # on a procedure point must affect path finding, not only final checking.
    out={};nodes=self.nodes;pk,sk,rk=set(point_rules),set(segment_rules),set(procedure_rules);ruled=bool(pk or sk or rk)      # une arête qu'aucune règle ne touche passe telle quelle
    for u,edges in g.items():
        if not ruled:out[u]=list(edges);continue
        iu=nodes[u]['id'];allowed=[]
        for v,e in edges:
            iv=nodes[v]['id']
            if iu not in pk and iv not in pk and (e['route'],iu,iv) not in sk and e.get('procedure_id') not in rk:allowed.append((v,e));continue
            relevant=relevant_rules(iu,iv,e)
            if any(rule.get('lower_ft') is None for rule in relevant):continue
            bands=[(e.get('lower') if isinstance(e.get('lower'),(int,float)) else 0,e.get('upper') if isinstance(e.get('upper'),(int,float)) else fl*100)]
            for rule in relevant:
                lo,hi=rule['lower_ft'],rule['upper_ft'];next_bands=[]
                for lower,upper in bands:
                    if hi<lower or lo>upper:next_bands.append((lower,upper));continue
                    if lower<lo:next_bands.append((lower,lo-.01))
                    if hi<upper:next_bands.append((hi+.01,upper))
                bands=next_bands
            allowed.extend((v,dict(e,lower=lower,upper=upper)) if relevant else (v,e) for lower,upper in bands)
        out[u]=allowed
    graph=RoutingGraph(out)
    graph.fra_discards=fra_disc      # SOG-0610
    graph.restricted=restricted      # SOG-0547 : les raccords de départ ont été restreints aux derniers points des SID
    graph.rad_avoid=frozenset(r['point'] for r in (terminal or {}).get('_rad_avoid',[]) if r.get('kind')=='point')      # SOG-0354 L5 (4) défaut 4 : les points qu'une règle RAD fait éviter (repli) : ni entrée ni sortie de route NAT ou de route libre
    graph.rad_compel={r['before']:r['point'] for r in (terminal or {}).get('_rad_avoid',[]) if r.get('kind')=='compel'}      # { Y : X } : Y s'atteint (se quitte) par X (la route libre)
    if profile_options:
        graph.flight=dict(profile_options,departure=flight_profile.elevation(dep,self.ads[dep].get('elev')),arrival=flight_profile.elevation(arr,self.ads[arr].get('elev')),ceiling=fl*100,free_departure=not used_procs.get(dep),free_arrival=not used_procs.get(arr),strict=strict)   # SOG-0161 : sans SID (STAR) lue, la montée (la descente) du raccord est celle que la procédure ferait : supposée libre, dite « repli » par le contrôle
    self.graph_seconds=round(time.perf_counter()-built,3)
    self._graph_cost=max(getattr(self,'_graph_cost',0.0),self.graph_seconds)      # SOG-0475 : le coût d'un graphe de CE calcul (remis à 0 par plan.plan)
    clock.close_horizon(whole)
    self._routing_cache[cache_key]=(graph,a,b)
    _horizons(self,'_routing_horizons')[cache_key]=whole
    if len(self._routing_cache)>1:_horizons(self,'_routing_horizons').pop(self._routing_cache.popitem(last=False)[0],None)
    return graph,a,b
