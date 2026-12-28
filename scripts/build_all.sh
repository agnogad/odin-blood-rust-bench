#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

mkdir -p \
  build/rust-default build/rust-checked-native build/rust-native \
  build/blood-default build/blood-opt3-lto \
  build/odin-default build/odin-native build/odin-nobounds

RUST_BINS=(nbody sieve matmul radix_sort binary_trees hashmap_bench hashmap_fx csv_scan par_mandelbrot)
BLOOD_BINS=(nbody sieve matmul radix_sort binary_trees hashmap_bench hashmap_secure csv_scan par_mandelbrot)
ODIN_BINS=(nbody sieve matmul radix_sort binary_trees hashmap_bench csv_scan par_mandelbrot)

echo "=== Building Rust variants ==="
cargo build --manifest-path benchmarks/rust/Cargo.toml --release
cp benchmarks/rust/target/release/{nbody,sieve,matmul,radix_sort,binary_trees,hashmap_bench,hashmap_fx,csv_scan,par_mandelbrot} build/rust-default/

RUSTFLAGS="-C target-cpu=native" cargo build --manifest-path benchmarks/rust/Cargo.toml --profile release-checked
cp benchmarks/rust/target/release-checked/{nbody,sieve,matmul,radix_sort,binary_trees,hashmap_bench,hashmap_fx,csv_scan,par_mandelbrot} build/rust-checked-native/

RUSTFLAGS="-C target-cpu=native" cargo build --manifest-path benchmarks/rust/Cargo.toml --release
cp benchmarks/rust/target/release/{nbody,sieve,matmul,radix_sort,binary_trees,hashmap_bench,hashmap_fx,csv_scan,par_mandelbrot} build/rust-native/

echo "=== Building Blood variants ==="
(
  cd benchmarks/blood
  for b in "${BLOOD_BINS[@]}"; do
    blood build "obrb.${b}.main" --release -o "../../build/blood-default/${b}"
    blood build "obrb.${b}.main" --release --opt 3 --lto thin -o "../../build/blood-opt3-lto/${b}"
  done
)

echo "=== Building Odin variants ==="
for b in "${ODIN_BINS[@]}"; do
  odin build "benchmarks/odin/${b}.odin" -file -o:speed -out:"build/odin-default/${b}"
  odin build "benchmarks/odin/${b}.odin" -file -o:speed -microarch:native -out:"build/odin-native/${b}"
  odin build "benchmarks/odin/${b}.odin" -file -o:speed -microarch:native -no-bounds-check -out:"build/odin-nobounds/${b}"
done

echo "=== All variants built under $ROOT/build/ ==="
