#!/usr/bin/env python3
"""Measure clean cold compile times and raw/stripped binary sizes."""

from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
OUT_JSON = ROOT / "results" / "compile_and_size.json"

BENCH_NAMES = [
    "nbody",
    "sieve",
    "matmul",
    "radix_sort",
    "binary_trees",
    "hashmap_bench",
    "hashmap_secure",
    "csv_scan",
    "par_mandelbrot",
]


def measure_cmd(cmd: list[str], cwd: Path, env_extra: dict[str, str], runs: int = 3) -> list[float]:
    env = os.environ.copy()
    env.update(env_extra)
    times_ms: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter_ns()
        subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        t1 = time.perf_counter_ns()
        times_ms.append((t1 - t0) / 1e6)
    return times_ms


def binary_sizes(path: Path) -> dict[str, int] | None:
    if not path.exists():
        return None
    raw = path.stat().st_size
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / path.name
        shutil.copy2(path, tmp)
        subprocess.run(["strip", str(tmp)], check=True)
        stripped = tmp.stat().st_size
    return {"raw_bytes": raw, "stripped_bytes": stripped}


def main() -> None:
    runs = int(os.environ.get("OBRB_BUILD_RUNS", "3"))
    results: dict[str, Any] = {"compile_ms": {}, "binary_sizes": {}, "notes": {
        "rust": "Cold single-file `rustc -C opt-level=3` with RUSTC_WRAPPER='' (no Cargo overhead, no external crates).",
        "blood": "Cold `blood build --release` with BLOOD_OBJ_CACHE=0 (uses Blood precompiled std-store).",
        "odin": "Cold `odin build -o:speed` (compiles used core:* packages from source each build).",
    }}

    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        # 1. Compile times
        print(f"=== Measuring cold release compile times ({runs} runs each) ===")
        for b in BENCH_NAMES:
            results["compile_ms"][b] = {}
            # Rust
            rs_name = "hashmap_fx" if b == "hashmap_bench" else ("hashmap_bench" if b == "hashmap_secure" else b)
            rs_src = ROOT / "benchmarks" / "rust" / "src" / "bin" / f"{rs_name}.rs"
            if rs_src.exists():
                out = tmp / f"rs_{b}"
                ts = measure_cmd(
                    ["rustc", "--edition", "2024", "-C", "opt-level=3", str(rs_src), "-o", str(out)],
                    cwd=ROOT,
                    env_extra={"RUSTC_WRAPPER": ""},
                    runs=runs,
                )
                results["compile_ms"][b]["rust"] = {
                    "runs_ms": ts,
                    "median_ms": statistics.median(ts),
                }
            # Blood (true cold build in a fresh temp workspace, no .blood/ store cache)
            bl_ws_src = ROOT / "benchmarks" / "blood"
            out = tmp / f"bl_{b}"
            ts = []
            for r_idx in range(runs):
                bws = tmp / f"bl_ws_{b}_{r_idx}"
                bws.mkdir()
                shutil.copytree(bl_ws_src / "common", bws / "common")
                shutil.copytree(bl_ws_src / b, bws / b)
                for cached in list(bws.rglob(".blood")):
                    shutil.rmtree(cached)
                (bws / "workspace.blood").write_text(f'Workspace {{\n    members: ["common", "{b}"]\n}}\n', encoding="utf-8")
                ts.extend(measure_cmd(
                    ["blood", "build", f"obrb.{b}.main", "--release", "-o", str(out)],
                    cwd=bws,
                    env_extra={"BLOOD_OBJ_CACHE": "0"},
                    runs=1,
                ))
            results["compile_ms"][b]["blood"] = {
                "runs_ms": ts,
                "median_ms": statistics.median(ts),
            }
            # Odin
            if b != "hashmap_secure":
                odin_src = ROOT / "benchmarks" / "odin" / f"{b}.odin"
                if odin_src.exists():
                    out = tmp / f"od_{b}"
                    ts = measure_cmd(
                        ["odin", "build", str(odin_src), "-file", "-o:speed", f"-out:{out}"],
                        cwd=ROOT,
                        env_extra={},
                        runs=runs,
                    )
                    results["compile_ms"][b]["odin"] = {
                        "runs_ms": ts,
                        "median_ms": statistics.median(ts),
                    }
            row = "  ".join(f"{k}={v['median_ms']:6.1f} ms" for k, v in results["compile_ms"][b].items())
            print(f"  {b:16s} {row}")

    # 2. Binary sizes (default release binaries)
    print("\n=== Measuring binary sizes (raw / stripped) ===")
    for b in BENCH_NAMES:
        results["binary_sizes"][b] = {}
        rs_name = "hashmap_fx" if b == "hashmap_bench" else ("hashmap_bench" if b == "hashmap_secure" else b)
        for lang, p in [
            ("rust", BUILD / "rust-default" / rs_name),
            ("blood", BUILD / "blood-default" / b),
            ("odin", BUILD / "odin-default" / b),
        ]:
            sz = binary_sizes(p)
            if sz is not None:
                results["binary_sizes"][b][lang] = sz
        row = "  ".join(
            f"{k}={v['raw_bytes']/1024:6.0f}/{v['stripped_bytes']/1024:6.0f} KiB"
            for k, v in results["binary_sizes"][b].items()
        )
        print(f"  {b:16s} {row}")

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved {OUT_JSON}")


if __name__ == "__main__":
    main()
