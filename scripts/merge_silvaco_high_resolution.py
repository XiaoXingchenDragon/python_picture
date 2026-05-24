"""
Merge Silvaco \"EXPORTED CROSS SECTION DATA\" .dat files from raw_high resolution.

Each *.dat: multi-column export; column 0 = x coordinate (shared depth/mesh).
Extract three quantities and write three wide CSVs to data/processed/silvaco/:
  - electron_conc_hires_all.csv
  - hole_conc_hires_all.csv
  - recombination_rate_hires_all.csv

First column in each CSV is the shared x; remaining columns are one file stem per
column (e.g. 001, 041, ... from 001.dat).

Usage (repo root):
  python scripts/merge_silvaco_high_resolution.py
  python scripts/merge_silvaco_high_resolution.py --root "data/raw/silvaco/raw_high resolution" \\
      --out-dir data/processed/silvaco
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd

# Column indices from Silvaco label block (0-based; first column is x)
COL_X = 0
COL_ELECTRON = 14
COL_HOLE = 15
COL_RECOMB = 23


def parse_cross_section_dat(path: Path) -> tuple[list[str], np.ndarray]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) < 5:
        raise ValueError(f"Too few lines: {path}")
    meta = lines[1].split()
    if len(meta) < 2:
        raise ValueError(f"Unexpected line 2 in {path}: {lines[1]!r}")
    ncols = int(meta[1])
    labels = [lines[2 + i].strip() for i in range(ncols)]
    data_start = 2 + ncols
    rows: list[list[float]] = []
    for line in lines[data_start:]:
        s = line.strip()
        if not s:
            continue
        parts = s.split()
        if len(parts) != ncols:
            raise ValueError(f"Expected {ncols} columns in {path}, got {len(parts)}: {s[:80]!r}")
        rows.append([float(p) for p in parts])
    arr = np.asarray(rows, dtype=float)
    return labels, arr


def stem_sort_key(path: Path) -> tuple[int, str]:
    stem = path.stem
    if re.fullmatch(r"\d+", stem):
        return (int(stem, 10), stem)
    return (10**12, stem)


def main() -> None:
    ap = argparse.ArgumentParser(description="Merge high-resolution Silvaco cross-section .dat exports.")
    ap.add_argument(
        "--root",
        type=Path,
        default=Path("data/raw/silvaco/raw_high resolution"),
        help="Folder containing *.dat exports",
    )
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/processed/silvaco"),
        help="Directory for output CSVs",
    )
    args = ap.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        raise SystemExit(f"Not a directory: {root}")

    dat_files = sorted(root.glob("*.dat"), key=stem_sort_key)
    if not dat_files:
        raise SystemExit(f"No .dat files under {root}")

    labels_ref: list[str] | None = None
    x_ref: np.ndarray | None = None

    cols_e: dict[str, np.ndarray] = {}
    cols_h: dict[str, np.ndarray] = {}
    cols_r: dict[str, np.ndarray] = {}

    for fp in dat_files:
        labels, arr = parse_cross_section_dat(fp)
        if labels_ref is None:
            labels_ref = labels
        elif labels != labels_ref:
            raise ValueError(f"Column labels differ from first file: {fp}")

        x = arr[:, COL_X]
        if x_ref is None:
            x_ref = x
        elif not np.allclose(x, x_ref, rtol=0, atol=1e-12):
            raise ValueError(f"x coordinate grid differs from first file: {fp}")

        name = fp.stem
        cols_e[name] = arr[:, COL_ELECTRON]
        cols_h[name] = arr[:, COL_HOLE]
        cols_r[name] = arr[:, COL_RECOMB]

    assert x_ref is not None and labels_ref is not None
    x_label = labels_ref[COL_X]

    out_dir = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    def write_table(col_dict: dict[str, np.ndarray], quantity: str) -> Path:
        df = pd.DataFrame({x_label: x_ref})
        for k in sorted(col_dict.keys(), key=lambda s: stem_sort_key(Path(s + ".dat"))):
            df[k] = col_dict[k]
        out_path = out_dir / f"{quantity}_hires_all.csv"
        df.to_csv(out_path, index=False)
        return out_path

    p1 = write_table(cols_e, "electron_conc")
    p2 = write_table(cols_h, "hole_conc")
    p3 = write_table(cols_r, "recombination_rate")

    for p in (p1, p2, p3):
        print(f"Wrote {p}  shape={pd.read_csv(p).shape}")


if __name__ == "__main__":
    main()
