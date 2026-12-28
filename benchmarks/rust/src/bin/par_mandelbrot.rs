use std::env;
use std::sync::Mutex;
use std::thread;
use std::time::Instant;

fn compute_rows(pixels: &mut [u8], size: usize, y_start: usize, max_iter: u32) {
    let inv_size = 1.0 / (size as f64);
    let rows = pixels.len() / size;
    for dy in 0..rows {
        let y = y_start + dy;
        let ci = -1.5 + 3.0 * (y as f64) * inv_size;
        let row_offset = dy * size;
        for x in 0..size {
            let cr = -2.0 + 3.0 * (x as f64) * inv_size;
            let mut zr = 0.0f64;
            let mut zi = 0.0f64;
            let mut iter = 0u32;
            while iter < max_iter {
                let zr2 = zr * zr;
                let zi2 = zi * zi;
                if zr2 + zi2 > 4.0 {
                    break;
                }
                zi = 2.0 * zr * zi + ci;
                zr = zr2 - zi2 + cr;
                iter += 1;
            }
            pixels[row_offset + x] = (iter & 0xff) as u8;
        }
    }
}

fn main() {
    let size: usize = env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(4000);
    let threads: usize = env::args()
        .nth(2)
        .and_then(|s| s.parse().ok())
        .unwrap_or(12)
        .max(1);
    let max_iter: u32 = 256;
    let rows_per_chunk: usize = 16;

    let start = Instant::now();
    let mut pixels = vec![0u8; size * size];

    if threads == 1 {
        compute_rows(&mut pixels, size, 0, max_iter);
    } else {
        let chunk_bytes = rows_per_chunk * size;
        // Dynamic 16-row work queue (100% safe Rust; ~250 lock acquisitions for 4000 rows).
        let queue = Mutex::new(pixels.chunks_mut(chunk_bytes).enumerate());
        thread::scope(|s| {
            for _ in 0..threads {
                let queue_ref = &queue;
                s.spawn(move || {
                    loop {
                        let next = queue_ref.lock().ok().and_then(|mut q| q.next());
                        match next {
                            Some((chunk_idx, chunk)) => {
                                compute_rows(chunk, size, chunk_idx * rows_per_chunk, max_iter);
                            }
                            None => break,
                        }
                    }
                });
            }
        });
    }

    let mut sum: u64 = 0;
    for &p in &pixels {
        sum = sum.wrapping_add(u64::from(p));
    }
    let elapsed_ns = start.elapsed().as_nanos();

    println!("BENCH=par_mandelbrot LANG=rust CHECKSUM={sum} INTERNAL_NS={elapsed_ns}");
}
