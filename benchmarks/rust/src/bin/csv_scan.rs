use std::env;
use std::fs;
use std::process;
use std::time::Instant;

#[inline]
fn parse_u64(data: &[u8], pos: &mut usize) -> u64 {
    let mut val = 0u64;
    while *pos < data.len() {
        let b = data[*pos];
        if b.is_ascii_digit() {
            val = val * 10 + u64::from(b - b'0');
            *pos += 1;
        } else {
            break;
        }
    }
    val
}

fn main() {
    let path = env::args()
        .nth(1)
        .unwrap_or_else(|| "data/records.csv".to_string());

    let io_start = Instant::now();
    let data = match fs::read(&path) {
        Ok(d) => d,
        Err(e) => {
            eprintln!("error reading {path}: {e}");
            process::exit(1);
        }
    };
    let io_ns = io_start.elapsed().as_nanos();

    let parse_start = Instant::now();
    let mut pos = 0usize;
    let len = data.len();

    // Skip header line
    while pos < len && data[pos] != b'\n' {
        pos += 1;
    }
    if pos < len {
        pos += 1;
    }

    let mut rows: u64 = 0;
    let mut sum_revenue: u64 = 0;
    let mut max_score: u64 = 0;
    let mut cat_counts = [0u64; 8];

    while pos < len {
        if data[pos] == b'\n' || data[pos] == b'\r' {
            pos += 1;
            continue;
        }
        let _id = parse_u64(&data, &mut pos);
        if pos < len && data[pos] == b',' {
            pos += 1;
        }
        let cat = parse_u64(&data, &mut pos);
        if pos < len && data[pos] == b',' {
            pos += 1;
        }
        let price = parse_u64(&data, &mut pos);
        if pos < len && data[pos] == b',' {
            pos += 1;
        }
        let qty = parse_u64(&data, &mut pos);
        if pos < len && data[pos] == b',' {
            pos += 1;
        }
        let score = parse_u64(&data, &mut pos);
        if pos < len && data[pos] == b',' {
            pos += 1;
        }
        let flag = parse_u64(&data, &mut pos);
        while pos < len && data[pos] != b'\n' {
            pos += 1;
        }
        if pos < len {
            pos += 1;
        }

        rows += 1;
        if flag == 1 {
            sum_revenue = sum_revenue.wrapping_add(price.wrapping_mul(qty));
        }
        if score > max_score {
            max_score = score;
        }
        cat_counts[(cat & 7) as usize] += 1;
    }

    let mut cat_hash: u64 = 0;
    for (i, &c) in cat_counts.iter().enumerate() {
        cat_hash ^= c.wrapping_mul((i as u64) + 1);
    }
    let parse_ns = parse_start.elapsed().as_nanos();
    let total_ns = io_ns + parse_ns;

    println!(
        "BENCH=csv_scan LANG=rust CHECKSUM={rows}:{sum_revenue}:{max_score}:{cat_hash} INTERNAL_NS={total_ns} IO_NS={io_ns} PARSE_NS={parse_ns}"
    );
}
