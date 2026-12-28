use std::env;
use std::time::Instant;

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
        .unwrap_or(8_000_000);

    let start = Instant::now();
    let mut state: u64 = 0x1234_5678_9abc_def0;
    let mut src = vec![0u64; n];
    let mut dst = vec![0u64; n];
    for x in src.iter_mut() {
        *x = splitmix64(&mut state);
    }

    for shift in (0..64).step_by(8) {
        let mut counts = [0usize; 256];
        for &v in src.iter() {
            let bucket = ((v >> shift) & 0xff) as usize;
            counts[bucket] += 1;
        }
        let mut offset = 0usize;
        for c in counts.iter_mut() {
            let tmp = *c;
            *c = offset;
            offset += tmp;
        }
        for &v in src.iter() {
            let bucket = ((v >> shift) & 0xff) as usize;
            let pos = counts[bucket];
            dst[pos] = v;
            counts[bucket] = pos + 1;
        }
        std::mem::swap(&mut src, &mut dst);
    }

    let mut hash: u64 = 14_695_981_039_346_656_037;
    let mut sorted_ok = 1u64;
    for i in 1..n {
        if src[i] < src[i - 1] {
            sorted_ok = 0;
        }
    }
    let mut i = 0usize;
    while i < n {
        hash = (hash ^ src[i]).wrapping_mul(1_099_511_628_211);
        i += 1024;
    }
    if n > 0 {
        hash = (hash ^ src[n - 1]).wrapping_mul(1_099_511_628_211);
    }
    let elapsed_ns = start.elapsed().as_nanos();

    println!("BENCH=radix_sort LANG=rust CHECKSUM={sorted_ok}:{hash} INTERNAL_NS={elapsed_ns}");
}
