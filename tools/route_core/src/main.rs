//! Banc du prototype : rejoue les appels enregistrés par rs_capture.py (mode `search`) et rs_capture2.py (mode `lot2`)
//! et compare chaque résultat à celui de Python.
mod core;
mod fra;
use crate::core::*;
use serde_json::Value;
use std::time::Instant;

fn f64v(v: &Value) -> f64 { v.as_f64().unwrap_or(0.0) }
fn optf(v: &Value) -> Option<f64> { v.as_f64() }
fn s_of(v: &Value) -> Option<String> { match v { Value::String(s) => Some(s.clone()), Value::Null => None, x => Some(x.to_string()) } }

fn load(path: &str) -> Value { serde_json::from_reader(std::io::BufReader::new(std::fs::File::open(path).unwrap())).unwrap() }

/// Les nœuds : toutes les clés de nœud d'abord (leur rang = l'ordre des chaînes de Python), puis le reste.
fn build_nodes(inter: &mut Interner, keys: Vec<String>, coords: &serde_json::Map<String, Value>) -> Vec<Node> {
    for k in &keys { inter.id(k); }
    let n = inter.names.len();
    let mut order: Vec<u32> = (0..n as u32).collect();
    order.sort_by(|&a, &b| inter.names[a as usize].cmp(&inter.names[b as usize]));
    let mut rank = vec![0u32; n];
    for (r, &i) in order.iter().enumerate() { rank[i as usize] = r as u32; }
    let mut nodes = Vec::with_capacity(n);
    for i in 0..n {
        let name = inter.names[i].clone();
        let c = coords.get(&name);
        let id = c.and_then(|c| s_of(&c[2])).map(|s| inter.id(&s));
        nodes.push(Node { lat: c.map_or(0.0, |c| f64v(&c[0])), lon: c.map_or(0.0, |c| f64v(&c[1])), id, known: c.is_some(), pipe: name.contains('|'), fra: name.contains("|FRA|"), rank: rank[i] });
    }
    nodes
}

fn flight_of(f: &Value) -> Option<Flight> {
    let f = f.as_object()?;
    let n = |k: &str| f.get(k).map(f64v).unwrap_or(0.0);
    let t = |k: &str| f.get(k).map_or(false, |v| v.as_bool().unwrap_or(false) || v.as_f64().map_or(false, |x| x != 0.0));
    Some(Flight { departure: n("departure"), ceiling: n("ceiling"), free_departure: t("free_departure"), arrival: n("arrival"), speed_kt: n("speed_kt"), climb_fps: n("climb_fps"),
        descent_fps: n("descent_fps"), strict: t("strict"), free_arrival: t("free_arrival"), ity: 0 })
}

fn mode_search(path: &str) {
    let d = load(path);
    let mut inter = Interner::new();
    let mut keys: Vec<String> = d["nodes"].as_object().unwrap().keys().cloned().collect();
    for g in d["graphs"].as_array().unwrap() { for row in g["adj"].as_array().unwrap() { keys.push(row[0].as_str().unwrap().into()); for x in row[1].as_array().unwrap() { keys.push(x[0].as_str().unwrap().into()); } } }
    for c in d["calls"].as_array().unwrap() { for k in ["start", "end"] { if let Some(s) = c[k].as_str() { keys.push(s.into()); } }
        for k in ["waypoints", "goals"] { for s in c[k].as_array().into_iter().flatten() { keys.push(s.as_str().unwrap().into()); } } }
    let nodes = build_nodes(&mut inter, keys, d["nodes"].as_object().unwrap());
    let free: Vec<String> = d["turn_free"].as_array().unwrap().iter().map(|x| x.as_str().unwrap().into()).collect();
    let n = nodes.len();
    let graphs: Vec<(Graph, Vec<EdgeAttr>)> = d["graphs"].as_array().unwrap().iter().map(|gd| {
        let ev = gd["edges"].as_array().unwrap();
        let edges: Vec<EdgeAttr> = ev.iter().map(|a| { let ks = a[2].as_str();
            EdgeAttr { nm: f64v(&a[0]), kind: Kind::of(ks), turn_free: ks.map_or(false, |k| free.iter().any(|f| f == k)), connector: a[3].as_bool().unwrap(), perm_err: a[4].as_bool().unwrap(),
                dct: a[5].as_bool().unwrap(), route: 0, procedure: None, lower: None, upper: None, nc: [None; 4], speed: f64v(&a[10]), nat_track: a[11].as_str().map(|s| inter.id(s)),
                has_nat: a[12].as_bool().unwrap(), fra_area: a[13].as_str().map(|s| inter.id(s)), series: a[14].as_u64().unwrap() as u8, ity: 0 } }).collect();
        let mut adj: Vec<Vec<Arc>> = vec![Vec::new(); n];
        for row in gd["adj"].as_array().unwrap() {
            adj[inter.map[row[0].as_str().unwrap()] as usize] = row[1].as_array().unwrap().iter().map(|x| { let ei = x[1].as_u64().unwrap() as usize; let a = &ev[ei];
                Arc { v: inter.map[x[0].as_str().unwrap()], e: ei as u32, lower: None, upper: None, cost: if a[1].is_null() { f64v(&a[0]) } else { f64v(&a[1]) },
                    sband: (f64v(&a[6]), f64v(&a[7])), eband: (f64v(&a[8]), f64v(&a[9])), ty: 0 } }).collect();
        }
        (Graph { adj, flight: flight_of(&gd["flight"]), reach: gd["reach"].as_f64(), fra_area: gd["fra_area"].as_str().map(|s| inter.id(s)) }, edges)
    }).collect();
    let (mut rs, mut py, mut same, mut diff) = (0f64, 0f64, 0, 0);
    for (i, c) in d["calls"].as_array().unwrap().iter().enumerate() {
        let (g, edges) = &graphs[c["g"].as_u64().unwrap() as usize];
        let cx = Ctx { nodes: &nodes, edges, turn_max: f64v(&d["turn_max"]) };
        let ids = |k: &str| -> Vec<u32> { c[k].as_array().into_iter().flatten().map(|s| inter.map[s.as_str().unwrap()]).collect() };
        let (wp, goals) = (ids("waypoints"), ids("goals"));
        let rejected: Vec<u32> = c["nat_rejected"].as_array().unwrap().iter().filter_map(|s| inter.map.get(s.as_str().unwrap()).copied()).collect();
        let cap = c["cap"].as_i64().unwrap();
        let qy = Query { start: inter.map[c["start"].as_str().unwrap()], end: c["end"].as_str().map_or(u32::MAX, |s| inter.map[s]), waypoints: &wp, require_fra: c["require_fra"].as_bool().unwrap(),
            fra_already: c["fra_already"].as_bool().unwrap(), initial_band: c["initial_band"].as_array().map(|b| (f64v(&b[0]), f64v(&b[1]))), band_ty: 0, gate: c["gate"].as_bool().unwrap(),
            goals: if c["goals"].is_null() { None } else { Some(&goals) }, need: c["need"].as_u64().map(|x| x as usize), cap: if cap > 0 { cap } else { 100000 }, work_cap: c["work_cap"].as_i64().unwrap(), rejected: &rejected, deadline: None };
        let t = Instant::now();
        let (out, st) = search(&cx, g, None, &qy);
        rs += t.elapsed().as_secs_f64(); py += f64v(&c["py_s"]);
        let o = &c["out"];
        let pe = |v: &Value| -> Vec<Step> { v.as_array().unwrap().iter().map(|x| (inter.map[x[0].as_str().unwrap()], inter.map[x[1].as_str().unwrap()], x[2].as_u64().unwrap() as u32)).collect() };
        // le chemin de Rust dit le rang de l'arc ; celui de Python l'arête : rang → arête
        let by_edge = |p: Vec<Step>| -> Vec<Step> { p.into_iter().map(|(x, y, k)| (x, y, g.adj[x as usize][k as usize].e)).collect() };
        let want = match o["kind"].as_str().unwrap() {
            "path" => Out::Path { path: pe(&o["path"]), cost: f64v(&o["cost"]), band: (f64v(&o["band"][0]), f64v(&o["band"][1])) },
            "none" => Out::None, "raise" => Out::Raise,
            _ => { let mut r: Vec<_> = o["reached"].as_object().unwrap().iter().map(|(k, x)| (inter.map[k.as_str()], pe(&x["path"]), f64v(&x["cost"]), (f64v(&x["band"][0]), f64v(&x["band"][1])))).collect();
                   r.sort_by_key(|x| x.0); Out::Goals(r) } };
        let got = match out { Out::Goals(r) => { let mut r: Vec<_> = r.into_iter().map(|(u, p, c, b)| (u, by_edge(p), c, b)).collect(); r.sort_by_key(|x| x.0); Out::Goals(r) },
            Out::Path { path, cost, band } => Out::Path { path: by_edge(path), cost, band }, x => x };
        if got == want && o["expanded"].as_i64() == Some(st.expanded) && o["work"].as_i64().map_or(true, |w| w == st.work) { same += 1 } else { diff += 1; if diff <= 3 { eprintln!("écart appel {i}"); } }
    }
    println!("{} : recherche, {} appels, identiques {}, différents {} ; Python {:.3} s, Rust {:.3} s", d["flight"].as_str().unwrap(), same + diff, same, diff, py, rs);
}

fn mode_lot2(path: &str) {
    let d = load(path);
    let mut inter = Interner::new();
    let mut keys: Vec<String> = d["nodes"].as_object().unwrap().keys().cloned().collect();
    for b in d["bases"].as_array().unwrap() { for row in b["adj"].as_array().unwrap() { keys.push(row[0].as_str().unwrap().into()); for x in row[1].as_array().unwrap() { keys.push(x[0].as_str().unwrap().into()); } } }
    for a in d["alts"].as_array().unwrap() { for k in ["start", "end"] { keys.push(a[k].as_str().unwrap().into()); } for s in a["mandatory"].as_array().unwrap() { keys.push(s.as_str().unwrap().into()); } }
    let nodes = build_nodes(&mut inter, keys, d["nodes"].as_object().unwrap());
    let n = nodes.len();
    let free: Vec<String> = d["turn_free"].as_array().unwrap().iter().map(|x| x.as_str().unwrap().into()).collect();
    let turn_max = f64v(&d["turn_max"]);
    let (mut py_cost, mut rs_cost, mut cost_bad, mut arcs_n) = (0f64, 0f64, 0usize, 0usize);
    // les graphes de base : arêtes, arcs (coût recalculé par Rust, comparé à celui de Python)
    let mut bases: Vec<(Vec<EdgeAttr>, Vec<Vec<Arc>>)> = Vec::new();
    for b in d["bases"].as_array().unwrap() {
        let ev = b["edges"].as_array().unwrap();
        let edges: Vec<EdgeAttr> = ev.iter().map(|a| { let ks = a[2].as_str(); let nc = a[9].as_array().unwrap();
            EdgeAttr { nm: f64v(&a[0]), kind: Kind::of(ks), turn_free: ks.map_or(false, |k| free.iter().any(|f| f == k)), connector: a[3].as_bool().unwrap(), perm_err: a[4].as_bool().unwrap(),
                dct: a[5].as_str() == Some("DCT"), route: { let r = s_of(&a[5]).unwrap_or_default(); inter.id(&r) }, procedure: s_of(&a[6]).map(|s| inter.id(&s)), lower: optf(&a[7]), upper: optf(&a[8]),
                nc: [optf(&nc[0]), optf(&nc[1]), optf(&nc[2]), optf(&nc[3])], speed: f64v(&a[10]), nat_track: a[11].as_str().map(|s| inter.id(s)), has_nat: a[12].as_bool().unwrap(),
                fra_area: a[13].as_str().map(|s| inter.id(s)), series: a[14].as_u64().unwrap() as u8, ity: 0 } }).collect();
        let r = &b["req"]; let rates = &r["rates"];
        let req = CostReq { speed_kt: r["speed_kt"].as_f64().unwrap_or(450.0), fra_preference: r["fra_preference"].as_f64().unwrap_or(0.0),
            objective: match r["objective"].as_str() { None | Some("distance") => 0, Some("fastest") => 1, _ => 2 }, climb: rates["climb"].as_f64(), cruise: rates["cruise"].as_f64(), descent: rates["descent"].as_f64() };
        // les arcs avant coût (la forme d'entrée de l'étape), puis l'étape de coût chronométrée
        let mut raw: Vec<Vec<(u32, u32)>> = vec![Vec::new(); n];
        for row in b["adj"].as_array().unwrap() { raw[inter.map[row[0].as_str().unwrap()] as usize] = row[1].as_array().unwrap().iter().map(|x| (inter.map[x[0].as_str().unwrap()], x[1].as_u64().unwrap() as u32)).collect(); }
        let t = Instant::now();
        let adj: Vec<Vec<Arc>> = raw.iter().map(|row| row.iter().map(|&(v, ei)| { let e = &edges[ei as usize];
            Arc { v, e: ei, lower: e.lower, upper: e.upper, cost: edge_cost(e, &req), sband: edge_band(e, e.lower, e.upper, 0), eband: edge_band(e, e.lower, e.upper, 1), ty: 0 } }).collect()).collect();
        rs_cost += t.elapsed().as_secs_f64(); py_cost += f64v(&b["py_cost_s"]);
        for row in &adj { for a in row { arcs_n += 1; let want = ev[a.e as usize][1].as_f64(); if want != Some(a.cost) { cost_bad += 1; } } }
        bases.push((edges, adj));
    }
    // les graphes de routage : bandes RAD, comparées aux nœuds que Python a changés (les autres doivent rester tels quels)
    let (mut py_rad, mut rs_rad, mut rad_bad) = (0f64, 0f64, 0usize);
    let mut routed: Vec<(usize, Graph)> = Vec::new();
    for r in d["rg"].as_array().unwrap() {
        let bi = r["base"].as_u64().unwrap() as usize; let (edges, adj) = &bases[bi];
        let band = |x: &Value| -> Vec<Band> { x.as_array().unwrap().iter().map(|p| (p[0].as_f64(), f64v(&p[1]))).collect() };
        let rr = &r["rules"];
        let rules = Rules {
            point: rr["point"].as_object().unwrap().iter().map(|(k, v)| (inter.id(k), band(v))).collect(),
            segment: rr["segment"].as_array().unwrap().iter().map(|kv| { let k = kv[0].as_array().unwrap();
                ((inter.id(&s_of(&k[0]).unwrap_or_default()), inter.id(&s_of(&k[1]).unwrap_or_default()), inter.id(&s_of(&k[2]).unwrap_or_default())), band(&kv[1])) }).collect(),
            procedure: rr["procedure"].as_object().unwrap().iter().map(|(k, v)| (inter.id(k), band(v))).collect() };
        let t = Instant::now();
        let out = rad_bands(adj, edges, &nodes, &rules, f64v(&r["fl"]));
        rs_rad += t.elapsed().as_secs_f64(); py_rad += f64v(&r["py_rad_s"]);
        let changed = r["changed"].as_object().unwrap();
        for (u, row) in out.iter().enumerate() {
            match changed.get(&inter.names[u]) {
                Some(want) => { let want = want.as_array().unwrap();
                    let ok = want.len() == row.len() && want.iter().zip(row).all(|(w, a)| inter.map[w[0].as_str().unwrap()] == a.v && w[1].as_f64() == a.lower && w[2].as_f64() == a.upper);
                    if !ok { rad_bad += 1; if rad_bad <= 3 { eprintln!("bandes : écart au nœud {} : py {} arcs, rs {}", inter.names[u], want.len(), row.len()); } } }
                None => { let base = &adj[u]; if base.len() != row.len() || base.iter().zip(row).any(|(a, b)| a.v != b.v || a.lower != b.lower || a.upper != b.upper) {
                    rad_bad += 1; if rad_bad <= 3 { eprintln!("bandes : nœud {} changé par Rust seul", inter.names[u]); } } }
            }
        }
        routed.push((bi, Graph { adj: out, flight: flight_of(&r["flight"]), reach: None, fra_area: None }));
    }
    // les routes de rechange
    let (mut py_alt, mut rs_alt, mut alt_bad) = (0f64, 0f64, 0usize);
    for a in d["alts"].as_array().unwrap() {
        let Some(gi) = a["rg"].as_u64() else { eprintln!("rechange sans graphe enregistré"); alt_bad += 1; continue };
        let (bi, g) = &routed[gi as usize];
        let cx = Ctx { nodes: &nodes, edges: &bases[*bi].0, turn_max };
        let mandatory: Vec<u32> = a["mandatory"].as_array().unwrap().iter().map(|s| inter.map[s.as_str().unwrap()]).collect();
        let rejected: Vec<u32> = a["nat_rejected"].as_array().unwrap().iter().filter_map(|s| inter.map.get(s.as_str().unwrap()).copied()).collect();
        let mut states = a["states_in"].as_i64().unwrap();
        let t = Instant::now();
        let got = alternate_routes(&cx, g, inter.map[a["start"].as_str().unwrap()], inter.map[a["end"].as_str().unwrap()], &mandatory, a["count"].as_u64().unwrap() as usize,
            a["require_fra"].as_bool().unwrap(), a["ceil"].as_i64(), &mut states, &rejected, None, &mut None);
        rs_alt += t.elapsed().as_secs_f64(); py_alt += f64v(&a["py_s"]);
        let ok = match (a["out"].as_str(), &got) {
            (Some("paths"), Ok(paths)) => { let paths: &Vec<Vec<Step>> = &paths.iter().map(|p| p.iter().map(|&(x, y, k, _)| (x, y, k)).collect()).collect(); let want: Vec<Vec<Step>> = a["paths"].as_array().unwrap().iter().map(|p| p.as_array().unwrap().iter().map(|x|
                    (inter.map[x[0].as_str().unwrap()], inter.map[x[1].as_str().unwrap()], x[2].as_i64().unwrap() as u32)).collect()).collect();
                if &want != paths { eprintln!("rechange : chemins différents ({} py, {} rs)", want.len(), paths.len()); } &want == paths }
            (Some("raise"), Err(_)) => true, _ => false };
        let st_ok = a["states_out"].as_i64() == Some(states);
        if !st_ok { eprintln!("rechange : états py {} rs {}", a["states_out"], states); }
        if !(ok && st_ok) { alt_bad += 1; }
    }
    println!("{} : coûts {} arcs, écarts {} (py {:.2} s, rs {:.3} s) ; bandes RAD {} graphes, écarts {} (py {:.2} s, rs {:.3} s) ; rechange {} appels, écarts {} (py {:.2} s, rs {:.3} s)",
        d["flight"].as_str().unwrap(), arcs_n, cost_bad, py_cost, rs_cost, routed.len(), rad_bad, py_rad, rs_rad, d["alts"].as_array().unwrap().len(), alt_bad, py_alt, rs_alt);
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args[1].as_str() { "search" => mode_search(&args[2]), "lot2" => mode_lot2(&args[2]), "fra" => mode_fra(&args[2]), m => panic!("mode inconnu {m}") }
}

fn mode_fra(path: &str) {
    use crate::fra::*;
    let d = load(path);
    let st = |v: &Value| v.as_str().unwrap_or("").to_string();
    let recs: Vec<Rec> = d["records"].as_array().unwrap().iter().map(|r| Rec { key: st(&r[0]), id: st(&r[1]), area: st(&r[2]), enroute: st(&r[3]), terminal: st(&r[4]), arr: st(&r[5]),
        dep: st(&r[6]), flos: st(&r[7]), lower: r[8].as_i64(), upper: r[9].as_i64(), time: st(&r[10]), remarks: r[11].as_bool().unwrap(), row: r[12].as_i64().unwrap(), cycle: st(&r[13]),
        lat: f64v(&r[14]), lon: f64v(&r[15]) }).collect();
    let corridor = f64v(&d["corridor"]);
    let (mut py, mut rs, mut bad) = (0f64, 0f64, 0usize);
    let mut kept: Option<(String, NeighCtx)> = None;
    let calls = d["calls"].as_array().unwrap();
    for c in calls {
        let p = |v: &Value| (f64v(&v[0]), f64v(&v[1]));
        let via: Vec<String> = c["via"].as_array().unwrap().iter().map(st).collect();
        let lvls: Vec<i64> = c["lvls"].as_array().unwrap().iter().map(|x| x.as_i64().unwrap()).collect();
        let resolved: Vec<(String, f64, f64)> = c["resolved"].as_array().unwrap().iter().map(|x| (st(&x[0]), f64v(&x[1]), f64v(&x[2]))).collect();
        let ckey = st(&c["ckey"]);
        let call = Call { dep: c["dep"].as_str().unwrap(), arr: c["arr"].as_str().unwrap(), dep_pos: p(&c["dep_pos"]), arr_pos: p(&c["arr_pos"]), fl: c["fl"].as_i64().unwrap(),
            hour: c["hour"].as_i64().unwrap(), minute: c["minute"].as_i64().unwrap(), summer: c["summer"].as_bool(), via: &via, steps: c["steps"].as_bool().unwrap(), wide: c["density"].as_str() == Some("wide"), lvls: &lvls, resolved: &resolved, texts: true };
        let cached = if c["hit"].as_bool().unwrap() { match kept.take() { Some((k, x)) if k == ckey => Some(x), _ => { eprintln!("contexte de voisins attendu absent"); None } } } else { None };
        let t = Instant::now();
        let (res, ctx) = graph(&recs, corridor, &call, cached);
        rs += t.elapsed().as_secs_f64(); py += f64v(&c["py_s"]);
        if lvls.len() > 1 { kept = Some((ckey, ctx)); }
        // comparaison : arcs ajoutés par nœud, écartés, travail des voisins
        let mut ok = true;
        let want = c["added"].as_array().unwrap();
        if want.len() != res.added.len() { ok = false; eprintln!("fra : {} nœuds touchés en Python, {} en Rust", want.len(), res.added.len()); }
        for row in want {
            let u = st(&row[0]);
            let w: Vec<Added> = row[1].as_array().unwrap().iter().map(|a| Added { v: st(&a[0]), kind: if a[1].as_str() == Some("FRA") { "FRA" } else { "FRA_GATE" }, area: st(&a[2]), nm: f64v(&a[3]),
                lower: a[4].as_i64().unwrap(), upper: a[5].as_i64().unwrap(), chained: a[6].as_bool().unwrap(), from_role: a[7].as_str().map(String::from), to_role: a[8].as_str().map(String::from),
                rows: a[9].as_array().map(|r| (r[0].as_i64().unwrap(), r[1].as_i64().unwrap())) }).collect();
            match res.added.get(&u) { Some(g) if *g == w => {}, g => { ok = false; if bad < 1 { if let Some(g) = g { if let Some(j) = (0..w.len().min(g.len())).find(|&j| w[j] != g[j]) { eprintln!("fra : nœud {u} rang {j}\n  py {:?}\n  rs {:?}", w[j], g[j]); } } } } }
        }
        let wd: Vec<(String, String, String, i64, String)> = c["discards"].as_array().unwrap().iter().map(|x| (st(&x["code"]), st(&x["area"]), st(&x["point"]), x["fl"].as_i64().unwrap(), st(&x["parity"]))).collect();
        let gd: Vec<(String, String, String, i64, String)> = res.discards.iter().map(|x| (x.0.to_string(), x.1.clone(), x.2.clone(), x.3, x.4.clone())).collect();
        if wd != gd { ok = false; eprintln!("fra : écartés différents ({} py, {} rs)", wd.len(), gd.len()); }
        if c["near_pairs"].as_u64() != Some(res.near_pairs as u64) { ok = false; eprintln!("fra : paires py {} rs {}", c["near_pairs"], res.near_pairs); }
        if !ok { bad += 1; }
    }
    println!("{} : route libre, {} appels, écarts {} ; Python {:.3} s, Rust {:.3} s", d["flight"].as_str().unwrap(), calls.len(), bad, py, rs);
}
