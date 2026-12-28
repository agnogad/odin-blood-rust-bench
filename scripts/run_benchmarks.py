#!/usr/bin/env python3
"""Fair, interleaved benchmark harness for Odin vs Blood vs Rust.

Captures wall time, internal kernel time, user/sys CPU, CPU %, peak RSS (RAM),
page faults, context switches, and verifies exact checksum parity on every run.
"""

from __future__ import annotations

import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
DATA_CSV = ROOT / "data" / "records.csv"
TIME_BIN = "/run/current-system/sw/bin/time"


@dataclass(frozen=True)
class BenchSpec:
    name: str
    args: tuple[str, ...]
    checksum_kind: str = "exact"  # "exact" or "float"
    float_tol: float = 1e-4


BENCHMARKS: list[BenchSpec] = [
    BenchSpec("nbody", ("20000000",), "exact"),
    BenchSpec("sieve", ("50000000",), "exact"),
    BenchSpec("matmul", ("1024",), "float", 1e-3),
    BenchSpec("radix_sort", ("16000000",), "exact"),
    BenchSpec("binary_trees", ("16",), "exact"),
    BenchSpec("hashmap_fast", ("2000000",), "exact"),
    BenchSpec("hashmap_sip", ("2000000",), "exact"),
    BenchSpec("csv_scan", (str(DATA_CSV),), "exact"),
]

MANDELBROT_SIZE = "4000"
MANDELBROT_THREADS = [1, 4, 8, 12]

# (variant_id, lang, profile_label, safety_notes, binary_map_fn)
VARIANTS: list[tuple[str, str, str, str]] = [
    ("rust-default", "rust", "default", "opt=3, overflow=OFF, bounds=ON, cpu=x86-64"),
    ("rust-checked-native", "rust", "checked-native", "opt=3, overflow=ON, bounds=ON, cpu=native"),
    ("rust-native", "rust", "native", "opt=3, overflow=OFF, bounds=ON, cpu=native"),
    ("blood-default", "blood", "default", "release, overflow=ON*, bounds=ON, cpu=default"),
    ("blood-opt3-lto", "blood", "opt3-lto", "opt=3, lto=thin, overflow=ON*, bounds=ON"),
    ("odin-default", "odin", "default", "o:speed, overflow=OFF, bounds=ON, cpu=x86-64"),
    ("odin-native", "odin", "native", "o:speed, overflow=OFF, bounds=ON, cpu=native"),
    ("odin-nobounds", "odin", "nobounds-native", "o:speed, overflow=OFF, bounds=OFF, cpu=native"),
]


def binary_path(variant: str, bench: str) -> Path | None:
    if bench == "hashmap_fast":
        exe_name = {
            "rust": "hashmap_fx",
            "blood": "hashmap_bench",
            "odin": "hashmap_bench",
        }[variant.split("-")[0]]
    elif bench == "hashmap_sip":
        if variant.startswith("odin"):
            return None  # Odin stdlib map is non-cryptographic; no SipHash map in core
        exe_name = {
            "rust": "hashmap_bench",
            "blood": "hashmap_secure",
        }[variant.split("-")[0]]
    else:
        exe_name = bench

    p = BUILD / variant / exe_name
    return p if p.exists() else None


TIME_RE_MAP = {
    "user_s": re.compile(r"User time \(seconds\):\s*([0-9.]+)"),
    "sys_s": re.compile(r"System time \(seconds\):\s*([0-9.]+)"),
    "cpu_pct": re.compile(r"Percent of CPU this job got:\s*([0-9]+)%"),
    "wall_str": re.compile(r"Elapsed \(wall clock\) time.*?:\s*([0-9:.]+)"),
    "max_rss_kb": re.compile(r"Maximum resident set size \(kbytes\):\s*([0-9]+)"),
    "major_faults": re.compile(r"Major \(requiring I/O\) page faults:\s*([0-9]+)"),
    "minor_faults": re.compile(r"Minor \(reclaiming a frame\) page faults:\s*([0-9]+)"),
    "vol_ctx": re.compile(r"Voluntary context switches:\s*([0-9]+)"),
    "invol_ctx": re.compile(r"Involuntary context switches:\s*([0-9]+)"),
}


def parse_wall_str(s: str) -> float:
    parts = s.split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60.0 + float(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
    return float(s)


def parse_output_kv(line: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for tok in line.strip().split():
        if "=" in tok:
            k, v = tok.split("=", 1)
            out[k] = v
    return out


def run_once(exe: Path, args: tuple[str, ...], env_extra: dict[str, str] | None = None) -> dict[str, Any]:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    t0 = time.perf_counter_ns()
    proc = subprocess.run(
        [TIME_BIN, "-v", str(exe), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        check=True,
    )
    t1 = time.perf_counter_ns()
    wall_ms = (t1 - t0) / 1e6

    stdout_lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("BENCH=")]
    if not stdout_lines:
        raise RuntimeError(f"Missing BENCH= line from {exe} {args}: stdout={proc.stdout!r} stderr={proc.stderr!r}")
    kv = parse_output_kv(stdout_lines[-1])

    metrics: dict[str, Any] = {
        "wall_ms": wall_ms,
        "internal_ms": int(kv["INTERNAL_NS"]) / 1e6 if "INTERNAL_NS" in kv else wall_ms,
        "checksum": kv.get("CHECKSUM", ""),
    }
    if "IO_NS" in kv:
        metrics["io_ms"] = int(kv["IO_NS"]) / 1e6
    if "PARSE_NS" in kv:
        metrics["parse_ms"] = int(kv["PARSE_NS"]) / 1e6

    stderr = proc.stderr
    for key, rx in TIME_RE_MAP.items():
        m = rx.search(stderr)
        if m:
            val = m.group(1)
            if key == "wall_str":
                metrics["time_wall_ms"] = parse_wall_str(val) * 1000.0
            elif key in ("user_s", "sys_s"):
                metrics[key] = float(val)
            else:
                metrics[key] = int(val)
    return metrics


def checksums_match(a: str, b: str, spec: BenchSpec) -> bool:
    if spec.checksum_kind == "exact":
        return a == b
    # Float comparison (comma-separated floats)
    pa = [float(x) for x in a.split(",")]
    pb = [float(x) for x in b.split(",")]
    if len(pa) != len(pb):
        return False
    return all(math.isclose(x, y, rel_tol=1e-6, abs_tol=spec.float_tol) for x, y in zip(pa, pb))


def summarize(values: list[float]) -> dict[str, float]:
    sv = sorted(values)
    n = len(sv)
    q1 = sv[n // 4]
    q3 = sv[(3 * n) // 4]
    return {
        "n": n,
        "median": statistics.median(sv),
        "mean": statistics.mean(sv),
        "stdev": statistics.stdev(sv) if n > 1 else 0.0,
        "min": sv[0],
        "max": sv[-1],
        "iqr": q3 - q1,
    }


def main() -> None:
    runs = int(os.environ.get("OBRB_RUNS", "5"))
    rng = random.Random(20261228)
    raw_results: dict[str, dict[str, list[dict[str, Any]]]] = {}
    ref_checksums: dict[str, str] = {}
    mismatches: list[str] = []

    print(f"=== Running main suite ({runs} interleaved rounds + 1 warmup) ===")
    for spec in BENCHMARKS:
        avail: list[tuple[str, Path]] = []
        for variant, _, _, _ in VARIANTS:
            p = binary_path(variant, spec.name)
            if p is not None:
                avail.append((variant, p))
        if not avail:
            print(f"[SKIP] {spec.name}: no binaries found")
            continue

        raw_results[spec.name] = {v: [] for v, _ in avail}
        print(f"\n--- {spec.name} {list(spec.args)} ({len(avail)} variants) ---")

        # Warmup (discarded)
        for variant, exe in avail:
            w = run_once(exe, spec.args)
            if spec.name not in ref_checksums:
                ref_checksums[spec.name] = w["checksum"]
            elif not checksums_match(ref_checksums[spec.name], w["checksum"], spec):
                msg = f"MISMATCH in {spec.name}/{variant}: expected {ref_checksums[spec.name]}, got {w['checksum']}"
                print("  [ERROR]", msg)
                mismatches.append(msg)

        # Interleaved measured rounds
        for r in range(runs):
            order = list(avail)
            rng.shuffle(order)
            for variant, exe in order:
                m = run_once(exe, spec.args)
                if not checksums_match(ref_checksums[spec.name], m["checksum"], spec):
                    msg = f"MISMATCH round {r} {spec.name}/{variant}: {m['checksum']}"
                    mismatches.append(msg)
                raw_results[spec.name][variant].append(m)
            sys.stdout.write(f"  round {r + 1}/{runs} done\n")
            sys.stdout.flush()

        for variant, _ in avail:
            recs = raw_results[spec.name][variant]
            med_int = statistics.median(x["internal_ms"] for x in recs)
            med_wall = statistics.median(x["wall_ms"] for x in recs)
            med_rss = statistics.median(x["max_rss_kb"] for x in recs) / 1024.0
            med_cpu = statistics.median(x["cpu_pct"] for x in recs)
            print(f"  {variant:22s} internal={med_int:8.2f} ms  wall={med_wall:8.2f} ms  rss={med_rss:6.2f} MiB  cpu={med_cpu:4.0f}%")

    # Multi-threaded scaling benchmark: par_mandelbrot
    mt_runs = int(os.environ.get("OBRB_MT_RUNS", "3"))
    mt_results: dict[str, dict[str, list[dict[str, Any]]]] = {}
    mt_spec = BenchSpec("par_mandelbrot", (MANDELBROT_SIZE,), "exact")
    print(f"\n=== Running par_mandelbrot scaling ({MANDELBROT_SIZE}x{MANDELBROT_SIZE}, threads={MANDELBROT_THREADS}, {mt_runs} rounds) ===")
    mt_variants = ["rust-native", "rust-checked-native", "blood-default", "blood-opt3-lto", "odin-native", "odin-nobounds"]
    for t in MANDELBROT_THREADS:
        key = f"t{t}"
        mt_results[key] = {}
        avail_mt: list[tuple[str, Path]] = []
        for v in mt_variants:
            p = binary_path(v, "par_mandelbrot")
            if p is not None:
                avail_mt.append((v, p))
                mt_results[key][v] = []
        # Warmup
        for v, exe in avail_mt:
            env_extra = {"BLOOD_THREADS": str(t)} if v.startswith("blood") else None
            w = run_once(exe, (MANDELBROT_SIZE, str(t)), env_extra=env_extra)
            if "par_mandelbrot" not in ref_checksums:
                ref_checksums["par_mandelbrot"] = w["checksum"]
            elif w["checksum"] != ref_checksums["par_mandelbrot"]:
                mismatches.append(f"MISMATCH par_mandelbrot/{key}/{v}: {w['checksum']}")
        for r in range(mt_runs):
            order = list(avail_mt)
            rng.shuffle(order)
            for v, exe in order:
                env_extra = {"BLOOD_THREADS": str(t)} if v.startswith("blood") else None
                m = run_once(exe, (MANDELBROT_SIZE, str(t)), env_extra=env_extra)
                if m["checksum"] != ref_checksums["par_mandelbrot"]:
                    mismatches.append(f"MISMATCH par_mandelbrot/{key}/{v}: {m['checksum']}")
                mt_results[key][v].append(m)
        print(f"\n  threads={t}:")
        for v, _ in avail_mt:
            recs = mt_results[key][v]
            med_int = statistics.median(x["internal_ms"] for x in recs)
            med_rss = statistics.median(x["max_rss_kb"] for x in recs) / 1024.0
            med_cpu = statistics.median(x["cpu_pct"] for x in recs)
            print(f"    {v:22s} internal={med_int:8.2f} ms  rss={med_rss:6.2f} MiB  cpu={med_cpu:5.0f}%")

    # Save raw + summary JSON
    out_dir = ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_doc = {
        "meta": {
            "runs_main": runs,
            "runs_mt": mt_runs,
            "mandelbrot_size": int(MANDELBROT_SIZE),
            "mandelbrot_threads": MANDELBROT_THREADS,
            "variants": [
                {"id": v, "lang": l, "profile": pr, "notes": n}
                for v, l, pr, n in VARIANTS
            ],
            "checksums": ref_checksums,
            "mismatches": mismatches,
        },
        "benchmarks": raw_results,
        "par_mandelbrot": mt_results,
    }
    (out_dir / "raw.json").write_text(json.dumps(raw_doc, indent=2), encoding="utf-8")

    summary: dict[str, Any] = {"meta": raw_doc["meta"], "benchmarks": {}, "par_mandelbrot": {}}
    for bname, vmap in raw_results.items():
        summary["benchmarks"][bname] = {}
        for v, recs in vmap.items():
            s: dict[str, Any] = {
                "internal_ms": summarize([x["internal_ms"] for x in recs]),
                "wall_ms": summarize([x["wall_ms"] for x in recs]),
                "max_rss_kb": summarize([float(x["max_rss_kb"]) for x in recs]),
                "user_s": summarize([float(x["user_s"]) for x in recs]),
                "sys_s": summarize([float(x["sys_s"]) for x in recs]),
                "cpu_pct": summarize([float(x["cpu_pct"]) for x in recs]),
                "minor_faults": summarize([float(x["minor_faults"]) for x in recs]),
                "major_faults": summarize([float(x["major_faults"]) for x in recs]),
                "vol_ctx": summarize([float(x["vol_ctx"]) for x in recs]),
                "invol_ctx": summarize([float(x["invol_ctx"]) for x in recs]),
            }
            if "parse_ms" in recs[0]:
                s["io_ms"] = summarize([x["io_ms"] for x in recs])
                s["parse_ms"] = summarize([x["parse_ms"] for x in recs])
            summary["benchmarks"][bname][v] = s

    for tkey, vmap in mt_results.items():
        summary["par_mandelbrot"][tkey] = {}
        for v, recs in vmap.items():
            summary["par_mandelbrot"][tkey][v] = {
                "internal_ms": summarize([x["internal_ms"] for x in recs]),
                "wall_ms": summarize([x["wall_ms"] for x in recs]),
                "max_rss_kb": summarize([float(x["max_rss_kb"]) for x in recs]),
                "user_s": summarize([float(x["user_s"]) for x in recs]),
                "sys_s": summarize([float(x["sys_s"]) for x in recs]),
                "cpu_pct": summarize([float(x["cpu_pct"]) for x in recs]),
                "vol_ctx": summarize([float(x["vol_ctx"]) for x in recs]),
                "invol_ctx": summarize([float(x["invol_ctx"]) for x in recs]),
            }

    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved {out_dir / 'raw.json'} and {out_dir / 'summary.json'}")
    if mismatches:
        print(f"ERRORS: {len(mismatches)} checksum mismatches!", file=sys.stderr)
        for m in mismatches:
            print(" ", m, file=sys.stderr)
        sys.exit(1)
    print("ALL CHECKSUMS MATCHED 100%!")


if __name__ == "__main__":
    main()
