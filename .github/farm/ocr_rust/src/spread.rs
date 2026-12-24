//! The same work on several items, spread over a few threads of the standard library. The results come back in the
//! order of the items, whatever thread did them.

pub fn spread<T: Sync, R: Send, F: Fn(usize, &T) -> R + Sync>(items: &[T], threads: usize, work: F) -> Vec<R> {
    let n = threads.clamp(1, items.len().max(1));
    if n == 1 {
        return items.iter().enumerate().map(|(i, t)| work(i, t)).collect();
    }
    let work = &work;
    // thread k takes the items k, k + n, k + 2n...: long and short ones are shared out
    let mut done: Vec<(usize, R)> = std::thread::scope(|s| {
        let hands: Vec<_> = (0..n)
            .map(|k| s.spawn(move || (k..items.len()).step_by(n).map(|i| (i, work(i, &items[i]))).collect::<Vec<_>>()))
            .collect();
        hands.into_iter().flat_map(|h| h.join().expect("a worker thread ended")).collect()
    });
    done.sort_by_key(|(i, _)| *i);
    done.into_iter().map(|(_, r)| r).collect()
}

#[cfg(test)]
mod tests {
    use super::spread;

    #[test]
    fn order_kept_whatever_the_threads() {
        let items: Vec<usize> = (0..37).collect();
        for threads in [0, 1, 2, 4, 64] {
            assert_eq!(spread(&items, threads, |i, v| i * 1000 + v * v), items.iter().map(|v| v * 1000 + v * v).collect::<Vec<_>>());
        }
        assert!(spread(&[] as &[usize], 4, |_, v| *v).is_empty());
    }
}
