//! The output of the recogniser, read: at each step the most likely class, repeats merged, blanks dropped.

/// `probs`: `t` steps of `c` classes. Class 0 is the blank, classes 1..=chars.len() the characters of the model, and
/// one class more, when the model has it, the space. Returns the text and the mean probability of the kept steps.
pub fn decode(probs: &[f32], t: usize, c: usize, chars: &[String]) -> (String, f32) {
    let mut text = String::new();
    let (mut sum, mut kept, mut last) = (0.0f32, 0usize, 0usize);
    for step in 0..t {
        let row = &probs[step * c..(step + 1) * c];
        let (mut best, mut p) = (0usize, f32::MIN);
        for (i, v) in row.iter().enumerate() {
            if *v > p {
                best = i;
                p = *v;
            }
        }
        if best != 0 && best != last {
            if best <= chars.len() {
                text.push_str(&chars[best - 1]);
            } else if best == chars.len() + 1 {
                text.push(' ');
            }
            sum += p;
            kept += 1;
        }
        last = best;
    }
    (text, if kept == 0 { 0.0 } else { sum / kept as f32 })
}

/// The characters of a model: one per line, as its metadata or its keys file gives them.
pub fn characters(text: &str) -> Vec<String> {
    text.split('\n').map(|l| l.trim_end_matches('\r').to_string()).filter(|l| !l.is_empty()).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn merges_repeats_drops_blanks_keeps_spaces() {
        let chars = characters("A\nB\r\n");
        assert_eq!(chars, vec!["A", "B"]);
        // classes: 0 blank, 1 A, 2 B, 3 space; steps: A A blank A space B
        let steps = [1usize, 1, 0, 1, 3, 2];
        let mut probs = vec![0.0f32; steps.len() * 4];
        for (i, s) in steps.iter().enumerate() {
            probs[i * 4 + s] = 0.9;
        }
        let (text, score) = decode(&probs, steps.len(), 4, &chars);
        assert_eq!(text, "AA B");
        assert!((score - 0.9).abs() < 1e-6);
        assert_eq!(decode(&vec![1.0, 0.0, 0.0, 0.0], 1, 4, &chars).0, "");
    }
}
