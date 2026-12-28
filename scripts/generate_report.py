#!/usr/bin/env python3
"""Generate detailed Markdown tables (results/summary.md) directly from benchmark JSON."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"


def fmt_ms(v: float) -> str:
    return f"{v:.1f}" if v >= 10 else f"{v:.2f}"


def fmt_ratio(v: float, best: float) -> str:
    r = v / best if best > 0 else 1.0
    return f"{r:.2f}x"


def main() -> None:
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    cs_path = RESULTS / "compile_and_size.json"
    cs = json.loads(cs_path.read_text(encoding="utf-8")) if cs_path.exists() else None
    bdata: dict[str, dict[str, Any]] = summary["benchmarks"]

    out: list[str] = []
    out.append("# Benchmark Results Summary")
    out.append("")
    out.append(f"- Main suite rounds: **{summary['meta']['runs_main']}** interleaved rounds (+ 1 discarded warmup per variant)")
    out.append(f"- Multi-threaded scaling rounds: **{summary['meta']['runs_mt']}** interleaved rounds (`par_mandelbrot` {summary['meta']['mandelbrot_size']}x{summary['meta']['mandelbrot_size']})")
    out.append(f"- Checksum mismatches: **{len(summary['meta']['mismatches'])}**")
    out.append("")

    # Table 1: Tuned native / opt3-lto internal median ms & ratio
    native_cols = ["rust-native", "rust-checked-native", "blood-opt3-lto", "odin-native", "odin-nobounds"]
    out.append("## 1. Execution Speed — Median Internal Kernel Time (ms, lower is faster)")
    out.append("")
    out.append("Ratios in parentheses are relative to the fastest among the 4 bounds-checked tuned profiles (`rust-native`, `rust-checked-native`, `blood-opt3-lto`, `odin-native`). `odin-nobounds` is shown separately as a reference with bounds checks disabled.")
    out.append("")
    header = "| Benchmark | " + " | ".join(native_cols) + " |"
    sep = "|---|" + "|".join("---:" for _ in native_cols) + "|"
    out.extend([header, sep])
    for b, vmap in bdata.items():
        cmp_vals = [vmap[c]["internal_ms"]["median"] for c in native_cols[:4] if c in vmap]
        best = min(cmp_vals) if cmp_vals else 1.0
        cells = []
        for c in native_cols:
            if c in vmap:
                med = vmap[c]["internal_ms"]["median"]
                iqr = vmap[c]["internal_ms"]["iqr"]
                cells.append(f"{fmt_ms(med)} ±{fmt_ms(iqr)} ({fmt_ratio(med, best)})")
            else:
                cells.append("—")
        out.append(f"| `{b}` | " + " | ".join(cells) + " |")
    out.append("")

    # Table 2: Out-of-the-box default release
    def_cols = ["rust-default", "blood-default", "odin-default"]
    out.append("## 2. Out-of-the-Box Default Release Flags (ms, lower is faster)")
    out.append("")
    out.append("> Note: Blood `--release` targets `x86-64-v3` (AVX2) by default, whereas Rust `--release` and Odin `-o:speed` target generic `x86-64` (SSE2).")
    out.append("")
    out.append("| Benchmark | " + " | ".join(def_cols) + " |")
    out.append("|---|" + "|".join("---:" for _ in def_cols) + "|")
    for b, vmap in bdata.items():
        cmp_vals = [vmap[c]["internal_ms"]["median"] for c in def_cols if c in vmap]
        best = min(cmp_vals) if cmp_vals else 1.0
        cells = [
            f"{fmt_ms(vmap[c]['internal_ms']['median'])} ({fmt_ratio(vmap[c]['internal_ms']['median'], best)})"
            if c in vmap else "—"
            for c in def_cols
        ]
        out.append(f"| `{b}` | " + " | ".join(cells) + " |")
    out.append("")

    # Table 3: Peak RSS (RAM) & CPU & page faults (tuned profiles)
    out.append("## 3. Peak Memory (Max RSS, MiB) & CPU / Page Faults")
    out.append("")
    out.append("| Benchmark | Variant | Wall (ms) | User (s) | Sys (s) | CPU % | Max RSS (MiB) | Minor Faults | Vol/Invol Ctx |")
    out.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for b, vmap in bdata.items():
        for c in ["rust-native", "rust-checked-native", "blood-opt3-lto", "odin-native"]:
            if c not in vmap:
                continue
            s = vmap[c]
            rss_mib = s["max_rss_kb"]["median"] / 1024.0
            out.append(
                f"| `{b}` | `{c}` | {fmt_ms(s['wall_ms']['median'])} | {s['user_s']['median']:.2f} | "
                f"{s['sys_s']['median']:.2f} | {s['cpu_pct']['median']:.0f}% | {rss_mib:.2f} | "
                f"{s['minor_faults']['median']:.0f} | {s['vol_ctx']['median']:.0f}/{s['invol_ctx']['median']:.0f} |"
            )
    out.append("")

    # Table 4: csv_scan IO vs parse breakdown
    if "csv_scan" in bdata:
        out.append("## 4. `csv_scan` Breakdown: File I/O vs Parsing (ms)")
        out.append("")
        out.append("| Variant | File Read (ms) | Parse (ms) | Total Internal (ms) | Peak RSS (MiB) |")
        out.append("|---|---:|---:|---:|---:|")
        for c, s in bdata["csv_scan"].items():
            if "parse_ms" in s:
                out.append(
                    f"| `{c}` | {fmt_ms(s['io_ms']['median'])} | {fmt_ms(s['parse_ms']['median'])} | "
                    f"{fmt_ms(s['internal_ms']['median'])} | {s['max_rss_kb']['median']/1024.0:.2f} |"
                )
        out.append("")

    # Table 5: par_mandelbrot scaling
    mt = summary.get("par_mandelbrot", {})
    if mt:
        out.append("## 5. Multi-Threaded Scaling (`par_mandelbrot`, 4000x4000, max_iter=256)")
        out.append("")
        out.append("| Threads | Variant | Internal (ms) | Speedup vs 1T | CPU % | Max RSS (MiB) |")
        out.append("|---:|---|---:|---:|---:|---:|")
        threads = sorted(int(k[1:]) for k in mt.keys())
        base_t = f"t{threads[0]}"
        for t in threads:
            tk = f"t{t}"
            for v in ["rust-native", "rust-checked-native", "blood-opt3-lto", "blood-default", "odin-native", "odin-nobounds"]:
                if v not in mt[tk]:
                    continue
                s = mt[tk][v]
                t1 = mt[base_t][v]["internal_ms"]["median"]
                sp = t1 / s["internal_ms"]["median"]
                out.append(
                    f"| {t} | `{v}` | {fmt_ms(s['internal_ms']['median'])} | {sp:.2f}x | "
                    f"{s['cpu_pct']['median']:.0f}% | {s['max_rss_kb']['median']/1024.0:.2f} |"
                )
        out.append("")

    # Table 6: Compile time & binary size
    if cs:
        out.append("## 6. Cold Compile Time (ms) & Binary Size (KiB)")
        out.append("")
        out.append("> Blood column shows true cold builds in a fresh temp workspace with `BLOOD_OBJ_CACHE=0` (warm-store cached relink time shown in parentheses). `rustc` uses `RUSTC_WRAPPER=\"\"` (`--edition 2024 -C opt-level=3`). `odin` compiles imported `core:*` packages from source on every `-file -o:speed` invocation.")
        out.append("")
        out.append("| Benchmark | Rust Cold | Blood Cold (warm) | Odin Cold | Rust (raw/strip) | Blood (raw/strip) | Odin (raw/strip) |")
        out.append("|---|---:|---:|---:|---:|---:|---:|")
        for b in cs["compile_ms"]:
            cm = cs["compile_ms"][b]
            bs = cs["binary_sizes"].get(b, {})

            def fcm(k: str) -> str:
                if k not in cm:
                    return "—"
                if k == "blood" and "blood_cached_ms" in cm:
                    return f"{cm[k]['median_ms']:.1f} ({cm['blood_cached_ms']:.1f})"
                return f"{cm[k]['median_ms']:.1f}"

            def fbs(k: str) -> str:
                if k not in bs:
                    return "—"
                return f"{bs[k]['raw_bytes']/1024:.0f}/{bs[k]['stripped_bytes']/1024:.0f}"

            out.append(f"| `{b}` | {fcm('rust')} | {fcm('blood')} | {fcm('odin')} | {fbs('rust')} | {fbs('blood')} | {fbs('odin')} |")
        out.append("")

    # Checksums
    out.append("## 7. Verified Reference Checksums")
    out.append("")
    out.append("| Benchmark | Checksum |")
    out.append("|---|---|")
    for b, ck in summary["meta"]["checksums"].items():
        out.append(f"| `{b}` | `{ck}` |")
    out.append("")

    # Geometric mean summary across tuned native profiles
    out.append("## 8. Geometric Mean Relative Speed (Tuned Profiles, lower is faster)")
    out.append("")
    common_benches = [b for b in bdata if all(v in bdata[b] for v in ["rust-native", "rust-checked-native", "blood-opt3-lto", "odin-native"])]
    no_map_benches = [b for b in common_benches if b != "hashmap_fast"]
    out.append("Normalized per benchmark to the fastest of the 4 bounds-checked tuned profiles = `1.00x`. Shown **both** with and without `hashmap_fast` (because stdlib hash map design dominates the aggregate):")
    out.append("")
    out.append(f"| Variant | All {len(common_benches)} Benchmarks | Excluding `hashmap_fast` ({len(no_map_benches)}) |")
    out.append("|---|---:|---:|")
    import math
    for v in ["rust-native", "rust-checked-native", "blood-opt3-lto", "odin-native"]:
        def geomean(bs: list[str]) -> float:
            ratios = []
            for b in bs:
                best = min(bdata[b][ov]["internal_ms"]["median"] for ov in ["rust-native", "rust-checked-native", "blood-opt3-lto", "odin-native"])
                ratios.append(bdata[b][v]["internal_ms"]["median"] / best)
            return math.exp(sum(math.log(r) for r in ratios) / len(ratios)) if ratios else 0.0
        out.append(f"| `{v}` | **{geomean(common_benches):.3f}x** | **{geomean(no_map_benches):.3f}x** |")
    out.append("")

    (RESULTS / "summary.md").write_text("\n".join(out), encoding="utf-8")
    print(f"Wrote {RESULTS / 'summary.md'}")


if __name__ == "__main__":
    main()
