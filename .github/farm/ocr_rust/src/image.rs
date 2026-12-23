//! A raw RGB image, as the caller rendered it. There is no decoder of any image format here, on purpose: the program
//! is given pixels, never a file somebody else wrote.

#[derive(Clone)]
pub struct Rgb {
    pub w: usize,
    pub h: usize,
    pub data: Vec<u8>,
}

impl Rgb {
    /// None unless `data` is exactly w * h * 3 bytes.
    pub fn new(w: usize, h: usize, data: Vec<u8>) -> Option<Rgb> {
        if w == 0 || h == 0 || w.checked_mul(h)?.checked_mul(3)? != data.len() {
            return None;
        }
        Some(Rgb { w, h, data })
    }

    /// The rectangle [x0, x1) x [y0, y1), clamped to the image; never empty.
    pub fn crop(&self, x0: usize, y0: usize, x1: usize, y1: usize) -> Rgb {
        let x0 = x0.min(self.w - 1);
        let y0 = y0.min(self.h - 1);
        let x1 = x1.clamp(x0 + 1, self.w);
        let y1 = y1.clamp(y0 + 1, self.h);
        let (w, h) = (x1 - x0, y1 - y0);
        let mut data = Vec::with_capacity(w * h * 3);
        for y in y0..y1 {
            let a = (y * self.w + x0) * 3;
            data.extend_from_slice(&self.data[a..a + w * 3]);
        }
        Rgb { w, h, data }
    }

    pub fn rotate180(&self) -> Rgb {
        let mut data = Vec::with_capacity(self.data.len());
        for px in self.data.chunks_exact(3).rev() {
            data.extend_from_slice(px);
        }
        Rgb { w: self.w, h: self.h, data }
    }

    /// One channel value at a real position, bilinear, pixel centres aligned (the convention of the usual resizers).
    fn sample(&self, fx: f32, fy: f32, c: usize) -> f32 {
        let fx = fx.clamp(0.0, (self.w - 1) as f32);
        let fy = fy.clamp(0.0, (self.h - 1) as f32);
        let (x0, y0) = (fx.floor() as usize, fy.floor() as usize);
        let (x1, y1) = ((x0 + 1).min(self.w - 1), (y0 + 1).min(self.h - 1));
        let (ax, ay) = (fx - x0 as f32, fy - y0 as f32);
        let p = |x: usize, y: usize| self.data[(y * self.w + x) * 3 + c] as f32;
        let top = p(x0, y0) * (1.0 - ax) + p(x1, y0) * ax;
        let bottom = p(x0, y1) * (1.0 - ax) + p(x1, y1) * ax;
        top * (1.0 - ay) + bottom * ay
    }

    /// The image resized to `cw` x `h`, laid at the left of a `w` x `h` plane (the rest is 0), as planar floats
    /// (channel, row, column) with the value (v / 255 - 0.5) / 0.5. `bgr`: blue plane first.
    pub fn planar(&self, cw: usize, w: usize, h: usize, bgr: bool) -> Vec<f32> {
        let cw = cw.clamp(1, w);
        let mut out = vec![0.0f32; 3 * w * h];
        let (sx, sy) = (self.w as f32 / cw as f32, self.h as f32 / h as f32);
        for plane in 0..3 {
            let c = if bgr { 2 - plane } else { plane };
            for y in 0..h {
                let fy = (y as f32 + 0.5) * sy - 0.5;
                for x in 0..cw {
                    let fx = (x as f32 + 0.5) * sx - 0.5;
                    out[plane * w * h + y * w + x] = (self.sample(fx, fy, c) / 255.0 - 0.5) / 0.5;
                }
            }
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn size_must_match() {
        assert!(Rgb::new(2, 2, vec![0; 12]).is_some());
        assert!(Rgb::new(2, 2, vec![0; 11]).is_none());
        assert!(Rgb::new(0, 2, vec![]).is_none());
    }

    #[test]
    fn crop_and_rotate() {
        let img = Rgb::new(3, 2, (0u8..18).collect()).unwrap();
        let c = img.crop(1, 0, 3, 1);
        assert_eq!((c.w, c.h), (2, 1));
        assert_eq!(c.data, vec![3, 4, 5, 6, 7, 8]);
        let r = img.rotate180();
        assert_eq!(&r.data[..3], &[15, 16, 17]);
        assert_eq!(img.crop(9, 9, 9, 9).data.len(), 3);
    }

    #[test]
    fn planar_values_and_padding() {
        let img = Rgb::new(2, 1, vec![255, 0, 0, 255, 0, 0]).unwrap();
        let p = img.planar(2, 4, 1, false);
        assert_eq!(p.len(), 12);
        assert!((p[0] - 1.0).abs() < 1e-6 && (p[1] - 1.0).abs() < 1e-6);      // red plane, content
        assert_eq!((p[2], p[3]), (0.0, 0.0));                                 // red plane, padding
        assert!((p[4] + 1.0).abs() < 1e-6);                                   // green plane
        let b = img.planar(2, 2, 1, true);
        assert!((b[0] + 1.0).abs() < 1e-6 && (b[4] - 1.0).abs() < 1e-6);      // blue first, red last
    }
}
