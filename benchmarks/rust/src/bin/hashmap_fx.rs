use std::collections::HashMap;
use std::env;
use std::hash::{BuildHasherDefault, Hasher};
use std::time::Instant;

// Minimal non-cryptographic FxHasher (matches unseeded map benchmarks in fairness mode).
#[derive(Default)]
struct FxHasher {
    hash: u64,
}

impl FxHasher {
    const K: u64 = 0x517c_c1b7_2722_0a95;

    #[inline]
    fn add_to_hash(&mut self, i: u64) {
        self.hash = (self.hash.rotate_left(5) ^ i).wrapping_mul(Self::K);
    }
}

impl Hasher for FxHasher {
    #[inline]
    fn finish(&self) -> u64 {
        self.hash
    }

    #[inline]
    fn write(&mut self, bytes: &[u8]) {
        for &b in bytes {
            self.add_to_hash(u64::from(b));
        }
    }

    #[inline]
    fn write_u64(&mut self, i: u64) {
        self.add_to_hash(i);
    }
}

#[inline]
fn splitmix64(state: &mut u64) -> u64 {
    *state = state.wrapping_add(0x9e37_79b9_7f4a_7c15);
    let mut z = *state;
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
    z ^ (z >> 31)
}

fn main() {
    let n: usize = env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(1_000_000);

    let start = Instant::now();
    let mut map: HashMap<u64, u64, BuildHasherDefault<FxHasher>> = HashMap::default();

    let mut s1: u64 = 0xdead_beef_cafe_babe;
    for i in 0..n {
        let k = splitmix64(&mut s1);
        map.insert(k, i as u64);
    }

    let mut hits: u64 = 0;
    let mut found_sum: u64 = 0;
    let mut s2: u64 = 0xdead_beef_cafe_babe;
    for _ in 0..n {
        let k = splitmix64(&mut s2);
        if let Some(&v) = map.get(&k) {
            hits += 1;
            found_sum = found_sum.wrapping_add(v);
        }
    }
    for _ in 0..n {
        let k = splitmix64(&mut s1);
        if let Some(&v) = map.get(&k) {
            hits += 1;
            found_sum = found_sum.wrapping_add(v);
        }
    }

    let mut removed: u64 = 0;
    let mut s3: u64 = 0xdead_beef_cafe_babe;
    for _ in 0..(n / 2) {
        let k = splitmix64(&mut s3);
        if map.remove(&k).is_some() {
            removed += 1;
        }
    }
    let remaining = map.len() as u64;
    let elapsed_ns = start.elapsed().as_nanos();

    println!(
        "BENCH=hashmap_fast LANG=rust CHECKSUM={hits}:{removed}:{remaining}:{found_sum} INTERNAL_NS={elapsed_ns}"
    );
}
