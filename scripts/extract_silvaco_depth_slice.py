"""
Read Silvaco step2_calc exports (per bias_* folder) and build a 5-column table:

  1) Voltage (V): folder bias_XX -> XX as integer / 10 (e.g. bias_01 -> 0.1, bias_11 -> 1.1)
  2) Recombination rate at depth 0.29666
  3) Recombination rate at depth 0.29936
  4) Electron concentration at depth 0.29666
  5) Hole concentration at depth 0.29936

Depth is the first column in each .dat (same convention as merge_step2_bias_to_csv.py).
Values at non-mesh depths are linearly interpolated along depth.

Usage (from repo root):
  python scripts/extract_silvaco_depth_slice.py
  python scripts/extract_silvaco_depth_slice.py --root data/raw/silvaco/raw/step2_calc \\
      --out data/processed/silvaco/bias_depth_slice.csv
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd


def parse_silvaco_xy_dat(path: Path) -> pd.DataFrame:
    """Two columns [depth, quantity] from Silvaco 2-column .dat export (same as merge script)."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) < 5:
        raise ValueError(f"Too few lines in {path}")
    x_label = lines[2].strip()
    y_label = lines[3].strip()
    rows: list[tuple[float, float]] = []
    for line in lines[4:]:
        s = line.strip()
        if not s:
            continue
        parts = s.split()
        if len(parts) < 2:
            continue
        rows.append((float(parts[0]), float(parts[1])))
    df = pd.DataFrame(rows, columns=[x_label, y_label])
    df = df.drop_duplicates(subset=[x_label], keep="last")
    return df.sort_values(by=x_label).reset_index(drop=True)


def bias_folder_voltage(name: str) -> float:
    m = re.match(r"^bias_(\d+)$", name, re.I)
    if not m:
        raise ValueError(f"Expected bias_XX folder name, got {name!r}")
    return int(m.group(1), 10) / 10.0


def interp_y_at_x(df: pd.DataFrame, x_query: float) -> float:
    x = df.iloc[:, 0].to_numpy(dtype=float)
    y = df.iloc[:, 1].to_numpy(dtype=float)
    if x.size < 2:
        raise ValueError("Need at least two depth samples for interpolation")
    return float(np.interp(x_query, x, y))


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract Silvaco quantities at fixed depths vs bias.")
    ap.add_argument(
        "--root",
        type=Path,
        default=Path("data/raw/silvaco/raw/step2_calc"),
        help="Directory containing bias_* subfolders",
    )
    ap.add_argument(
        "--out",
        type=Path,
        default=Path("data/processed/silvaco/bias_depth_slice.csv"),
        help="Output CSV path (5 columns)",
    )
    ap.add_argument("--x1", type=float, default=0.29666, help="Depth for Rcomb and electron conc")
    ap.add_argument("--x2", type=float, default=0.29936, help="Depth for Rcomb and hole conc")
    args = ap.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        raise SystemExit(f"Not a directory: {root}")

    bias_dirs = sorted(
        [p for p in root.iterdir() if p.is_dir() and re.match(r"^bias_\d+$", p.name, re.I)],
        key=lambda p: bias_folder_voltage(p.name),
    )
    if not bias_dirs:
        raise SystemExit(f"No bias_* folders under {root}")

    rows: list[dict[str, float]] = []
    for d in bias_dirs:
        v = bias_folder_voltage(d.name)
        rpath = d / "Recombination_Rate.dat"
        epath = d / "Electron_Conc.dat"
        hpath = d / "Hole_Conc.dat"
        for p in (rpath, epath, hpath):
            if not p.is_file():
                raise FileNotFoundError(p)

        rdf = parse_silvaco_xy_dat(rpath)
        edf = parse_silvaco_xy_dat(epath)
        hdf = parse_silvaco_xy_dat(hpath)

        rows.append(
            {
                "Voltage_V": v,
                "RecombinationRate_at_0.29666": interp_y_at_x(rdf, args.x1),
                "RecombinationRate_at_0.29936": interp_y_at_x(rdf, args.x2),
                "ElectronConc_at_0.29666": interp_y_at_x(edf, args.x1),
                "HoleConc_at_0.29936": interp_y_at_x(hdf, args.x2),
            }
        )

    out_df = pd.DataFrame(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(args.out, index=False)
    print(f"Wrote {args.out.resolve()}  rows={len(out_df)}")
    print(out_df.to_string(index=False))


if __name__ == "__main__":
    main()
