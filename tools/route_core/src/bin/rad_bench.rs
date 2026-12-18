//! Banc du portage des règles RAD : rejoue chaque appel de `rad_flight.evaluate` enregistré par bench/capture_rad.py et compare TOUT
//! (le dictionnaire rendu, l'ordre de ses phases, l'appréciation de chaque règle après l'appel, les diagnostics, les rappels rejoués).
//! argv : un ou plusieurs fichiers JSON (un par vol). Par vol : appels identiques / différents, temps Python, temps Rust
//! (l'analyse des règles comptée à part de l'évaluation).
#[path = "../rad.rs"]
mod rad;

use rad::*;
use rustc_hash::{FxHashMap, FxHashSet};
use serde_json::Value;
use std::rc::Rc;
use std::time::Instant;

/// Les évaluations Rust sont refaites ce nombre de fois ; le temps gardé est le plus court (le résultat est le même à chaque fois).
const REPEAT: usize = 5;

fn load(path: &str) -> Value {
    serde_json::from_reader(std::io::BufReader::new(std::fs::File::open(path).unwrap())).unwrap()
}
fn strs(v: &Value) -> FxHashSet<String> {
    v.as_array().into_iter().flatten().map(|x| x.as_str().unwrap().to_string()).collect()
}
fn pt(v: &Value) -> Pt {
    Pt { id: v["id"].as_str().unwrap_or("").to_string(), lat: v.get("lat").and_then(|x| x.as_f64()), lon: v.get("lon").and_then(|x| x.as_f64()), repr: v["repr"].as_str().unwrap().to_string() }
}
fn leg(v: &Value) -> Leg {
    let g = |k: &str| v.get(k).cloned().unwrap_or(Value::Null);
    Leg {
        kind: v["kind"].as_str().unwrap().to_string(),
        via: v["via"].as_str().unwrap().to_string(),
        source_zone: v.get("source_zone").and_then(|x| x.as_str()).map(String::from),
        procedure_id: g("procedure_id"),
        alt_start: g("altitude_start_ft"),
        alt_end: g("altitude_end_ft"),
        nat_start: g("natural_start_ft"),
        nat_end: g("natural_end_ft"),
        t_start: v.get("time_start_min").cloned(),
        t_end: v.get("time_end_min").cloned(),
        start: pt(&v["start"]),
        end: pt(&v["end"]),
    }
}
fn pairs(v: &Value) -> FxHashSet<(String, String)> {
    v.as_array().unwrap().iter().map(|p| (p[0].as_str().unwrap().to_string(), p[1].as_str().unwrap().to_string())).collect()
}
fn callbacks(cb: &Value) -> Callbacks {
    let mut out = Callbacks::default();
    for a in cb["airway"].as_array().unwrap() {
        let key = (a[0].as_str().unwrap().to_string(), a[1].as_str().unwrap().to_string(), a[2].as_str().unwrap().to_string());
        out.airway.insert(key, if a[3].is_null() { None } else { Some((pairs(&a[3][0]), pairs(&a[3][1]))) });
    }
    for (k, v) in cb["locate"].as_object().unwrap() {
        out.locate.insert(k.clone(), v.as_array().map(|xs| xs.iter().map(|p| (p[0].as_f64().unwrap(), p[1].as_f64().unwrap())).collect()));
    }
    for l in cb["lookup"].as_array().unwrap() {
        out.lookup.insert(l[0].as_str().unwrap().to_string(), l[1].clone());
    }
    out
}
/// Le premier endroit où deux valeurs diffèrent, en chemin lisible.
fn first_diff(a: &Value, b: &Value, path: &str) -> Option<String> {
    match (a, b) {
        (Value::Object(x), Value::Object(y)) => {
            for k in x.keys().chain(y.keys()) {
                match (x.get(k), y.get(k)) {
                    (Some(p), Some(q)) => {
                        if let Some(d) = first_diff(p, q, &format!("{path}.{k}")) {
                            return Some(d);
                        }
                    }
                    (p, q) => return Some(format!("{path}.{k} : Rust {:?} / Python {:?}", p.map(short), q.map(short))),
                }
            }
            None
        }
        (Value::Array(x), Value::Array(y)) => {
            for (i, (p, q)) in x.iter().zip(y).enumerate() {
                if let Some(d) = first_diff(p, q, &format!("{path}[{i}]")) {
                    return Some(d);
                }
            }
            if x.len() != y.len() { Some(format!("{path} : longueur Rust {} / Python {}", x.len(), y.len())) } else { None }
        }
        _ => if a != b { Some(format!("{path} : Rust {} / Python {}", short(a), short(b))) } else { None },
    }
}
fn short(v: &Value) -> String {
    let s = v.to_string();
    if s.chars().count() > 300 { format!("{}…", s.chars().take(300).collect::<String>()) } else { s }
}

/// Rejoue un appel enregistré : (les écarts, le temps Rust le plus court de l'évaluation).
fn replay(c: &Value, rules: &[RuleC], radd: &RadData, known_base: &FxHashSet<String>, borders: &[FxHashSet<String>]) -> (Vec<String>, f64) {
    if c["out"]["kind"] != "ok" {
        return (vec![format!("Python a levé {} (non rejoué)", c["out"]["type"])], 0.0);
    }
    let legs: Vec<Leg> = c["legs"].as_array().unwrap().iter().map(leg).collect();
    let cands: Vec<(usize, String)> = c["cand"].as_array().unwrap().iter().map(|x| (x[0].as_u64().unwrap() as usize, x[1].as_str().unwrap().to_string())).collect();
    let cb = callbacks(&c["cb"]);
    let known = if c["known"].is_null() { None } else { Some(Known { base: known_base, add: strs(&c["known"]["add"]), drop: strs(&c["known"]["drop"]) }) };
    let call = Call {
        dep: c["dep"].as_str().unwrap(),
        arr: c["arr"].as_str().unwrap(),
        when_us: parse_when(c["when"].as_str().unwrap()),
        when_iso: c["when"].as_str().unwrap(),
        fl: &c["fl"],
        natural: c["natural"].as_bool().unwrap(),
        legs: &legs,
        cands: &cands,
        known,
        border: c["border"].as_u64().map(|i| &borders[i as usize]),
        has_airway: c["has_airway"].as_bool().unwrap(),
        has_locate: c["has_locate"].as_bool().unwrap(),
        has_lookup: c["has_lookup"].as_bool().unwrap(),
        cb: &cb,
    };
    let mut best = f64::INFINITY;
    let mut out = None;
    for _ in 0..REPEAT {
        let t = Instant::now();
        let o = evaluate(rules, radd, &call);
        best = best.min(t.elapsed().as_secs_f64());
        out = Some(o);
    }
    let o = out.unwrap();
    let mut why = Vec::new();
    if let Some(x) = first_diff(&o.value, &c["out"]["value"], "rendu") {
        why.push(x);
    }
    let py_order: Vec<String> = c["out"]["phases_order"].as_array().unwrap().iter().map(|x| x.as_str().unwrap().to_string()).collect();
    if o.phases_order != py_order {
        why.push(format!("ordre des phases : Rust {:?} / Python {:?}", o.phases_order, py_order));
    }
    let after = Value::Array(o.after.iter().map(|x| Value::String(x.clone())).collect());
    if let Some(x) = first_diff(&after, &c["after"], "appréciations") {
        why.push(x);
    }
    if let Some(x) = first_diff(&o.diag, &c["diag"], "diagnostics") {
        why.push(x);
    }
    if !o.missing.is_empty() {
        why.push(format!("rappels absents de la table : {:?}", o.missing));
    }
    (why, best)
}

fn main() {
    let files: Vec<String> = std::env::args().skip(1).collect();
    let mut first = true;
    let (mut t_py, mut t_plain, mut t_cb, mut t_parse, mut t_eval, mut n_same, mut n_diff) = (0f64, 0f64, 0f64, 0f64, 0f64, 0, 0);
    let (mut n_vsame, mut n_vdiff) = (0, 0);
    for path in &files {
        let d = load(path);
        let groups: FxHashMap<String, String> = d["groups"].as_object().unwrap().iter().map(|(k, v)| (k.clone(), v.as_str().unwrap().to_string())).collect();
        let headers: FxHashMap<String, Rc<Vec<Value>>> = d["headers"].as_object().unwrap().iter().map(|(k, v)| (k.clone(), Rc::new(v.as_array().cloned().unwrap_or_default()))).collect();
        let rules_in = |d: &Value| -> Vec<RuleIn> {
            d["rules"]
                .as_array()
                .unwrap()
                .iter()
                .map(|r| {
                    let sheet = r["sheet"].as_str().unwrap().to_string();
                    RuleIn { headers: headers[&sheet].clone(), sheet, row: r["row"].clone(), id: r["id"].clone(), change: r["change"].clone(), values: r["values"].as_array().unwrap().clone() }
                })
                .collect()
        };
        if first {
            // les motifs sont compilés au premier usage (une fois par processus, comme le cache `re` de Python) : hors de la mesure
            let t = Instant::now();
            let _ = compile(rules_in(&d), &RadData::new(groups.clone()));
            println!("compilation des motifs et première analyse (une fois par processus) : {:.1} ms", t.elapsed().as_secs_f64() * 1e3);
            first = false;
        }
        let radd = RadData::new(groups);
        let rin = rules_in(&d);
        let t = Instant::now();
        let rules = compile(rin, &radd);
        let parse = t.elapsed().as_secs_f64();
        let known_base = strs(&d["known_base"]);
        let borders: Vec<FxHashSet<String>> = d["borders"].as_array().unwrap().iter().map(strs).collect();
        let calls = d["calls"].as_array().unwrap();
        let (mut same, mut diff, mut py, mut plain, mut cbs, mut ev) = (0, 0, 0f64, 0f64, 0f64, 0f64);
        let mut shown = 0;
        for (ci, c) in calls.iter().enumerate() {
            py += c["py_s"].as_f64().unwrap();
            plain += c["py_plain_s"].as_f64().unwrap_or(f64::NAN);
            cbs += c["cb_s"].as_f64().unwrap_or(0.0);
            let (why, t) = replay(c, &rules, &radd, &known_base, &borders);
            ev += t;
            if why.is_empty() {
                same += 1;
            } else {
                diff += 1;
                if shown < 4 {
                    shown += 1;
                    println!("  appel {ci} différent :");
                    for w in why {
                        println!("    {w}");
                    }
                }
            }
        }
        // les variantes (autres instants, niveaux, altitudes) : comparées, hors des temps
        let (mut vsame, mut vdiff) = (0, 0);
        let variants = d["variants"].as_array().cloned().unwrap_or_default();
        for (vi, c) in variants.iter().enumerate() {
            let (why, _) = replay(c, &rules, &radd, &known_base, &borders);
            if why.is_empty() {
                vsame += 1;
            } else {
                vdiff += 1;
                if shown < 8 {
                    shown += 1;
                    println!("  variante {vi} ({}) différente :", c["variant"].as_str().unwrap_or("?"));
                    for w in why {
                        println!("    {w}");
                    }
                }
            }
        }
        if !variants.is_empty() {
            println!("{} : variantes {} identiques, {} différentes", d["flight"].as_str().unwrap(), vsame, vdiff);
        }
        n_vsame += vsame;
        n_vdiff += vdiff;
        println!(
            "{} : {} appels, {} identiques, {} différents ; Python {:.3} s (sans diagnostics {:.3} s, dont rappels {:.3} s) ; Rust : analyse des {} règles {:.2} ms, évaluation {:.2} ms ({:.2} ms par appel)",
            d["flight"].as_str().unwrap(),
            calls.len(),
            same,
            diff,
            py,
            plain,
            cbs,
            rules.len(),
            parse * 1e3,
            ev * 1e3,
            ev * 1e3 / calls.len().max(1) as f64
        );
        t_py += py;
        t_plain += plain;
        t_cb += cbs;
        t_parse += parse;
        t_eval += ev;
        n_same += same;
        n_diff += diff;
    }
    println!(
        "total : {} identiques, {} différents (variantes : {} identiques, {} différentes) ; Python {:.3} s (sans diagnostics {:.3} s, dont rappels {:.3} s) ; Rust : analyse {:.2} ms, évaluation {:.2} ms",
        n_same, n_diff, n_vsame, n_vdiff, t_py, t_plain, t_cb, t_parse * 1e3, t_eval * 1e3
    );
}
