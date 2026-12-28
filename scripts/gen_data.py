#!/usr/bin/env python3
"""Generate deterministic CSV input for the csv_scan benchmark."""

from pathlib import Path

MASK64 = (1 << 64) - 1


def splitmix64(state: int) -> tuple[int, int]:
    state = (state + 0x9E3779B97F4A7C15) & MASK64
    z = state
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    return state, z ^ (z >> 31)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    out_path = root / "data" / "records.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = 2_500_000
    state = 0xCAFEBABE12345678
    lines = ["id,category,price_cents,qty,score_milli,flag\n"]
    for i in range(rows):
        state, r1 = splitmix64(state)
        state, r2 = splitmix64(state)
        cat = r1 & 7
        price = 100 + ((r1 >> 8) % 50000)
        qty = 1 + ((r1 >> 32) % 25)
        score = r2 % 1_000_000
        flag = (r2 >> 32) & 1
        lines.append(f"{i},{cat},{price},{qty},{score},{flag}\n")

    out_path.write_text("".join(lines), encoding="ascii")
    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Generated {out_path} ({rows} rows, {size_mb:.2f} MiB)")


if __name__ == "__main__":
    main()
