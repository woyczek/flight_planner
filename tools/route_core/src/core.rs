//! Le cœur porté du moteur de route (tools/route_engine) : graphe en tables, recherche A* à étiquettes d'altitude (Nav._search),
//! coût des arêtes (planning.edge_cost), bandes RAD (fin de Nav.routing_graph), routes de rechange (Nav.alternate_routes).
//! Chaque fonction suit son original ligne à ligne, dans le même ordre d'opérations (mêmes résultats au bit près).
use rustc_hash::{FxHashMap, FxHashSet};
use std::cmp::Ordering;
use std::collections::BinaryHeap;

pub const R_NM: f64 = 3440.065;
const LOW_MARGIN_FT: f64 = 1000.0;
const LOW_ALLOW: f64 = 1.3;
const LOW_PENALTY: f64 = 3.0;
const LOW_CLIMB_MARGIN_FT: f64 = 1000.0;
const DETOUR: f64 = 1.15;

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Kind { None, Airway, Fra, Sid, Star, ApproachLink, FraGate, Other }
impl Kind {
    pub fn of(s: Option<&str>) -> Kind {
        match s { None => Kind::None, Some("AIRWAY") => Kind::Airway, Some("FRA") => Kind::Fra, Some("SID") => Kind::Sid, Some("STAR") => Kind::Star,
            Some("APPROACH_LINK") => Kind::ApproachLink, Some("FRA_GATE") => Kind::FraGate, Some(_) => Kind::Other }
    }
}

/// Les attributs d'une arête qui ne changent pas d'une copie à l'autre (la source).
pub struct EdgeAttr { pub nm: f64, pub kind: Kind, pub turn_free: bool, pub connector: bool, pub perm_err: bool, pub dct: bool, pub route: u32, pub procedure: Option<u32>,
    pub lower: Option<f64>, pub upper: Option<f64>, pub nc: [Option<f64>; 4], pub speed: f64, pub nat_track: Option<u32>, pub has_nat: bool, pub fra_area: Option<u32>, pub series: u8,
    /// Les nombres ENTIERS côté Python (int, pas float) : 1 lower, 2 upper, 4 8 16 32 les contraintes de nœud (start_min, start_max, end_min, end_max).
    pub ity: u8 }

/// Un arc du graphe : la destination, l'arête source, et ce qu'une copie Python (dict(e, …)) y change : bornes, coût.
#[derive(Clone, Copy)]
pub struct Arc { pub v: u32, pub e: u32, pub lower: Option<f64>, pub upper: Option<f64>, pub cost: f64, pub sband: (f64, f64), pub eband: (f64, f64),
    /// Les bornes entières côté Python : 1 et 2 la bande de départ (bas, haut), 4 et 8 celle d'arrivée.
    pub ty: u8 }

pub struct Flight { pub departure: f64, pub ceiling: f64, pub free_departure: bool, pub arrival: f64, pub speed_kt: f64, pub climb_fps: f64, pub descent_fps: f64, pub strict: bool, pub free_arrival: bool,
    /// Les niveaux entiers côté Python : 1 departure, 2 ceiling, 4 arrival.
    pub ity: u8 }

pub struct Graph { pub adj: Vec<Vec<Arc>>, pub flight: Option<Flight>, pub reach: Option<f64>, pub fra_area: Option<u32> }

pub struct Node { pub lat: f64, pub lon: f64, pub id: Option<u32>, pub known: bool, pub pipe: bool, pub fra: bool, pub rank: u32 }

pub struct Interner { pub map: FxHashMap<String, u32>, pub names: Vec<String> }
impl Interner {
    pub fn new() -> Self { Interner { map: FxHashMap::default(), names: Vec::new() } }
    pub fn id(&mut self, s: &str) -> u32 {
        if let Some(&i) = self.map.get(s) { return i; }
        let i = self.names.len() as u32; self.map.insert(s.to_string(), i); self.names.push(s.to_string()); i
    }
}

unsafe extern "C" { fn pow(x: f64, y: f64) -> f64; }
/// `x ** 2` de Python : le pow de la bibliothèque C, pas x * x (LLVM remplace pow(x, 2.0) par un produit, qui peut différer du dernier bit) ;
/// l'exposant passe par black_box pour que le compilateur ne le voie pas.
#[inline]
pub fn py_sq(x: f64) -> f64 { unsafe { pow(x, std::hint::black_box(2.0)) } }

pub fn nm_ll(lat1: f64, lon1: f64, lat2: f64, lon2: f64) -> f64 {
    let (x, y) = (lat1.to_radians(), lat2.to_radians());
    let d = py_sq(((y - x) / 2.0).sin()) + x.cos() * y.cos() * py_sq(((lon2 - lon1).to_radians() / 2.0).sin());
    R_NM * 2.0 * d.sqrt().min(1.0).asin()
}
fn py_mod(a: f64, b: f64) -> f64 { let m = a % b; if m != 0.0 && ((m < 0.0) != (b < 0.0)) { m + b } else { m } }
fn bearing(a: &Node, b: &Node) -> f64 {
    let (x, y) = (a.lat.to_radians(), b.lat.to_radians());
    let dl = (b.lon - a.lon).to_radians();
    py_mod((dl.sin() * y.cos()).atan2(x.cos() * y.sin() - x.sin() * y.cos() * dl.cos()).to_degrees() + 360.0, 360.0)
}
fn turn_deg(a: &Node, b: &Node, c: &Node) -> f64 { (py_mod(bearing(b, c) - bearing(a, b) + 180.0, 360.0) - 180.0).abs() }
/// round(x, 6) de Python (arrondi décimal exact).
fn round6(x: f64) -> f64 { format!("{:.6}", x).parse().unwrap() }

/// Nav.edge_band : les bornes d'une arête à son début (side 0) ou à sa fin (side 1).
pub fn edge_band(e: &EdgeAttr, lower: Option<f64>, upper: Option<f64>, side: usize) -> (f64, f64) {
    let mut low = lower.unwrap_or(-1e9); let mut high = upper.unwrap_or(1e9);
    if let Some(x) = e.nc[side * 2] { low = low.max(x); }
    if let Some(x) = e.nc[side * 2 + 1] { high = high.min(x); }
    (low, high)
}

/// Le type (entier ou flottant, côté Python) des deux bornes que rend Nav.edge_band : bit 1 le bas, bit 2 le haut. `max`/`min` de Python rendent
/// le premier argument à égalité : une contrainte ne remplace la borne que si elle est strictement plus serrée.
pub fn edge_band_ty(e: &EdgeAttr, lower: Option<f64>, upper: Option<f64>, lty: bool, uty: bool, side: usize) -> u8 {
    let (mut low, mut li) = match lower { Some(x) => (x, lty), None => (-1e9, false) };
    let (mut high, mut hi) = match upper { Some(x) => (x, uty), None => (1e9, false) };
    if let Some(x) = e.nc[side * 2] { if x > low { low = x; li = e.ity & (4 << (side * 2)) != 0; } }
    if let Some(x) = e.nc[side * 2 + 1] { if x < high { high = x; hi = e.ity & (8 << (side * 2)) != 0; } }
    let _ = (low, high);
    (li as u8) | ((hi as u8) << 1)
}

/// Un nombre de Python et son type : `i` vrai pour un int. `max`/`min` de Python rendent le premier argument à égalité, et `a - b` est un int si les deux le sont.
#[derive(Clone, Copy)]
struct T { v: f64, i: bool }
fn pmax(a: T, b: T) -> T { if b.v > a.v { b } else { a } }
fn pmin(a: T, b: T) -> T { if b.v < a.v { b } else { a } }

/// planning.edge_cost.
pub struct CostReq { pub speed_kt: f64, pub fra_preference: f64, pub objective: u8, pub climb: Option<f64>, pub cruise: Option<f64>, pub descent: Option<f64> }
pub fn edge_cost(e: &EdgeAttr, r: &CostReq) -> f64 {
    let speed = if e.speed != 0.0 { e.speed } else { r.speed_kt };
    let fra = e.kind == Kind::Fra;
    let factor = 1.0 - r.fra_preference;
    if r.objective == 0 { return if fra { e.nm * factor } else { e.nm }; }
    let hours = e.nm / speed;
    if r.objective == 1 { return if fra { hours * factor } else { hours }; }
    let rate = match e.kind { Kind::Sid => r.climb, Kind::Star | Kind::ApproachLink => r.descent, _ => r.cruise }.filter(|&x| x != 0.0).unwrap_or(1.0);
    if fra { hours * rate * factor } else { hours * rate }
}

/// Les règles RAD de routing_graph : (plancher, plafond) ; un plancher absent (None) exclut l'arête.
pub type Band = (Option<f64>, f64);
pub struct Rules { pub point: FxHashMap<u32, Vec<Band>>, pub segment: FxHashMap<(u32, u32, u32), Vec<Band>>, pub procedure: FxHashMap<u32, Vec<Band>> }

/// La fin de Nav.routing_graph : chaque arc découpé par les bandes des règles RAD qui le touchent (out).
pub fn rad_bands(base: &[Vec<Arc>], edges: &[EdgeAttr], nodes: &[Node], rules: &Rules, fl: f64) -> Vec<Vec<Arc>> {
    let none: Vec<Band> = Vec::new();
    let mut relevant: Vec<Band> = Vec::new();
    base.iter().enumerate().map(|(u, arcs)| {
        let mut allowed = Vec::with_capacity(arcs.len());
        if arcs.is_empty() { return allowed; }
        let a = nodes[u].id;
        for arc in arcs {
            let e = &edges[arc.e as usize];
            let b = nodes[arc.v as usize].id;
            relevant.clear();
            if let Some(a) = a { relevant.extend_from_slice(rules.point.get(&a).unwrap_or(&none)); }
            if let Some(b) = b { relevant.extend_from_slice(rules.point.get(&b).unwrap_or(&none)); }
            if let (Some(a), Some(b)) = (a, b) { relevant.extend_from_slice(rules.segment.get(&(e.route, a, b)).unwrap_or(&none)); }
            if let Some(p) = e.procedure { relevant.extend_from_slice(rules.procedure.get(&p).unwrap_or(&none)); }
            if relevant.is_empty() { allowed.push(*arc); continue; }
            if relevant.iter().any(|r| r.0.is_none()) { continue; }
            let mut bands: Vec<(f64, f64)> = vec![(arc.lower.unwrap_or(0.0), arc.upper.unwrap_or(fl * 100.0))];
            for &(lo, hi) in relevant.iter() {
                let lo = lo.unwrap();
                let mut next = Vec::with_capacity(bands.len() + 1);
                for &(lower, upper) in &bands {
                    if hi < lower || lo > upper { next.push((lower, upper)); continue; }
                    if lower < lo { next.push((lower, lo - 0.01)); }
                    if hi < upper { next.push((hi + 0.01, upper)); }
                }
                bands = next;
            }
            for (lower, upper) in bands {
                let (l, h) = (Some(lower), Some(upper));
                allowed.push(Arc { v: arc.v, e: arc.e, lower: l, upper: h, cost: arc.cost, sband: edge_band(e, l, h, 0), eband: edge_band(e, l, h, 1), ty: 0 });
            }
        }
        allowed
    }).collect()
}

#[derive(Clone, Copy)]
pub struct State { pub u: u32, pub index: u16, pub seen: bool, pub c: f64, pub d: f64 }
impl PartialEq for State { fn eq(&self, o: &Self) -> bool { self.u == o.u && self.index == o.index && self.seen == o.seen && self.c == o.c && self.d == o.d } }
impl Eq for State {}
impl std::hash::Hash for State {
    fn hash<H: std::hash::Hasher>(&self, h: &mut H) { self.u.hash(h); self.index.hash(h); self.seen.hash(h); (self.c + 0.0).to_bits().hash(h); (self.d + 0.0).to_bits().hash(h); }
}
struct Entry { f: f64, cost: f64, rank: u32, s: State, ty: u8 }
impl Entry {
    fn key_cmp(&self, o: &Self) -> Ordering {
        self.f.partial_cmp(&o.f).unwrap().then(self.cost.partial_cmp(&o.cost).unwrap()).then(self.rank.cmp(&o.rank)).then(self.s.index.cmp(&o.s.index))
            .then(self.s.seen.cmp(&o.s.seen)).then(self.s.c.partial_cmp(&o.s.c).unwrap()).then(self.s.d.partial_cmp(&o.s.d).unwrap())
    }
}
impl PartialEq for Entry { fn eq(&self, o: &Self) -> bool { self.key_cmp(o) == Ordering::Equal } }
impl Eq for Entry {}
impl PartialOrd for Entry { fn partial_cmp(&self, o: &Self) -> Option<Ordering> { Some(self.cmp(o)) } }
impl Ord for Entry { fn cmp(&self, o: &Self) -> Ordering { o.key_cmp(self) } }

/// Un pas du chemin : (nœud de départ, nœud d'arrivée, rang de l'arc dans adj[départ]).
pub type Step = (u32, u32, u32);
#[derive(Debug, PartialEq)]
pub enum Out { Path { path: Vec<Step>, cost: f64, band: (f64, f64) }, Goals(Vec<(u32, Vec<Step>, f64, (f64, f64))>), None, Raise, Interrupted }
/// Le compte rendu de la recherche (`last_search`) : `truncated` = « work », « states » (le budget d'états) ou None ; `fra_reachable` = un état de route libre a été dépilé.
/// `band_ty` : les bornes entières de la bande rendue (1 bas, 2 haut) ; `goal_ty` : de même pour chaque porte atteinte, dans l'ordre de `Out::Goals`.
pub struct Stats { pub expanded: i64, pub work: i64, pub truncated: Option<&'static str>, pub fra_reachable: bool, pub band_ty: u8, pub goal_ty: Vec<u8> }

pub struct Ctx<'a> { pub nodes: &'a [Node], pub edges: &'a [EdgeAttr], pub turn_max: f64 }
pub struct Query<'a> { pub start: u32, pub end: u32, pub waypoints: &'a [u32], pub require_fra: bool, pub fra_already: bool, pub initial_band: Option<(f64, f64)>, pub band_ty: u8, pub gate: bool,
    pub goals: Option<&'a [u32]>, pub need: Option<usize>, pub cap: i64, pub work_cap: i64, pub rejected: &'a [u32], pub deadline: Option<std::time::Instant> }

fn series_ok(e: &EdgeAttr, feet: f64) -> Option<bool> {
    if e.series == 0 { return Some(true); }
    if feet > 41000.0 { return None; }
    let k = feet / 1000.0;
    if feet < 1000.0 || (k - k.round_ties_even()).abs() > 0.000001 { return Some(false); }
    let odd = (k.round_ties_even() as i64).rem_euclid(2) == 1;
    Some(if odd { e.series & 2 != 0 } else { e.series & 4 != 0 })
}

/// Nav._search. `costs` remplace, s'il est donné, le coût de chaque arc (même forme que g.adj) : les routes de rechange.
pub fn search(cx: &Ctx, g: &Graph, costs_of: Option<&[Vec<f64>]>, qy: &Query) -> (Out, Stats) {
    let nodes = cx.nodes; let edges = cx.edges;
    let nm = |a: u32, b: u32| { let (p, q) = (&nodes[a as usize], &nodes[b as usize]); nm_ll(p.lat, p.lon, q.lat, q.lon) };
    let empty: Vec<Arc> = Vec::new();
    let arc_cost = |u: u32, k: usize, a: &Arc| -> f64 { match costs_of { Some(c) => c[u as usize][k], None => a.cost } };
    let start = qy.start;
    let mut waypoints: Vec<u32> = qy.waypoints.to_vec();
    let mut names: Vec<u32> = waypoints.iter().map(|&k| nodes[k as usize].id.unwrap()).collect();
    let flight = g.flight.as_ref();
    let (low0, high0) = match qy.initial_band { Some(b) => b, None => match flight {
        Some(f) => (f.departure, if f.free_departure { f.ceiling } else { f.departure }), None => (-1e9, 1e9) } };
    let ty0: u8 = match qy.initial_band { Some(_) => qy.band_ty, None => match flight {
        Some(f) => (f.ity & 1) | (if f.free_departure { f.ity & 2 } else { (f.ity & 1) << 1 }), None => 0 } };
    let origin = State { u: start, index: 0, seen: qy.fra_already, c: low0, d: high0 };
    let fl_t = |x: f64, bit: u8| T { v: x, i: flight.map_or(false, |f| f.ity & bit != 0) };
    let ground_t = match flight { Some(f) => pmin(pmin(T { v: 0.0, i: true }, fl_t(f.departure, 1)), fl_t(f.arrival, 4)), None => T { v: 0.0, i: true } };
    let ground = ground_t.v;
    let mut ratio = f64::INFINITY; let mut any = false;
    for (u, arcs) in g.adj.iter().enumerate() { for (k, a) in arcs.iter().enumerate() { let e = &edges[a.e as usize]; if e.nm > 0.00001 { ratio = ratio.min(arc_cost(u as u32, k, a) / e.nm); any = true; } } }
    if !any { ratio = 0.0; }
    let goal_set = qy.goals;
    let reach = g.reach;
    let mut end = qy.end;
    if let Some(gs) = goal_set { end = *gs.iter().min_by_key(|&&k| nodes[k as usize].rank).unwrap(); waypoints.clear(); names.clear(); }
    let mut targets = waypoints.clone(); targets.push(end);
    let mut suffix = vec![0f64; targets.len()];
    for i in (0..targets.len().saturating_sub(1)).rev() { suffix[i] = suffix[i + 1] + nm(targets[i], targets[i + 1]); }
    let mut heuristics: FxHashMap<(u32, u16), f64> = FxHashMap::default();
    let mut heuristic = |u: u32, index: u16| -> f64 {
        *heuristics.entry((u, index)).or_insert_with(|| ratio * match goal_set {
            Some(gs) => gs.iter().map(|&x| nm(u, x)).fold(f64::INFINITY, f64::min),
            None => nm(u, targets[index as usize]) + suffix[index as usize] })
    };
    let initial = qy.initial_band.is_some(); let gate = qy.gate;
    let (cruise, kt, climb_nm, descent_nm) = match flight { Some(f) => { let kt = f.speed_kt / 3600.0;
        (f.ceiling, kt, if initial { 0.0 } else { (f.ceiling - f.departure).max(0.0) / f.climb_fps * kt * LOW_ALLOW },
         if gate { 0.0 } else { (f.ceiling - f.arrival).max(0.0) / f.descent_fps * kt * LOW_ALLOW }) }, None => (0.0, 0.0, 0.0, 0.0) };
    let first = start; let last = *targets.last().unwrap();
    let strict = flight.map_or(false, |f| f.strict);
    let lane_fits = |u: u32, v: u32, a: &Arc, top: f64, ds_u: f64, de_v: f64| -> bool {
        let f = flight.unwrap();
        let fl = a.sband.0.max(a.eband.0).max(-1e9); let floor = if fl > -1e8 { Some(fl) } else { None };
        let cf = f.climb_fps / kt; let df = f.descent_fps / kt;
        if !initial { let ds_v = nm(first, v);
            if cruise.min(f.departure + ds_v * DETOUR * cf) + LOW_CLIMB_MARGIN_FT <= top && floor.map_or(true, |x| f.departure + ds_u * cf >= x) { return true; } }
        if !gate { let de_u = nm(u, last);
            if cruise.min(f.arrival + de_u * DETOUR * df) + LOW_CLIMB_MARGIN_FT <= top && floor.map_or(true, |x| f.arrival + de_v * df >= x) { return true; } }
        false
    };
    let low_factor = |u: u32, v: u32, a: &Arc, e: &EdgeAttr| -> Option<f64> {
        if flight.is_none() || e.connector { return Some(1.0); }
        if e.perm_err { return None; }
        if e.kind == Kind::Fra { if !strict { return Some(1.0); } }
        else if !(e.kind == Kind::None || e.kind == Kind::Airway) || e.dct { return Some(1.0); }
        let mut top = a.sband.1.max(a.eband.1);
        let bad = series_ok(e, cruise) == Some(false);
        if bad { top = top.min(cruise - LOW_MARGIN_FT - 1.0); }
        if top >= cruise - LOW_MARGIN_FT { return Some(1.0); }
        let ds = nm(first, u); let de = nm(v, last);
        if strict || bad { return if lane_fits(u, v, a, top, ds, de) { Some(1.0) } else { None }; }
        Some(if ds <= climb_nm || de <= descent_nm { 1.0 } else { LOW_PENALTY })
    };
    let sharp_turn = |previous: u32, u: u32, v: u32, inc: &EdgeAttr, e: &EdgeAttr| -> bool {
        if cx.turn_max == 0.0 { return false; }
        let (p, n, w) = (&nodes[previous as usize], &nodes[u as usize], &nodes[v as usize]);
        if p.pipe || n.pipe || w.pipe || inc.connector || e.connector || inc.turn_free || e.turn_free { return false; }
        if p.known && n.known && w.known { previous != v && turn_deg(p, n, w) > cx.turn_max } else { false }
    };
    let cap = qy.cap; let work_cap = qy.work_cap;
    let mut q = BinaryHeap::new();
    let mut costs: FxHashMap<State, f64> = FxHashMap::default();
    let mut prev: FxHashMap<State, (State, u32)> = FxHashMap::default();
    let mut labels: FxHashMap<(u32, u16, bool), Vec<(f64, f64, f64, State)>> = FxHashMap::default();
    q.push(Entry { f: heuristic(start, 0), cost: 0.0, rank: nodes[start as usize].rank, s: origin, ty: ty0 });
    let mut goal_ty: Vec<u8> = Vec::new();
    costs.insert(origin, 0.0);
    labels.entry((origin.u, origin.index, origin.seen)).or_default().push((0.0, low0, high0, origin));
    let mut expanded: i64 = 0; let mut work: i64 = 0; let mut fra_reachable = false;
    let mut reached: Vec<(u32, Vec<Step>, f64, (f64, f64))> = Vec::new();
    let walk = |prev: &FxHashMap<State, (State, u32)>, mut s: State| -> Vec<Step> {
        let mut path = Vec::new();
        while s != origin { let (p, k) = prev[&s]; path.push((p.u, s.u, k)); s = p; }
        path.reverse(); path
    };
    while !q.is_empty() {
        if work_cap != 0 && work >= work_cap { return (if goal_set.is_some() { Out::Goals(reached) } else { Out::Raise }, Stats { expanded, work, truncated: Some("work"), fra_reachable, band_ty: 0, goal_ty }); }
        if expanded % 128 == 0 { if let Some(t) = qy.deadline { if std::time::Instant::now() > t { return (Out::Interrupted, Stats { expanded, work, truncated: Some("time"), fra_reachable, band_ty: 0, goal_ty }); } } }
        if expanded % 128 == 0 && expanded >= cap { return (if goal_set.is_some() { Out::Goals(reached) } else { Out::Raise }, Stats { expanded, work, truncated: Some("states"), fra_reachable, band_ty: 0, goal_ty }); }
        let Entry { cost, s: state, ty: sty, .. } = q.pop().unwrap();
        if costs.get(&state) != Some(&cost) { continue; }
        expanded += 1;
        fra_reachable = fra_reachable || nodes[state.u as usize].fra;
        let (u, index, seen, low, high) = (state.u, state.index, state.seen, state.c, state.d);
        if let Some(gs) = goal_set {
            if gs.contains(&u) && !reached.iter().any(|r| r.0 == u) && reach.map_or(true, |r| high >= r - 0.01) {
                reached.push((u, walk(&prev, state), cost, (low, high))); goal_ty.push(sty);
                if reached.len() == gs.len() || qy.need.map_or(false, |n| n > 0 && reached.len() >= n) { return (Out::Goals(reached), Stats { expanded, work, truncated: None, fra_reachable, band_ty: 0, goal_ty }); }
            }
        } else if u == end && index as usize == names.len() && (seen || !qy.require_fra) {
            if let Some(f) = flight { if !gate && !(low - 0.01 <= f.arrival && f.arrival <= high + 0.01) { continue; } }
            return (Out::Path { path: walk(&prev, state), cost, band: (low, high) }, Stats { expanded, work, truncated: None, fra_reachable, band_ty: sty, goal_ty });
        }
        let came = if state != origin { prev.get(&state).map(|&(p, k)| (p.u, g.adj[p.u as usize][k as usize].e)) } else { None };
        let adjacent = g.adj.get(u as usize).unwrap_or(&empty); work += adjacent.len() as i64;
        for (k, a) in adjacent.iter().enumerate() {
            let v = a.v; let e = &edges[a.e as usize];
            if !qy.rejected.is_empty() && e.has_nat { if let Some(t) = e.nat_track { if qy.rejected.contains(&t) { continue; } } }
            if let Some((pu, inc)) = came { if sharp_turn(pu, u, v, &edges[inc as usize], e) { continue; } }
            // les bornes et leur type Python (int ou float), calculés comme Python : max et min rendent le premier argument à égalité
            let mut lo = T { v: a.sband.0, i: a.ty & 1 != 0 }; let mut hi = T { v: a.sband.1, i: a.ty & 2 != 0 };
            if lo.v == 0.0 { lo = ground_t; }
            lo = pmax(lo, T { v: low, i: sty & 1 != 0 }); hi = pmin(hi, T { v: high, i: sty & 2 != 0 });
            if lo.v > hi.v + 0.001 { continue; }
            let mut c = T { v: a.eband.0, i: a.ty & 4 != 0 }; let mut d = T { v: a.eband.1, i: a.ty & 8 != 0 };
            if c.v == 0.0 { c = ground_t; }
            if let Some(f) = flight {
                let ceiling = fl_t(f.ceiling, 2);
                hi = pmin(hi, ceiling); d = pmin(d, ceiling);
                if lo.v > hi.v + 0.001 { continue; }
                let seconds = e.nm / (if e.speed != 0.0 { e.speed } else { f.speed_kt }) * 3600.0;
                let up = if e.kind == Kind::Star || e.kind == Kind::ApproachLink { T { v: 0.0, i: true } } else { T { v: f.climb_fps * seconds, i: false } };
                let mut down = if e.kind == Kind::Sid { T { v: 0.0, i: true } } else { T { v: f.descent_fps * seconds, i: false } };
                if v == end && !gate && f.free_arrival && e.connector { down = T { v: 1e9, i: false }; }
                c = pmax(pmax(c, T { v: lo.v - down.v, i: lo.i && down.i }), ground_t); d = pmin(d, T { v: hi.v + up.v, i: hi.i && up.i });
                if v == end && !gate { let arr = fl_t(f.arrival, 4); c = pmax(c, arr); d = pmin(d, arr); }
            } else if e.nm < 0.00001 { c = pmax(c, lo); d = pmin(d, hi); }
            let nty = (c.i as u8) | ((d.i as u8) << 1);
            let (c, d) = (c.v, d.v);
            if c > d + 0.001 { continue; }
            let (c, d) = (round6(c), round6(d));
            let next_index = if (index as usize) < names.len() && nodes[v as usize].id == Some(names[index as usize]) && nm(v, waypoints[index as usize]) < 0.15 { index + 1 } else { index };
            let qualifies = e.kind == Kind::Fra && (g.fra_area.is_none() || e.fra_area == g.fra_area);
            let Some(factor) = low_factor(u, v, a, e) else { continue };
            let next = State { u: v, index: next_index, seen: seen || qualifies, c, d };
            let new = cost + arc_cost(u, k, a) * factor;
            let bucket = labels.entry((v, next_index, next.seen)).or_default();
            work += bucket.len() as i64;
            let (new_t, c_t, d_t) = (new + 1e-10, c + 0.001, d - 0.001);
            if bucket.iter().any(|&(old, lo, hi, _)| old <= new_t && lo <= c_t && hi >= d_t) { continue; }
            bucket.retain(|&(old, lo, hi, key)| { let drop = new <= old + 1e-10 && c <= lo + 0.001 && d >= hi - 0.001; if drop { costs.remove(&key); } !drop });
            bucket.push((new, c, d, next));
            costs.insert(next, new); prev.insert(next, (state, k as u32));
            q.push(Entry { f: new + heuristic(v, next_index), cost: new, rank: nodes[v as usize].rank, s: next, ty: nty });
        }
    }
    (if goal_set.is_some() { Out::Goals(reached) } else { Out::None }, Stats { expanded, work, truncated: None, fra_reachable, band_ty: 0, goal_ty })
}

/// Nav.alternate_routes (sans la mise en mots) : les chemins retenus, ou Err si une recherche a levé ; `states` = states_total du Nav, avancé.
/// Chaque pas rendu porte, en plus, le nombre d'usages de son lien à l'essai qui l'a trouvé (0 : l'arête d'origine ; sinon Python en fait une copie au coût majoré).
/// Err(true) : interrompu par le garde-fou de temps ; Err(false) : une recherche a levé (budget).
pub fn alternate_routes(cx: &Ctx, g: &Graph, start: u32, end: u32, mandatory: &[u32], count: usize, require_fra: bool, ceil: Option<i64>, states: &mut i64, rejected: &[u32],
    deadline: Option<std::time::Instant>, last: &mut Option<(&'static str, Stats, (f64, f64), f64)>) -> Result<Vec<Vec<(u32, u32, u32, u32)>>, bool> {
    let edges = cx.edges; let nodes = cx.nodes;
    let mut selected: Vec<Vec<(u32, u32, u32, u32)>> = Vec::new(); let mut seen: FxHashSet<Vec<(Option<u32>, Option<u32>, u32, Option<u32>)>> = FxHashSet::default();
    let mut usage: FxHashMap<(u32, u32, u32, Option<u32>), u32> = FxHashMap::default();
    let key = |u: u32, a: &Arc| { let e = &edges[a.e as usize]; (u, a.v, e.route, e.fra_area) };
    let links = |p: &[Step]| -> FxHashSet<(Option<u32>, Option<u32>, u32, Option<u32>)> {
        p.iter().filter_map(|&(x, _y, k)| { let a = &g.adj[x as usize][k as usize]; let e = &edges[a.e as usize];
            if e.kind == Kind::FraGate || e.connector { None } else { Some((nodes[x as usize].id, nodes[a.v as usize].id, e.route, e.fra_area)) } }).collect()
    };
    let mut costs: Vec<Vec<f64>> = g.adj.iter().map(|arcs| arcs.iter().map(|a| a.cost).collect()).collect();
    for _attempt in 0..std::cmp::max(8, count * 3) {
        if let Some(c) = ceil { if *states >= c { break; } }
        for (u, arcs) in g.adj.iter().enumerate() { for (k, a) in arcs.iter().enumerate() {
            let n = usage.get(&key(u as u32, a)).copied().unwrap_or(0);
            costs[u][k] = if n > 0 { a.cost * (1.0 + 0.4 * n as f64) } else { a.cost };
        } }
        let cap = match ceil { Some(c) => 1.max(100000.min(c - *states)), None => 100000 };
        let qy = Query { start, end, waypoints: mandatory, require_fra, fra_already: false, initial_band: None, band_ty: 0, gate: false, goals: None, need: None, cap, work_cap: 0, rejected, deadline };
        let (out, st) = search(cx, g, Some(&costs), &qy);
        *states += st.expanded;
        let (kind, band, cost) = match &out { Out::Path { band, cost, .. } => ("path", *band, *cost), Out::None => ("none", (0.0, 0.0), 0.0), Out::Interrupted => ("interrupted", (0.0, 0.0), 0.0), _ => ("raise", (0.0, 0.0), 0.0) };
        *last = Some((kind, st, band, cost));
        let path = match out { Out::Path { path, .. } => path, Out::None => break, Out::Interrupted => return Err(true), _ => return Err(false) };
        let uses: Vec<u32> = path.iter().map(|&(x, _y, k)| usage.get(&key(x, &g.adj[x as usize][k as usize])).copied().unwrap_or(0)).collect();
        let sig: Vec<_> = path.iter().filter_map(|&(x, _y, k)| { let a = &g.adj[x as usize][k as usize]; let e = &edges[a.e as usize];
            if e.kind == Kind::FraGate { None } else { Some((nodes[x as usize].id, nodes[a.v as usize].id, e.route, e.fra_area)) } }).collect();
        let mine = links(&path);
        for &(x, _y, k) in &path { let a = &g.adj[x as usize][k as usize]; if edges[a.e as usize].kind != Kind::FraGate { *usage.entry(key(x, a)).or_insert(0) += 1; } }
        if !seen.insert(sig) { continue; }
        if selected.is_empty() || selected.iter().all(|p| { let o = links(&p.iter().map(|&(x, y, k, _)| (x, y, k)).collect::<Vec<Step>>());
            let inter = mine.intersection(&o).count(); let uni = mine.union(&o).count(); (inter as f64) / (1.max(uni) as f64) < 0.93 }) { selected.push(path.iter().zip(&uses).map(|(&(x, y, k), &n)| (x, y, k, n)).collect()); }
        if selected.len() >= count { break; }
    }
    Ok(selected)
}
