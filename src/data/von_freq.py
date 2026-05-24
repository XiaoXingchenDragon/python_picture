from __future__ import annotations

"""Read data/raw/von.xlsx, bin into (0, 2) with width 0.1, write frequency table to data/processed/."""

import numpy as np
import pandas as pd

from src.common.io import project_path, read_excel


def compute_frequency_table(
    values: np.ndarray,
    start: float,
    end: float,
    width: float,
) -> pd.DataFrame:
    """Bins [start, end] with step `width` (right edge included on last bin per numpy)."""
    edges = np.arange(start, end + width * 0.5, width)
    counts, _ = np.histogram(values, bins=edges)
    n = int(counts.sum())
    rel = counts / n if n else np.zeros_like(counts, dtype=float)

    rows: list[dict[str, object]] = []
    for i in range(len(counts)):
        lo, hi = float(edges[i]), float(edges[i + 1])
        rows.append({
            "bin_start": lo,
            "bin_end": hi,
            "interval": f"[{lo:.1f}, {hi:.1f})" if i < len(counts) - 1 else f"[{lo:.1f}, {hi:.1f}]",
            "count": int(counts[i]),
            "frequency": float(rel[i]),
        })
    return pd.DataFrame(rows)


def main() -> None:
    raw = read_excel("data/raw/von.xlsx", header=0)
    col = raw.columns[0]
    series = pd.to_numeric(raw[col], errors="coerce").dropna()
    values = series.to_numpy(dtype=float)

    out = project_path("data/processed", "von_frequency.xlsx")
    out.parent.mkdir(parents=True, exist_ok=True)

    # (0, 2, 0.1) → 区间 0~2、组距 0.1
    freq = compute_frequency_table(values, start=0.0, end=2.0, width=0.1)
    meta = pd.DataFrame([
        {"key": "source", "value": "data/raw/von.xlsx"},
        {"key": "value_column", "value": str(col)},
        {"key": "n_valid", "value": str(len(values))},
        {"key": "bin_spec", "value": "start=0, end=2, width=0.1"},
    ])
    with pd.ExcelWriter(out, engine="openpyxl") as w:
        meta.to_excel(w, sheet_name="meta", index=False)
        freq.to_excel(w, sheet_name="frequency", index=False)

    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
