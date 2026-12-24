//! The boxes of the detector: its probability map, cut at a threshold, each connected region given an upright box,
//! grown by the usual ratio, then put back in the coordinates of the page.
//! Limit of this trial, said and not hidden: the boxes are UPRIGHT rectangles. A table of a procedure is upright;
//! text drawn at an angle on a chart is not read well by this.

#[derive(Clone, Debug, PartialEq)]
pub struct TextBox {
    pub x0: f32,
    pub y0: f32,
    pub x1: f32,
    pub y1: f32,
    pub score: f32,
}

pub struct Params {
    pub thresh: f32,
    pub box_thresh: f32,
    pub unclip: f32,
    pub min_size: f32,
    pub max_candidates: usize,
    pub dilate: bool,
}

impl Default for Params {
    fn default() -> Params {
        Params { thresh: 0.3, box_thresh: 0.5, unclip: 1.6, min_size: 3.0, max_candidates: 1000, dilate: true }
    }
}

/// `prob`: `h` rows of `w` values in 0..1. `sx`, `sy`: page pixels per map pixel. `pw`, `ph`: size of the page.
pub fn boxes(prob: &[f32], w: usize, h: usize, p: &Params, sx: f32, sy: f32, pw: usize, ph: usize) -> Vec<TextBox> {
    assert_eq!(prob.len(), w * h);
    let mut mask: Vec<bool> = prob.iter().map(|v| *v > p.thresh).collect();
    if p.dilate {
        let src = mask.clone();
        for y in 0..h {
            for x in 0..w {
                if !src[y * w + x] {
                    mask[y * w + x] = (x > 0 && src[y * w + x - 1]) || (y > 0 && src[(y - 1) * w + x]) || (x > 0 && y > 0 && src[(y - 1) * w + x - 1]);
                }
            }
        }
    }
    let mut seen = vec![false; w * h];
    let mut stack: Vec<usize> = Vec::new();
    let mut out: Vec<TextBox> = Vec::new();
    for start in 0..w * h {
        if !mask[start] || seen[start] {
            continue;
        }
        if out.len() >= p.max_candidates {
            break;
        }
        let (mut minx, mut maxx, mut miny, mut maxy) = (w, 0usize, h, 0usize);
        seen[start] = true;
        stack.push(start);
        while let Some(i) = stack.pop() {
            let (x, y) = (i % w, i / w);
            minx = minx.min(x);
            maxx = maxx.max(x);
            miny = miny.min(y);
            maxy = maxy.max(y);
            for ny in y.saturating_sub(1)..=(y + 1).min(h - 1) {
                for nx in x.saturating_sub(1)..=(x + 1).min(w - 1) {
                    let j = ny * w + nx;
                    if mask[j] && !seen[j] {
                        seen[j] = true;
                        stack.push(j);
                    }
                }
            }
        }
        let (bw, bh) = ((maxx - minx + 1) as f32, (maxy - miny + 1) as f32);
        if bw.min(bh) < p.min_size {
            continue;
        }
        let mut sum = 0.0f32;
        for y in miny..=maxy {
            for x in minx..=maxx {
                sum += prob[y * w + x];
            }
        }
        let score = sum / (bw * bh);
        if score < p.box_thresh {
            continue;
        }
        let d = bw * bh * p.unclip / (2.0 * (bw + bh));
        if (bw + 2.0 * d).min(bh + 2.0 * d) < p.min_size + 2.0 {
            continue;
        }
        out.push(TextBox {
            x0: ((minx as f32 - d) * sx).clamp(0.0, pw as f32),
            y0: ((miny as f32 - d) * sy).clamp(0.0, ph as f32),
            x1: ((maxx as f32 + 1.0 + d) * sx).clamp(0.0, pw as f32),
            y1: ((maxy as f32 + 1.0 + d) * sy).clamp(0.0, ph as f32),
            score,
        });
    }
    reading_order(&mut out);
    out
}

/// Top to bottom, and left to right among boxes whose tops are within 10 pixels of each other.
pub fn reading_order(b: &mut Vec<TextBox>) {
    b.sort_by(|a, c| a.y0.partial_cmp(&c.y0).unwrap_or(std::cmp::Ordering::Equal).then(a.x0.partial_cmp(&c.x0).unwrap_or(std::cmp::Ordering::Equal)));
    for i in 1..b.len() {
        let mut j = i;
        while j > 0 && (b[j].y0 - b[j - 1].y0).abs() < 10.0 && b[j].x0 < b[j - 1].x0 {
            b.swap(j, j - 1);
            j -= 1;
        }
    }
}

/// The size the page is given to the detector: its short side at least `limit`, no side over `max`, both multiples of 32.
pub fn detector_size(w: usize, h: usize, limit: usize, max: usize) -> (usize, usize) {
    let mut ratio = 1.0f32;
    if w.min(h) < limit {
        ratio = limit as f32 / w.min(h) as f32;
    }
    if (w.max(h) as f32 * ratio) > max as f32 {
        ratio = max as f32 / w.max(h) as f32;
    }
    let round = |v: usize| (((v as f32 * ratio / 32.0).round() as usize).max(1)) * 32;
    (round(w), round(h))
}

/// The rows of a page of `h` rows cut in `n` bands of ONE height (so the detector is prepared for one size), each
/// reaching `overlap` rows into its neighbours: the height of a band, then for each band the first row given to the
/// detector and the rows kept from its answer (first, last plus one). One band, or bands as tall as the page: the page.
pub fn bands(h: usize, n: usize, overlap: usize) -> (usize, Vec<(usize, usize, usize)>) {
    let core = (h.div_ceil(n.max(1)) + 31) / 32 * 32;
    let height = core + 2 * overlap;
    if n <= 1 || height >= h {
        return (h, vec![(0, 0, h)]);
    }
    let cut = (0..n).map(|i| i * core).filter(|a| *a < h).map(|a| (a.saturating_sub(overlap).min(h - height), a, (a + core).min(h))).collect();
    (height, cut)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn two_regions_in_reading_order() {
        let (w, h) = (40usize, 30usize);
        let mut prob = vec![0.0f32; w * h];
        for y in 20..24 {
            for x in 4..16 {
                prob[y * w + x] = 0.9;      // lower left
            }
        }
        for y in 5..9 {
            for x in 22..36 {
                prob[y * w + x] = 0.8;      // upper right
            }
        }
        for y in 6..9 {
            for x in 2..10 {
                prob[y * w + x] = 0.9;      // upper left, one row lower than the upper right
            }
        }
        prob[0] = 0.9;                      // one pixel: too small
        let b = boxes(&prob, w, h, &Params { dilate: false, ..Params::default() }, 2.0, 2.0, 80, 60);
        assert_eq!(b.len(), 3);
        assert!(b[0].x0 < b[1].x0 && b[0].y0 < 20.0 && b[1].y0 < 20.0, "{:?}", b);
        assert!(b[2].y0 > 30.0);
        assert!(b[2].x0 < 8.0 && b[2].x1 > 32.0, "grown and scaled: {:?}", b[2]);
        assert!(b.iter().all(|t| t.x1 <= 80.0 && t.y1 <= 60.0 && t.x0 >= 0.0));
    }

    #[test]
    fn weak_region_dropped() {
        let (w, h) = (20usize, 20usize);
        let mut prob = vec![0.0f32; w * h];
        for y in 5..10 {
            for x in 5..15 {
                prob[y * w + x] = 0.35;     // over the map threshold, under the box threshold
            }
        }
        assert!(boxes(&prob, w, h, &Params::default(), 1.0, 1.0, 20, 20).is_empty());
    }

    #[test]
    fn sizes_are_multiples_of_32() {
        assert_eq!(detector_size(1654, 2339, 736, 2000), (1408, 1984));
        assert_eq!(detector_size(400, 800, 736, 2000), (736, 1472));
        let (w, h) = detector_size(100, 100, 736, 2000);
        assert_eq!((w % 32, h % 32), (0, 0));
    }

    #[test]
    fn bands_cover_the_page_once() {
        assert_eq!(bands(1984, 1, 96), (1984, vec![(0, 0, 1984)]));
        assert_eq!(bands(256, 4, 96), (256, vec![(0, 0, 256)]));
        let (height, cut) = bands(1984, 4, 96);
        assert_eq!(height, 704);
        assert_eq!(cut, vec![(0, 0, 512), (416, 512, 1024), (928, 1024, 1536), (1280, 1536, 1984)]);
        for (h, n) in [(1984, 2), (1984, 3), (1984, 4), (2000 / 32 * 32, 8), (1408, 3)] {
            let (height, cut) = bands(h, n, 96);
            assert_eq!(height % 32, 0);
            let mut next = 0;
            for (start, from, to) in cut {
                assert!(start <= from && from < to && to <= start + height && start + height <= h);
                assert_eq!(from, next);
                next = to;
            }
            assert_eq!(next, h);
        }
    }
}
