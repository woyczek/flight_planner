//! sog-ocr (a trial of the build farm): the text lines of one page, read by three ONNX models.
//!
//!   sog-ocr --size WxH --rgb FILE --det FILE --det-sha256 HEX --rec FILE --rec-sha256 HEX
//!           [--cls FILE --cls-sha256 HEX] [--keys FILE] [--rgb-order] [--limit 736] [--out FILE]
//!
//! The page is RAW pixels (W * H * 3 bytes, red green blue) the caller rendered itself: no image format is decoded
//! here. Each model is given by its path and must have the SHA-256 given with it. There is no network code in this
//! program: a model that is absent or altered ends it, nothing goes to fetch another.
//! Exit codes, closed: 0 read; 2 arguments; 3 the page (size, bytes, bound); 4 a model (absent, altered, no
//! characters); 5 the engine cannot run a model; 6 the output cannot be written. What is written beside the code is
//! one bounded line for the log of the trial; a caller goes by the code alone.
#![forbid(unsafe_code)]
mod engine;

use engine::{Failure, Model};
use sog_ocr::{ctc, detect, image::Rgb};
use std::collections::HashMap;
use std::time::Instant;

const MAX_PIXELS: usize = 12_000_000;      // an A4 page at 300 dpi, and a margin
const REC_HEIGHT: usize = 48;
const REC_STEP: usize = 160;               // recogniser widths are 320, 480, 640...: few sizes, each prepared once
const REC_MAX_WIDTH: usize = 3200;
const DET_MAX_SIDE: usize = 2000;
const MAX_LINES: usize = 2000;             // the output is bounded: lines, and characters of a line
const MAX_TEXT: usize = 400;
const MAX_SAID: usize = 600;

fn fail(code: i32, what: &str) -> ! {
    eprintln!("sog-ocr: {}", what.chars().take(MAX_SAID).collect::<String>());
    std::process::exit(code)
}

fn model_or_exit(r: Result<Model, Failure>) -> Model {
    match r {
        Ok(m) => m,
        Err(Failure::Model(e)) => fail(4, &format!("model refused: {}", e)),
        Err(Failure::Engine(e)) => fail(5, &format!("model not readable by the engine: {}", e)),
    }
}

fn run_or_exit(name: &str, r: Result<(Vec<usize>, Vec<f32>), Failure>) -> (Vec<usize>, Vec<f32>) {
    match r {
        Ok(v) => v,
        Err(Failure::Model(e)) => fail(4, &format!("{}: {}", name, e)),
        Err(Failure::Engine(e)) => fail(5, &format!("{}: the engine cannot run this model: {}", name, e)),
    }
}

fn json_string(s: &str) -> String {
    let mut out = String::from("\"");
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let mut opt: HashMap<String, String> = HashMap::new();
    let mut i = 0;
    while i < args.len() {
        let key = args[i].as_str();
        match key {
            "--rgb-order" => {
                opt.insert(key.to_string(), "1".to_string());
                i += 1;
            }
            "--size" | "--rgb" | "--det" | "--det-sha256" | "--rec" | "--rec-sha256" | "--cls" | "--cls-sha256" | "--keys" | "--limit" | "--out" if i + 1 < args.len() => {
                opt.insert(key.to_string(), args[i + 1].clone());
                i += 2;
            }
            _ => fail(2, "unknown or incomplete argument"),
        }
    }
    let need = |k: &str| opt.get(k).cloned().unwrap_or_else(|| fail(2, &format!("{} is required", k)));
    let size = need("--size");
    let (w, h) = match size.split_once('x').map(|(a, b)| (a.parse::<usize>(), b.parse::<usize>())) {
        Some((Ok(w), Ok(h))) if w > 0 && h > 0 => (w, h),
        _ => fail(2, "--size is WxH"),
    };
    if w.saturating_mul(h) > MAX_PIXELS {
        fail(3, "page too large");
    }
    let limit: usize = opt.get("--limit").map(|v| v.parse().unwrap_or_else(|_| fail(2, "--limit is a number"))).unwrap_or(736);
    let bgr = !opt.contains_key("--rgb-order");
    // the length is compared BEFORE anything is read: the file is exactly W x H x 3 bytes, or it is not opened
    let wanted = (w as u64).checked_mul(h as u64).and_then(|p| p.checked_mul(3)).unwrap_or_else(|| fail(3, "page too large"));
    let path = need("--rgb");
    match std::fs::metadata(&path) {
        Ok(m) if m.is_file() && m.len() == wanted => {}
        Ok(_) => fail(3, "the page is not W x H x 3 bytes"),
        Err(e) => fail(3, &format!("page not readable: {}", e.kind())),
    }
    let raw = std::fs::read(&path).unwrap_or_else(|e| fail(3, &format!("page not readable: {}", e.kind())));
    let page = Rgb::new(w, h, raw).unwrap_or_else(|| fail(3, "the page is not W x H x 3 bytes"));

    let started = Instant::now();
    let mut det = model_or_exit(Model::load(&need("--det"), &need("--det-sha256")));
    let mut rec = model_or_exit(Model::load(&need("--rec"), &need("--rec-sha256")));
    let mut cls = opt.get("--cls").map(|p| model_or_exit(Model::load(p, &need("--cls-sha256"))));
    let chars = match (opt.get("--keys"), rec.meta.get("character")) {
        (Some(path), _) => ctc::characters(&std::fs::read_to_string(path).unwrap_or_else(|e| fail(4, &format!("keys not readable: {}", e.kind())))),
        (None, Some(text)) => ctc::characters(text),
        (None, None) => fail(4, "the recogniser carries no list of characters, and --keys gives none"),
    };
    if chars.is_empty() {
        fail(4, "empty list of characters");
    }
    let loaded = started.elapsed().as_millis();

    // detection
    let t = Instant::now();
    let (dw, dh) = detect::detector_size(w, h, limit, DET_MAX_SIDE);
    let (shape, prob) = run_or_exit("detector", det.run(dh, dw, page.planar(dw, dw, dh, bgr)));
    if shape.iter().product::<usize>() != dw * dh {
        fail(5, &format!("detector: output of shape {:?} for an input of {} x {}", shape, dw, dh));
    }
    let boxes = detect::boxes(&prob, dw, dh, &detect::Params::default(), w as f32 / dw as f32, h as f32 / dh as f32, w, h);
    let detected = t.elapsed().as_millis();

    // each line: turned if it stands upside down, then recognised
    let t = Instant::now();
    let mut lines: Vec<String> = Vec::new();
    for b in boxes.iter().take(MAX_LINES) {
        let mut crop = page.crop(b.x0.floor() as usize, b.y0.floor() as usize, b.x1.ceil() as usize, b.y1.ceil() as usize);
        if let Some(c) = cls.as_mut() {
            let cw = ((48.0 * crop.w as f32 / crop.h as f32).ceil() as usize).clamp(1, 192);
            let (_, p) = run_or_exit("orientation", c.run(48, 192, crop.planar(cw, 192, 48, bgr)));
            if p.len() >= 2 && p[1] > p[0] && p[1] > 0.9 {
                crop = crop.rotate180();
            }
        }
        let content = ((REC_HEIGHT as f32 * crop.w as f32 / crop.h as f32).ceil() as usize).clamp(1, REC_MAX_WIDTH);
        let width = (content.max(320) + REC_STEP - 1) / REC_STEP * REC_STEP;
        let (shape, probs) = run_or_exit("recogniser", rec.run(REC_HEIGHT, width, crop.planar(content, width, REC_HEIGHT, bgr)));
        let classes = *shape.last().unwrap_or(&0);
        if classes < 2 || probs.len() % classes != 0 {
            fail(5, &format!("recogniser: output of shape {:?}", shape));
        }
        let (text, score) = ctc::decode(&probs, probs.len() / classes, classes, &chars);
        let text: String = text.chars().take(MAX_TEXT).collect();
        let score = score.clamp(0.0, 1.0);
        if !text.trim().is_empty() {
            lines.push(format!(
                "{{\"box\":[{:.1},{:.1},{:.1},{:.1}],\"text\":{},\"score\":{:.4},\"found\":{:.4}}}",
                b.x0, b.y0, b.x1, b.y1, json_string(&text), score, b.score
            ));
        }
    }
    let recognised = t.elapsed().as_millis();

    let json = format!(
        "{{\"schema\":1,\"engine\":\"sog-ocr\",\"inference\":\"tract\",\"size\":[{},{}],\"detector_size\":[{},{}],\"boxes\":{},\"characters\":{},\"ms\":{{\"load\":{},\"detect\":{},\"recognise\":{}}},\"models\":{{\"det\":{},\"rec\":{}}},\"lines\":[{}]}}\n",
        w, h, dw, dh, boxes.len(), chars.len(), loaded, detected, recognised, json_string(&det.sha256), json_string(&rec.sha256), lines.join(",")
    );
    match opt.get("--out") {
        Some(path) => std::fs::write(path, json).unwrap_or_else(|e| fail(6, &format!("output not written: {}", e.kind()))),
        None => print!("{}", json),
    }
}
