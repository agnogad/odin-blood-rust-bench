#!/usr/bin/env python3
"""Generate clean, self-contained SVG charts from results JSON (zero dependencies)."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
CHARTS = RESULTS / "charts"

# Colorblind-safe Okabe-Ito-inspired palette
COLORS = {
    "rust-default": "#E69F00",
    "rust-checked-native": "#D55E00",
    "rust-native": "#B84700",
    "rust": "#D55E00",
    "blood-default": "#CC79A7",
    "blood-opt3-lto": "#9B2C6F",
    "blood": "#9B2C6F",
    "odin-default": "#56B4E9",
    "odin-native": "#0072B2",
    "odin-nobounds": "#009E73",
    "odin": "#0072B2",
}

LABELS = {
    "rust-default": "Rust (default)",
    "rust-checked-native": "Rust (checked, native)",
    "rust-native": "Rust (native)",
    "blood-default": "Blood (default)",
    "blood-opt3-lto": "Blood (opt3 + thin LTO)",
    "odin-default": "Odin (default)",
    "odin-native": "Odin (native)",
    "odin-nobounds": "Odin (native, no-bounds)",
}


def svg_header(width: int, height: int, title: str, subtitle: str = "") -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif">',
        f'<rect width="{width}" height="{height}" fill="#ffffff" rx="8"/>',
        f'<rect x="0.5" y="0.5" width="{width-1}" height="{height-1}" fill="none" stroke="#e5e7eb" rx="8"/>',
        f'<text x="28" y="34" font-size="18" font-weight="700" fill="#111827">{html.escape(title)}</text>',
        f'<text x="28" y="54" font-size="12" fill="#6b7280">{html.escape(subtitle)}</text>',
    ]


def draw_grouped_hbars(
    out_path: Path,
    title: str,
    subtitle: str,
    groups: list[str],
    series: list[tuple[str, dict[str, float]]],
    unit: str,
    note: str = "",
) -> None:
    margin_l, margin_r, margin_t, margin_b = 148, 92, 92, 48
    bar_h = 15
    bar_gap = 4
    group_gap = 20
    n_series = len(series)
    group_h = n_series * (bar_h + bar_gap) - bar_gap
    plot_h = len(groups) * (group_h + group_gap) - group_gap
    width = 920
    height = margin_t + plot_h + margin_b + (22 if note else 0)
    plot_w = width - margin_l - margin_r

    max_val = 0.0
    for _, data in series:
        for g in groups:
            if g in data:
                max_val = max(max_val, data[g])
    if max_val <= 0:
        max_val = 1.0

    lines = svg_header(width, height, title, subtitle)

    # Legend
    lx = 28
    ly = 74
    for sid, _ in series:
        lbl = LABELS.get(sid, sid)
        col = COLORS.get(sid, "#374151")
        lines.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" rx="2" fill="{col}"/>')
        lines.append(f'<text x="{lx+17}" y="{ly}" font-size="11.5" fill="#374151">{html.escape(lbl)}</text>')
        lx += 28 + int(len(lbl) * 6.5)

    # Gridlines (5 ticks)
    for t in range(6):
        val = max_val * t / 5.0
        gx = margin_l + (plot_w * t / 5.0)
        lines.append(f'<line x1="{gx:.1f}" y1="{margin_t - 4}" x2="{gx:.1f}" y2="{margin_t + plot_h}" stroke="#e5e7eb" stroke-dasharray="3,3"/>')
        txt = f"{val:.1f}" if max_val < 20 else f"{val:.0f}"
        lines.append(f'<text x="{gx:.1f}" y="{margin_t + plot_h + 16}" font-size="10.5" fill="#6b7280" text-anchor="middle">{txt}</text>')
    lines.append(f'<text x="{margin_l + plot_w / 2:.1f}" y="{margin_t + plot_h + 34}" font-size="11" fill="#4b5563" text-anchor="middle">{html.escape(unit)}</text>')

    y = margin_t
    for g in groups:
        lines.append(f'<text x="{margin_l - 12}" y="{y + group_h / 2 + 4:.1f}" font-size="12.5" font-weight="600" fill="#111827" text-anchor="end">{html.escape(g)}</text>')
        for i, (sid, data) in enumerate(series):
            by = y + i * (bar_h + bar_gap)
            if g not in data:
                lines.append(f'<text x="{margin_l + 6}" y="{by + bar_h - 3}" font-size="10" fill="#9ca3af">N/A</text>')
                continue
            val = data[g]
            bw = max(2.0, (val / max_val) * plot_w)
            col = COLORS.get(sid, "#374151")
            lines.append(f'<rect x="{margin_l}" y="{by}" width="{bw:.1f}" height="{bar_h}" rx="3" fill="{col}"/>')
            val_txt = f"{val:.2f} {unit}" if val < 10 else (f"{val:.1f} {unit}" if val < 1000 else f"{val:.0f} {unit}")
            lines.append(f'<text x="{margin_l + bw + 6:.1f}" y="{by + bar_h - 3}" font-size="10.5" fill="#374151">{html.escape(val_txt)}</text>')
        y += group_h + group_gap

    if note:
        lines.append(f'<text x="28" y="{height - 12}" font-size="10.5" fill="#6b7280">{html.escape(note)}</text>')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def draw_scaling_lines(out_path: Path, mt_data: dict[str, Any]) -> None:
    threads = sorted(int(k[1:]) for k in mt_data.keys())
    variants = ["rust-native", "rust-checked-native", "blood-opt3-lto", "blood-default", "odin-native", "odin-nobounds"]
    series: dict[str, list[tuple[int, float]]] = {}
    for v in variants:
        base_key = f"t{threads[0]}"
        if v not in mt_data.get(base_key, {}):
            continue
        t1 = mt_data[base_key][v]["internal_ms"]["median"]
        pts = []
        for t in threads:
            tk = f"t{t}"
            if v in mt_data.get(tk, {}):
                tt = mt_data[tk][v]["internal_ms"]["median"]
                pts.append((t, t1 / tt))
        if pts:
            series[v] = pts

    width, height = 860, 440
    ml, mr, mt, mb = 64, 210, 82, 54
    pw, ph = width - ml - mr, height - mt - mb
    max_x = max(threads)
    max_y = max(max(y for _, y in pts) for pts in series.values()) * 1.1
    max_y = max(max_y, float(max_x) * 0.85)

    def px(x: float) -> float:
        return ml + (x - 1) / max(1, max_x - 1) * pw

    def py(y: float) -> float:
        return mt + ph - (y / max_y) * ph

    lines = svg_header(
        width, height,
        "Parallel Mandelbrot Scaling (Speedup vs 1 Thread)",
        "4000x4000 Mandelbrot grid, max_iter=256 — hybrid Intel i5-13420H (4P+4E cores / 12 threads)",
    )

    # Grid
    y_step = 2.0
    yv = 0.0
    while yv <= max_y + 0.01:
        yy = py(yv)
        lines.append(f'<line x1="{ml}" y1="{yy:.1f}" x2="{ml+pw}" y2="{yy:.1f}" stroke="#e5e7eb"/>')
        lines.append(f'<text x="{ml-10}" y="{yy+4:.1f}" font-size="11" fill="#6b7280" text-anchor="end">{yv:.0f}x</text>')
        yv += y_step

    for t in threads:
        xx = px(t)
        lines.append(f'<line x1="{xx:.1f}" y1="{mt}" x2="{xx:.1f}" y2="{mt+ph}" stroke="#f3f4f6"/>')
        lines.append(f'<text x="{xx:.1f}" y="{mt+ph+20}" font-size="11" fill="#4b5563" text-anchor="middle">{t}T</text>')
    lines.append(f'<text x="{ml+pw/2:.1f}" y="{mt+ph+40}" font-size="11.5" fill="#374151" text-anchor="middle">Threads / BLOOD_THREADS</text>')

    # Ideal linear reference line
    lines.append(f'<line x1="{px(1):.1f}" y1="{py(1):.1f}" x2="{px(min(max_x, max_y)):.1f}" y2="{py(min(max_x, max_y)):.1f}" stroke="#9ca3af" stroke-dasharray="5,5" stroke-width="1.5"/>')
    lines.append(f'<text x="{px(min(max_x, max_y)) - 8:.1f}" y="{py(min(max_x, max_y)) - 6:.1f}" font-size="10.5" fill="#6b7280" text-anchor="end">Ideal linear</text>')

    # Series lines + legend
    ly = mt + 14
    for v, pts in series.items():
        col = COLORS.get(v, "#111827")
        d = " ".join(f"{'M' if i == 0 else 'L'}{px(x):.1f},{py(y):.1f}" for i, (x, y) in enumerate(pts))
        lines.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.5"/>')
        for x, y in pts:
            lines.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="3.8" fill="{col}"/>')
        lines.append(f'<line x1="{ml+pw+18}" y1="{ly-4}" x2="{ml+pw+38}" y2="{ly-4}" stroke="{col}" stroke-width="2.8"/>')
        last_y = pts[-1][1]
        lines.append(f'<text x="{ml+pw+44}" y="{ly}" font-size="11.5" fill="#111827">{html.escape(LABELS.get(v, v))} ({last_y:.1f}x)</text>')
        ly += 24

    lines.append(f'<text x="28" y="{height-10}" font-size="10.5" fill="#6b7280">Note: i5-13420H mixes 4 P-cores (8 HT) and 4 E-cores; 12T ideal speedup is sub-12x.</text>')
    lines.append("</svg>")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    bdata = summary["benchmarks"]
    benches = list(bdata.keys())

    # 1. Matched-native speed (normalized to fastest = 1.00x)
    native_variants = ["rust-native", "rust-checked-native", "blood-opt3-lto", "odin-native"]
    norm_series: list[tuple[str, dict[str, float]]] = []
    for v in native_variants:
        d: dict[str, float] = {}
        for b in benches:
            if v in bdata[b]:
                fastest = min(bdata[b][ov]["internal_ms"]["median"] for ov in native_variants if ov in bdata[b])
                d[b] = bdata[b][v]["internal_ms"]["median"] / fastest
        norm_series.append((v, d))
    draw_grouped_hbars(
        CHARTS / "speed_normalized_native.svg",
        "Relative Execution Time — Tuned Native / Opt3+LTO Profiles (lower is faster)",
        "Median internal kernel time normalized per benchmark (1.00x = fastest among the 4 shown profiles)",
        benches,
        norm_series,
        "x",
        "hashmap_sip compares DoS-resistant SipHash maps (Odin stdlib has no SipHash map). Blood keeps overflow checks ON.",
    )

    # 2. Default release speed (normalized)
    def_variants = ["rust-default", "blood-default", "odin-default"]
    def_series: list[tuple[str, dict[str, float]]] = []
    for v in def_variants:
        d = {}
        for b in benches:
            if v in bdata[b]:
                fastest = min(bdata[b][ov]["internal_ms"]["median"] for ov in def_variants if ov in bdata[b])
                d[b] = bdata[b][v]["internal_ms"]["median"] / fastest
        def_series.append((v, d))
    draw_grouped_hbars(
        CHARTS / "speed_normalized_default.svg",
        "Relative Execution Time — Out-of-the-Box Default Release Flags (lower is faster)",
        "Shows what developers get with standard release builds before manual CPU/LTO tuning",
        benches,
        def_series,
        "x",
        "Warning: Blood --release targets x86-64-v3 (AVX2) while Rust and Odin default to generic x86-64 (SSE2).",
    )

    # 3. Peak RSS (RAM) in MiB
    rss_variants = ["rust-native", "blood-opt3-lto", "odin-native"]
    rss_series = [
        (v, {b: bdata[b][v]["max_rss_kb"]["median"] / 1024.0 for b in benches if v in bdata[b]})
        for v in rss_variants
    ]
    draw_grouped_hbars(
        CHARTS / "memory_rss.svg",
        "Peak Memory Usage (Max RSS) Across Benchmarks (lower is better)",
        "Measured via GNU time -v across 5 interleaved runs (median)",
        benches,
        rss_series,
        "MiB",
        "Includes runtime overhead, allocator fragmentation, and working-set buffers.",
    )

    # 4. Mandelbrot scaling
    if summary.get("par_mandelbrot"):
        draw_scaling_lines(CHARTS / "mandelbrot_scaling.svg", summary["par_mandelbrot"])

    # 5. Compile time & stripped binary size
    cs_path = RESULTS / "compile_and_size.json"
    if cs_path.exists():
        cs = json.loads(cs_path.read_text(encoding="utf-8"))
        c_benches = list(cs["compile_ms"].keys())
        c_series = [
            (lang, {b: cs["compile_ms"][b][lang]["median_ms"] for b in c_benches if lang in cs["compile_ms"][b]})
            for lang in ["rust", "blood", "odin"]
        ]
        draw_grouped_hbars(
            CHARTS / "compile_time.svg",
            "True Cold Release Compile Time per Benchmark (lower is faster)",
            "Fresh workspace cold build (RUSTC_WRAPPER='' rustc, BLOOD_OBJ_CACHE=0 blood, odin -file -o:speed)",
            c_benches,
            c_series,
            "ms",
            "Note: Blood uses a precompiled std-store; Odin compiles used core:* packages from source on every build.",
        )
        s_series = [
            (lang, {b: cs["binary_sizes"][b][lang]["stripped_bytes"] / 1024.0 for b in c_benches if lang in cs["binary_sizes"][b]})
            for lang in ["rust", "blood", "odin"]
        ]
        draw_grouped_hbars(
            CHARTS / "binary_size.svg",
            "Stripped Release Binary Size (lower is smaller)",
            "Default release executables after `strip`",
            c_benches,
            s_series,
            "KiB",
            "Size reflects statically linked runtime/stdlib footprint (no external packages used).",
        )

    print(f"Generated SVG charts in {CHARTS}")


if __name__ == "__main__":
    main()
