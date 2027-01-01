#![allow(dead_code)]      // core.rs et fra.rs servent aussi le banc : ce que le module n’appelle pas reste
//! route_core_native : le cœur Rust du moteur de route vu de Python (tools/route_engine/rust_core.py l'appelle).
//! Un graphe est converti UNE fois (tables plates données par Python) ; la recherche et les routes de rechange
//! rendent des pas (nœud, nœud, rang de l'arc dans la liste du nœud) : Python retrouve ses propres arêtes, sans copie.
#[path = "../../src/core.rs"]
mod core;
#[path = "../../src/fra.rs"]
mod fra;

use crate::core::*;
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict, PyFloat, PyInt, PyList};
use std::time::{Duration, Instant};

/// Un graphe du moteur, converti.
#[pyclass(frozen)]
struct RGraph { g: Graph, edges: Vec<EdgeAttr>, nodes: Vec<Node>, turn_max: f64 }

fn opt(x: f64) -> Option<f64> { if x.is_nan() { None } else { Some(x) } }
fn opt_id(x: i64) -> Option<u32> { if x < 0 { None } else { Some(x as u32) } }

fn flight_of(f: Option<&Bound<'_, PyDict>>) -> PyResult<Option<Flight>> {
    let Some(f) = f else { return Ok(None) };
    let n = |k: &str| -> PyResult<f64> { Ok(match f.get_item(k)? { Some(v) if !v.is_none() => v.extract::<f64>()?, _ => 0.0 }) };
    let t = |k: &str| -> PyResult<bool> { Ok(match f.get_item(k)? { Some(v) => v.is_truthy()?, None => false }) };
    let int = |k: &str| -> PyResult<bool> { Ok(match f.get_item(k)? { Some(v) => v.is_instance_of::<PyInt>(), None => false }) };
    Ok(Some(Flight { departure: n("departure")?, ceiling: n("ceiling")?, free_departure: t("free_departure")?, arrival: n("arrival")?, speed_kt: n("speed_kt")?,
        climb_fps: n("climb_fps")?, descent_fps: n("descent_fps")?, strict: t("strict")?, free_arrival: t("free_arrival")?,
        ity: (int("departure")? as u8) | ((int("ceiling")? as u8) << 1) | ((int("arrival")? as u8) << 2) }))
}

impl RGraph {
    /// Les tables : nœuds (nom, position, identifiant interné ou -1, connu), arcs en lignes compactes (offsets, destination), et pour chaque arc
    /// ses attributs (kind : 0 aucun, 1 AIRWAY, 2 FRA, 3 SID, 4 STAR, 5 APPROACH_LINK, 6 FRA_GATE, 7 autre ; flags : 1 raccord, 2 permission illisible,
    /// 4 route DCT, 8 NAT, 16 sans virage ; les bornes absentes valent NaN, les identifiants absents -1).
    #[allow(clippy::too_many_arguments)]
    fn assemble(names: Vec<String>, lat: Vec<f64>, lon: Vec<f64>, ids: Vec<i64>, known: Vec<bool>, offsets: Vec<usize>, arc_v: Vec<u32>, nm: Vec<f64>, cost: Vec<f64>, kind: Vec<u8>,
           flags: Vec<u8>, ity: Vec<u8>, lower: Vec<f64>, upper: Vec<f64>, nc: Vec<[f64; 4]>, speed: Vec<f64>, nat: Vec<i64>, fra_area: Vec<i64>, series: Vec<u8>, route: Vec<u32>,
           flight: Option<&Bound<'_, PyDict>>, reach: Option<f64>, g_fra_area: Option<i64>, turn_max: f64) -> PyResult<Self> {
        let n = names.len();
        let mut order: Vec<u32> = (0..n as u32).collect();
        order.sort_by(|&a, &b| names[a as usize].cmp(&names[b as usize]));
        let mut rank = vec![0u32; n];
        for (r, &i) in order.iter().enumerate() { rank[i as usize] = r as u32; }
        let nodes: Vec<Node> = (0..n).map(|i| Node { lat: lat[i], lon: lon[i], id: opt_id(ids[i]), known: known[i], pipe: names[i].contains('|'), fra: names[i].contains("|FRA|"), rank: rank[i] }).collect();
        let kinds = [Kind::None, Kind::Airway, Kind::Fra, Kind::Sid, Kind::Star, Kind::ApproachLink, Kind::FraGate, Kind::Other];
        let edges: Vec<EdgeAttr> = (0..arc_v.len()).map(|a| EdgeAttr { nm: nm[a], kind: kinds[kind[a] as usize], turn_free: flags[a] & 16 != 0, connector: flags[a] & 1 != 0,
            perm_err: flags[a] & 2 != 0, dct: flags[a] & 4 != 0, route: route[a], procedure: None, lower: opt(lower[a]), upper: opt(upper[a]),
            nc: [opt(nc[a][0]), opt(nc[a][1]), opt(nc[a][2]), opt(nc[a][3])], speed: speed[a], nat_track: opt_id(nat[a]), has_nat: flags[a] & 8 != 0,
            fra_area: opt_id(fra_area[a]), series: series[a], ity: ity[a] }).collect();
        let adj: Vec<Vec<Arc>> = (0..n).map(|u| (offsets[u]..offsets[u + 1]).map(|a| { let e = &edges[a];
            Arc { v: arc_v[a], e: a as u32, lower: e.lower, upper: e.upper, cost: cost[a], sband: edge_band(e, e.lower, e.upper, 0), eband: edge_band(e, e.lower, e.upper, 1),
            ty: edge_band_ty(e, e.lower, e.upper, e.ity & 1 != 0, e.ity & 2 != 0, 0) | (edge_band_ty(e, e.lower, e.upper, e.ity & 1 != 0, e.ity & 2 != 0, 1) << 2) } }).collect()).collect();
        Ok(RGraph { g: Graph { adj, flight: flight_of(flight)?, reach, fra_area: g_fra_area.and_then(opt_id) }, edges, nodes, turn_max })
    }
}

#[pymethods]
impl RGraph {
    /// Le graphe du moteur lu directement (dict { nœud: [(nœud, arête), …] }) : `nodes` = Nav.nodes, `intern` = la table d'internement du Nav
    /// (identifiants, routes, tracks, aires : un objet Python -> un entier), `free` = Nav.TURN_FREE_KINDS. Rend (graphe, noms, index) : les noms sont
    /// les clés de nœud elles-mêmes (le graphe d'abord, puis les seules destinations), index = { clé: rang }.
    #[staticmethod]
    #[pyo3(signature = (g, nodes, intern, free, flight, reach, g_fra_area, turn_max))]
    #[allow(clippy::too_many_arguments)]
    fn from_graph<'py>(py: Python<'py>, g: &Bound<'py, PyDict>, nodes: &Bound<'py, PyDict>, intern: &Bound<'py, PyDict>, free: Vec<String>, flight: Option<&Bound<'py, PyDict>>,
                       reach: Option<f64>, g_fra_area: Option<Bound<'py, PyAny>>, turn_max: f64) -> PyResult<(Self, Bound<'py, PyList>, Bound<'py, PyDict>)> {
        let names = PyList::empty(py); let index = PyDict::new(py);
        let id_of = |k: &Bound<'py, PyAny>| -> PyResult<i64> {
            if let Some(i) = intern.get_item(k)? { return i.extract::<i64>(); }
            let i = intern.len() as i64; intern.set_item(k, i)?; Ok(i) };
        // un nombre de Python (int, bool compris, ou float) et s'il est entier ; NaN sinon (une borne absente ou non numérique)
        let num = |x: Option<Bound<'py, PyAny>>| -> PyResult<(f64, bool)> { Ok(match x { Some(v) if v.is_instance_of::<PyFloat>() || v.is_instance_of::<PyInt>() => (v.extract::<f64>()?, v.is_instance_of::<PyInt>()), _ => (f64::NAN, false) }) };
        let mut rows: Vec<Bound<'py, PyAny>> = Vec::with_capacity(g.len());
        for (k, es) in g.iter() { index.set_item(&k, names.len())?; names.append(&k)?; rows.push(es); }
        let mut arcs: Vec<(Bound<'py, PyAny>, Bound<'py, PyDict>)> = Vec::new();
        let mut offsets = vec![0usize];
        for es in &rows {
            for t in es.try_iter()? {
                let t = t?; let v = t.get_item(0)?; let e = t.get_item(1)?.cast_into::<PyDict>().map_err(PyErr::from)?;
                if !index.contains(&v)? { index.set_item(&v, names.len())?; names.append(&v)?; }
                arcs.push((v, e));
            }
            offsets.push(arcs.len());
        }
        let n = names.len();
        let mut key_names = Vec::with_capacity(n); let (mut lat, mut lon, mut ids, mut known) = (Vec::with_capacity(n), Vec::with_capacity(n), Vec::with_capacity(n), Vec::with_capacity(n));
        for k in names.iter() {
            key_names.push(k.extract::<String>()?);
            match nodes.get_item(&k)? {
                Some(p) => { lat.push(p.get_item("lat")?.extract::<f64>()?); lon.push(p.get_item("lon")?.extract::<f64>()?);
                    let id = p.cast::<PyDict>().map_err(PyErr::from)?.get_item("id")?; ids.push(match id { Some(x) if !x.is_none() => id_of(&x)?, _ => -1 }); known.push(true); }
                None => { lat.push(0.0); lon.push(0.0); ids.push(-1); known.push(false); }
            }
        }
        while offsets.len() < n + 1 { offsets.push(arcs.len()); }
        let m = arcs.len();
        let (mut arc_v, mut nm, mut cost, mut kind, mut flags) = (Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m));
        let (mut lower, mut upper, mut nc, mut speed) = (Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m));
        let mut ity: Vec<u8> = Vec::with_capacity(m);
        let (mut nat, mut area, mut series, mut route) = (Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m));
        let kinds = ["AIRWAY", "FRA", "SID", "STAR", "APPROACH_LINK", "FRA_GATE"];
        for (v, e) in &arcs {
            arc_v.push(index.get_item(v)?.unwrap().extract::<u32>()?);
            let d = e.get_item("nm")?.ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("nm"))?.extract::<f64>()?;
            nm.push(d);
            cost.push(match e.get_item("_cost")? { Some(c) => c.extract::<f64>()?, None => d });
            let kd = e.get_item("kind")?.filter(|x| !x.is_none());
            let ks = match &kd { Some(x) => x.extract::<String>().ok(), None => None };
            kind.push(match (&kd, &ks) { (None, _) => 0u8, (_, Some(s)) => kinds.iter().position(|k| k == s).map_or(7, |p| p as u8 + 1), _ => 7 });
            let truthy = |k: &str| -> PyResult<bool> { Ok(match e.get_item(k)? { Some(x) => x.is_truthy()?, None => false }) };
            let r = e.get_item("route")?;
            let dct = match &r { Some(x) => x.extract::<String>().map_or(false, |s| s == "DCT"), None => false };
            let nt = e.get_item("nat")?.filter(|x| x.is_truthy().unwrap_or(false));
            let tf = ks.as_ref().map_or(false, |s| free.iter().any(|f| f == s));
            flags.push((truthy("connector")? as u8) | ((truthy("permission_error")? as u8) << 1) | ((dct as u8) << 2) | ((nt.is_some() as u8) << 3) | ((tf as u8) << 4));
            let (lw, li) = num(e.get_item("lower")?)?; let (up, ui) = num(e.get_item("upper")?)?;
            lower.push(lw); upper.push(up);
            let mut it = (li as u8) | ((ui as u8) << 1);
            let mut c4 = [f64::NAN; 4];
            if let Some(c) = e.get_item("node_constraints")?.filter(|x| x.is_truthy().unwrap_or(false)) {
                for (j, key) in ["start_min", "start_max", "end_min", "end_max"].iter().enumerate() {
                    if let Ok(Some(x)) = c.get_item(*key).map(Some).or_else(|_| Ok::<_, PyErr>(None)) { if !x.is_none() { c4[j] = x.extract::<f64>()?; if x.is_instance_of::<PyInt>() { it |= 4 << j; } } }
                }
            }
            nc.push(c4); ity.push(it);
            speed.push(match e.get_item("planned_speed_kt")? { Some(x) if x.is_truthy()? => x.extract::<f64>()?, _ => 0.0 });
            nat.push(match &nt { Some(x) => match x.get_item("track").ok().filter(|t| !t.is_none()) { Some(t) => id_of(&t)?, None => -1 }, None => -1 });
            area.push(match e.get_item("fra_area")?.filter(|x| !x.is_none()) { Some(x) => id_of(&x)?, None => -1 });
            series.push(match e.get_item("published_series")?.filter(|x| x.is_truthy().unwrap_or(false)) {
                Some(s) => 1 | if s.contains("odd")? { 2 } else { 0 } | if s.contains("even")? { 4 } else { 0 }, None => 0 });
            route.push(match &r { Some(x) => id_of(x)? as u32, None => id_of(&py.None().into_bound(py))? as u32 });
        }
        let fa = match g_fra_area { Some(x) if x.is_truthy()? => Some(id_of(&x)?), _ => None };
        let rg = Self::assemble(key_names, lat, lon, ids, known, offsets, arc_v, nm, cost, kind, flags, ity, lower, upper, nc, speed, nat, area, series, route, flight, reach, fa, turn_max)?;
        Ok((rg, names, index))
    }

    /// La mémoire tenue par ce graphe converti, en octets (tables de Rust ; les noms et l'index rendus à Python sont à part).
    fn nbytes(&self) -> usize {
        use std::mem::size_of;
        self.g.adj.capacity() * size_of::<Vec<Arc>>() + self.g.adj.iter().map(|a| a.capacity() * size_of::<Arc>()).sum::<usize>()
            + self.edges.capacity() * size_of::<EdgeAttr>() + self.nodes.capacity() * size_of::<Node>()
    }

    /// Nav._search : (« path » | « goals » | « none » | « raise » | « interrupted », chemin ou buts, coût, bande, états, travail, coupure, route libre atteinte).
    #[pyo3(signature = (start, end, waypoints, require_fra, fra_already, initial_band, gate, goals, need, cap, work_cap, rejected, seconds_left))]
    #[allow(clippy::too_many_arguments)]
    fn search(&self, py: Python<'_>, start: u32, end: u32, waypoints: Vec<u32>, require_fra: bool, fra_already: bool, initial_band: Option<(Bound<'_, PyAny>, Bound<'_, PyAny>)>, gate: bool,
              goals: Option<Vec<u32>>, need: Option<usize>, cap: i64, work_cap: i64, rejected: Vec<u32>, seconds_left: Option<f64>) -> PyResult<Py<PyAny>> {
        let deadline = seconds_left.map(|s| Instant::now() + Duration::from_secs_f64(s.max(0.0)));
        let cx = Ctx { nodes: &self.nodes, edges: &self.edges, turn_max: self.turn_max };
        let band_ty = initial_band.as_ref().map_or(0, |(a, b)| (a.is_instance_of::<PyInt>() as u8) | ((b.is_instance_of::<PyInt>() as u8) << 1));
        let initial_band = match &initial_band { Some((a, b)) => Some((a.extract::<f64>()?, b.extract::<f64>()?)), None => None };
        let qy = Query { start, end, waypoints: &waypoints, require_fra, fra_already, initial_band, band_ty, gate, goals: goals.as_deref(), need, cap, work_cap, rejected: &rejected, deadline };
        let (out, st) = py.detach(|| search(&cx, &self.g, None, &qy));
        let stats = (st.expanded, st.work, st.truncated, st.fra_reachable, st.band_ty, st.goal_ty);
        Ok(match out {
            Out::Path { path, cost, band } => ("path", path, cost, band, stats).into_pyobject(py)?.into_any().unbind(),
            Out::Goals(r) => ("goals", r, 0.0, (0.0, 0.0), stats).into_pyobject(py)?.into_any().unbind(),
            Out::None => ("none", Vec::<Step>::new(), 0.0, (0.0, 0.0), stats).into_pyobject(py)?.into_any().unbind(),
            Out::Raise => ("raise", Vec::<Step>::new(), 0.0, (0.0, 0.0), stats).into_pyobject(py)?.into_any().unbind(),
            Out::Interrupted => ("interrupted", Vec::<Step>::new(), 0.0, (0.0, 0.0), stats).into_pyobject(py)?.into_any().unbind(),
        })
    }

    /// Nav.alternate_routes, sans la mise en mots : (« ok » | « raise » | « interrupted », chemins [(u, v, rang, usages)], états après).
    #[pyo3(signature = (start, end, mandatory, count, require_fra, ceil, states, rejected, seconds_left))]
    #[allow(clippy::too_many_arguments)]
    fn alternates(&self, py: Python<'_>, start: u32, end: u32, mandatory: Vec<u32>, count: usize, require_fra: bool, ceil: Option<i64>, states: i64, rejected: Vec<u32>,
                  seconds_left: Option<f64>) -> (&'static str, Vec<Vec<(u32, u32, u32, u32)>>, i64, Option<(&'static str, i64, i64, Option<&'static str>, bool, (f64, f64), f64, u8)>) {
        let deadline = seconds_left.map(|s| Instant::now() + Duration::from_secs_f64(s.max(0.0)));
        let cx = Ctx { nodes: &self.nodes, edges: &self.edges, turn_max: self.turn_max };
        let mut st = states;
        let mut last = None;
        let r = py.detach(|| alternate_routes(&cx, &self.g, start, end, &mandatory, count, require_fra, ceil, &mut st, &rejected, deadline, &mut last));
        // la dernière recherche (le `last_search` de Python) : sorte, états, travail, coupure, route libre atteinte, bande, coût
        let last = last.map(|(k, s, b, c)| (k, s.expanded, s.work, s.truncated, s.fra_reachable, b, c, s.band_ty));
        match r { Ok(p) => ("ok", p, st, last), Err(true) => ("interrupted", Vec::new(), st, last), Err(false) => ("raise", Vec::new(), st, last) }
    }
}

/// Les lignes de la liste de route libre (fra.Fra.records) et la position du point de chacune (nav.nodes), converties une fois par liste.
#[pyclass(frozen)]
struct FraRecs { recs: Vec<fra::Rec> }

#[pymethods]
impl FraRecs {
    /// Colonnes de même longueur : textes (clé, nom, aire, rôle en route, rôle terminal, arrivées, départs, orientation, heures), bornes (None : absente),
    /// remarques (vrai : la ligne ne sert pas), numéro de ligne, position.
    #[new]
    #[allow(clippy::too_many_arguments)]
    fn new(text: Vec<(String, String, String, String, String, String, String, String, String)>, lower: Vec<Option<i64>>, upper: Vec<Option<i64>>, remarks: Vec<bool>,
           row: Vec<i64>, lat: Vec<f64>, lon: Vec<f64>) -> PyResult<Self> {
        let n = text.len();
        if [lower.len(), upper.len(), remarks.len(), row.len(), lat.len(), lon.len()].iter().any(|&x| x != n) { return Err(pyo3::exceptions::PyValueError::new_err("colonnes de longueurs différentes")); }
        let recs = text.into_iter().enumerate().map(|(i, (key, id, area, enroute, terminal, arr, dep, flos, time))| fra::Rec { key, id, area, enroute, terminal, arr, dep, flos,
            lower: lower[i], upper: upper[i], time, remarks: remarks[i], row: row[i], cycle: String::new(), lat: lat[i], lon: lon[i] }).collect();
        Ok(FraRecs { recs })
    }
    fn __len__(&self) -> usize { self.recs.len() }

    /// fra.Fra.graph sans la mise en arêtes : (arcs dans l'ordre, en quatre colonnes d'octets — sortes (u8), lignes de départ et d'arrivée (u32), distances
    /// (f64), ordre de la machine, lues par array.array —, lignes admises, écartés [(0 entrée | 1 sortie, ligne)], paires de voisins examinées). `ctx` : le contexte des voisins du clic (FraCtx), pris puis rendu ; None : rien n'est gardé.
    #[pyo3(signature = (corridor, dep, arr, dep_pos, arr_pos, fl, hour, minute, summer, via, steps, wide, lvls, resolved, ctx))]
    #[allow(clippy::too_many_arguments, clippy::type_complexity)]
    fn graph(&self, py: Python<'_>, corridor: f64, dep: String, arr: String, dep_pos: (f64, f64), arr_pos: (f64, f64), fl: i64, hour: i64, minute: i64, summer: Option<bool>, via: Vec<String>, steps: bool,
             wide: bool, lvls: Vec<i64>, resolved: Vec<(String, f64, f64)>, ctx: Option<&FraCtx>) -> PyResult<(Py<PyBytes>, Py<PyBytes>, Py<PyBytes>, Py<PyBytes>, Vec<usize>, Vec<(u8, usize)>, usize)> {
        let cached = ctx.and_then(|c| c.0.lock().ok().and_then(|mut x| x.take()));
        let (res, kept) = py.detach(|| {
            let call = fra::Call { dep: &dep, arr: &arr, dep_pos, arr_pos, fl, hour, minute, summer, via: &via, steps, wide, lvls: &lvls, resolved: &resolved, texts: false };
            fra::graph(&self.recs, corridor, &call, cached)
        });
        if let Some(c) = ctx { if let Ok(mut x) = c.0.lock() { *x = Some(kept); } }
        let n = res.seq.len();
        let (mut kind, mut a, mut b, mut d) = (Vec::with_capacity(n), Vec::with_capacity(4 * n), Vec::with_capacity(4 * n), Vec::with_capacity(8 * n));
        for &(k, x, y, z) in &res.seq {
            kind.push(k);
            a.extend_from_slice(&u32::try_from(x).map_err(|_| pyo3::exceptions::PyOverflowError::new_err("ligne"))?.to_ne_bytes());
            b.extend_from_slice(&u32::try_from(y).map_err(|_| pyo3::exceptions::PyOverflowError::new_err("ligne"))?.to_ne_bytes());
            d.extend_from_slice(&z.to_ne_bytes());
        }
        Ok((PyBytes::new(py, &kind).unbind(), PyBytes::new(py, &a).unbind(), PyBytes::new(py, &b).unbind(), PyBytes::new(py, &d).unbind(), res.admitted, res.disc, res.near_pairs))
    }
}

/// Le contexte des voisins de route libre d'un clic (le `_neigh` de fra.Fra), gardé entre les niveaux du clic.
#[pyclass(frozen)]
struct FraCtx(std::sync::Mutex<Option<fra::NeighCtx>>);

#[pymethods]
impl FraCtx {
    #[new]
    fn new() -> Self { FraCtx(std::sync::Mutex::new(None)) }
}

#[pymodule]
fn route_core_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<RGraph>()?;
    m.add_class::<FraRecs>()?;
    m.add_class::<FraCtx>()?;
    m.add("VERSION", env!("CARGO_PKG_VERSION"))?;
    m.add("SOURCES", env!("ROUTE_CORE_SOURCES"))?;      // l'empreinte des sources (build.rs) : rust_core.py la compare à celle du dépôt
    Ok(())
}
