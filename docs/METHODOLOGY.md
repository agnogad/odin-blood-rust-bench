# Methodology & Fairness Notes

This benchmark compares **Odin**, **Blood**, and **Rust** running **identical algorithms with verified exact checksum parity** on the same Linux machine.

## Fairness Principles

1. **Same Algorithm, Zero External Dependencies**: Every benchmark implements the exact same algorithm using only each language's standard library (`std` in Rust, `std` in Blood, `core:*` in Odin). No SIMD intrinsics, no custom allocators, no unsafe blocks in Rust.
2. **Exact Checksum Verification**: Every single measured run must match a reference checksum (exact integer equality, or `1e-6` relative / `1e-3` absolute tolerance for dense `matmul` floating-point summation). The harness fails with exit code 1 on any mismatch.
3. **Interleaved Randomized Rounds**: Instead of running all repetitions of one language consecutively (which biases results under laptop thermal throttling or turbo-boost shifts), each round shuffles all variants and runs them interleaved after a discarded warmup run.
4. **Dual-Clock Timing**: Each run records both:
   - **Internal monotonic kernel time** (`std::time::Instant` in Rust, `std.perf.now_ns()` in Blood, `core:time.tick_now()` in Odin)
   - **Full process wall clock, CPU user/sys time, CPU %, peak RSS (RAM), page faults, and context switches** via GNU `time -v`.
5. **No Naive ISA Mismatch**: We inspected compiled assembly (`objdump -d`) and discovered that out-of-the-box release builds do **not** target the same x86-64 microarchitecture:
   - Rust default (`--release`) targets generic **`x86-64`** (SSE2).
   - Odin default (`-o:speed`) targets generic **`x86-64`** unless `-microarch:native` is passed.
   - Blood default (`--release`) targets **`x86-64-v3`** (AVX2, verified in emitted LLVM IR: `"target-cpu"="x86-64-v3"`, `"frame-pointer"="non-leaf"`).
   Therefore, we report **both** out-of-the-box default release builds **and** tuned native profiles (`-C target-cpu=native` / `-microarch:native` / `--opt 3 --lto thin`).

## Compiler Profiles Compared

| Variant ID | Language | Optimization | Integer Overflow Checks | Bounds Checks | Target CPU |
|---|---|---|---|---|---|
| `rust-default` | Rust | `opt-level=3` | OFF | ON | generic `x86-64` |
| `rust-checked-native` | Rust | `opt-level=3` | **ON** | ON | `native` |
| `rust-native` | Rust | `opt-level=3` | OFF | ON | `native` |
| `blood-default` | Blood | `--release` | **ON**\* | ON | `x86-64-v3` |
| `blood-opt3-lto` | Blood | `--release --opt 3 --lto thin` | **ON**\* | ON | `x86-64-v3` |
| `odin-default` | Odin | `-o:speed` | OFF | ON | generic `x86-64` |
| `odin-native` | Odin | `-o:speed` | OFF | ON | `native` |
| `odin-nobounds` | Odin | `-o:speed` | OFF | **OFF** | `native` |

\* Blood keeps overflow trapping enabled in `--release` builds. Functions whose mathematical specification requires 64-bit modular wraparound (`splitmix64`, `radix_sort`, `hashmap` checksum accumulation, `csv_scan` hash) explicitly opt into wrapping arithmetic via `@overflow(wrap)` in Blood and `.wrapping_add`/`.wrapping_mul` in Rust. Odin unsigned integer arithmetic wraps by default.

## Hash Map Fairness (`hashmap_fast` vs `hashmap_sip`)

Comparing Rust's default `std::collections::HashMap` (which uses **SipHash-1-3**, a keyed DoS-resistant pseudorandom function) directly against an unseeded fast hash map is a classic unfair benchmark. We split it into two explicit tests:

- **`hashmap_fast`** (non-cryptographic): Rust `HashMap<_, _, FxHasher>` vs Blood `std.Map` vs Odin built-in `map[u64]u64`.
- **`hashmap_sip`** (DoS-resistant SipHash): Rust default `std::collections::HashMap` vs Blood `std.SecureMap` (Odin `core` does not ship a keyed SipHash map).

## Benchmarks

1. **`nbody`** (`20,000,000` steps): 5-body orbital simulation — FP64 throughput, `sqrt`, register pressure.
2. **`sieve`** (`limit = 50,000,000`): Byte-array Sieve of Eratosthenes — integer loops, branch prediction, ~50 MiB memory sweep.
3. **`matmul`** (`1024 x 1024` `f64`, `i-k-j`): Dense matrix multiplication — cache locality, auto-vectorization, bounds checks, ~24 MiB working set.
4. **`radix_sort`** (`16,000,000` `u64` keys): 8-pass LSD 8-bit radix sort — memory bandwidth, scatter/gather, ~256 MiB working set.
5. **`binary_trees`** (`max_depth = 16`): Recursive allocation/deallocation churn — default heap allocator speed, recursion, drop/free overhead, peak RSS. Every implementation uses an unboxed/null empty leaf (`Option<Box<Tree>>` in Rust, `nil` pointer in Odin, unboxed `Tree.Empty` variant in Blood) so all three allocate the **exact same number of heap nodes**.
6. **`hashmap_fast` & `hashmap_sip`** (`2,000,000` keys): Insert, 50% hit / 50% miss lookup, delete half.
7. **`csv_scan`** (`2,500,000` rows, ~64 MiB ASCII CSV): Whole-file read + handwritten zero-allocation byte parser (separate `IO_NS` and `PARSE_NS` timers reported).
8. **`par_mandelbrot`** (`4000 x 4000`, `max_iter = 256`, `1/4/8/12` threads): Parallel 16-row dynamic work distribution (avoids Mandelbrot equator load imbalance) using `std::thread::scope` + safe `Mutex` chunk iterator (Rust), `std.tasks.PoolTasks` + `par_for_chunks_mut` (Blood), and `core:thread` + atomic chunk counter (Odin).

## Limitations

- Single consumer hybrid x86-64 CPU (`Intel Core i5-13420H`: 4 P-cores / 8 threads + 4 E-cores / 4 threads, 12 logical CPUs). Scaling past 8 threads engages efficiency cores.
- Blood is `0.0.20` (pre-1.0, rapidly evolving); Odin is `dev-2026-12`; Rust is `1.99.1`. Results are a snapshot of these exact versions.
- Compile-time comparisons are inherently asymmetric due to stdlib architectures: Blood uses a precompiled `std-store`, `rustc` links its prebuilt `std`, and `odin` compiles imported `core:*` packages from source on each invocation.
- Peak RSS reflects the default allocator behavior and any runtime/thread-pool startup overhead on Linux (`glibc`).
