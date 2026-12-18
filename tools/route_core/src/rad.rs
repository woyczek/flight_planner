//! Portage Rust de `rad_flight.evaluate` (tools/route_engine/rad_flight.py, avec ce qu'il appelle de rad_via.py, de rad_diagnostics.py
//! et de la classe `Rad` d'engine.py) : le jugement des règles RAD sur un vol entier.
//!
//! Fidèle ligne à ligne : même ordre, mêmes cas « non décidé » (None en Python, `None` ici), mêmes textes produits, mêmes diagnostics.
//! La seule différence voulue : chaque texte de règle (cible, condition, horaire) est analysé UNE fois en une forme compilée (`compile`),
//! puis cette forme est évaluée pour chaque route (`evaluate`) ; Python relit et ré-analyse les textes à chaque évaluation.
//! L'analyse ne dépend que du texte (et des groupes de l'annexe 1, fixes pour un classeur) : la forme compilée rend donc, pour chaque
//! route, exactement ce que rendrait la relecture.
//!
//! Les rappels vers le moteur (`airway`, `locate`, `volume_lookup`) ne sont pas portés : ils sont rejoués depuis la table enregistrée
//! par bench/capture_rad.py (un appel absent de la table est signalé dans `Output::missing`).
//!
//! Les motifs de Python sont repris tels quels ; `re.fullmatch` devient un motif ancré `\A(?:…)\z`, `re.match` un motif qui commence par `^`.
//! Trois motifs ont des assertions avant/arrière (IN_GLUE, les repères de listes) : ils passent par `fancy_regex`.

use fancy_regex::Regex as FRegex;
use regex::Regex;
use rustc_hash::{FxHashMap, FxHashSet};
use serde_json::{Map, Value};
use sha2::{Digest, Sha256};
use std::cell::{OnceCell, RefCell};
use std::collections::{BTreeMap, BTreeSet};
use std::rc::Rc;
use std::sync::LazyLock;

/// Vrai, faux, ou non décidé (None de Python).
pub type Tri = Option<bool>;

/// Un motif cherché n'importe où (re.search, re.sub, re.split, re.finditer).
macro_rules! rx {
    ($n:ident, $p:expr) => {
        static $n: LazyLock<Regex> = LazyLock::new(|| Regex::new($p).unwrap());
    };
}
/// Un motif lu en entier (re.fullmatch) : ancré aux deux bouts.
macro_rules! full {
    ($n:ident, $p:expr) => {
        static $n: LazyLock<Regex> = LazyLock::new(|| Regex::new(&format!(r"\A(?:{})\z", $p)).unwrap());
    };
}
/// Un motif avec assertion avant/arrière (le moteur `regex` n'en a pas).
macro_rules! frx {
    ($n:ident, $p:expr) => {
        static $n: LazyLock<FRegex> = LazyLock::new(|| FRegex::new($p).unwrap());
    };
}

// ---------------------------------------------------------------- motifs de rad_flight.py (mêmes noms)

const RFL_ATOM_P: &str = r"\bRFL\s+(?:(ABV|BLW)\s+FL\s*(\d{2,3})|BTN\s+FL\s*(\d{2,3})\s*-\s*FL\s*(\d{2,3}))\b";
const AT_ATOM_P: &str = r"\b(?:RFL\s+)?(ABV|BLW)\s+FL\s*(\d{2,3})\s+AT\s+([A-Z][A-Z0-9]{1,6})\b";
const AT_LIST_P: &str = r"\b(?:RFL\s+)?(ABV|BLW)\s+FL\s*(\d{2,3})\s+AT\s+\(\s*([A-Z][A-Z0-9]{1,6}(?:\s*,\s*[A-Z][A-Z0-9]{1,6})+)\s*\)";
const AT_RUN_P: &str = r"(?:RFL\s+)?(ABV|BLW)\s+FL\s*(\d{2,3})\s+AT\s+(\(.*\))";
const AT_RUN_SEARCH_P: &str = r"\b(?:RFL\s+)?(?:ABV|BLW)\s+FL\s*\d{2,3}\s+AT\s+\((?:[^()]|\([^()]*\))*\)";
const BTN_ATOM_P: &str = r"\bBTN\s+FL\s*(\d{2,3})\s*-\s*FL\s*(\d{2,3})\s+AT\s+([A-Z][A-Z0-9]{1,6})\b";
const IN_ATOM_P: &str = r"(?:(RFL)\s+)?(?:(ABV|BLW)\s+FL\s*(\d{2,3})|BTN\s+FL\s*(\d{2,3})\s*-\s*FL\s*(\d{2,3}))\s+IN\s+(?:([A-Z]{2})|\(\s*([A-Z]{2}(?:\s*,\s*[A-Z0-9]{2,12})*)\s*\))";
const PAIR: &str = r"\d\d:\d\d\s*-\s*\d\d:\d\d";
const PAIR_GROUPS: &str = r"(\d\d):(\d\d)\s*-\s*(\d\d):(\d\d)";
const TOKEN: &str = r"[A-Z][A-Z0-9_*]{1,30}";

rx!(RFL_ATOM, RFL_ATOM_P);
full!(RFL_ATOM_F, RFL_ATOM_P);
rx!(AT_ATOM, AT_ATOM_P);
full!(AT_ATOM_F, AT_ATOM_P);
rx!(AT_LIST, AT_LIST_P);
full!(AT_LIST_F, AT_LIST_P);
full!(AT_RUN_F, AT_RUN_P);
rx!(AT_RUN_SEARCH, AT_RUN_SEARCH_P);
rx!(BTN_ATOM, BTN_ATOM_P);
full!(BTN_ATOM_F, BTN_ATOM_P);
full!(IN_ATOM_F, IN_ATOM_P);
frx!(IN_GLUE, r"(\bIN\s+(?:[A-Z]{2}|\(\s*[A-Z]{2}(?:\s*,\s*[A-Z0-9]{2,12})*\s*\)))\s+(?=(?:VIA|ARR|DEP)\b)");
rx!(GUARD, r"\b(?:BELOW|ABOVE|BLW|ABV|RFL|ACFT|PBN|EXCEPT|FL\d+)\b");
full!(TERM_F, r"(ARR/DEP|DEP/ARR|DEP|ARR|VIA|RFL|ABV|BLW|BTN)\s+([A-Z0-9_*(), /-]+)");
rx!(AT_WORD, r"\bAT\b");
rx!(CONJ_BAD, r"\bOR\b|(?:^|\s)(?:[A-Z]\.|\d{1,2}\.|[IVX]{1,4}\))\s");
rx!(CHILD_BAD, r"\b(?:EXC|AND-THEN|OR)\b|;|(?:^|\s)(?:[A-Z]\.|\d{1,2}\.|[IVX]{1,4}\))\s");
rx!(MARK_A, r"\s+A\.\s+");
static HEAD_F: LazyLock<Regex> = LazyLock::new(|| {
    let spec = format!(r"{TOKEN}|\(\s*{TOKEN}(?:\s*,\s*{TOKEN})*\s*\)");
    Regex::new(&format!(r"\A(?:(?:ARR/DEP|DEP/ARR|ARR|DEP)\s+(?:{spec}))\z")).unwrap()
});
rx!(EXC_S, r"(?:^|\s)EXC\s+");
rx!(EXC_S2, r"(?:^|\s)EXC\s");
rx!(THEN_SPLIT, r"\s+AND-THEN\s+");
rx!(ALT_START, r"^1\.\s");
frx!(ALT_SPLIT, r"\s*(?:^|(?<=\s))(\d{1,2})\.\s+");
frx!(SUB_A, r"(?:^|(?<=\s))([A-Z])\.\s+");
frx!(SUB_I, r"(?:^|(?<=\s))([IVX]{1,4})\)\s+");
rx!(NUM_MARK, r"(?:^|\s)\d{1,2}\.\s+(?:[A-Za-z]\.\s+)?");
rx!(DASH4, r"-{4,}");
full!(PAIR_F, PAIR);
full!(PAIR_GROUPS_F, PAIR_GROUPS);
static WS_F: LazyLock<Regex> = LazyLock::new(|| Regex::new(&format!(r"\A(?:({PAIR})\s*\(({PAIR})\))\z")).unwrap());
full!(AIRAC_PERIOD_F, r"(?:FIRST\s+|LAST\s+)?AIRAC\s+([A-Z]{3})\s*-\s*(?:FIRST\s+|LAST\s+)?AIRAC\s+([A-Z]{3})\s+(.+)");
full!(UTIL_F, r"(NOT AVBL FOR TFC|ONLY AVBL AND COMPULSORY FOR TFC|ONLY AVBL FOR TFC|COMPULSORY FOR TFC)(?:\s+(.*))?");
full!(VIA_F, r"VIA\s+([A-Z0-9_*(), /-]+)");
full!(P8_F, r"[A-Z0-9]{2,8}");
full!(P12_F, r"[A-Z0-9]{2,12}");
full!(SLASH_POINTS_F, r"[A-Z0-9]{2,8}(?:\s*/\s*[A-Z0-9]{2,8})+");
full!(AIRWAY_PLAIN_F, r"\(\s*([A-Z0-9]{2,7}(?:\s*,\s*[A-Z0-9]{2,7}){0,11})\s*\)|([A-Z0-9]{2,7}(?:\s*,\s*[A-Z0-9]{2,7}){1,11})");
// les raisons d'une règle non décidée (reasons_of, pour les diagnostics)
const SPACE_P: &str = r"(?:[A-Z]{2,6}(?:FIR|UIR|CTA|UTA|FRA|ACC|SECT|TMA|CTR)[A-Z0-9]*|[A-Z]{3,6}(?:ZON|ZOC)[A-Z]?|(?:LFRR|LFBB|LFFF|LFMM|EDUU|EDGG|EDMM|EDYY|EGTT|EGPX|LECB|LECM|LIMM|LIRR|LSAG|LOVV|EBBU|EHAA|ELLX|LPPC|LGGG|LTAA|EKDK|ESAA|ENOR|EFIN|EPWW|LKAA|LZBB|LHCC|LRBB|LBSR|LYBA)[A-Z0-9]{1,6})";
static SPACE_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(&format!(r"\b{SPACE_P}\b")).unwrap());
rx!(R_ZONE_STATE, r"\b(?:NOT\s+ACT|ACT|NOT\s+AVBL|AVBL)\b");
rx!(R_AIRAC, r"\bAIRAC\b");
rx!(R_DST, r"\(\s*\d\d:\d\d\s*-\s*\d\d:\d\d\s*\)");
rx!(R_DAYS, r"\b(?:MON|TUE|WED|THU|FRI|SAT|SUN)\b");
rx!(R_SEASON, r"\b(?:SUMMER|WINTER|HOL|SUMMERTIME|WINTERTIME)\b");
rx!(R_ALONG, r"\b(?:ABV|BLW)\s+FL\d+\s+AT\s+\(");
rx!(R_AIRCRAFT, r"\b(?:ACFT|TYP|PBN|NAV)\b");
rx!(KEYWORD, r"\b(?:ARR/DEP|DEP/ARR|DEP|ARR|VIA)\b");
rx!(RFL_IN, r"\bRFL\s+(?:ABV|BLW)\s+FL\d+\s+IN\b");
rx!(AMP_NL, r"[&\n]");
rx!(NUM_LINE, r"^\s*\d+\.");

const MAX_THEN: usize = 8;
const MAX_CONDITION: usize = 4000;
const MAX_ITEMS: usize = 60;
const MONTHS: [&str; 12] = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
const ROMAN: [&str; 12] = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"];
const RESERVED: [&str; 19] = ["AND", "OR", "EXC", "DEP", "ARR", "VIA", "ABV", "BLW", "FL", "RFL", "TYP", "PBN", "NOT", "DCT", "SID", "STAR", "BELOW", "ABOVE", "EXCEPT"];
const VIA_MAX_ITEMS: usize = 40;
const VIA_MAX_STEPS: u32 = 200000;
const MAX_RUNS: usize = 20;
const R_NM: f64 = 3440.065;
const DIAG_MAX_RULES: usize = 1500;
const DIAG_MAX_CELL: usize = 1000;
const DIAG_MAX_FRAGMENT: usize = 1000;
const SCOPE: &str = "Vol entier : départ, tous les points SID, route, tous les points STAR et arrivée";

// ---------------------------------------------------------------- les textes comme Python les traite

/// Les blancs de `str.split()` et `str.strip()` de Python (str.isspace) : ceux d'Unicode, plus les séparateurs \x1c à \x1f.
fn py_space(c: char) -> bool {
    matches!(c, '\t' | '\n' | '\x0b' | '\x0c' | '\r' | '\x1c'..='\x1f' | ' ' | '\u{85}' | '\u{a0}' | '\u{1680}' | '\u{2000}'..='\u{200a}' | '\u{2028}' | '\u{2029}' | '\u{202f}' | '\u{205f}' | '\u{3000}')
}
/// `' '.join(s.split())`.
fn norm(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    for w in s.split(py_space).filter(|w| !w.is_empty()) {
        if !out.is_empty() {
            out.push(' ');
        }
        out.push_str(w);
    }
    out
}
fn strip(s: &str) -> &str {
    s.trim_matches(py_space)
}
fn upper(s: &str) -> String {
    s.to_uppercase()
}
fn nchars(s: &str) -> usize {
    s.chars().count()
}
/// `s[:n]` (en caractères).
fn trunc(s: &str, n: usize) -> &str {
    match s.char_indices().nth(n) {
        Some((i, _)) => &s[..i],
        None => s,
    }
}
/// `int(x)` d'un groupe de chiffres d'un motif.
fn py_int(s: &str) -> i64 {
    s.parse().expect("chiffres non ASCII dans un texte de règle")
}
/// `re.split` avec un groupe : [avant, groupe, entre, groupe, …, après].
fn fsplit(re: &FRegex, text: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut last = 0;
    for c in re.captures_iter(text) {
        let c = c.unwrap();
        let m = c.get(0).unwrap();
        out.push(text[last..m.start()].to_string());
        out.push(c.get(1).map_or(String::new(), |g| g.as_str().to_string()));
        last = m.end();
    }
    out.push(text[last..].to_string());
    out
}

/// `re.findall(r'[A-Z][A-Z0-9_*]{1,30}', s.upper())`, en ensemble : `names` de rad_flight et `tokens` d'engine.
fn word_list(s: &str) -> Vec<String> {
    let up = upper(s);
    let b = up.as_bytes();
    let cls = |c: u8| c.is_ascii_uppercase() || c.is_ascii_digit() || c == b'_' || c == b'*';
    let mut out: Vec<String> = Vec::new();
    let mut i = 0;
    while i < b.len() {
        if b[i].is_ascii_uppercase() {
            let mut j = i + 1;
            while j < b.len() && j - i < 31 && cls(b[j]) {
                j += 1;
            }
            if j - i >= 2 {
                let w = &up[i..j];
                if !out.iter().any(|x| x == w) {
                    out.push(w.to_string());
                }
                i = j;
                continue;
            }
        }
        i += 1;
    }
    out
}
fn names(s: &str) -> Vec<String> {
    word_list(s)
}

/// `aliases` : le nom d'une voie sans ce qui n'est pas lettre ou chiffre, et sans son suffixe « chiffre + lettre ».
fn aliases_of(text: &str) -> Vec<String> {
    let t: String = upper(text).chars().filter(|c| c.is_ascii_uppercase() || c.is_ascii_digit()).collect();
    let b = t.as_bytes();
    let n = b.len();
    let cut = if n >= 2 && b[n - 2].is_ascii_digit() && b[n - 1].is_ascii_uppercase() { t[..n - 2].to_string() } else { t.clone() };
    let mut out = Vec::new();
    if !t.is_empty() {
        out.push(t.clone());
    }
    if !cut.is_empty() && cut != t {
        out.push(cut);
    }
    out
}

/// `fnmatch.fnmatchcase(ad, motif)` pour un motif de lettres et d'étoiles.
fn fnmatch(s: &[char], p: &[char]) -> bool {
    match p.first() {
        None => s.is_empty(),
        Some('*') => (0..=s.len()).any(|k| fnmatch(&s[k..], &p[1..])),
        Some(c) => !s.is_empty() && s[0] == *c && fnmatch(&s[1..], &p[1..]),
    }
}

/// Le caractère de mot de `\b` en Python (alnum ou souligné).
fn word_char(c: char) -> bool {
    c.is_alphanumeric() || c == '_'
}
/// `re.search(r'\b' + re.escape(code) + r'\b', text)` : une limite de mot de part et d'autre du code.
fn word_search(code: &str, text: &str) -> bool {
    let first = code.chars().next().map_or(false, word_char);
    let last = code.chars().next_back().map_or(false, word_char);
    let step = code.chars().next().map_or(1, |c| c.len_utf8());
    let mut from = 0;
    while let Some(k) = text[from..].find(code) {
        let a = from + k;
        let b = a + code.len();
        let prev = text[..a].chars().next_back().map_or(false, word_char);
        let next = text[b..].chars().next().map_or(false, word_char);
        if prev != first && next != last {
            return true;
        }
        from = a + step;
    }
    false
}

// ---------------------------------------------------------------- repr de Python (la signature des diagnostics)

fn py_repr_str(s: &str) -> String {
    let q = if s.contains('\'') && !s.contains('"') { '"' } else { '\'' };
    let mut out = String::with_capacity(s.len() + 2);
    out.push(q);
    for c in s.chars() {
        match c {
            '\\' => out.push_str("\\\\"),
            '\t' => out.push_str("\\t"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            c if c == q => {
                out.push('\\');
                out.push(c)
            }
            c if (c as u32) < 0x20 || (0x7f..=0xa0).contains(&(c as u32)) || c == '\u{ad}' => out.push_str(&format!("\\x{:02x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push(q);
    out
}
/// `repr(float)` : les chiffres les plus courts, en notation fixe de 1e-4 à 1e16, scientifique au-delà.
fn py_repr_float(x: f64) -> String {
    if x == 0.0 {
        return if x.is_sign_negative() { "-0.0".into() } else { "0.0".into() };
    }
    let e = format!("{:e}", x.abs());
    let (mant, exp) = e.split_once('e').unwrap();
    let digits: String = mant.chars().filter(|c| *c != '.').collect();
    let exp: i32 = exp.parse().unwrap();
    let decpt = exp + 1;
    let nd = digits.len() as i32;
    let body = if decpt <= -4 || decpt > 16 {
        let rest = if nd > 1 { format!(".{}", &digits[1..]) } else { String::new() };
        format!("{}{}e{}{:02}", &digits[..1], rest, if exp < 0 { '-' } else { '+' }, exp.abs())
    } else if decpt <= 0 {
        format!("0.{}{}", "0".repeat((-decpt) as usize), digits)
    } else if decpt >= nd {
        format!("{}{}.0", digits, "0".repeat((decpt - nd) as usize))
    } else {
        format!("{}.{}", &digits[..decpt as usize], &digits[decpt as usize..])
    };
    if x < 0.0 { format!("-{body}") } else { body }
}
fn py_repr(v: &Value) -> String {
    match v {
        Value::Null => "None".into(),
        Value::Bool(b) => if *b { "True".into() } else { "False".into() },
        Value::Number(n) => if n.is_f64() { py_repr_float(n.as_f64().unwrap()) } else { n.to_string() },
        Value::String(s) => py_repr_str(s),
        _ => panic!("repr d'une liste ou d'un dictionnaire : non porté"),
    }
}
/// `str(x)` d'une valeur de cellule ou d'en-tête.
fn py_str(v: &Value) -> String {
    match v {
        Value::String(s) => s.clone(),
        Value::Null => "None".into(),
        x => py_repr(x),
    }
}
fn truthy(v: &Value) -> bool {
    match v {
        Value::Null => false,
        Value::Bool(b) => *b,
        Value::Number(n) => n.as_f64().map_or(true, |x| x != 0.0),
        Value::String(s) => !s.is_empty(),
        Value::Array(a) => !a.is_empty(),
        Value::Object(o) => !o.is_empty(),
    }
}
/// `isinstance(x, (int, float))` (un booléen en est un, comme en Python).
fn num_any(v: &Value) -> Option<f64> {
    match v {
        Value::Number(n) => n.as_f64(),
        Value::Bool(b) => Some(if *b { 1.0 } else { 0.0 }),
        _ => None,
    }
}

// ---------------------------------------------------------------- dates (datetime naïf, en microsecondes depuis 1970)

const US_MIN: i64 = 60_000_000;
const US_DAY: i64 = 86_400_000_000;

fn days_from_civil(y: i64, m: i64, d: i64) -> i64 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = y.div_euclid(400);
    let yoe = y - era * 400;
    let mp = (m + 9) % 12;
    let doy = (153 * mp + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe - 719468
}
fn civil_from_days(z: i64) -> (i64, i64, i64) {
    let z = z + 719468;
    let era = z.div_euclid(146097);
    let doe = z - era * 146097;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let y = yoe + era * 400;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    (if m <= 2 { y + 1 } else { y }, m, d)
}
/// « AAAA-MM-JJTHH:MM:SS[.ffffff] » → microsecondes.
pub fn parse_when(s: &str) -> i64 {
    let n = |a: usize, b: usize| -> i64 { s[a..b].parse().unwrap() };
    let mut us = days_from_civil(n(0, 4), n(5, 7), n(8, 10)) * US_DAY + n(11, 13) * 3_600_000_000 + n(14, 16) * US_MIN + n(17, 19) * 1_000_000;
    if s.len() > 20 {
        let f = &s[20..];
        us += f.parse::<i64>().unwrap() * 10i64.pow(6 - f.len() as u32);
    }
    us
}
/// `timedelta(minutes=x)` en microsecondes, avec l'arrondi de CPython (delta_new : partie entière exacte, reste arrondi au pair).
fn td_minutes(v: &Value) -> i64 {
    if let Some(i) = v.as_i64() {
        return i * US_MIN;
    }
    if let Value::Bool(b) = v {
        return if *b { US_MIN } else { 0 };
    }
    let x = v.as_f64().expect("time_start_min non numérique");
    let ip = x.trunc();
    let fp = x - ip;
    let mut sum = (ip as i64) * US_MIN;
    if fp == 0.0 {
        return sum;
    }
    let d = (US_MIN as f64) * fp;
    let ip2 = d.trunc();
    let left = d - ip2;
    sum += ip2 as i64;
    if left != 0.0 {
        let mut whole = left.round();
        if (whole - left).abs() == 0.5 {
            let odd = (sum & 1) as f64;
            whole = 2.0 * ((left + odd) * 0.5).round() - odd;
        }
        sum += whole as i64;
    }
    sum
}
fn active_during(a: i64, b: i64, start: i64, end: i64) -> bool {
    let mut day = start.div_euclid(US_DAY) * US_DAY - US_DAY;
    while day <= end {
        let left = day + a * US_MIN;
        let right = day + (b + if b <= a { 1440 } else { 0 }) * US_MIN;
        if start < right && end >= left {
            return true;
        }
        day += US_DAY;
    }
    false
}
fn summer_time(moment: i64) -> Tri {
    let (y, _, _) = civil_from_days(moment.div_euclid(US_DAY));
    let last_sunday = |month: i64| -> i64 {
        let d = days_from_civil(y, month, 31);
        let wd = (d + 3).rem_euclid(7);
        (d - (wd + 1) % 7) * US_DAY + 3_600_000_000
    };
    let (begin, end) = (last_sunday(3), last_sunday(10));
    if (moment - begin).abs() < US_DAY || (moment - end).abs() < US_DAY {
        return None;
    }
    Some(begin < moment && moment < end)
}
fn airac_state(a: usize, b: usize, moment: i64) -> Tri {
    let (_, m, _) = civil_from_days(moment.div_euclid(US_DAY));
    let span = (b as i64 - a as i64).rem_euclid(12);
    let pos = (m - 1 - a as i64).rem_euclid(12);
    if span == 0 {
        return None;
    }
    if 1 <= pos && pos <= span - 1 {
        return Some(true);
    }
    if span + 2 <= pos && pos <= 10 {
        return Some(false);
    }
    None
}

// ---------------------------------------------------------------- les horaires, compilés

#[derive(Debug)]
enum Win {
    H24,
    Pair(i64, i64),
    WinterSummer { w: (i64, i64), s: (i64, i64), one_hour: bool },
    Unread,
}
#[derive(Debug)]
struct One {
    airac: Option<(usize, usize)>,
    win: Win,
}
#[derive(Debug)]
enum ClockC {
    Unread,
    Single(One),
    List(Vec<One>),
}

fn pair_of(text: &str) -> (i64, i64) {
    let m = PAIR_GROUPS_F.captures(text).unwrap();
    (py_int(&m[1]) * 60 + py_int(&m[2]), py_int(&m[3]) * 60 + py_int(&m[4]))
}
fn numbered_items(clock: &str) -> Option<Vec<String>> {
    let text = norm(clock);
    let marks: Vec<_> = NUM_MARK.find_iter(&text).collect();
    if marks.len() < 2 || marks[0].start() != 0 || marks.len() > MAX_ITEMS {
        return None;
    }
    let mut out = Vec::new();
    for (k, m) in marks.iter().enumerate() {
        let e = if k + 1 < marks.len() { marks[k + 1].start() } else { text.len() };
        out.push(strip(&text[m.end()..e]).to_string());
    }
    Some(out)
}
fn simple_ok(clock: &str) -> bool {
    clock == "H24" || PAIR_F.is_match(clock) || WS_F.is_match(clock)
}
fn airac_period(clock: &str) -> Option<(usize, usize, String)> {
    let p = AIRAC_PERIOD_F.captures(clock)?;
    let a = MONTHS.iter().position(|m| *m == &p[1])?;
    let b = MONTHS.iter().position(|m| *m == &p[2])?;
    Some((a, b, strip(&p[3]).to_string()))
}
fn one_ok(clock: &str) -> bool {
    let clock = norm(clock);
    match airac_period(&clock) {
        Some((_, _, rest)) => simple_ok(&rest),
        None => simple_ok(&clock),
    }
}
fn clock_ok(clock: &str) -> bool {
    if nchars(clock) > MAX_CONDITION {
        return false;
    }
    match numbered_items(clock) {
        Some(items) => items.iter().all(|x| !x.is_empty() && numbered_items(x).is_none() && one_ok(x)),
        None => one_ok(clock),
    }
}
fn compile_win(clock: &str) -> Win {
    if let Some(m) = WS_F.captures(clock) {
        let (w, s) = (pair_of(&m[1]), pair_of(&m[2]));
        let one_hour = (s.0 - w.0).rem_euclid(1440) == 1380 && (s.1 - w.1).rem_euclid(1440) == 1380;
        return Win::WinterSummer { w, s, one_hour };
    }
    if !simple_ok(clock) {
        return Win::Unread;
    }
    let c = clock.replace(' ', "");
    if c == "H24" { Win::H24 } else { Win::Pair(pair_of(&c).0, pair_of(&c).1) }
}
fn compile_one(clock: &str) -> One {
    let clock = norm(clock);
    match airac_period(&clock) {
        Some((a, b, rest)) => One { airac: Some((a, b)), win: compile_win(&rest) },
        None => One { airac: None, win: compile_win(&clock) },
    }
}
fn compile_clock(clock: &str) -> ClockC {
    if nchars(clock) > MAX_CONDITION {
        return ClockC::Unread;
    }
    match numbered_items(clock) {
        None => ClockC::Single(compile_one(clock)),
        Some(items) => {
            if items.iter().any(|x| x.is_empty() || numbered_items(x).is_some()) {
                return ClockC::Unread;
            }
            ClockC::List(items.iter().map(|x| compile_one(x)).collect())
        }
    }
}
impl Win {
    fn active(&self, start: i64, end: i64) -> Tri {
        match self {
            Win::H24 => Some(true),
            Win::Pair(a, b) => Some(active_during(*a, *b, start, end)),
            Win::WinterSummer { w, s, one_hour } => {
                let a = active_during(w.0, w.1, start, end);
                let b = active_during(s.0, s.1, start, end);
                if a == b {
                    return Some(a);
                }
                if !one_hour {
                    return None;
                }
                let (first, last) = (summer_time(start), summer_time(end));
                if first.is_none() || first != last {
                    return None;
                }
                Some(if first.unwrap() { b } else { a })
            }
            Win::Unread => None,
        }
    }
}
impl One {
    fn active(&self, start: i64, end: i64) -> Tri {
        let Some((a, b)) = self.airac else { return self.win.active(start, end) };
        let window = self.win.active(start, end);
        let (first, last) = (airac_state(a, b, start), airac_state(a, b, end));
        let state = if first == last { first } else { None };
        if window == Some(false) || state == Some(false) {
            return Some(false);
        }
        if window == Some(true) && state == Some(true) { Some(true) } else { None }
    }
}
impl ClockC {
    fn active(&self, start: i64, end: i64) -> Tri {
        match self {
            ClockC::Unread => None,
            ClockC::Single(o) => o.active(start, end),
            ClockC::List(items) => {
                let seen: Vec<Tri> = items.iter().map(|o| o.active(start, end)).collect();
                if seen[0].is_some() && seen.iter().all(|x| *x == seen[0]) { seen[0] } else { None }
            }
        }
    }
}

// ---------------------------------------------------------------- rad_via : les suites « VIA (A DCT B) », compilées

type ViaSeq = Vec<(bool, Vec<String>)>; // (nœud ?, mots)

fn via_tokens(spec: &str) -> Vec<String> {
    let up = upper(spec);
    let mut out = Vec::new();
    let mut cur = String::new();
    for c in up.chars() {
        if c.is_ascii_uppercase() || c.is_ascii_digit() || c == '_' || c == '*' {
            cur.push(c);
            continue;
        }
        if !cur.is_empty() {
            out.push(std::mem::take(&mut cur));
        }
        if c == '(' || c == ')' || c == ',' {
            out.push(c.to_string());
        }
    }
    if !cur.is_empty() {
        out.push(cur);
    }
    out
}
fn is_airway(w: &str) -> bool {
    let b = w.as_bytes();
    let l = b.iter().take_while(|c| c.is_ascii_uppercase()).count();
    if !(1..=2).contains(&l) {
        return false;
    }
    let d = b[l..].iter().take_while(|c| c.is_ascii_digit()).count();
    if !(1..=4).contains(&d) {
        return false;
    }
    let rest = &b[l + d..];
    rest.is_empty() || rest.len() == 1 && rest[0].is_ascii_uppercase()
}
fn is_point(w: &str) -> bool {
    let b = w.as_bytes();
    (2..=7).contains(&b.len()) && b[0].is_ascii_uppercase() && b[1..].iter().all(|c| c.is_ascii_uppercase() || c.is_ascii_digit())
}
fn via_read(spec: &str) -> Option<ViaSeq> {
    let toks = via_tokens(spec);
    if toks.len() < 3 || toks[0] != "(" || toks[toks.len() - 1] != ")" || toks.len() > 4 * VIA_MAX_ITEMS {
        return None;
    }
    let mut pos = 1;
    let mut items: Vec<Vec<String>> = Vec::new();
    let add = |set: &mut Vec<String>, t: &str| {
        if !set.iter().any(|x| x == t) {
            set.push(t.to_string())
        }
    };
    while pos < toks.len() - 1 {
        let t = toks[pos].as_str();
        if t == "(" {
            // alt() : « ( x , y ) » dans un groupe
            let mut out: Vec<String> = Vec::new();
            pos += 1;
            let mut ok = false;
            while pos < toks.len() {
                let t = toks[pos].as_str();
                if t == ")" {
                    pos += 1;
                    ok = !out.is_empty();
                    break;
                }
                if t == "(" || t == "," {
                    if t == "(" {
                        break;
                    }
                    pos += 1;
                    continue;
                }
                add(&mut out, t);
                pos += 1;
            }
            if !ok {
                return None;
            }
            items.push(out);
        } else if t == ")" || t == "," {
            return None;
        } else {
            items.push(vec![t.to_string()]);
            pos += 1;
        }
        if items.len() > VIA_MAX_ITEMS {
            return None;
        }
    }
    if items.len() < 3 || items.len() % 2 == 0 {
        return None;
    }
    let mut out = Vec::new();
    for (n, words) in items.into_iter().enumerate() {
        if n % 2 == 0 {
            let star = words.iter().any(|w| w == "*");
            if (star && words.len() > 1) || words.iter().any(|w| w != "*" && (!is_point(w) || is_airway(w))) {
                return None;
            }
            out.push((true, words));
        } else {
            if words.iter().any(|w| w != "DCT" && !is_airway(w)) {
                return None;
            }
            out.push((false, words));
        }
    }
    Some(out)
}

// ---------------------------------------------------------------- les conditions, compilées

#[derive(Debug, Clone, Copy)]
enum Rfl {
    Unread,
    Abv(i64),
    Blw(i64),
    Btn(i64, i64),
}
fn compile_rfl(spec: &str) -> Rfl {
    let text = format!("RFL {}", strip(spec));
    let Some(m) = RFL_ATOM_F.captures(&text) else { return Rfl::Unread };
    match m.get(1) {
        Some(k) if k.as_str() == "ABV" => Rfl::Abv(py_int(&m[2])),
        Some(_) => Rfl::Blw(py_int(&m[2])),
        None => Rfl::Btn(py_int(&m[3]), py_int(&m[4])),
    }
}
impl Rfl {
    fn test(&self, fl: Option<i64>) -> Tri {
        let fl = fl?;
        match *self {
            Rfl::Unread => None,
            Rfl::Abv(x) => if fl == x { None } else { Some(fl > x) },
            Rfl::Blw(x) => if fl == x { None } else { Some(fl < x) },
            Rfl::Btn(lo, hi) => if fl == lo || fl == hi || lo > hi { None } else { Some(lo < fl && fl < hi) },
        }
    }
}

#[derive(Debug)]
struct InState {
    rfl: Option<Rfl>,
    lo: Option<i64>,
    hi: Option<i64>,
    zones: Vec<&'static str>,
}

#[derive(Debug)]
enum Term {
    Unread,
    InState(InState),
    Between(i64, i64, String),
    At(bool, i64, String),
    AtList(bool, i64, Vec<String>),
    AtRun(bool, i64, Option<ViaSeq>),
    Rfl(Rfl),
    Via(ViaSeq),
    DepArr { spec: String, dep: bool, arr: bool },
    Names(Vec<String>),
}
#[derive(Debug)]
enum Conj {
    Unread,
    Terms(Vec<Term>),
}
#[derive(Debug)]
enum Place {
    Unread,
    Via(Vec<String>),
    Dep,
    Arr,
}
#[derive(Debug)]
enum Seq {
    One(Conj),
    Unread,
    Many(Vec<(Conj, Place)>),
}
#[derive(Debug)]
enum ExcRest {
    Items(Vec<ExcNode>),
    Unread,
    Single(Seq),
}
#[derive(Debug)]
enum ExcNode {
    Plain(Seq),
    Exc { main: Option<Seq>, rest: ExcRest },
}
#[derive(Debug)]
enum Cond {
    Const(Tri),
    Or(Vec<Cond>),
    Airport { parent: Conj, children: Vec<Conj> },
    Exc(ExcNode),
}

fn alternatives(text: &str) -> Option<Vec<String>> {
    if !ALT_START.is_match(text) {
        return None;
    }
    let pieces = fsplit(&ALT_SPLIT, text);
    let nums: Vec<&String> = pieces.iter().skip(1).step_by(2).collect();
    let body: Vec<String> = pieces.iter().skip(2).step_by(2).map(|x| strip(x).to_string()).collect();
    if body.is_empty() || nums.iter().enumerate().any(|(i, n)| **n != (i + 1).to_string()) || nums.len() != body.len() || body.iter().any(|x| x.is_empty()) {
        return None;
    }
    if body.iter().any(|x| x.starts_with("EXC ")) || body.iter().any(|x| x.contains(';')) {
        return None;
    }
    Some(body)
}
fn sublist(text: &str) -> Option<Vec<String>> {
    for (first, marker, roman) in [("A.", &*SUB_A, false), ("I)", &*SUB_I, true)] {
        if !text.starts_with(&format!("{first} ")) {
            continue;
        }
        let pieces = fsplit(marker, text);
        let found: Vec<&String> = pieces.iter().skip(1).step_by(2).collect();
        let body: Vec<String> = pieces.iter().skip(2).step_by(2).map(|x| strip(x).to_string()).collect();
        let names_: Vec<String> = if roman { ROMAN.iter().map(|x| x.to_string()).collect() } else { (0..26u8).map(|i| ((b'A' + i) as char).to_string()).collect() };
        let want = &names_[..body.len().min(names_.len())];
        if !strip(&pieces[0]).is_empty() || body.len() < 2 || found.len() != want.len() || found.iter().zip(want).any(|(a, b)| *a != b) || body.iter().any(|x| x.is_empty()) {
            return None;
        }
        return Some(body);
    }
    None
}
fn parens_ok(text: &str) -> bool {
    let mut depth = 0i64;
    for c in text.chars() {
        if c == '(' {
            depth += 1;
        } else if c == ')' {
            if depth == 0 {
                return false;
            }
            depth -= 1;
        }
    }
    depth == 0
}
/// split_and : les termes d'une conjonction « X & Y AND Z », coupée hors des parenthèses seulement.
fn split_and(value: &str) -> Vec<String> {
    let b = value.as_bytes();
    let n = b.len();
    let sp = |c: u8| c == b' ' || (b'\t'..=b'\r').contains(&c);
    let conj_at = |i: usize| -> Option<usize> {
        // \s*&\s*
        let mut j = i;
        while j < n && sp(b[j]) {
            j += 1;
        }
        if j < n && b[j] == b'&' {
            j += 1;
            while j < n && sp(b[j]) {
                j += 1;
            }
            return Some(j);
        }
        // \s+AND\s+
        let mut j = i;
        while j < n && sp(b[j]) {
            j += 1;
        }
        if j > i && j + 3 <= n && &b[j..j + 3] == b"AND" {
            let mut k = j + 3;
            while k < n && sp(b[k]) {
                k += 1;
            }
            if k > j + 3 {
                return Some(k);
            }
        }
        None
    };
    let (mut atoms, mut depth, mut last, mut i) = (Vec::new(), 0i64, 0usize, 0usize);
    while i < n {
        let c = b[i];
        if c == b'(' {
            depth += 1;
        } else if c == b')' {
            depth = (depth - 1).max(0);
        } else if depth == 0 {
            if let Some(e) = conj_at(i) {
                if e > i {
                    atoms.push(value[last..i].to_string());
                    i = e;
                    last = e;
                    continue;
                }
            }
        }
        i += 1;
    }
    atoms.push(value[last..].to_string());
    atoms.into_iter().map(|a| strip(&a).to_string()).collect()
}

fn compile_condition(text: &str, groups: &FxHashMap<String, String>) -> Cond {
    if nchars(text) > MAX_CONDITION {
        return Cond::Const(None);
    }
    let t = norm(&upper(text));
    if t.is_empty() {
        return Cond::Const(Some(true));
    }
    let t = IN_GLUE.replace_all(&t, "${1} & ").into_owned();
    if let Some(body) = alternatives(&t) {
        return Cond::Or(body.iter().map(|a| compile_condition(a, groups)).collect());
    }
    let t = t.strip_prefix("ALL ").unwrap_or(&t);
    match airport_children(t, groups) {
        Some(c) => c,
        None => Cond::Exc(compile_exc(t, groups)),
    }
}
/// None : NotImplemented de Python (la forme n'est pas celle-ci).
fn airport_children(text: &str, groups: &FxHashMap<String, String>) -> Option<Cond> {
    let mark = MARK_A.find(text)?;
    let head = &text[..mark.start()];
    if !HEAD_F.is_match(head) {
        return None;
    }
    let Some(children) = sublist(strip(&text[mark.start()..])) else { return Some(Cond::Const(None)) };
    for child in &children {
        if CHILD_BAD.is_match(child) || !parens_ok(child) {
            return Some(Cond::Const(None));
        }
    }
    Some(Cond::Airport { parent: compile_conj(head, groups), children: children.iter().map(|c| compile_conj(c, groups)).collect() })
}
fn compile_exc(text: &str, groups: &FxHashMap<String, String>) -> ExcNode {
    let Some(m) = EXC_S.find(text) else { return ExcNode::Plain(compile_seq(text, groups)) };
    let head = strip(&text[..m.start()]);
    let tail = strip(&text[m.end()..]);
    let main = if head.is_empty() { None } else { Some(compile_seq(head, groups)) };
    let rest = if let Some(items) = sublist(tail) {
        ExcRest::Items(items.iter().map(|x| compile_exc(x, groups)).collect())
    } else if EXC_S2.is_match(tail) {
        ExcRest::Unread
    } else {
        ExcRest::Single(compile_seq(tail, groups))
    };
    ExcNode::Exc { main, rest }
}
fn compile_seq(text: &str, groups: &FxHashMap<String, String>) -> Seq {
    let terms: Vec<&str> = THEN_SPLIT.split(text).map(strip).collect();
    if terms.len() == 1 {
        return Seq::One(compile_conj(text, groups));
    }
    if terms.len() > MAX_THEN || terms.iter().any(|x| x.is_empty()) {
        return Seq::Unread;
    }
    Seq::Many(terms.iter().map(|x| (compile_conj(x, groups), compile_place(x))).collect())
}
fn compile_place(term: &str) -> Place {
    let atoms: Vec<&str> = term.split('&').map(strip).collect();
    let via: Vec<&&str> = atoms.iter().filter(|x| x.starts_with("VIA ")).collect();
    if via.len() == 1 {
        let spec = strip(&via[0][4..]);
        if via_read(spec).is_some() {
            return Place::Unread;
        }
        return Place::Via(names(spec));
    }
    if !via.is_empty() {
        return Place::Unread;
    }
    if atoms.len() == 1 && atoms[0].starts_with("DEP ") {
        return Place::Dep;
    }
    if atoms.len() == 1 && atoms[0].starts_with("ARR ") {
        return Place::Arr;
    }
    Place::Unread
}
fn compile_conj(value: &str, groups: &FxHashMap<String, String>) -> Conj {
    if CONJ_BAD.is_match(value) || !parens_ok(value) {
        return Conj::Unread;
    }
    Conj::Terms(split_and(value).iter().map(|a| compile_term(a, groups)).collect())
}
fn compile_term(atom: &str, groups: &FxHashMap<String, String>) -> Term {
    if let Some(m) = IN_ATOM_F.captures(strip(atom)) {
        let states: Vec<String> = match m.get(6) {
            Some(s) => vec![s.as_str().to_string()],
            None => m[7].split(',').map(|x| strip(x).to_string()).collect(),
        };
        let zones: Vec<&'static str> = if states.iter().any(|s| s == "EG") { vec!["gb"] } else { vec![] };
        let spec = match m.get(2) {
            Some(k) => format!("{} FL{}", k.as_str(), &m[3]),
            None => format!("BTN FL{}-FL{}", &m[4], &m[5]),
        };
        let (lo, hi) = match m.get(2).map(|k| k.as_str()) {
            Some("ABV") => (Some(py_int(&m[3]) * 100), None),
            Some(_) => (None, Some(py_int(&m[3]) * 100)),
            None => (Some(py_int(&m[4]) * 100), Some(py_int(&m[5]) * 100)),
        };
        return Term::InState(InState { rfl: m.get(1).map(|_| compile_rfl(&spec)), lo, hi, zones });
    }
    let s = RFL_ATOM.replace_all(atom, " ");
    let s = AT_ATOM.replace_all(&s, " ");
    let s = AT_LIST.replace_all(&s, " ");
    let s = AT_RUN_SEARCH.replace_all(&s, " ");
    let s = BTN_ATOM.replace_all(&s, " ");
    if GUARD.is_match(&s) {
        return Term::Unread;
    }
    let Some(m) = TERM_F.captures(atom) else { return Term::Unread };
    let (kind, spec) = (m.get(1).unwrap().as_str(), m.get(2).unwrap().as_str());
    if kind == "BTN" {
        return match BTN_ATOM_F.captures(&format!("BTN {}", strip(spec))) {
            Some(a) => Term::Between(py_int(&a[1]), py_int(&a[2]), a[3].to_string()),
            None => Term::Unread,
        };
    }
    if kind == "ABV" || kind == "BLW" || (kind == "RFL" && AT_WORD.is_match(spec)) {
        let text = format!("{} {}", kind, strip(spec));
        if let Some(a) = AT_ATOM_F.captures(&text) {
            return Term::At(&a[1] == "ABV", py_int(&a[2]), a[3].to_string());
        }
        if let Some(l) = AT_LIST_F.captures(&text) {
            return Term::AtList(&l[1] == "ABV", py_int(&l[2]), l[3].split(',').map(|x| strip(x).to_string()).collect());
        }
        if let Some(r) = AT_RUN_F.captures(&text) {
            return Term::AtRun(&r[1] == "ABV", py_int(&r[2]), via_read(&r[3]));
        }
        return Term::Unread;
    }
    if kind == "RFL" {
        return Term::Rfl(compile_rfl(spec));
    }
    if kind == "VIA" {
        if let Some(seq) = via_read(strip(spec)) {
            return Term::Via(seq);
        }
    }
    let toks = names(spec);
    if toks.iter().any(|t| RESERVED.contains(&t.as_str())) {
        return Term::Unread;
    }
    if matches!(kind, "DEP" | "ARR" | "ARR/DEP" | "DEP/ARR") {
        let four = |t: &str| t.len() == 4 && t.bytes().all(|c| c.is_ascii_uppercase() || c.is_ascii_digit() || c == b'_' || c == b'*');
        if toks.iter().any(|t| !(four(t) || groups.contains_key(t))) {
            return Term::Unread;
        }
        let both = kind.contains('/');
        return Term::DepArr { spec: spec.to_string(), dep: both || kind == "DEP", arr: both || kind == "ARR" };
    }
    if toks.iter().any(|t| t.contains('_') || t.contains('*')) {
        return Term::Unread;
    }
    if toks.len() > 1 && !spec.contains(',') {
        return Term::Unread;
    }
    Term::Names(toks)
}

// ---------------------------------------------------------------- les règles, compilées

#[derive(Debug, Clone, Copy, PartialEq)]
enum Sheet {
    B2,
    Dep3A,
    Arr3A,
    Other,
}
#[derive(Debug, Clone, Copy, PartialEq)]
enum Mode {
    NotAvbl,
    OnlyComp,
    Only,
    Comp,
}
impl Mode {
    fn name(&self) -> &'static str {
        match self {
            Mode::NotAvbl => "NOT AVBL FOR TFC",
            Mode::OnlyComp => "ONLY AVBL AND COMPULSORY FOR TFC",
            Mode::Only => "ONLY AVBL FOR TFC",
            Mode::Comp => "COMPULSORY FOR TFC",
        }
    }
}
#[derive(Debug)]
enum Target {
    A3 { expr: String, wanted: Vec<String>, v6: Option<Vec<String>> },
    Point { v7: String, many: Option<Vec<String>>, short: bool, long: bool },
    Segment { ways: Vec<String>, p: String, q: String },
    Unread,
}
#[derive(Debug)]
struct Part {
    util: String,
    clock: String,
    clock_ok: bool,
    clock_c: ClockC,
    /// le mode et la condition (m[2]) quand l'utilisation se lit, sinon None
    use_: Option<(Mode, Option<String>, Cond, bool)>,
}

/// Une ligne du classeur telle que l'enregistrement la donne.
pub struct RuleIn {
    pub sheet: String,
    pub row: Value,
    pub id: Value,
    pub change: Value,
    pub values: Vec<Value>,
    pub headers: Rc<Vec<Value>>,
}
/// Une règle analysée une fois.
pub struct RuleC {
    r: RuleIn,
    sheet: Sheet,
    dup: u32,
    target: Target,
    parts: Option<Vec<Part>>,
    joined: String,
    point_rule: bool,
    v7_short: bool,
    reasons: OnceCell<Vec<&'static str>>,
}
impl RuleC {
    fn v(&self, i: usize) -> &str {
        self.r.values.get(i).and_then(|x| x.as_str()).unwrap_or("")
    }
    fn reasons(&self) -> &Vec<&'static str> {
        self.reasons.get_or_init(|| reasons_of(&self.r.values))
    }
}

/// `airway_names` : les noms de la colonne « Voie » (une voie, une liste d'alias, « P/UP83 »).
fn airway_names(text: &str) -> Vec<String> {
    let t = strip(text);
    if let Some(m) = AIRWAY_PLAIN_F.captures(t) {
        let g = m.get(1).or(m.get(2)).unwrap().as_str();
        return g.split(',').map(|x| strip(x).to_string()).take(12).collect();
    }
    let b = t.as_bytes();
    if b.len() >= 5 && b[0].is_ascii_uppercase() && b[1] == b'/' && b[2] == b'U' && b[3] == b[0] && (1..=4).contains(&(b.len() - 4)) && b[4..].iter().all(|c| c.is_ascii_digit()) {
        let (l, d) = (&t[..1], &t[4..]);
        return vec![format!("{l}{d}"), format!("U{l}{d}")];
    }
    vec![text.to_string()]
}
fn slash_points(text: &str) -> Option<Vec<String>> {
    let t = strip(text);
    if !SLASH_POINTS_F.is_match(t) {
        return None;
    }
    let parts: Vec<String> = t.split('/').map(|x| strip(x).to_string()).collect();
    if !parts.is_empty() && parts.len() <= 16 { Some(parts) } else { None }
}
fn split_parts(util: &str, clock: &str) -> Option<Vec<(String, String)>> {
    let texts: Vec<String> = DASH4.split(util).map(|x| norm(&upper(x))).filter(|x| !x.is_empty()).collect();
    let clocks: Vec<String> = DASH4.split(clock).map(|x| strip(x).to_string()).filter(|x| !x.is_empty()).collect();
    if texts.is_empty() {
        return None;
    }
    if clocks.len() == texts.len() {
        return Some(texts.into_iter().zip(clocks).collect());
    }
    if clocks.len() == 1 {
        return Some(texts.into_iter().map(|t| (t, clocks[0].clone())).collect());
    }
    None
}

/// L'analyse des règles : une fois par classeur, jamais par route.
pub fn compile(rules: Vec<RuleIn>, rad: &RadData) -> Vec<RuleC> {
    let mut dups: FxHashMap<(String, String), u32> = FxHashMap::default();
    let mut out = Vec::with_capacity(rules.len());
    for r in rules {
        let key = (r.sheet.clone(), serde_json::to_string(&r.id).unwrap());
        let n = dups.len() as u32;
        let dup = *dups.entry(key).or_insert(n);
        let sheet = match r.sheet.as_str() {
            "Annex 2B" => Sheet::B2,
            "Annex 3A DEP" => Sheet::Dep3A,
            "Annex 3A ARR" => Sheet::Arr3A,
            _ => Sheet::Other,
        };
        let v = |i: usize| -> &str { r.values.get(i).and_then(|x| x.as_str()).unwrap_or("") };
        let target = match sheet {
            Sheet::Dep3A | Sheet::Arr3A => Target::A3 { expr: v(4).to_string(), wanted: names(v(5)), v6: if v(6).is_empty() { None } else { Some(names(v(6))) } },
            Sheet::B2 if !v(7).is_empty() && [4, 5, 6].iter().all(|&i| v(i).is_empty()) => {
                Target::Point { v7: v(7).to_string(), many: slash_points(v(7)), short: P8_F.is_match(v(7)), long: P12_F.is_match(v(7)) }
            }
            Sheet::B2 if [4, 5, 6].iter().all(|&i| !v(i).is_empty()) && v(7).is_empty() => {
                let mut ways: Vec<String> = Vec::new();
                for w in airway_names(v(4)) {
                    if !ways.contains(&w) {
                        ways.push(w);
                    }
                }
                Target::Segment { ways, p: v(5).to_string(), q: v(6).to_string() }
            }
            _ => Target::Unread,
        };
        let parts = if sheet == Sheet::Other {
            None
        } else {
            let (cu, cc) = if sheet == Sheet::B2 { (8, 9) } else { (7, 8) };
            split_parts(v(cu), v(cc)).map(|pl| {
                pl.into_iter()
                    .map(|(util, clock)| {
                        let use_ = UTIL_F.captures(&util).map(|m| {
                            let mode = match &m[1] {
                                "NOT AVBL FOR TFC" => Mode::NotAvbl,
                                "ONLY AVBL AND COMPULSORY FOR TFC" => Mode::OnlyComp,
                                "ONLY AVBL FOR TFC" => Mode::Only,
                                _ => Mode::Comp,
                            };
                            let text = m.get(2).map(|x| x.as_str().to_string());
                            let t = text.clone().unwrap_or_default();
                            let fault = t.matches('(').count() != t.matches(')').count();
                            (mode, text, compile_condition(&t, &rad.groups), fault)
                        });
                        Part { clock_ok: clock_ok(&clock), clock_c: compile_clock(&clock), util, clock, use_ }
                    })
                    .collect()
            })
        };
        let joined = r.values.iter().map(py_str).collect::<Vec<_>>().join(" ");
        let v7_short = P8_F.is_match(v(7));
        let point_rule = sheet == Sheet::B2 && !v(7).is_empty() && [4, 5, 6].iter().all(|&i| v(i).is_empty()) && v7_short;
        out.push(RuleC { r, sheet, dup, target, parts, joined, point_rule, v7_short, reasons: OnceCell::new() });
    }
    out
}

// ---------------------------------------------------------------- le classeur (groupes de l'annexe 1) et Rad.match

pub struct RadData {
    pub groups: FxHashMap<String, String>,
    memo: RefCell<FxHashMap<String, FxHashMap<String, bool>>>,
    toks: RefCell<FxHashMap<String, Rc<Vec<String>>>>,
    alias: RefCell<FxHashMap<String, Rc<Vec<String>>>>,
}
impl RadData {
    pub fn new(groups: FxHashMap<String, String>) -> Self {
        RadData { groups, memo: Default::default(), toks: Default::default(), alias: Default::default() }
    }
    fn tokens(&self, s: &str) -> Rc<Vec<String>> {
        if let Some(t) = self.toks.borrow().get(s) {
            return t.clone();
        }
        let t = Rc::new(word_list(s));
        self.toks.borrow_mut().insert(s.to_string(), t.clone());
        t
    }
    fn aliases(&self, s: &str) -> Rc<Vec<String>> {
        if let Some(t) = self.alias.borrow().get(s) {
            return t.clone();
        }
        let t = Rc::new(aliases_of(s));
        self.alias.borrow_mut().insert(s.to_string(), t.clone());
        t
    }
    /// Rad.match (mémorisé par (texte, terrain), comme engine.py).
    fn matches(&self, expr: &str, ad: &str) -> bool {
        if let Some(x) = self.memo.borrow().get(expr).and_then(|m| m.get(ad)) {
            return *x;
        }
        let r = self.match_of(expr, ad, &mut Vec::new());
        self.memo.borrow_mut().entry(expr.to_string()).or_default().insert(ad.to_string(), r);
        r
    }
    fn match_of(&self, expr: &str, ad: &str, seen: &mut Vec<String>) -> bool {
        let adc: Vec<char> = ad.chars().collect();
        for t in self.tokens(expr).iter() {
            if self.groups.contains_key(t) && !seen.contains(t) {
                seen.push(t.clone());
                let r = self.match_of(&self.groups[t], ad, seen);
                seen.pop();
                if r {
                    return true;
                }
            } else if (2..=4).contains(&t.len()) && t.bytes().all(|c| c.is_ascii_uppercase() || c == b'*') && (t.contains('*') || t.len() == 4) {
                let p: Vec<char> = t.chars().collect();
                if fnmatch(&adc, &p) {
                    return true;
                }
            }
        }
        false
    }
}

// ---------------------------------------------------------------- les entrées d'un appel

pub struct Pt {
    pub id: String,
    pub lat: Option<f64>,
    pub lon: Option<f64>,
    pub repr: String,
}
pub struct Leg {
    pub kind: String,
    pub via: String,
    pub source_zone: Option<String>,
    pub procedure_id: Value,
    pub alt_start: Value,
    pub alt_end: Value,
    pub nat_start: Value,
    pub nat_end: Value,
    pub t_start: Option<Value>,
    pub t_end: Option<Value>,
    pub start: Pt,
    pub end: Pt,
}
/// Les identifiants connus : ceux du réseau (communs aux appels d'un vol) plus et moins ceux de l'appel.
pub struct Known<'a> {
    pub base: &'a FxHashSet<String>,
    pub add: FxHashSet<String>,
    pub drop: FxHashSet<String>,
}
impl Known<'_> {
    fn has(&self, x: &str) -> bool {
        self.add.contains(x) || (self.base.contains(x) && !self.drop.contains(x))
    }
}
/// Les réponses enregistrées des rappels vers le moteur.
#[derive(Default)]
pub struct Callbacks {
    pub airway: FxHashMap<(String, String, String), Option<(FxHashSet<(String, String)>, FxHashSet<(String, String)>)>>,
    pub locate: FxHashMap<String, Option<Vec<(f64, f64)>>>,
    pub lookup: FxHashMap<String, Value>,
}
pub struct Call<'a> {
    pub dep: &'a str,
    pub arr: &'a str,
    pub when_us: i64,
    pub when_iso: &'a str,
    pub fl: &'a Value,
    pub natural: bool,
    pub legs: &'a [Leg],
    /// (rang de la règle, appréciation avant l'appel)
    pub cands: &'a [(usize, String)],
    pub known: Option<Known<'a>>,
    pub border: Option<&'a FxHashSet<String>>,
    pub has_airway: bool,
    pub has_locate: bool,
    pub has_lookup: bool,
    pub cb: &'a Callbacks,
}
pub struct Output {
    pub value: Value,
    pub phases_order: Vec<String>,
    pub after: Vec<String>,
    pub diag: Value,
    pub missing: Vec<String>,
}

// ---------------------------------------------------------------- le contexte d'un vol (rad_flight.context)

struct Ctx<'a> {
    c: &'a Call<'a>,
    rad: &'a RadData,
    points: FxHashSet<&'a str>,
    routes: FxHashSet<String>,
    sid: FxHashSet<String>,
    star: FxHashSet<String>,
    phases: Vec<(String, i64)>,
    alt: FxHashMap<&'a str, f64>,
    alt_nodes: Vec<Option<f64>>,
    leg_alias: Vec<Rc<Vec<String>>>,
    flight: OnceCell<Option<(Vec<&'a str>, Vec<&'a str>)>>,
    fl: Option<i64>,
    missing: RefCell<Vec<String>>,
}
impl<'a> Ctx<'a> {
    fn new(c: &'a Call<'a>, rad: &'a RadData) -> Self {
        let legs = c.legs;
        let mut points: FxHashSet<&str> = [c.dep, c.arr].into_iter().collect();
        let (mut routes, mut sid, mut star) = (FxHashSet::default(), FxHashSet::default(), FxHashSet::default());
        let mut phases: Vec<(String, i64)> = Vec::new();
        let leg_alias: Vec<Rc<Vec<String>>> = legs.iter().map(|l| rad.aliases(&l.via)).collect();
        for (l, al) in legs.iter().zip(&leg_alias) {
            points.insert(&l.start.id);
            points.insert(&l.end.id);
            routes.extend(al.iter().cloned());
            match phases.iter_mut().find(|(k, _)| *k == l.kind) {
                Some(p) => p.1 += 1,
                None => phases.push((l.kind.clone(), 1)),
            }
            if l.kind == "SID" {
                sid.extend(al.iter().cloned());
            }
            if l.kind == "STAR" || l.kind == "APPROACH_LINK" {
                star.extend(al.iter().cloned());
            }
        }
        if let Some(l) = legs.iter().rev().find(|l| l.kind == "SID") {
            sid.insert(l.end.id.clone());
        }
        if let Some(l) = legs.iter().find(|l| l.kind == "STAR" || l.kind == "APPROACH_LINK") {
            star.insert(l.start.id.clone());
        }
        let mut alt = FxHashMap::default();
        let mut alt_nodes = Vec::with_capacity(legs.len() + 1);
        for (n, l) in legs.iter().enumerate() {
            let (s, e) = if c.natural && num_any(&l.nat_end).is_some() { (&l.nat_start, &l.nat_end) } else { (&l.alt_start, &l.alt_end) };
            let (s, e) = (num_any(s), num_any(e));
            if n == 0 {
                alt_nodes.push(s);
            }
            alt_nodes.push(e);
            if n == 0 {
                if let Some(x) = s {
                    alt.insert(l.start.id.as_str(), x);
                }
            }
            if let Some(x) = e {
                alt.insert(l.end.id.as_str(), x);
            }
        }
        let fl = match c.fl {
            Value::Number(n) => Some(n.as_i64().unwrap_or_else(|| n.as_f64().unwrap().trunc() as i64)),
            Value::Bool(b) => Some(*b as i64),
            _ => None,
        };
        Ctx { c, rad, points, routes, sid, star, phases, alt, alt_nodes, leg_alias, flight: OnceCell::new(), fl, missing: RefCell::new(Vec::new()) }
    }
    fn in_all(&self, x: &str) -> bool {
        self.points.contains(x) || self.routes.contains(x)
    }
    fn known(&self) -> Option<&Known<'a>> {
        self.c.known.as_ref()
    }
    /// rad_via._flight : les nœuds et les voies du vol, si les tronçons s'enchaînent.
    fn flight(&self) -> Option<&(Vec<&'a str>, Vec<&'a str>)> {
        self.flight
            .get_or_init(|| {
                let legs = self.c.legs;
                if legs.is_empty() {
                    return None;
                }
                let mut nodes = vec![legs[0].start.id.as_str()];
                let mut edges = Vec::new();
                for l in legs {
                    if l.start.id != *nodes.last().unwrap() {
                        return None;
                    }
                    nodes.push(&l.end.id);
                    edges.push(l.via.as_str());
                }
                Some((nodes, edges))
            })
            .as_ref()
    }
    fn airway(&self, name: &str, p: &str, q: &str) -> Option<&(FxHashSet<(String, String)>, FxHashSet<(String, String)>)> {
        if !self.c.has_airway {
            return None;
        }
        match self.c.cb.airway.get(&(name.to_string(), p.to_string(), q.to_string())) {
            Some(r) => r.as_ref(),
            None => {
                self.missing.borrow_mut().push(format!("airway({name}, {p}, {q})"));
                None
            }
        }
    }
    fn locate(&self, name: &str) -> Vec<(f64, f64)> {
        match self.c.cb.locate.get(name) {
            Some(r) => r.clone().unwrap_or_default(),
            None => {
                self.missing.borrow_mut().push(format!("locate({name})"));
                Vec::new()
            }
        }
    }
}

// ---------------------------------------------------------------- l'évaluation des formes compilées

fn at_test(abv: bool, level: i64, point: &str, ctx: &Ctx) -> Tri {
    if !ctx.points.contains(point) {
        return Some(false);
    }
    let alt = *ctx.alt.get(point)?;
    if !alt.is_finite() {
        return None;
    }
    let x = (level * 100) as f64;
    if (alt - x).abs() < 1.0 { None } else { Some(if abv { alt > x } else { alt < x }) }
}
fn via_match(seq: &ViaSeq, ctx: &Ctx) -> Tri {
    if let Some(k) = ctx.known() {
        if seq.iter().any(|(node, ws)| *node && ws.iter().any(|w| w != "*" && !k.has(w))) {
            return None;
        }
    }
    let (nodes, edges) = ctx.flight()?;
    let names_: Vec<&[String]> = edges.iter().enumerate().map(|(j, e)| if *e != "DCT" { ctx.leg_alias[j].as_slice() } else { &[][..] }).collect();
    if !via_present(seq, nodes, edges, &names_) {
        return Some(false);
    }
    let n_nodes = nodes.len();
    let mut failed = vec![false; seq.len() * n_nodes];
    let mut steps = 0u32;
    fn go(n: usize, i: usize, seq: &ViaSeq, nodes: &[&str], edges: &[&str], names_: &[&[String]], failed: &mut Vec<bool>, steps: &mut u32) -> Result<bool, ()> {
        let nn = nodes.len();
        if failed[n * nn + i] {
            return Ok(false);
        }
        *steps += 1;
        if *steps > VIA_MAX_STEPS {
            return Err(());
        }
        let words = &seq[n].1;
        if !words.iter().any(|w| w == "*") && !words.iter().any(|w| w == nodes[i]) {
            failed[n * nn + i] = true;
            return Ok(false);
        }
        if n == seq.len() - 1 {
            return Ok(true);
        }
        let cwords = &seq[n + 1].1;
        let wanted: Vec<&String> = cwords.iter().filter(|w| *w != "DCT").collect();
        let has_dct = cwords.iter().any(|w| w == "DCT");
        let mut along = !wanted.is_empty();
        for j in i + 1..nn {
            along = along && wanted.iter().any(|w| names_[j - 1].contains(w));
            let direct = has_dct && j == i + 1 && edges[i] == "DCT";
            if (direct || along) && go(n + 2, j, seq, nodes, edges, names_, failed, steps)? {
                return Ok(true);
            }
            if !along {
                break;
            }
        }
        failed[n * nn + i] = true;
        Ok(false)
    }
    for i in 0..n_nodes {
        match go(0, i, seq, nodes, edges, &names_, &mut failed, &mut steps) {
            Ok(true) => return Some(true),
            Ok(false) => {}
            Err(()) => return None,
        }
    }
    None
}
/// Ce que la suite exige est-il sur le vol (un point de chaque nœud, chaque voie, un direct) ? Sinon : faux / [].
fn via_present(seq: &ViaSeq, nodes: &[&str], edges: &[&str], names_: &[&[String]]) -> bool {
    for (node, words) in seq {
        if *node && !words.iter().any(|w| w == "*") && !words.iter().any(|w| nodes.contains(&w.as_str())) {
            return false;
        }
        if !*node && !words.iter().any(|w| (w == "DCT" && edges.contains(&"DCT")) || (w != "DCT" && names_.iter().any(|n| n.contains(w)))) {
            return false;
        }
    }
    true
}
/// rad_via.runs : les passages (premier, dernier nœud) de la suite ; Some([]) : absente ; None : non décidé.
fn via_runs(seq: &ViaSeq, ctx: &Ctx) -> Option<Vec<(usize, usize)>> {
    if let Some(k) = ctx.known() {
        if seq.iter().any(|(node, ws)| *node && ws.iter().any(|w| w != "*" && !k.has(w))) {
            return None;
        }
    }
    let (nodes, edges) = ctx.flight()?;
    let names_: Vec<&[String]> = edges.iter().enumerate().map(|(j, e)| if *e != "DCT" { ctx.leg_alias[j].as_slice() } else { &[][..] }).collect();
    if !via_present(seq, nodes, edges, &names_) {
        return Some(Vec::new());
    }
    let nn = nodes.len();
    let mut memo: Vec<Option<Rc<BTreeSet<usize>>>> = vec![None; seq.len() * nn];
    let mut steps = 0u32;
    fn ends(n: usize, i: usize, seq: &ViaSeq, nodes: &[&str], edges: &[&str], names_: &[&[String]], memo: &mut Vec<Option<Rc<BTreeSet<usize>>>>, steps: &mut u32) -> Result<Rc<BTreeSet<usize>>, ()> {
        let nn = nodes.len();
        if let Some(x) = &memo[n * nn + i] {
            return Ok(x.clone());
        }
        *steps += 1;
        if *steps > VIA_MAX_STEPS {
            return Err(());
        }
        let words = &seq[n].1;
        if !words.iter().any(|w| w == "*") && !words.iter().any(|w| w == nodes[i]) {
            let r = Rc::new(BTreeSet::new());
            memo[n * nn + i] = Some(r.clone());
            return Ok(r);
        }
        if n == seq.len() - 1 {
            let r = Rc::new(BTreeSet::from([i]));
            memo[n * nn + i] = Some(r.clone());
            return Ok(r);
        }
        let cwords = &seq[n + 1].1;
        let wanted: Vec<&String> = cwords.iter().filter(|w| *w != "DCT").collect();
        let has_dct = cwords.iter().any(|w| w == "DCT");
        let mut along = !wanted.is_empty();
        let mut out = BTreeSet::new();
        for j in i + 1..nn {
            along = along && wanted.iter().any(|w| names_[j - 1].contains(w));
            let direct = has_dct && j == i + 1 && edges[i] == "DCT";
            if direct || along {
                out.extend(ends(n + 2, j, seq, nodes, edges, names_, memo, steps)?.iter().copied());
            }
            if !along {
                break;
            }
        }
        let r = Rc::new(out);
        memo[n * nn + i] = Some(r.clone());
        Ok(r)
    }
    let mut found = Vec::new();
    for i in 0..nn {
        match ends(0, i, seq, nodes, edges, &names_, &mut memo, &mut steps) {
            Ok(s) => found.extend(s.iter().map(|&j| (i, j))),
            Err(()) => return None,
        }
    }
    found.sort();
    if !found.is_empty() && found.len() <= MAX_RUNS { Some(found) } else { None }
}
fn run_test(abv: bool, level: i64, seq: &Option<ViaSeq>, ctx: &Ctx) -> Tri {
    let found = via_runs(seq.as_ref()?, ctx)?;
    if found.is_empty() {
        return Some(false);
    }
    let x = (level * 100) as f64;
    let mut out = Vec::new();
    for (first, last) in found {
        let along = &ctx.alt_nodes[first.min(ctx.alt_nodes.len())..(last + 1).min(ctx.alt_nodes.len())];
        if along.len() != last - first + 1 {
            return None;
        }
        let mut vals = Vec::with_capacity(along.len());
        for a in along {
            match a {
                Some(a) if a.is_finite() && (a - x).abs() >= 1.0 => vals.push(*a),
                _ => return None,
            }
        }
        let above: Vec<bool> = vals.iter().map(|a| *a > x).collect();
        if above.iter().all(|x| *x) {
            out.push(abv);
        } else if !above.iter().any(|x| *x) {
            out.push(!abv);
        } else {
            return None;
        }
    }
    if out.iter().all(|o| *o == out[0]) { Some(out[0]) } else { None }
}
fn in_state(s: &InState, ctx: &Ctx) -> Tri {
    let border = ctx.c.border?;
    if ctx.c.legs.is_empty() || s.zones.is_empty() {
        return None;
    }
    let inside: Vec<&Leg> = ctx
        .c
        .legs
        .iter()
        .filter(|l| l.kind == "AIRWAY" && l.source_zone.as_deref().map_or(false, |z| s.zones.contains(&z)) && !border.contains(&l.start.id) && !border.contains(&l.end.id))
        .collect();
    if inside.is_empty() {
        return None;
    }
    if let Some(r) = s.rfl {
        return if r.test(ctx.fl) == Some(true) { Some(true) } else { None };
    }
    let held = |l: &Leg| -> bool {
        let mut xs = Vec::new();
        for v in [&l.alt_start, &l.alt_end] {
            match v {
                Value::Number(n) if n.as_f64().unwrap().is_finite() => xs.push(n.as_f64().unwrap()),
                _ => return false,
            }
        }
        xs.iter().all(|x| s.lo.map_or(true, |lo| *x > lo as f64) && s.hi.map_or(true, |hi| *x < hi as f64))
    };
    if inside.iter().any(|l| held(l)) { Some(true) } else { None }
}
fn eval_term(t: &Term, ctx: &Ctx) -> Tri {
    match t {
        Term::Unread => None,
        Term::InState(s) => in_state(s, ctx),
        Term::Between(lo, hi, point) => {
            if !ctx.points.contains(point.as_str()) {
                return Some(false);
            }
            let alt = *ctx.alt.get(point.as_str())?;
            if !alt.is_finite() {
                return None;
            }
            let (a, b) = ((lo * 100) as f64, (hi * 100) as f64);
            if a >= b || (alt - a).abs() < 1.0 || (alt - b).abs() < 1.0 {
                return None;
            }
            Some(a < alt && alt < b)
        }
        Term::At(abv, level, point) => at_test(*abv, *level, point, ctx),
        Term::AtList(abv, level, points) => {
            let each: Vec<Tri> = points.iter().map(|p| at_test(*abv, *level, p, ctx)).collect();
            if each.iter().any(|r| *r == Some(true)) {
                Some(true)
            } else if each.iter().all(|r| *r == Some(false)) {
                Some(false)
            } else {
                None
            }
        }
        Term::AtRun(abv, level, seq) => run_test(*abv, *level, seq, ctx),
        Term::Rfl(r) => r.test(ctx.fl),
        Term::Via(seq) => via_match(seq, ctx),
        Term::DepArr { spec, dep, arr } => Some((*dep && ctx.rad.matches(spec, ctx.c.dep)) || (*arr && ctx.rad.matches(spec, ctx.c.arr))),
        Term::Names(toks) => {
            if let Some(k) = ctx.known() {
                if !toks.iter().all(|t| k.has(t)) {
                    return None;
                }
            }
            Some(toks.iter().any(|t| ctx.in_all(t)))
        }
    }
}
fn eval_conj(c: &Conj, ctx: &Ctx) -> Tri {
    let Conj::Terms(terms) = c else { return None };
    let mut undecided = false;
    for t in terms {
        match eval_term(t, ctx) {
            Some(false) => return Some(false),
            None => undecided = true,
            _ => {}
        }
    }
    if undecided { None } else { Some(true) }
}
fn eval_place(p: &Place, ctx: &Ctx) -> Option<Vec<f64>> {
    let (nodes, _) = ctx.flight()?;
    match p {
        Place::Unread => None,
        Place::Dep => Some(vec![-1.0]),
        Place::Arr => Some(vec![nodes.len() as f64 + 1.0]),
        Place::Via(toks) => {
            let mut out: Vec<f64> = nodes.iter().enumerate().filter(|(_, n)| toks.iter().any(|t| t == **n)).map(|(i, _)| i as f64).collect();
            for (j, al) in ctx.leg_alias.iter().enumerate().take(nodes.len() - 1) {
                if al.iter().any(|a| toks.contains(a)) {
                    out.push(j as f64 + 0.5);
                }
            }
            out.sort_by(|a, b| a.partial_cmp(b).unwrap());
            Some(out)
        }
    }
}
fn eval_seq(s: &Seq, ctx: &Ctx) -> Tri {
    match s {
        Seq::One(c) => eval_conj(c, ctx),
        Seq::Unread => None,
        Seq::Many(terms) => {
            let results: Vec<Tri> = terms.iter().map(|(c, _)| eval_conj(c, ctx)).collect();
            if results.iter().any(|r| *r == Some(false)) {
                return Some(false);
            }
            if results.iter().any(|r| r.is_none()) {
                return None;
            }
            let mut found = Vec::with_capacity(terms.len());
            for (_, p) in terms {
                found.push(eval_place(p, ctx)?);
            }
            let mut here = -2.0;
            for f in found {
                let later = f.iter().copied().filter(|p| *p >= here).fold(f64::INFINITY, f64::min);
                if later == f64::INFINITY {
                    return Some(false);
                }
                here = later;
            }
            Some(true)
        }
    }
}
fn eval_exc(e: &ExcNode, ctx: &Ctx) -> Tri {
    match e {
        ExcNode::Plain(s) => eval_seq(s, ctx),
        ExcNode::Exc { main, rest } => {
            let main = match main {
                None => Some(true),
                Some(s) => eval_seq(s, ctx),
            };
            if main == Some(false) {
                return Some(false);
            }
            let exc = match rest {
                ExcRest::Items(items) => {
                    let results: Vec<Tri> = items.iter().map(|x| eval_exc(x, ctx)).collect();
                    if results.iter().any(|r| *r == Some(true)) {
                        Some(true)
                    } else if results.iter().all(|r| *r == Some(false)) {
                        Some(false)
                    } else {
                        None
                    }
                }
                ExcRest::Unread => return None,
                ExcRest::Single(s) => eval_seq(s, ctx),
            };
            if exc == Some(true) {
                return Some(false);
            }
            match (main, exc) {
                (Some(m), Some(x)) => Some(m && !x),
                _ => None,
            }
        }
    }
}
fn eval_cond(c: &Cond, ctx: &Ctx) -> Tri {
    match c {
        Cond::Const(x) => *x,
        Cond::Or(items) => {
            let results: Vec<Tri> = items.iter().map(|a| eval_cond(a, ctx)).collect();
            if results.iter().any(|r| *r == Some(true)) {
                Some(true)
            } else if results.iter().all(|r| *r == Some(false)) {
                Some(false)
            } else {
                None
            }
        }
        Cond::Airport { parent, children } => {
            let parent = eval_conj(parent, ctx);
            let results: Vec<Tri> = children.iter().map(|c| eval_conj(c, ctx)).collect();
            let child = if results.iter().any(|x| *x == Some(true)) {
                Some(true)
            } else if results.iter().all(|x| *x == Some(false)) {
                Some(false)
            } else {
                None
            };
            if parent == Some(false) || child == Some(false) {
                Some(false)
            } else if parent == Some(true) && child == Some(true) {
                Some(true)
            } else {
                None
            }
        }
        Cond::Exc(e) => eval_exc(e, ctx),
    }
}

// ---------------------------------------------------------------- la cible d'une règle (rad_flight.target)

#[derive(Debug, Clone, Copy, PartialEq)]
enum App {
    T,
    F,
    Unsure,
}
impl App {
    fn json(&self) -> Value {
        match self {
            App::T => Value::Bool(true),
            App::F => Value::Bool(false),
            App::Unsure => Value::String("?".into()),
        }
    }
}
/// L'état que target écrit dans le contexte (volumes, espaces inconnus, terrains cités).
#[derive(Default)]
struct St {
    volumes: Vec<(String, Value)>,
    volumes_limited: bool,
    unknown_spaces: BTreeMap<String, Vec<String>>,
    unknown_ad: Option<FxHashSet<String>>,
    unknown_by_terrain: BTreeMap<(bool, String), BTreeSet<String>>,
}
fn geo_nm(a: (f64, f64), b: (f64, f64)) -> f64 {
    let (x, y) = (a.0.to_radians(), b.0.to_radians());
    let d = ((y - x) / 2.0).sin().powi(2) + x.cos() * y.cos() * ((b.1 - a.1).to_radians() / 2.0).sin().powi(2);
    R_NM * 2.0 * d.sqrt().min(1.0).asin()
}
fn near_segment(p: &str, q: &str, used: &[usize], ctx: &Ctx) -> bool {
    if !ctx.c.has_locate {
        return true;
    }
    let (ps, qs) = (ctx.locate(p), ctx.locate(q));
    if ps.is_empty() || qs.is_empty() {
        return false;
    }
    for &i in used {
        let l = &ctx.c.legs[i];
        let (Some(a1), Some(b1), Some(a2), Some(b2)) = (l.start.lat, l.end.lat, l.start.lon, l.end.lon) else { return true };
        let m = ((a1 + b1) / 2.0, (a2 + b2) / 2.0);
        for a in &ps {
            for b in &qs {
                if geo_nm(m, *a) + geo_nm(m, *b) <= 2.0 * geo_nm(*a, *b) + 60.0 {
                    return true;
                }
            }
        }
    }
    false
}
fn target(rule: &RuleC, ctx: &Ctx, st: &mut St, assessment: &mut String) -> (Option<App>, Vec<usize>) {
    let legs = ctx.c.legs;
    let b = |x: bool| if x { App::T } else { App::F };
    match &rule.target {
        Target::A3 { expr, wanted, v6 } => {
            let sid = rule.sheet == Sheet::Dep3A;
            if !ctx.rad.matches(expr, if sid { ctx.c.dep } else { ctx.c.arr }) {
                return (Some(App::F), vec![]);
            }
            let scope = if sid { &ctx.sid } else { &ctx.star };
            let mut ids: Vec<usize> = Vec::new();
            if wanted.iter().any(|w| scope.contains(w)) {
                ids = legs.iter().enumerate().filter(|(_, l)| if sid { l.kind == "SID" } else { l.kind == "STAR" || l.kind == "APPROACH_LINK" }).map(|(i, _)| i).collect();
            }
            if let Some(v6) = v6 {
                for (i, l) in legs.iter().enumerate() {
                    if l.via == "DCT" && (if sid { l.start.id == ctx.c.dep } else { l.end.id == ctx.c.arr }) && v6.contains(if sid { &l.end.id } else { &l.start.id }) {
                        ids.push(i);
                    }
                }
            }
            ids.sort();
            ids.dedup();
            (Some(b(!ids.is_empty())), ids)
        }
        Target::Point { v7, many, short, long } => {
            if let Some(many) = many {
                let hit: Vec<usize> = legs.iter().enumerate().filter(|(_, l)| many.contains(&l.start.id) || many.contains(&l.end.id)).map(|(i, _)| i).collect();
                if !hit.is_empty() {
                    return (Some(App::T), hit);
                }
                if let Some(k) = ctx.known() {
                    if many.iter().any(|x| !k.has(x)) {
                        return (None, vec![]);
                    }
                }
                return (Some(App::F), vec![]);
            }
            if !short && !(ctx.c.has_lookup && *long) {
                return (None, vec![]);
            }
            if let Some(k) = ctx.known() {
                if !k.has(v7) {
                    let pos = st.volumes.iter().position(|(c, _)| c == v7);
                    if ctx.c.has_lookup && pos.is_none() {
                        if st.volumes.len() < 256 {
                            let r = match ctx.c.cb.lookup.get(v7) {
                                Some(r) => r.clone(),
                                None => {
                                    ctx.missing.borrow_mut().push(format!("volume_lookup({v7})"));
                                    Value::Object(Map::new())
                                }
                            };
                            st.volumes.push((v7.clone(), r));
                        } else {
                            st.volumes_limited = true;
                        }
                    }
                    let id = rule.r.id.as_str().unwrap_or("").to_string();
                    st.unknown_spaces.entry(v7.clone()).or_default().push(id.clone());
                    let cited: Vec<(bool, &str)> = [(true, ctx.c.dep), (false, ctx.c.arr)].into_iter().filter(|(_, code)| !code.is_empty() && word_search(code, &rule.joined)).collect();
                    if !cited.is_empty() {
                        st.unknown_ad.get_or_insert_with(FxHashSet::default).insert(id.clone());
                    }
                    for (dep, code) in cited {
                        st.unknown_by_terrain.entry((!dep, code.to_string())).or_default().insert(id.clone());
                    }
                    *assessment = format!("À interpréter : la cible est un ESPACE ({v7}) inconnu de la base (aucun polygone) : règle non appliquée");
                    if ctx.c.has_lookup {
                        *assessment = format!("À interpréter : la cible est un ESPACE ({v7}) sans contour lié par un code publié exact : règle non décidée");
                    }
                    if st.volumes.iter().find(|(c, _)| c == v7).map_or(false, |(_, r)| r.get("matches").map_or(false, truthy)) {
                        *assessment = format!("À interpréter : la cible est un ESPACE ({v7}) identifié dans la base ; contour ou activation non qualifiés : règle non décidée");
                    }
                    return (None, vec![]);
                }
            }
            if !ctx.points.contains(v7.as_str()) {
                return (Some(App::F), vec![]);
            }
            (Some(App::T), legs.iter().enumerate().filter(|(_, l)| l.start.id == *v7 || l.end.id == *v7).map(|(i, _)| i).collect())
        }
        Target::Segment { ways, p, q } => {
            let on = |i: usize| ctx.leg_alias[i].iter().any(|a| ways.contains(a));
            let mut ids: Vec<usize> = Vec::new();
            for (i, l) in legs.iter().enumerate() {
                if !on(i) || l.start.id != *p {
                    continue;
                }
                for j in i..legs.len() {
                    if !on(j) {
                        break;
                    }
                    if legs[j].end.id == *q {
                        ids.extend(i..=j);
                        break;
                    }
                }
            }
            if !ids.is_empty() {
                ids.sort();
                ids.dedup();
                return (Some(App::T), ids);
            }
            let used: Vec<usize> = (0..legs.len()).filter(|&i| on(i)).collect();
            if used.is_empty() {
                return (Some(App::F), vec![]);
            }
            let mut flown: Vec<&String> = ways.iter().filter(|w| used.iter().any(|&i| ctx.leg_alias[i].contains(w))).collect();
            flown.sort();
            let paths: Vec<_> = flown.iter().map(|name| ctx.airway(name, p, q)).collect();
            if paths.iter().any(|x| x.is_none()) {
                if ways.len() > 1 && !near_segment(p, q, &used, ctx) {
                    return (Some(App::F), vec![]);
                }
                return (Some(App::Unsure), used);
            }
            let paths: Vec<_> = paths.into_iter().map(|x| x.unwrap()).collect();
            let pair = |i: usize| (legs[i].start.id.clone(), legs[i].end.id.clone());
            let ids: Vec<usize> = used.iter().copied().filter(|&i| paths.iter().any(|x| x.0.contains(&pair(i)))).collect();
            if !ids.is_empty() {
                return (Some(App::T), ids);
            }
            if used.iter().any(|&i| paths.iter().any(|x| x.1.contains(&pair(i)))) {
                return (Some(App::Unsure), used);
            }
            (Some(App::F), vec![])
        }
        Target::Unread => (None, vec![]),
    }
}

// ---------------------------------------------------------------- rad_diagnostics

fn reasons_of(values: &[Value]) -> Vec<&'static str> {
    let cell = |c: usize| -> String { if values.len() > c { upper(trunc(&cell_str(&values[c]), MAX_CONDITION)) } else { String::new() } };
    let (c9, c8) = (cell(9), cell(8));
    let mut out: Vec<&'static str> = Vec::new();
    let checks: [(&'static str, &str, Option<&Regex>); 8] = [
        ("zone_state", &c9, Some(&R_ZONE_STATE)),
        ("schedule_airac", &c9, Some(&R_AIRAC)),
        ("schedule_dst", &c9, Some(&R_DST)),
        ("schedule_days", &c9, Some(&R_DAYS)),
        ("schedule_season", &c9, Some(&R_SEASON)),
        ("level_along_points", &c8, Some(&R_ALONG)),
        ("aircraft", &c8, Some(&R_AIRCRAFT)),
        ("space_unread", &c8, None),
    ];
    for (code, text, rx) in checks {
        let hit = match rx {
            Some(r) => r.is_match(text),
            None => space_unread(text),
        };
        if hit && !out.contains(&code) {
            out.push(code);
        }
    }
    let clock = if values.len() > 9 { trunc(&cell_str(&values[9]), MAX_CONDITION).to_string() } else { String::new() };
    if clock.split('\n').filter(|x| NUM_LINE.is_match(x)).count() > 1 && !out.contains(&"schedule_list") {
        out.push("schedule_list");
    }
    if out.is_empty() {
        out.push("unread");
    }
    out
}
/// `str(x or '')`.
fn cell_str(v: &Value) -> String {
    if truthy(v) { py_str(v) } else { String::new() }
}
fn space_unread(text: &str) -> bool {
    for segment in AMP_NL.split(text) {
        if let Some(k) = KEYWORD.find(segment) {
            if SPACE_RE.find_at(segment, k.end()).is_some() {
                return true;
            }
        }
    }
    RFL_IN.is_match(text)
}

struct Diag {
    rules: Vec<(Value, Value)>,
    index: FxHashMap<String, usize>,
    dropped: i64,
}
impl Diag {
    fn stalled(&mut self, rule: &RuleC, stage: &str, code: &str, columns: &[usize], fragment: &str, app: Value) {
        let key = Value::Array(vec![Value::String(rule.r.sheet.clone()), rule.r.row.clone(), rule.r.id.clone()]);
        let ks = key.to_string();
        if !self.index.contains_key(&ks) && self.rules.len() >= DIAG_MAX_RULES {
            self.dropped += 1;
            return;
        }
        let values = &rule.r.values;
        let headers = &rule.r.headers;
        let cells: Vec<Value> = columns
            .iter()
            .map(|&c| {
                let text = if c < values.len() { cell_str(&values[c]) } else { String::new() };
                let mut o = Map::new();
                o.insert("column".into(), Value::from(c + 1));
                o.insert("header".into(), Value::String(if c < headers.len() { trunc(&py_str(&headers[c]), 120).to_string() } else { String::new() }));
                o.insert("text".into(), Value::String(trunc(&text, DIAG_MAX_CELL).to_string()));
                o.insert("truncated".into(), Value::Bool(nchars(&text) > DIAG_MAX_CELL));
                Value::Object(o)
            })
            .collect();
        let mut hints: Vec<&str> = vec!["interpreter"];
        if code == "target-unresolved" && values.len() > 7 && truthy(&values[7]) {
            hints = vec!["target-identity-or-airspace-data"];
        } else if code == "no-phase-legs" {
            hints = vec!["procedure-data-or-phase-selection"];
        } else if code == "airway-applicability-undecided" {
            hints = vec!["airway-order-or-direction"];
        } else if stage == "condition" {
            let r = rule.reasons();
            if r.contains(&"aircraft") {
                hints.push("flight-context-or-equipment-grammar");
            }
            if r.contains(&"space_unread") {
                hints.push("airspace-data-or-space-grammar");
            }
        } else if stage == "schedule" && rule.reasons().contains(&"zone_state") {
            hints.push("activation-data-or-activation-grammar");
        }
        let mut o = Map::new();
        o.insert("id".into(), rule.r.id.clone());
        o.insert("sheet".into(), Value::String(rule.r.sheet.clone()));
        o.insert("row".into(), rule.r.row.clone());
        o.insert("stage".into(), Value::String(stage.into()));
        o.insert("code".into(), Value::String(code.into()));
        o.insert("applicability".into(), app);
        o.insert("cells".into(), Value::Array(cells));
        o.insert("fragment".into(), Value::String(trunc(fragment, DIAG_MAX_FRAGMENT).to_string()));
        o.insert("fragment_truncated".into(), Value::Bool(nchars(fragment) > DIAG_MAX_FRAGMENT));
        o.insert("investigate".into(), Value::Array(hints.into_iter().map(|h| Value::String(h.into())).collect()));
        match self.index.get(&ks) {
            Some(&i) => self.rules[i].1 = Value::Object(o),
            None => {
                self.index.insert(ks, self.rules.len());
                self.rules.push((key, Value::Object(o)));
            }
        }
    }
}
/// rad_diagnostics.signature : le sha256 du repr Python des entrées.
fn signature(c: &Call) -> String {
    let mut legs = Vec::with_capacity(c.legs.len());
    for l in c.legs {
        let t = |v: &Option<Value>| v.as_ref().map_or("None".to_string(), py_repr);
        let items = [
            l.start.repr.clone(),
            l.end.repr.clone(),
            py_repr_str(&l.via),
            py_repr_str(&l.kind),
            py_repr(&l.alt_start),
            py_repr(&l.alt_end),
            py_repr(&l.nat_start),
            py_repr(&l.nat_end),
            t(&l.t_start),
            t(&l.t_end),
        ];
        legs.push(format!("({})", items.join(", ")));
    }
    let legs = match legs.len() {
        0 => "()".to_string(),
        1 => format!("({},)", legs[0]),
        _ => format!("({})", legs.join(", ")),
    };
    let text = format!("({}, {}, {}, {}, {})", py_repr_str(c.dep), py_repr_str(c.arr), py_repr_str(&c.when_iso[..16]), py_repr(c.fl), legs);
    let h = Sha256::digest(text.as_bytes());
    h.iter().map(|b| format!("{b:02x}")).collect()
}

// ---------------------------------------------------------------- rad_flight.evaluate

fn leg_label(l: &Leg) -> String {
    let a = trunc(&l.start.id, 20);
    let b = trunc(&l.end.id, 20);
    let via = trunc(&l.via, 20);
    if !via.is_empty() && via != "DCT" { format!("{via} {a}–{b}") } else { format!("{a}–{b}") }
}
fn obj(items: Vec<(&str, Value)>) -> Value {
    Value::Object(items.into_iter().map(|(k, v)| (k.to_string(), v)).collect())
}
/// (actif, infraction, mode, rang de la partie)
type Outcome = (bool, bool, Option<Mode>, Option<usize>);

pub fn evaluate(rules: &[RuleC], rad: &RadData, c: &Call) -> Output {
    let ctx = Ctx::new(c, rad);
    let legs = c.legs;
    let mut st = St::default();
    let mut findings: Vec<Value> = Vec::new();
    let mut avoids: Vec<Value> = Vec::new();
    let mut decided = 0i64;
    let mut diag = Diag { rules: Vec::new(), index: FxHashMap::default(), dropped: 0 };
    let sig = signature(c);
    let mut after: Vec<String> = c.cands.iter().map(|(_, a)| a.clone()).collect();
    let mut dups: FxHashMap<u32, u32> = FxHashMap::default();
    for (ri, _) in c.cands {
        let r = &rules[*ri];
        if r.r.change.as_str() != Some("DEL") {
            *dups.entry(r.dup).or_default() += 1;
        }
    }
    // les instants de passage de chaque tronçon
    let times: Vec<(i64, i64)> = legs
        .iter()
        .map(|l| {
            let zero = Value::from(0);
            let s = l.t_start.as_ref().unwrap_or(&zero);
            let e = l.t_end.as_ref().unwrap_or(s);
            (c.when_us + td_minutes(s), c.when_us + td_minutes(e))
        })
        .collect();
    let sid_legs: Vec<usize> = (0..legs.len()).filter(|&i| legs[i].kind == "SID").collect();
    let star_legs: Vec<usize> = (0..legs.len()).filter(|&i| legs[i].kind == "STAR" || legs[i].kind == "APPROACH_LINK").collect();
    for (k, (ri, _)) in c.cands.iter().enumerate() {
        let rule = &rules[*ri];
        if rule.r.change.as_str() == Some("DEL") || rule.sheet == Sheet::Other {
            continue;
        }
        if dups[&rule.dup] > 1 {
            diag.stalled(rule, "selection", "duplicate-rule-id", &[], "", Value::Null);
            continue;
        }
        let (applicability, mut affected) = target(rule, &ctx, &mut st, &mut after[k]);
        let Some(applicability) = applicability else {
            diag.stalled(rule, "target", "target-unresolved", &[4, 5, 6, 7], "", Value::Null);
            continue;
        };
        let b2 = rule.sheet == Sheet::B2;
        let (cu, cc) = if b2 { (8usize, 9usize) } else { (7, 8) };
        let Some(parts) = &rule.parts else {
            diag.stalled(rule, "parts", "parts-clock-mismatch", &[cu, cc], "", applicability.json());
            continue;
        };
        let all_legs: Vec<usize>;
        let timed: &[usize] = if !affected.is_empty() {
            &affected
        } else if rule.sheet == Sheet::Dep3A {
            &sid_legs
        } else if rule.sheet == Sheet::Arr3A {
            &star_legs
        } else {
            all_legs = (0..legs.len()).collect();
            &all_legs
        };
        if timed.is_empty() {
            diag.stalled(rule, "context", "no-phase-legs", &[], "", applicability.json());
            continue;
        }
        let run = |app: bool, diag: &mut Diag, assessment: &mut String| -> Option<Vec<Outcome>> {
            let mut outcomes = Vec::new();
            for (pi, p) in parts.iter().enumerate() {
                if !p.clock_ok {
                    diag.stalled(rule, "schedule", "schedule-syntax", &[cc], &p.clock, Value::Bool(app));
                    return None;
                }
                let mut any = false;
                for &i in timed {
                    match p.clock_c.active(times[i].0, times[i].1) {
                        None => {
                            diag.stalled(rule, "schedule", "schedule-undecided", &[cc], &p.clock, Value::Bool(app));
                            return None;
                        }
                        Some(true) => any = true,
                        _ => {}
                    }
                }
                if !any {
                    outcomes.push((false, false, None, None));
                    continue;
                }
                let Some((mode, text, cond, fault)) = &p.use_ else {
                    diag.stalled(rule, "utilisation", "utilisation-syntax", &[cu], &p.util, Value::Bool(app));
                    return None;
                };
                let Some(test) = eval_cond(cond, &ctx) else {
                    diag.stalled(rule, "condition", if *fault { "source-unbalanced-parenthesis" } else { "condition-undecided" }, &[cu], text.as_deref().unwrap_or(""), Value::Bool(app));
                    if *fault {
                        *assessment = "À interpréter : les parenthèses du texte publié de la règle ne se ferment pas (faute de la source), non corrigées : règle non décidée".into();
                    }
                    return None;
                };
                let bad = match mode {
                    Mode::NotAvbl => app && test,
                    Mode::Only => app && !test,
                    Mode::OnlyComp => app != test,
                    Mode::Comp => test && !app,
                };
                outcomes.push((true, bad, Some(*mode), Some(pi)));
            }
            Some(outcomes)
        };
        let outcomes = if applicability == App::Unsure {
            let first = run(true, &mut diag, &mut after[k]);
            let second = run(false, &mut diag, &mut after[k]);
            let (Some(first), Some(second)) = (first, second) else { continue };
            if first.iter().map(|o| o.1).ne(second.iter().map(|o| o.1)) {
                diag.stalled(rule, "target", "airway-applicability-undecided", &[4, 5, 6], "", App::Unsure.json());
                continue;
            }
            first
        } else {
            match run(applicability == App::T, &mut diag, &mut after[k]) {
                Some(o) => o,
                None => continue,
            }
        };
        if !outcomes.iter().any(|o| o.0) {
            after[k] = "Hors horaire au passage estimé (UTC)".into();
            decided += 1;
            continue;
        }
        let bad: Vec<&Outcome> = outcomes.iter().filter(|o| o.0 && o.1).collect();
        let violation = !bad.is_empty();
        let (mode, mtext) = if violation { (bad[0].2, bad[0].3.and_then(|pi| parts[pi].use_.as_ref().and_then(|u| u.1.as_deref()))) } else { (None, None) };
        decided += 1;
        after[k] = if violation { "INFRACTION : condition RAD évaluée sur tout le vol".into() } else { "Condition simple évaluée sur tout le vol : aucune infraction détectée".into() };
        if !violation {
            continue;
        }
        if affected.is_empty() {
            affected = if rule.sheet == Sheet::Dep3A {
                sid_legs.clone()
            } else if rule.sheet == Sheet::Arr3A {
                star_legs.clone()
            } else {
                vec![]
            };
        }
        let phases: BTreeSet<&str> = affected.iter().map(|&i| legs[i].kind.as_str()).collect();
        let mut focus: Option<String> = None;
        let (id, sheet, row) = (rule.r.id.clone(), Value::String(rule.r.sheet.clone()), rule.r.row.clone());
        if mode == Some(Mode::Comp) && affected.is_empty() && b2 {
            if let Some(via) = VIA_F.captures(mtext.unwrap_or("")) {
                let mut pts = names(&via[1]);
                pts.sort();
                for point in pts {
                    if P8_F.is_match(&point) && ctx.points.contains(point.as_str()) {
                        if focus.is_none() {
                            focus = Some(point.clone());
                        }
                        if rule.v7_short {
                            avoids.push(obj(vec![("kind", "compel".into()), ("point", rule.v(7).into()), ("before", point.clone().into()), ("id", id.clone()), ("sheet", sheet.clone()), ("row", row.clone())]));
                        }
                        avoids.push(obj(vec![("kind", "point".into()), ("point", point.clone().into()), ("fallback", true.into()), ("id", id.clone()), ("sheet", sheet.clone()), ("row", row.clone())]));
                    }
                }
            }
        }
        let target_v = if !affected.is_empty() { Value::String(leg_label(&legs[affected[0]])) } else { focus.map_or(Value::Null, Value::String) };
        let text = format!("RAD {} ({}, ligne {}) : {} ; contexte départ–SID–route–STAR–arrivée pris en compte.", py_str(&id), rule.r.sheet, py_str(&row), mode.map_or("None", |m| m.name()));
        findings.push(obj(vec![
            ("id", id.clone()),
            ("sheet", sheet.clone()),
            ("row", row.clone()),
            ("segments", Value::Array(affected.iter().map(|&i| Value::from(i)).collect())),
            ("phases", Value::Array(phases.iter().map(|p| Value::String(p.to_string())).collect())),
            ("target", target_v),
            ("text", Value::String(text)),
        ]));
        let point_rule = rule.point_rule && rule.v(7) != c.dep && rule.v(7) != c.arr;
        for &i in &affected {
            let l = &legs[i];
            if truthy(&l.procedure_id) {
                avoids.push(obj(vec![("kind", "procedure".into()), ("procedure_id", l.procedure_id.clone())]));
            } else if point_rule {
                let block = obj(vec![("kind", "point".into()), ("point", rule.v(7).into()), ("id", id.clone()), ("sheet", sheet.clone()), ("row", row.clone())]);
                if !avoids.contains(&block) {
                    avoids.push(block);
                }
            } else {
                avoids.push(obj(vec![("kind", "segment".into()), ("via", l.via.clone().into()), ("start", l.start.id.clone().into()), ("end", l.end.id.clone().into())]));
            }
        }
    }
    // le dictionnaire rendu
    let mut out = Map::new();
    out.insert("scope".into(), SCOPE.into());
    out.insert("segments".into(), Value::from(legs.len()));
    out.insert("phases".into(), Value::Object(ctx.phases.iter().map(|(k, n)| (k.clone(), Value::from(*n))).collect()));
    if c.has_lookup {
        out.insert("volume_targets".into(), Value::Array(st.volumes.iter().map(|(_, v)| v.clone()).collect()));
        out.insert("volume_targets_limited".into(), Value::Bool(st.volumes_limited));
    }
    out.insert("evaluated_conditions".into(), Value::from(decided));
    out.insert("review_conditions".into(), Value::from(after.iter().filter(|a| a.contains("interpréter")).count()));
    out.insert("findings".into(), Value::Array(findings));
    out.insert("search_exclusions".into(), Value::Array(avoids));
    out.insert(
        "terrain_rules".into(),
        Value::Array(
            st.unknown_by_terrain
                .iter()
                .map(|((arr, code), ids)| obj(vec![("role", if *arr { "arr" } else { "dep" }.into()), ("ad", code.clone().into()), ("rules", Value::Array(ids.iter().map(|x| x.clone().into()).collect()))]))
                .collect(),
        ),
    );
    out.insert(
        "unknown_spaces".into(),
        Value::Array(
            st.unknown_spaces
                .iter()
                .map(|(s, r)| {
                    let set: BTreeSet<&String> = r.iter().collect();
                    let mut o = vec![("space", Value::String(s.clone())), ("rules", Value::Array(set.iter().map(|x| Value::String((*x).clone())).collect()))];
                    if let Some(ad) = &st.unknown_ad {
                        let both: Vec<Value> = set.iter().filter(|x| ad.contains(**x)).map(|x| Value::String((*x).clone())).collect();
                        if !both.is_empty() {
                            o.push(("ad", Value::Array(both)));
                        }
                    }
                    obj(o)
                })
                .collect(),
        ),
    );
    let diag_v = obj(vec![
        ("signature", Value::String(sig)),
        ("dropped", Value::from(diag.dropped)),
        ("rules", Value::Array(diag.rules.into_iter().map(|(k, v)| Value::Array(vec![k, v])).collect())),
    ]);
    Output { value: Value::Object(out), phases_order: ctx.phases.iter().map(|(k, _)| k.clone()).collect(), after, diag: diag_v, missing: ctx.missing.into_inner() }
}
