# Benchmark Results Summary

- Main suite rounds: **5** interleaved rounds (+ 1 discarded warmup per variant)
- Multi-threaded scaling rounds: **3** interleaved rounds (`par_mandelbrot` 4000x4000)
- Checksum mismatches: **0**

## 1. Execution Speed — Median Internal Kernel Time (ms, lower is faster)

Ratios in parentheses are relative to the fastest among the 4 bounds-checked tuned profiles (`rust-native`, `rust-checked-native`, `blood-opt3-lto`, `odin-native`). `odin-nobounds` is shown separately as a reference with bounds checks disabled.

| Benchmark | rust-native | rust-checked-native | blood-opt3-lto | odin-native | odin-nobounds |
|---|---:|---:|---:|---:|---:|
| `nbody` | 876.4 ±3.00 (1.00x) | 876.5 ±3.86 (1.00x) | 874.8 ±2.33 (1.00x) | 886.6 ±6.72 (1.01x) | 885.2 ±3.35 (1.01x) |
| `sieve` | 308.6 ±8.16 (1.09x) | 330.5 ±20.7 (1.17x) | 282.4 ±9.67 (1.00x) | 342.5 ±33.5 (1.21x) | 314.4 ±3.63 (1.11x) |
| `matmul` | 273.8 ±8.36 (1.01x) | 283.2 ±13.2 (1.05x) | 270.9 ±4.89 (1.00x) | 286.3 ±28.2 (1.06x) | 274.9 ±5.05 (1.01x) |
| `radix_sort` | 359.0 ±14.2 (1.00x) | 398.3 ±2.78 (1.11x) | 399.3 ±90.8 (1.11x) | 361.9 ±7.51 (1.01x) | 369.3 ±34.6 (1.03x) |
| `binary_trees` | 385.1 ±3.81 (1.14x) | 382.6 ±3.67 (1.13x) | 337.5 ±5.54 (1.00x) | 423.0 ±4.86 (1.25x) | 422.1 ±4.74 (1.25x) |
| `hashmap_fast` | 185.0 ±7.56 (1.01x) | 182.3 ±14.5 (1.00x) | 313.8 ±37.2 (1.72x) | 479.1 ±22.3 (2.63x) | 473.8 ±12.5 (2.60x) |
| `hashmap_sip` | 416.2 ±21.8 (1.00x) | 428.7 ±65.1 (1.03x) | 510.7 ±64.7 (1.23x) | — | — |
| `csv_scan` | 88.9 ±2.97 (1.00x) | 112.9 ±1.93 (1.27x) | 105.0 ±0.49 (1.18x) | 99.8 ±2.48 (1.12x) | 98.6 ±1.41 (1.11x) |

## 2. Out-of-the-Box Default Release Flags (ms, lower is faster)

> Note: Blood `--release` targets `x86-64-v3` (AVX2) by default, whereas Rust `--release` and Odin `-o:speed` target generic `x86-64` (SSE2).

| Benchmark | rust-default | blood-default | odin-default |
|---|---:|---:|---:|
| `nbody` | 705.6 (1.00x) | 877.4 (1.24x) | 887.3 (1.26x) |
| `sieve` | 310.0 (1.07x) | 289.3 (1.00x) | 326.0 (1.13x) |
| `matmul` | 348.9 (1.30x) | 267.7 (1.00x) | 350.3 (1.31x) |
| `radix_sort` | 366.5 (1.00x) | 373.0 (1.02x) | 371.6 (1.01x) |
| `binary_trees` | 382.9 (1.15x) | 332.0 (1.00x) | 414.3 (1.25x) |
| `hashmap_fast` | 172.7 (1.00x) | 291.9 (1.69x) | 471.7 (2.73x) |
| `hashmap_sip` | 414.1 (1.00x) | 516.0 (1.25x) | — |
| `csv_scan` | 91.5 (1.00x) | 102.3 (1.12x) | 95.4 (1.04x) |

## 3. Peak Memory (Max RSS, MiB) & CPU / Page Faults

| Benchmark | Variant | Wall (ms) | User (s) | Sys (s) | CPU % | Max RSS (MiB) | Minor Faults | Vol/Invol Ctx |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `nbody` | `rust-native` | 878.7 | 0.87 | 0.00 | 99% | 2.06 | 93 | 1/9 |
| `nbody` | `rust-checked-native` | 878.6 | 0.87 | 0.00 | 99% | 2.06 | 91 | 1/15 |
| `nbody` | `blood-opt3-lto` | 877.0 | 0.87 | 0.00 | 99% | 1.64 | 85 | 1/10 |
| `nbody` | `odin-native` | 888.9 | 0.88 | 0.00 | 99% | 2.08 | 96 | 1/44 |
| `sieve` | `rust-native` | 313.4 | 0.29 | 0.01 | 99% | 49.65 | 12300 | 1/4 |
| `sieve` | `rust-checked-native` | 335.5 | 0.31 | 0.01 | 99% | 49.60 | 12300 | 1/3 |
| `sieve` | `blood-opt3-lto` | 284.4 | 0.26 | 0.01 | 99% | 49.26 | 12292 | 1/4 |
| `sieve` | `odin-native` | 347.2 | 0.32 | 0.01 | 99% | 49.41 | 12301 | 1/5 |
| `matmul` | `rust-native` | 277.2 | 0.26 | 0.01 | 99% | 26.08 | 8286 | 1/4 |
| `matmul` | `rust-checked-native` | 287.3 | 0.27 | 0.00 | 99% | 26.09 | 8288 | 1/4 |
| `matmul` | `blood-opt3-lto` | 274.3 | 0.25 | 0.01 | 99% | 25.64 | 8243 | 1/2 |
| `matmul` | `odin-native` | 289.6 | 0.27 | 0.00 | 99% | 25.80 | 8290 | 1/4 |
| `radix_sort` | `rust-native` | 374.1 | 0.30 | 0.07 | 99% | 246.13 | 62595 | 1/5 |
| `radix_sort` | `rust-checked-native` | 413.4 | 0.34 | 0.06 | 99% | 246.09 | 62595 | 1/4 |
| `radix_sort` | `blood-opt3-lto` | 401.3 | 0.32 | 0.06 | 99% | 245.76 | 62587 | 1/4 |
| `radix_sort` | `odin-native` | 377.9 | 0.30 | 0.07 | 99% | 245.97 | 62597 | 1/4 |
| `binary_trees` | `rust-native` | 388.6 | 0.34 | 0.04 | 99% | 10.04 | 41564 | 1/7 |
| `binary_trees` | `rust-checked-native` | 386.8 | 0.34 | 0.03 | 99% | 10.07 | 41563 | 1/5 |
| `binary_trees` | `blood-opt3-lto` | 341.8 | 0.33 | 0.00 | 99% | 13.50 | 3158 | 1/6 |
| `binary_trees` | `odin-native` | 425.8 | 0.41 | 0.00 | 99% | 13.99 | 3167 | 1/4 |
| `hashmap_fast` | `rust-native` | 190.8 | 0.14 | 0.03 | 98% | 104.14 | 34918 | 1/3 |
| `hashmap_fast` | `rust-checked-native` | 188.2 | 0.14 | 0.03 | 99% | 104.16 | 34918 | 1/3 |
| `hashmap_fast` | `blood-opt3-lto` | 318.3 | 0.28 | 0.03 | 99% | 91.40 | 23081 | 1/3 |
| `hashmap_fast` | `odin-native` | 487.1 | 0.41 | 0.06 | 99% | 146.06 | 49256 | 1/4 |
| `hashmap_sip` | `rust-native` | 422.0 | 0.38 | 0.03 | 99% | 104.10 | 34924 | 1/9 |
| `hashmap_sip` | `rust-checked-native` | 434.4 | 0.38 | 0.03 | 99% | 104.26 | 34923 | 1/6 |
| `hashmap_sip` | `blood-opt3-lto` | 513.3 | 0.47 | 0.03 | 99% | 107.95 | 27312 | 1/6 |
| `csv_scan` | `rust-native` | 93.9 | 0.06 | 0.02 | 98% | 65.99 | 16492 | 1/1 |
| `csv_scan` | `rust-checked-native` | 117.9 | 0.08 | 0.02 | 99% | 65.98 | 16494 | 1/3 |
| `csv_scan` | `blood-opt3-lto` | 106.8 | 0.07 | 0.02 | 99% | 65.52 | 16484 | 1/2 |
| `csv_scan` | `odin-native` | 105.1 | 0.07 | 0.02 | 99% | 65.92 | 16498 | 1/2 |

## 4. `csv_scan` Breakdown: File I/O vs Parsing (ms)

| Variant | File Read (ms) | Parse (ms) | Total Internal (ms) | Peak RSS (MiB) |
|---|---:|---:|---:|---:|
| `rust-default` | 23.7 | 68.5 | 91.5 | 66.06 |
| `rust-checked-native` | 23.8 | 87.9 | 112.9 | 65.98 |
| `rust-native` | 23.0 | 65.6 | 88.9 | 65.99 |
| `blood-default` | 24.5 | 78.0 | 102.3 | 65.52 |
| `blood-opt3-lto` | 24.1 | 81.0 | 105.0 | 65.52 |
| `odin-default` | 22.8 | 73.4 | 95.4 | 65.84 |
| `odin-native` | 26.0 | 75.3 | 99.8 | 65.92 |
| `odin-nobounds` | 26.1 | 72.1 | 98.6 | 65.91 |

## 5. Multi-Threaded Scaling (`par_mandelbrot`, 4000x4000, max_iter=256)

| Threads | Variant | Internal (ms) | Speedup vs 1T | CPU % | Max RSS (MiB) |
|---:|---|---:|---:|---:|---:|
| 1 | `rust-native` | 1920.9 | 1.00x | 99% | 16.93 |
| 1 | `rust-checked-native` | 1897.2 | 1.00x | 99% | 17.21 |
| 1 | `blood-opt3-lto` | 1932.8 | 1.00x | 99% | 16.92 |
| 1 | `blood-default` | 1927.3 | 1.00x | 99% | 17.04 |
| 1 | `odin-native` | 1863.0 | 1.00x | 99% | 16.75 |
| 1 | `odin-nobounds` | 1898.1 | 1.00x | 99% | 16.96 |
| 4 | `rust-native` | 519.6 | 3.70x | 396% | 17.28 |
| 4 | `rust-checked-native` | 533.5 | 3.56x | 396% | 17.04 |
| 4 | `blood-opt3-lto` | 531.7 | 3.63x | 392% | 17.61 |
| 4 | `blood-default` | 523.2 | 3.68x | 392% | 17.67 |
| 4 | `odin-native` | 515.4 | 3.61x | 396% | 17.12 |
| 4 | `odin-nobounds` | 516.6 | 3.67x | 396% | 17.11 |
| 8 | `rust-native` | 303.7 | 6.33x | 779% | 17.16 |
| 8 | `rust-checked-native` | 309.3 | 6.13x | 781% | 17.26 |
| 8 | `blood-opt3-lto` | 313.8 | 6.16x | 759% | 18.04 |
| 8 | `blood-default` | 309.3 | 6.23x | 768% | 17.84 |
| 8 | `odin-native` | 302.5 | 6.16x | 781% | 17.18 |
| 8 | `odin-nobounds` | 300.5 | 6.32x | 785% | 17.07 |
| 12 | `rust-native` | 221.4 | 8.68x | 1050% | 17.03 |
| 12 | `rust-checked-native` | 225.2 | 8.42x | 1062% | 16.98 |
| 12 | `blood-opt3-lto` | 219.6 | 8.80x | 1068% | 18.23 |
| 12 | `blood-default` | 225.7 | 8.54x | 1033% | 18.17 |
| 12 | `odin-native` | 221.0 | 8.43x | 1059% | 16.95 |
| 12 | `odin-nobounds` | 227.7 | 8.33x | 1008% | 17.10 |

## 6. Cold Compile Time (ms) & Binary Size (KiB)

> Blood column shows true cold builds in a fresh temp workspace with `BLOOD_OBJ_CACHE=0` (warm-store cached relink time shown in parentheses). `rustc` uses `RUSTC_WRAPPER=""` (`--edition 2024 -C opt-level=3`). `odin` compiles imported `core:*` packages from source on every `-file -o:speed` invocation.

| Benchmark | Rust Cold | Blood Cold (warm) | Odin Cold | Rust (raw/strip) | Blood (raw/strip) | Odin (raw/strip) |
|---|---:|---:|---:|---:|---:|---:|
| `nbody` | 206.2 | 765.4 (5.5) | 2838.9 | 559/380 | 206/206 | 282/262 |
| `sieve` | 157.9 | 721.7 (6.8) | 2792.9 | 525/351 | 194/194 | 282/262 |
| `matmul` | 188.3 | 875.0 (5.9) | 2811.9 | 555/376 | 202/202 | 282/262 |
| `radix_sort` | 185.5 | 1237.7 (7.9) | 2802.8 | 526/352 | 198/198 | 282/262 |
| `binary_trees` | 172.9 | 959.6 (7.2) | 2758.6 | 527/352 | 194/194 | 282/262 |
| `hashmap_bench` | 276.5 | 1849.8 (7.1) | 2924.8 | 530/354 | 150/150 | 286/266 |
| `hashmap_secure` | 356.0 | 1082.2 (5.6) | — | 542/362 | 218/218 | — |
| `csv_scan` | 182.6 | 1847.7 (7.5) | 2875.4 | 533/356 | 150/150 | 299/278 |
| `par_mandelbrot` | 355.8 | 3244.1 (5.7) | 2855.9 | 581/385 | 430/430 | 297/275 |

## 7. Verified Reference Checksums

| Benchmark | Checksum |
|---|---|
| `nbody` | `-0.169075164,-0.169031665` |
| `sieve` | `3001134:72619548630277` |
| `matmul` | `262126.173304` |
| `radix_sort` | `1:8950350506150917927` |
| `binary_trees` | `14985902` |
| `hashmap_fast` | `2000000:1000000:1000000:1999999000000` |
| `hashmap_sip` | `2000000:1000000:1000000:1999999000000` |
| `csv_scan` | `2500000:407679213180:999999:1843254` |
| `par_mandelbrot` | `67573485` |

## 8. Geometric Mean Relative Speed (Tuned Profiles, lower is faster)

Normalized per benchmark to the fastest of the 4 bounds-checked tuned profiles = `1.00x`. Shown **both** with and without `hashmap_fast` (because stdlib hash map design dominates the aggregate):

| Variant | All 7 Benchmarks | Excluding `hashmap_fast` (6) |
|---|---:|---:|
| `rust-native` | **1.036x** | **1.040x** |
| `rust-checked-native` | **1.101x** | **1.118x** |
| `blood-opt3-lto` | **1.124x** | **1.046x** |
| `odin-native` | **1.253x** | **1.107x** |
