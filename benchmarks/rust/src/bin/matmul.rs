use std::env;
use std::time::Instant;

fn main() {
    let n: usize = env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(1024);

    let start = Instant::now();
    let len = n * n;
    let mut a = vec![0.0f64; len];
    let mut b = vec![0.0f64; len];
    let mut c = vec![0.0f64; len];

    for i in 0..n {
        let row = i * n;
        for j in 0..n {
            a[row + j] = ((i * 131 + j * 17) % 1000) as f64 * 0.001;
            b[row + j] = ((i * 37 + j * 97) % 1000) as f64 * 0.001;
        }
    }

    for i in 0..n {
        let row_i = i * n;
        for k in 0..n {
            let r = a[row_i + k];
            let row_k = k * n;
            for j in 0..n {
                c[row_i + j] += r * b[row_k + j];
            }
        }
    }

    let mut trace = 0.0f64;
    for i in 0..n {
        trace += c[i * n + i];
    }
    let checksum = trace + c[0] + c[len - 1];
    let elapsed_ns = start.elapsed().as_nanos();

    println!("BENCH=matmul LANG=rust CHECKSUM={checksum:.6} INTERNAL_NS={elapsed_ns}");
}
