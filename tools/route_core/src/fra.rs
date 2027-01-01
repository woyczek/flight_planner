//! Le graphe de route libre (fra.Fra.graph) : portes d'entrée et de sortie, chaînage entre aires, directs vers les voisins choisis.
//! Suit l'original ligne à ligne : mêmes ordres de parcours, tris stables, mêmes arrondis.
use crate::core::{R_NM, py_sq};
use rustc_hash::FxHashMap;

/// Une ligne de la liste FRA (fra.Fra.records) et la position de son point.
pub struct Rec { pub key: String, pub id: String, pub area: String, pub enroute: String, pub terminal: String, pub arr: String, pub dep: String, pub flos: String,
    pub lower: Option<i64>, pub upper: Option<i64>, pub time: String, pub remarks: bool, pub row: i64, pub cycle: String, pub lat: f64, pub lon: f64 }

/// Une position en radians avec le cosinus de sa latitude (le `tr` de fra.graph).
#[derive(Clone, Copy)]
pub struct Tr { la: f64, lo: f64, cos: f64 }
pub fn tr(lat: f64, lon: f64) -> Tr { let la = lat.to_radians(); Tr { la, lo: lon.to_radians(), cos: la.cos() } }
/// geo.chord_nm.
pub fn chord(a: Tr, b: Tr) -> f64 {
    R_NM * 2.0 * (py_sq(((b.la - a.la) / 2.0).sin()) + a.cos * b.cos * py_sq(((b.lo - a.lo) / 2.0).sin())).sqrt().min(1.0).asin()
}

/// Les blancs de `\s` dans un motif Python sur un texte ASCII (le module ne reçoit que des horaires ASCII : rust_core._fra_rows).
fn blank(c: u8) -> bool { matches!(c, b' ' | b'\t' | b'\n' | b'\r' | 0x0b | 0x0c | 0x1c..=0x1f) }

/// Une fenêtre « HH:MM-HH:MM » lue en entier, blancs permis autour du tiret (le PAIR de rad_flight) : (début, fin) en minutes.
fn pair(b: &[u8]) -> Option<(i64, i64)> {
    let dig = |i: usize| -> Option<i64> { b.get(i).filter(|c| c.is_ascii_digit()).map(|c| (*c - b'0') as i64) };
    let two = |i: usize| -> Option<i64> { Some(dig(i)? * 10 + dig(i + 1)?) };
    let (h1, m1) = (two(0)?, two(3)?);
    if b.get(2) != Some(&b':') { return None; }
    let mut i = 5;
    while i < b.len() && blank(b[i]) { i += 1; }
    if b.get(i) != Some(&b'-') { return None; }
    i += 1;
    while i < b.len() && blank(b[i]) { i += 1; }
    let (h2, m2) = (two(i)?, two(i + 3)?);
    if b.get(i + 2) != Some(&b':') || i + 5 != b.len() { return None; }
    Some((h1 * 60 + m1, h2 * 60 + m2))
}

/// La fenêtre (début, fin) est-elle ouverte à la minute `t` du jour (UTC), minuit franchi compris.
fn open((a, z): (i64, i64), t: i64) -> bool { if a < z { a <= t && t < z } else { t >= a || t < z } }

/// rad_flight.active_during pour un passage d'un instant (minute `t` du jour) : la fenêtre de la veille et celle du jour, comptées en minutes depuis
/// minuit, la fin le lendemain quand elle n'est pas après le début ; la même réponse que `open` pour des heures possibles, et celle de Python pour des
/// heures impossibles (« 25:00 ») de la forme « hiver (été) » (revue de Sécurisation, 1er janv. 2027).
fn during((a, z): (i64, i64), t: i64) -> bool {
    let z = if z <= a { z + 1440 } else { z };
    [-1440, 0].iter().any(|d| d + a <= t && t < d + z)
}

/// fra.time_ok : « H24 », une fenêtre « HH:MM-HH:MM » (UTC), ou « hiver (été) » lue comme rad_flight.window_active (SOG-0532, lot du 20/12) : les deux
/// fenêtres disent la même chose, ou, quand l'été est exactement l'hiver une heure plus tôt, celle de la saison de l'instant (`summer`, rad_flight.summer_time
/// calculé par rust_core.fra_graph ; None : à moins de 24 h d'un changement d'heure, non décidé). Non lu ou non décidé : fermé, comme Python.
fn time_ok(value: &str, hour: i64, minute: i64, summer: Option<bool>) -> bool {
    if value == "H24" { return true; }
    let (b, t) = (value.as_bytes(), hour * 60 + minute);
    if let Some(w) = pair(b) { return open(w, t); }
    // (PAIR)\s*\((PAIR)\), en entier
    let Some(p) = b.iter().position(|&c| c == b'(') else { return false };
    let mut e = p;
    while e > 0 && blank(b[e - 1]) { e -= 1; }
    if b.last() != Some(&b')') { return false; }
    let (Some(w), Some(s)) = (pair(&b[..e]), pair(&b[p + 1..b.len() - 1])) else { return false };
    let (a, z) = (during(w, t), during(s, t));
    if a == z { return a; }
    if !((s.0 - w.0).rem_euclid(1440) == 1380 && (s.1 - w.1).rem_euclid(1440) == 1380) { return false; }      // rad_flight.one_hour_earlier
    match summer { Some(true) => z, Some(false) => a, None => false }
}

fn parity(value: &str, fl: i64, role: char) -> bool {
    let mut v = value.to_string();
    if ["-", "", "ALL", "ALL/ALL", "EVEN/ODD", "ODD/EVEN"].contains(&value) {
        if value == "EVEN/ODD" || value == "ODD/EVEN" {
            v = if role == 'E' || role == 'X' { value.split('/').nth(if role == 'E' { 0 } else { 1 }).unwrap().to_string() } else { "-".into() };
        } else { return true; }
    }
    if v == "-" { return true; }
    if v != "ODD" && v != "EVEN" { return false; }
    fl % 10 == 0 && (fl / 10) % 2 == if v == "ODD" { 1 } else { 0 }
}
fn orientation(value: &str, role: char) -> Option<String> {
    if ["-", "", "ALL", "ALL/ALL"].contains(&value) { return None; }
    let v = if value == "EVEN/ODD" || value == "ODD/EVEN" { value.split('/').nth(if role == 'E' { 0 } else { 1 }).unwrap().to_string() } else { value.to_string() };
    if v == "ODD" || v == "EVEN" { Some(v) } else { None }
}
/// Fra.airport_match : `airport` est l'un des mots de quatre signes [A-Z0-9] que re.findall trouve dans `value`.
fn airport_match(value: &str, airport: &str) -> bool {
    let b = value.as_bytes(); let mut i = 0;
    let ok = |c: u8| c.is_ascii_uppercase() || c.is_ascii_digit();
    while i + 4 <= b.len() {
        if b[i..i + 4].iter().all(|&c| ok(c)) { if &value[i..i + 4] == airport { return true; } i += 4; } else { i += 1; }
    }
    false
}

/// Un arc ajouté : (destination, sorte, aire, distance, plancher, plafond, chaîné, rôle de départ, rôle d'arrivée, lignes).
#[derive(Debug, PartialEq, Clone)]
pub struct Added { pub v: String, pub kind: &'static str, pub area: String, pub nm: f64, pub lower: i64, pub upper: i64, pub chained: bool, pub from_role: Option<String>, pub to_role: Option<String>, pub rows: Option<(i64, i64)> }

struct Member { rec: usize, state: String, tr: Tr }
/// Le contexte des voisins (SOG-0587), gardé d'un niveau à l'autre d'un même calcul.
pub struct NeighCtx { members: Vec<Member>, areas: Vec<(String, Vec<usize>)>, cells: FxHashMap<String, FxHashMap<(i64, i64), Vec<usize>>>,
    cand: FxHashMap<(String, i64, i64), Vec<usize>>, near: FxHashMap<usize, (Vec<f64>, Vec<usize>, Vec<u8>)> }

pub struct Call<'a> { pub dep: &'a str, pub arr: &'a str, pub dep_pos: (f64, f64), pub arr_pos: (f64, f64), pub fl: i64, pub hour: i64, pub minute: i64,
    /// la saison de l'instant (rad_flight.summer_time) : vrai l'été, faux l'hiver, None à moins de 24 h d'un changement d'heure
    pub summer: Option<bool>, pub via: &'a [String],
    pub steps: bool, pub wide: bool, pub lvls: &'a [i64], pub resolved: &'a [(String, f64, f64)],
    /// le banc compare `added` et `discards` ; le module ne lit que `seq`, `admitted` et `disc` (faux : ni l'un ni l'autre n'est rempli)
    pub texts: bool }

/// `seq` : les arcs dans l'ORDRE où Python les ajoute au graphe (sorte : 0 entrée, 1 sortie, 2 chaînage, 3 direct ; ligne de départ, ligne d'arrivée, distance),
/// `admitted` : les lignes admissibles à ce niveau, dans l'ordre (leurs états deviennent des nœuds), `disc` : les écartés (0 entrée, 1 sortie ; ligne) ; le module
/// Python refait ses arêtes depuis ses propres lignes (types et objets de Python), le banc compare `added`.
pub struct Result { pub added: FxHashMap<String, Vec<Added>>, pub discards: Vec<(&'static str, String, String, i64, String)>, pub near_pairs: usize,
    pub seq: Vec<(u8, usize, usize, f64)>, pub admitted: Vec<usize>, pub disc: Vec<(u8, usize)> }

/// fra.Fra.graph. `cached` : le contexte d'un appel précédent du même calcul (même clé), ou None ; rend le contexte pour le suivant.
pub fn graph(recs: &[Rec], corridor: f64, c: &Call, cached: Option<NeighCtx>) -> (Result, NeighCtx) {
    let fl = c.fl;
    let mut anchor: Vec<(f64, f64)> = vec![c.dep_pos, c.arr_pos];
    anchor.extend(c.resolved.iter().map(|r| (r.1, r.2)));
    let latlo = anchor.iter().map(|p| p.0).fold(f64::INFINITY, f64::min) - 4.0; let lathi = anchor.iter().map(|p| p.0).fold(f64::NEG_INFINITY, f64::max) + 4.0;
    let lonlo = anchor.iter().map(|p| p.1).fold(f64::INFINITY, f64::min) - 6.0; let lonhi = anchor.iter().map(|p| p.1).fold(f64::NEG_INFINITY, f64::max) + 6.0;
    let legs: Vec<(Tr, Tr, f64)> = anchor.windows(2).map(|w| { let (a, b) = (tr(w[0].0, w[0].1), tr(w[1].0, w[1].1)); (a, b, chord(a, b)) }).collect();
    let in_corridor = |q: Tr| c.wide || legs.is_empty() || legs.iter().any(|&(a, b, d)| chord(a, q) + chord(q, b) - d <= corridor);
    let mut ctx = match cached { Some(x) => x, None => {
        let mut members = Vec::new();
        for (i, r) in recs.iter().enumerate() {
            let (Some(lo), Some(hi)) = (r.lower, r.upper) else { continue };
            if !(time_ok(&r.time, c.hour, c.minute, c.summer) && !r.remarks) || !(latlo <= r.lat && r.lat <= lathi && lonlo <= r.lon && r.lon <= lonhi) { continue; }
            let t = tr(r.lat, r.lon);
            if !in_corridor(t) { continue; }
            if !c.lvls.iter().any(|&x| lo <= x * 100 && (c.steps || x * 100 <= hi)) { continue; }
            members.push(Member { rec: i, state: if c.texts { format!("{}|FRA|{}|{}", r.key, r.area, r.row) } else { String::new() }, tr: t });      // l'état n'est écrit que pour le banc
        }
        let mut areas: Vec<(String, Vec<usize>)> = Vec::new();
        for (m, mem) in members.iter().enumerate() {
            let a = &recs[mem.rec].area;
            match areas.iter_mut().find(|x| &x.0 == a) { Some(x) => x.1.push(m), None => areas.push((a.clone(), vec![m])) }
        }
        NeighCtx { members, areas, cells: FxHashMap::default(), cand: FxHashMap::default(), near: FxHashMap::default() }
    } };
    let floor_ft = fl * 100;
    let mut added: FxHashMap<String, Vec<Added>> = FxHashMap::default();
    let texts = c.texts;
    let mut push = |u: &str, a: Added| added.entry(u.to_string()).or_default().push(a);
    let mut discards = Vec::new();
    let (mut seq, mut admitted, mut disc): (Vec<(u8, usize, usize, f64)>, Vec<usize>, Vec<(u8, usize)>) = (Vec::new(), Vec::new(), Vec::new());
    let mut groups: Vec<(String, Vec<usize>)> = Vec::new();
    for (m, mem) in ctx.members.iter().enumerate() {
        let r = &recs[mem.rec]; let (lo, hi) = (r.lower.unwrap(), r.upper.unwrap());
        if !(lo <= floor_ft && (c.steps || floor_ft <= hi)) { continue; }
        admitted.push(mem.rec);
        match groups.iter_mut().find(|x| x.0 == r.area) { Some(x) => x.1.push(m), None => groups.push((r.area.clone(), vec![m])) }
        let enter = (r.enroute.contains('E') && parity(&r.flos, fl, 'E')) || (r.terminal.contains('D') && airport_match(&r.dep, c.dep));
        let leave = (r.enroute.contains('X') && parity(&r.flos, fl, 'X')) || (r.terminal.contains('A') && airport_match(&r.arr, c.arr));
        if !enter && r.enroute.contains('E') { if let Some(o) = orientation(&r.flos, 'E') { if texts { discards.push(("fra_entry_orientation", r.area.clone(), r.id.clone(), fl, o)); } disc.push((0, mem.rec)); } }
        if !leave && r.enroute.contains('X') { if let Some(o) = orientation(&r.flos, 'X') { if texts { discards.push(("fra_exit_orientation", r.area.clone(), r.id.clone(), fl, o)); } disc.push((1, mem.rec)); } }
        let gate = |v: &str| Added { v: v.to_string(), kind: "FRA_GATE", area: r.area.clone(), nm: 0.0, lower: lo, upper: hi, chained: false, from_role: None, to_role: None, rows: None };
        if enter { if texts { push(&r.key, gate(&mem.state)); } seq.push((0, mem.rec, mem.rec, 0.0)); }
        if leave { if texts { push(&mem.state, gate(&r.key)); } seq.push((1, mem.rec, mem.rec, 0.0)); }
    }
    // le chaînage : un point intermédiaire commun à deux aires
    let mut shared: Vec<(String, Vec<usize>)> = Vec::new();
    for (_, ms) in &groups { for &m in ms { let r = &recs[ctx.members[m].rec];
        if r.enroute == "I" { match shared.iter_mut().find(|x| x.0 == r.key) { Some(x) => x.1.push(m), None => shared.push((r.key.clone(), vec![m])) } } } }
    for (_, rows) in &shared { for &a in rows { for &b in rows {
        let (ra, rb) = (&recs[ctx.members[a].rec], &recs[ctx.members[b].rec]);
        let (lo, hi) = (ra.lower.unwrap().max(rb.lower.unwrap()), ra.upper.unwrap().min(rb.upper.unwrap()));
        if ra.area != rb.area && lo <= hi {
            seq.push((2, ctx.members[a].rec, ctx.members[b].rec, 0.0));
            if texts { push(&ctx.members[a].state, Added { v: ctx.members[b].state.clone(), kind: "FRA_GATE", area: rb.area.clone(), nm: 0.0, lower: lo, upper: hi, chained: true, from_role: None, to_role: None, rows: None }); }
        }
    } } }
    let mut near_pairs = 0usize;
    let max_nm = if c.wide { 900.0 } else { 500.0 };
    let arr_tr = tr(c.arr_pos.0, c.arr_pos.1);
    for (area, ms) in &groups {
        if !ctx.cells.contains_key(area) {
            let mut cells: FxHashMap<(i64, i64), Vec<usize>> = FxHashMap::default();
            for &m in &ctx.areas.iter().find(|x| &x.0 == area).unwrap().1 { let r = &recs[ctx.members[m].rec]; cells.entry((r.lat.floor() as i64, r.lon.floor() as i64)).or_default().push(m); }
            ctx.cells.insert(area.clone(), cells);
        }
        for &m in ms {
            let r = &recs[ctx.members[m].rec];
            let can_depart = r.enroute.contains('E') || r.enroute == "I" || (r.terminal.contains('D') && airport_match(&r.dep, c.dep));
            if !can_depart { continue; }
            let tp = ctx.members[m].tr;
            if !ctx.near.contains_key(&m) {
                // near_of
                let (la, lo) = (r.lat.floor() as i64, r.lon.floor() as i64);
                let k = (area.clone(), la, lo);
                if !c.wide && !ctx.cand.contains_key(&k) {
                    let cells = &ctx.cells[area]; let mut v = Vec::new();
                    for x in la - 9..la + 10 { for y in lo - 16..lo + 17 { if let Some(cs) = cells.get(&(x, y)) { v.extend_from_slice(cs); } } }
                    ctx.cand.insert(k.clone(), v);
                }
                let candidates: &[usize] = if c.wide { &ctx.areas.iter().find(|x| &x.0 == area).unwrap().1 } else { &ctx.cand[&k] };      // empruntés, jamais copiés
                near_pairs += candidates.len();
                let mut found: Vec<(f64, usize)> = Vec::new();
                for &o in candidates {
                    let ro = &recs[ctx.members[o].rec];
                    if ro.key == r.key { continue; }
                    if !(ro.enroute.contains('X') || ro.enroute == "I" || (ro.terminal.contains('A') && airport_match(&ro.arr, c.arr))) { continue; }
                    if r.lower.unwrap().max(ro.lower.unwrap()) > r.upper.unwrap().min(ro.upper.unwrap()) { continue; }
                    let d = chord(tp, ctx.members[o].tr);
                    if 0.1 < d && d <= max_nm { found.push((d, o)); }
                }
                found.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
                let sector: Vec<u8> = found.iter().map(|&(_, o)| { let t = &recs[ctx.members[o].rec];
                    let angle = (t.lat - r.lat).atan2((t.lon - r.lon) * r.lat.to_radians().cos());
                    (((angle + std::f64::consts::PI) / (std::f64::consts::PI / 4.0)) as i64).rem_euclid(8) as u8 }).collect();
                ctx.near.insert(m, (found.iter().map(|x| x.0).collect(), found.iter().map(|x| x.1).collect(), sector));
            }
            let near = &ctx.near[&m];
            let mut neighbors: Vec<(f64, usize)> = Vec::new(); let mut sector_of: Vec<u8> = Vec::new();
            for ((&d, &i), &k) in near.0.iter().zip(&near.1).zip(&near.2) {
                let ro = &recs[ctx.members[i].rec];
                if ro.lower.unwrap() <= floor_ft && (c.steps || floor_ft <= ro.upper.unwrap()) { neighbors.push((d, i)); sector_of.push(k); }
            }
            let mut goals: Vec<Tr> = c.resolved.iter().map(|x| tr(x.1, x.2)).collect(); goals.push(arr_tr);
            let mut keyed: Vec<(f64, Tr)> = goals.iter().map(|&g| (chord(tp, g), g)).collect();
            keyed.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
            let mut goals: Vec<Tr> = keyed.iter().take(2).map(|x| x.1).collect(); goals.push(arr_tr);
            let mut chosen: Vec<(f64, usize)> = neighbors.iter().take(if c.wide { 100 } else { 24 }).copied().collect();
            chosen.extend(neighbors.iter().filter(|x| recs[ctx.members[x.1].rec].enroute.contains('X')).take(if c.wide { 40 } else { 12 }).copied());
            for g in &goals {
                // heapq.nsmallest(8, neighbors, key) = sorted(neighbors, key)[:8] (stable)
                let mut ks: Vec<(f64, usize)> = neighbors.iter().enumerate().map(|(j, x)| (chord(ctx.members[x.1].tr, *g), j)).collect();
                ks.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap().then(a.1.cmp(&b.1)));
                chosen.extend(ks.iter().take(8).map(|&(_, j)| neighbors[j]));
            }
            let mut sectors: Vec<(u8, Vec<(f64, usize)>)> = Vec::new();
            for (pair, &k) in neighbors.iter().zip(&sector_of) { match sectors.iter_mut().find(|x| x.0 == k) { Some(x) => x.1.push(*pair), None => sectors.push((k, vec![*pair])) } }
            for (_, values) in &sectors { chosen.extend(values.iter().take(4).copied()); }
            chosen.extend(neighbors.iter().filter(|x| c.via.iter().any(|v| v == &recs[ctx.members[x.1].rec].id)).copied());
            let mut used: Vec<usize> = Vec::new();
            for (d, o) in chosen {
                if used.contains(&o) { continue; }
                used.push(o);
                let ro = &recs[ctx.members[o].rec];
                let (lo, hi) = (r.lower.unwrap().max(ro.lower.unwrap()), r.upper.unwrap().min(ro.upper.unwrap()));
                if lo > hi { continue; }
                seq.push((3, ctx.members[m].rec, ctx.members[o].rec, d));
                let role = |x: &Rec| Some(if x.enroute.is_empty() { x.terminal.clone() } else { x.enroute.clone() });
                if texts { push(&ctx.members[m].state, Added { v: ctx.members[o].state.clone(), kind: "FRA", area: area.clone(), nm: d, lower: lo, upper: hi, chained: false,
                    from_role: role(r), to_role: role(ro), rows: Some((r.row, ro.row)) }); }
            }
        }
    }
    (Result { added, discards, near_pairs, seq, admitted, disc }, ctx)
}
