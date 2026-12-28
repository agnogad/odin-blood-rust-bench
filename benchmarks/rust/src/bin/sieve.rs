use std::env;
use std::time::Instant;

fn main() {
    let limit: usize = env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(50_000_000);

    let start = Instant::now();
    let mut is_prime = vec![1u8; limit + 1];
    is_prime[0] = 0;
    if limit >= 1 {
        is_prime[1] = 0;
    }

    let mut i = 2usize;
    while i * i <= limit {
        if is_prime[i] == 1 {
            let mut j = i * i;
            while j <= limit {
                is_prime[j] = 0;
                j += i;
            }
        }
        i += 1;
    }

    let mut count: u64 = 0;
    let mut sum: u64 = 0;
    for (idx, &flag) in is_prime.iter().enumerate() {
        if flag == 1 {
            count += 1;
            sum = sum.wrapping_add(idx as u64);
        }
    }
    let elapsed_ns = start.elapsed().as_nanos();

    println!("BENCH=sieve LANG=rust CHECKSUM={count}:{sum} INTERNAL_NS={elapsed_ns}");
}
