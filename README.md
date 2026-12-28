# Odin vs Blood vs Rust Benchmark

A fair, reproducible, checksum-verified benchmark comparing **Odin**, **Blood**, and **Rust** across **execution speed**, **CPU utilization & multi-core scaling**, **peak memory (RSS)**, **page faults**, **safety-check overhead**, **cold/warm compile time**, and **binary size**.

Every benchmark uses **identical algorithms**, **zero external dependencies**, and **strict checksum parity** across all three languages and compiler profiles.

> **TL;DR — Tuned Bounds-Checked Profiles (Geometric Mean, lower is faster)**
>
> | Profile | Overflow Checks | All 7 Common Benchmarks | Excluding `hashmap_fast` (6) |
> |---|---|---:|---:|
> | **`rust-native`** (`rustc -C opt-level=3 -C target-cpu=native`) | OFF | **1.036x** | **1.040x** |
> | **`blood-opt3-lto`** (`blood --release --opt 3 --lto thin`) | **ON**\* | **1.124x** | **1.046x** |
> | **`odin-native`** (`odin -o:speed -microarch:native`) | OFF | **1.253x** | **1.107x** |
> | **`rust-checked-native`** (`rustc -C overflow-checks=yes -C target-cpu=native`) | **ON** | **1.101x** | **1.118x** |
>
> \* Blood keeps overflow trapping enabled in `--release` builds (only explicit `@overflow(wrap)` functions wrap).

---

## Key Fairness Findings

Before interpreting raw numbers, three discoveries from inspecting generated assembly and runtime behavior shaped this benchmark:

1. **Out-of-the-Box ISA Mismatch**: Inspecting LLVM IR and `objdump -d` showed that Blood `--release` targets **`x86-64-v3`** (AVX2, `"frame-pointer"="non-leaf"`) by default, while both Rust (`--release`) and Odin (`-o:speed`) default to generic **`x86-64`** (SSE2). Naive default-flag comparisons mistakenly credit Blood with a ~1.3x lead on `matmul` solely due to AVX2 vs SSE2. This repo reports **both** default release flags and matched native/AVX2 builds.
2. **Hash Map Security Parity**: Comparing Rust's default DoS-resistant **SipHash-1-3** `std::collections::HashMap` against an unseeded map is unfair. We split hashing into two benchmarks:
   - `hashmap_fast`: Rust `HashMap<_, _, FxHasher>` vs Blood `std.Map` vs Odin built-in `map[u64]u64`.
   - `hashmap_sip`: Rust default `std::collections::HashMap` vs Blood `std.SecureMap` (Odin `core` has no SipHash map).
3. **Allocation & Load-Balance Parity**:
   - In `binary_trees`, every implementation uses an unboxed/null empty leaf (`Option<Box<Tree>>` in Rust, `nil` in Odin, unboxed `Tree.Empty` in Blood) so all three allocate the exact same number of heap nodes.
   - In `par_mandelbrot`, all three use **dynamic 16-row work chunks** instead of static thread splits, preventing Mandelbrot equator stragglers and pushing CPU utilization past **1000%** on 12 logical threads.
4. **Warm vs True Cold Blood Compiles**: Blood keeps a `.blood/` store cache in the workspace (`5.5–7.9 ms` cached relink). Cold compile measurements run inside a fresh temp workspace with `BLOOD_OBJ_CACHE=0` (`722–3244 ms`).

See [docs/METHODOLOGY.md](docs/METHODOLOGY.md) for full details and limitations.

---

## Environment

- **CPU**: 13th Gen Intel Core i5-13420H (4 P-cores / 8 HT + 4 E-cores / 4 T = **12 logical CPUs**, 12 MiB L3 cache)
- **RAM**: 15 GiB DDR (no swap pressure)
- **OS / Kernel**: NixOS Linux `7.3.9` x86_64
- **Compilers**:
  - **Rust**: `rustc 1.99.1` (`58cf8f9c3 2026-10-13`), `cargo 1.99.0`
  - **Blood**: `blood 0.0.20` (`#46d1449e`, store vintage `#c0ae8ad1`)
  - **Odin**: `dev-2026-12-nightly:0cb00f8`
- **Measurement**: 5 interleaved randomized rounds + 1 discarded warmup per variant (`par_mandelbrot`: 3 interleaved rounds per thread count). Zero checksum mismatches across all runs.

---

## Charts

### Execution Speed (Tuned Native / Opt3+LTO Profiles)
![Normalized speed tuned](results/charts/speed_normalized_native.svg)

### Execution Speed (Out-of-the-Box Default Release Flags)
![Normalized speed default](results/charts/speed_normalized_default.svg)

### Peak Memory Usage (Max RSS, MiB)
![Peak memory RSS](results/charts/memory_rss.svg)

### Multi-Threaded Scaling (`par_mandelbrot`, 1T–12T)
![Parallel Mandelbrot scaling](results/charts/mandelbrot_scaling.svg)

### Cold Compile Time & Stripped Binary Size
![Cold compile time](results/charts/compile_time.svg)
![Stripped binary size](results/charts/binary_size.svg)

---

## Detailed Results

### 1. Tuned Profiles — Median Internal Kernel Time (ms, lower is faster)

| Benchmark | `rust-native` | `rust-checked-native` | `blood-opt3-lto` | `odin-native` | `odin-nobounds`\* |
|---|---:|---:|---:|---:|---:|
| `nbody` (20M) | 876.4 ±3.00 (1.00x) | 876.5 ±3.86 (1.00x) | **874.8 ±2.33 (1.00x)** | 886.6 ±6.72 (1.01x) | 885.2 ±3.35 (1.01x) |
| `sieve` (50M) | 308.6 ±8.16 (1.09x) | 330.5 ±20.7 (1.17x) | **282.4 ±9.67 (1.00x)** | 342.5 ±33.5 (1.21x) | 314.4 ±3.63 (1.11x) |
| `matmul` (1024²) | 273.8 ±8.36 (1.01x) | 283.2 ±13.2 (1.05x) | **270.9 ±4.89 (1.00x)** | 286.3 ±28.2 (1.06x) | 274.9 ±5.05 (1.01x) |
| `radix_sort` (16M) | **359.0 ±14.2 (1.00x)** | 398.3 ±2.78 (1.11x) | 399.3 ±90.8 (1.11x) | 361.9 ±7.51 (1.01x) | 369.3 ±34.6 (1.03x) |
| `binary_trees` (16) | 385.1 ±3.81 (1.14x) | 382.6 ±3.67 (1.13x) | **337.5 ±5.54 (1.00x)** | 423.0 ±4.86 (1.25x) | 422.1 ±4.74 (1.25x) |
| `hashmap_fast` (2M) | 185.0 ±7.56 (1.01x) | **182.3 ±14.5 (1.00x)** | 313.8 ±37.2 (1.72x) | 479.1 ±22.3 (2.63x) | 473.8 ±12.5 (2.60x) |
| `hashmap_sip` (2M) | **416.2 ±21.8 (1.00x)** | 428.7 ±65.1 (1.03x) | 510.7 ±64.7 (1.23x) | — | — |
| `csv_scan` (2.5M) | **88.9 ±2.97 (1.00x)** | 112.9 ±1.93 (1.27x) | 105.0 ±0.49 (1.18x) | 99.8 ±2.48 (1.12x) | 98.6 ±1.41 (1.11x) |

\* `odin-nobounds` disables bounds checks (`-no-bounds-check`) and is shown for reference only. Ratios are normalized against the fastest of the 4 bounds-checked profiles. Full IQR, mean, stdev, page-fault, context-switch, and I/O vs parse breakdowns live in [results/summary.md](results/summary.md) and [results/raw.json](results/raw.json).

### 2. Notable Highlights

- **Compute & Tight Loops (`nbody`, `sieve`, `matmul`, `radix_sort`)**: All three LLVM-backed languages are remarkably close. Blood (`opt3-lto`, with overflow checks ON) slightly leads `sieve` (282.4 ms) and `matmul` (270.9 ms), ties `nbody` (874.8 ms vs Rust 876.4 ms), and trails only slightly on `radix_sort` (373.0 ms default / 399.3 ms opt3-lto vs Rust 359.0 ms and Odin 361.9 ms).
- **SSE2 vs AVX2 Surprise on `nbody`**: `rust-default` (generic `x86-64` SSE2) ran `nbody` in **705.6 ms**, ~24% faster than every AVX2/`native` build (875–887 ms), likely due to scalar/vector transition overhead on the fixed 5-body inner loop.
- **Heap Churn (`binary_trees`)**: Blood finished fastest (**337.5 ms**, `0.00s` sys, 3,158 minor faults, 13.50 MiB RSS), followed by Rust (**385.1 ms**, `0.04s` sys, 41,564 minor faults, **lowest RSS at 10.04 MiB**) and Odin (**423.0 ms**, `0.00s` sys, 3,167 minor faults, 13.99 MiB RSS).
- **Hash Maps (`hashmap_fast` & `hashmap_sip`)**: Rust's HashBrown SwissTable dominates `hashmap_fast` (**182–185 ms**), 1.72x faster than Blood `std.Map` (313.8 ms, **lowest RSS at 91.4 MiB** vs Rust 104.1 MiB and Odin 146.1 MiB) and 2.63x faster than Odin `map[u64]u64` (479.1 ms). With SipHash, Rust (`416.2 ms`) is 1.23x faster than Blood `std.SecureMap` (`510.7 ms`).
- **CSV Byte Parsing (`csv_scan`, 64 MiB)**: File read times are ~23–26 ms across all three. Parse time is fastest in Rust `native` (**65.6 ms**), followed by Odin `native` (**75.3 ms**), Blood `default`/`opt3-lto` (**78.0–81.0 ms**), and Rust `checked-native` (**87.9 ms** — showing overflow checks add +34% in tight decimal-digit accumulation loops).
- **Multi-Core Scaling (`par_mandelbrot`, 4000×4000)**: Virtual **three-way dead heat** across 1T, 4T, 8T, and 12T. At 12T: Blood `opt3-lto` **219.6 ms (8.80x speedup, 1068% CPU)**, Odin `native` **221.0 ms (8.43x, 1059% CPU)**, Rust `native` **221.4 ms (8.68x, 1050% CPU)**.
- **Peak Memory (Max RSS)**: Blood uses slightly less baseline RSS (~0.4–0.5 MiB less) on nearly every array/compute benchmark (`nbody`: 1.64 MiB vs 2.06–2.08 MiB) and the lowest RSS on `hashmap_fast` (91.4 MiB). Rust uses the lowest RSS on `binary_trees` (10.04 MiB) and `hashmap_sip` (104.1 MiB).
- **Compile Time & Binary Size**:
  - **Cold compile time**: Rust (`rustc`, 158–356 ms) < Blood (true cold fresh workspace, 722–1850 ms; 3244 ms when pulling in `PoolTasks`) < Odin (`-file -o:speed`, 2759–2925 ms, compiling `core:*` from source each build). Warm-store Blood relinks in **5.5–7.9 ms**.
  - **Stripped binary size**: Blood produces the smallest binaries on 8 of 9 benchmarks (**150–218 KiB**; 430 KiB on `par_mandelbrot` due to `PoolTasks`), followed by Odin (**262–278 KiB**) and Rust (**351–385 KiB**).

---

## Reproducing Locally

Requirements: `rustc`/`cargo`, `blood`, `odin`, `python3`, GNU `time` (at `/run/current-system/sw/bin/time` or adjust `TIME_BIN` in `scripts/run_benchmarks.py`), and `strip`.

```bash
python3 scripts/gen_data.py        # generates deterministic 2.5M-row data/records.csv (64 MiB)
bash scripts/build_all.sh          # compiles all 8 variants across Rust, Blood, and Odin
python3 scripts/run_benchmarks.py  # runs interleaved suite + verifies all checksums
python3 scripts/measure_build.py   # measures true-cold compile times & raw/stripped sizes
python3 scripts/generate_report.py # writes results/summary.md
python3 scripts/plot_charts.py     # generates SVG charts under results/charts/
```

## License

MIT — see [LICENSE](LICENSE).
