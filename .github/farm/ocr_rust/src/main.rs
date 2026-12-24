//! sog-ocr (a trial of the build farm): the text lines of one page, read by three ONNX models.
//!
//!   sog-ocr --size WxH --rgb FILE --det FILE --det-sha256 HEX --rec FILE --rec-sha256 HEX
//!           [--cls FILE --cls-sha256 HEX] [--keys FILE] [--rgb-order] [--limit 736] [--out FILE]
//!           [--threads 1] [--bands 1]
//!
//! The page is RAW pixels (W * H * 3 bytes, red green blue) the caller rendered itself: no image format is decoded
//! here. Each model is given by its path and must have the SHA-256 given with it. There is no network code in this
//! program: a model that is absent or altered ends it, nothing goes to fetch another.
//! --threads: the lines of the page are read by that many threads (the caller says how many: nothing of the machine is
//! asked here). --bands: the detector reads the page in that many bands, at once, instead of the page whole.
//! Exit codes, closed: 0 read; 2 arguments; 3 the page (size, bytes, bound); 4 a model (absent, altered, no
//! characters); 5 the engine cannot run a model; 6 the output cannot be written. What is written beside the code is
//! one bounded line for the log of the trial; a caller goes by the code alone.
#![forbid(unsafe_code)]
mod engine;

use engine::{Failure, Model};
use sog_ocr::{ctc, detect, image::Rgb, spread::spread};
use std::collections::HashMap;
use std::time::Instant;

const MAX_PIXELS: usize = 12_000_000;      // an A4 page at 300 dpi, and a margin
const REC_HEIGHT: usize = 48;
const REC_STEP: usize = 160;               // recogniser widths are 320, 480, 640...: few sizes, each prepared once
const REC_MAX_WIDTH: usize = 3200;
const DET_MAX_SIDE: usize = 2000;
const DET_OVERLAP: usize = 96;             // rows a band of the detector reads beyond its own, on each side
const MAX_THREADS: usize = 16;
const MAX_BANDS: usize = 8;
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

fn prepared_or_exit(name: &str, r: Result<(), Failure>) {
    match r {
        Ok(()) => {}
        Err(Failure::Model(e)) => fail(4, &format!("{}: {}", name, e)),
        Err(Failure::Engine(e)) => fail(5, &format!("{}: the engine cannot run this model: {}", name, e)),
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
            "--size" | "--rgb" | "--det" | "--det-sha256" | "--rec" | "--rec-sha256" | "--cls" | "--cls-sha256" | "--keys" | "--limit" | "--out" | "--threads" | "--bands" if i + 1 < args.len() => {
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
    let count = |k: &str, max: usize| match opt.get(k).map(|v| v.parse::<usize>()) {
        None => 1,
        Some(Ok(n)) if n >= 1 && n <= max => n,
        Some(_) => fail(2, &format!("{} is a number from 1 to {}", k, max)),
    };
    let (threads, bands) = (count("--threads", MAX_THREADS), count("--bands", MAX_BANDS));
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

    // detection: the page whole, or cut in bands of one height that several threads read at once
    let t = Instant::now();
    let (dw, dh) = detect::detector_size(w, h, limit, DET_MAX_SIDE);
    let (band, cuts) = detect::bands(dh, bands, DET_OVERLAP);
    prepared_or_exit("detector", det.prepare(&[(band, dw)], 1));
    let det_prepared = t.elapsed().as_millis();
    let input = page.planar(dw, dw, dh, bgr);
    let plane = dw * dh;
    let parts = spread(&cuts, threads, |_, cut| {
        let mut rows = Vec::with_capacity(3 * band * dw);
        for c in 0..3 {
            rows.extend_from_slice(&input[c * plane + cut.0 * dw..c * plane + (cut.0 + band) * dw]);
        }
        det.run(band, dw, rows)
    });
    let mut prob = vec![0f32; plane];
    for (cut, part) in cuts.iter().zip(parts) {
        let (shape, values) = run_or_exit("detector", part);
        if shape.iter().product::<usize>() != dw * band {
            fail(5, &format!("detector: output of shape {:?} for an input of {} x {}", shape, dw, band));
        }
        prob[cut.1 * dw..cut.2 * dw].copy_from_slice(&values[(cut.1 - cut.0) * dw..(cut.2 - cut.0) * dw]);
    }
    let boxes = detect::boxes(&prob, dw, dh, &detect::Params::default(), w as f32 / dw as f32, h as f32 / dh as f32, w, h);
    let detected = t.elapsed().as_millis();

    // each line: cut out, turned if it stands upside down
    let t = Instant::now();
    let found: Vec<&detect::TextBox> = boxes.iter().take(MAX_LINES).collect();
    if let Some(c) = cls.as_mut() {
        prepared_or_exit("orientation", c.prepare(&[(48, 192)], 1));
    }
    let turn = cls.as_ref();
    let crops: Vec<Rgb> = spread(&found, threads, |_, b| {
        let crop = page.crop(b.x0.floor() as usize, b.y0.floor() as usize, b.x1.ceil() as usize, b.y1.ceil() as usize);
        if let Some(c) = turn {
            let cw = ((48.0 * crop.w as f32 / crop.h as f32).ceil() as usize).clamp(1, 192);
            let (_, p) = run_or_exit("orientation", c.run(48, 192, crop.planar(cw, 192, 48, bgr)));
            if p.len() >= 2 && p[1] > p[0] && p[1] > 0.9 {
                return crop.rotate180();
            }
        }
        crop
    });
    let oriented = t.elapsed().as_millis();

    // the recogniser is prepared for the few widths these lines need, then reads them, several at once
    let t = Instant::now();
    let widths: Vec<(usize, usize)> = crops
        .iter()
        .map(|crop| {
            let content = ((REC_HEIGHT as f32 * crop.w as f32 / crop.h as f32).ceil() as usize).clamp(1, REC_MAX_WIDTH);
            (content, (content.max(320) + REC_STEP - 1) / REC_STEP * REC_STEP)
        })
        .collect();
    let sizes: Vec<(usize, usize)> = widths.iter().map(|size| (REC_HEIGHT, size.1)).collect();
    prepared_or_exit("recogniser", rec.prepare(&sizes, threads));
    let rec_prepared = t.elapsed().as_millis();
    let t = Instant::now();
    let read: Vec<Option<String>> = spread(&crops, threads, |i, crop| {
        let (content, width) = widths[i];
        let (shape, probs) = run_or_exit("recogniser", rec.run(REC_HEIGHT, width, crop.planar(content, width, REC_HEIGHT, bgr)));
        let classes = *shape.last().unwrap_or(&0);
        if classes < 2 || probs.len() % classes != 0 {
            fail(5, &format!("recogniser: output of shape {:?}", shape));
        }
        let (text, score) = ctc::decode(&probs, probs.len() / classes, classes, &chars);
        let text: String = text.chars().take(MAX_TEXT).collect();
        if text.trim().is_empty() {
            return None;
        }
        let b = found[i];
        Some(format!(
            "{{\"box\":[{:.1},{:.1},{:.1},{:.1}],\"text\":{},\"score\":{:.4},\"found\":{:.4}}}",
            b.x0, b.y0, b.x1, b.y1, json_string(&text), score.clamp(0.0, 1.0), b.score
        ))
    });
    let lines: Vec<String> = read.into_iter().flatten().collect();
    let recognised = t.elapsed().as_millis();

    let json = format!(
        "{{\"schema\":1,\"engine\":\"sog-ocr\",\"inference\":\"tract\",\"threads\":{},\"bands\":{},\"size\":[{},{}],\"detector_size\":[{},{}],\"boxes\":{},\"characters\":{},\"ms\":{{\"load\":{},\"detect\":{},\"detect_prepare\":{},\"orient\":{},\"recognise\":{},\"recognise_prepare\":{}}},\"models\":{{\"det\":{},\"rec\":{}}},\"lines\":[{}]}}\n",
        threads, cuts.len(), w, h, dw, dh, boxes.len(), chars.len(), loaded, detected, det_prepared, oriented, oriented + rec_prepared + recognised, rec_prepared,
        json_string(&det.sha256), json_string(&rec.sha256), lines.join(",")
    );
    match opt.get("--out") {
        Some(path) => std::fs::write(path, json).unwrap_or_else(|e| fail(6, &format!("output not written: {}", e.kind()))),
        None => print!("{}", json),
    }
}
