"""
Extract RSE from IV curves (linear V vs I at 3.7, 3.75, 3.8 V),
classify ideal vs non-ideal, chi-square / Fisher independence tests.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, fisher_exact

DEFAULT_XLSX = Path(__file__).resolve().parents[1] / "data" / "processed" / "iv before RHCS.xlsx"
VOLTAGES = np.array([3.7, 3.75, 3.8])


def sheet_device_type(sheet_name: str) -> str:
    n = sheet_name.lower().replace(" ", "")
    if re.search(r"type1", n) and not re.search(r"type2", n):
        return "Type1"
    if re.search(r"type2", n):
        return "Type2"
    raise ValueError(f"Cannot classify sheet as Type1/Type2: {sheet_name!r}")


def current_column_indices(df: pd.DataFrame) -> list[int]:
    V = df.iloc[:, 0].astype(float).values
    candidates: list[int] = []
    for j in range(1, df.shape[1]):
        col = df.iloc[:, j].astype(float).values
        if np.allclose(col, V, rtol=1e-9, atol=1e-9):
            continue
        candidates.append(j)

    # Drop duplicate current traces (e.g. Type 2 repeats V,I pairs with same I as col 1)
    unique: list[int] = []
    for j in candidates:
        if any(
            np.allclose(df.iloc[:, j].astype(float).values, df.iloc[:, u].astype(float).values)
            for u in unique
        ):
            continue
        unique.append(j)
    return unique


def row_at_voltage(df: pd.DataFrame, v_target: float) -> pd.Series:
    V = df.iloc[:, 0].astype(float)
    mask = np.isclose(V, v_target, rtol=0, atol=1e-9)
    if mask.any():
        idx = np.flatnonzero(mask)[0]
        return df.iloc[int(idx)]
    idx = int((V - v_target).abs().idxmin())
    return df.iloc[idx]


def rse_from_three_points(df: pd.DataFrame, col: int) -> float:
    I_list = []
    for v in VOLTAGES:
        row = row_at_voltage(df, float(v))
        I_list.append(float(row.iloc[col]))
    I = np.array(I_list, dtype=float)
    V = VOLTAGES.astype(float)
    # RSE = dV/dI from linear regression V = R*I + const (least squares, 3 points)
    Ic = I - I.mean()
    Vc = V - V.mean()
    denom = float(np.dot(Ic, Ic))
    if denom <= 1e-30:
        return float("nan")
    return float(np.dot(Ic, Vc) / denom)


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_XLSX
    if not path.exists():
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)

    rows: list[dict] = []
    xl = pd.ExcelFile(path)
    for sheet in xl.sheet_names:
        dtype = sheet_device_type(sheet)
        df = pd.read_excel(path, sheet_name=sheet, header=None)
        cols = current_column_indices(df)
        for col in cols:
            rse = rse_from_three_points(df, col)
            if np.isnan(rse):
                label = "undefined"
            elif rse > 100:
                label = "non-ideal"
            else:
                label = "ideal"
            dev_id = f"{sheet}_col{col}"
            rows.append(
                {
                    "device_id": dev_id,
                    "sheet": sheet,
                    "material_type": dtype,
                    "RSE_Ohm": rse,
                    "category": label,
                }
            )

    out = pd.DataFrame(rows)
    pd.set_option("display.max_rows", None)
    pd.set_option("display.width", 200)
    pd.set_option("display.float_format", lambda x: f"{x:.6g}")

    print("=== RSE for all devices (linear fit V vs I at 3.7, 3.75, 3.8 V) ===\n")
    print(out.to_string(index=False))

    undef = out[out["category"] == "undefined"]
    if len(undef):
        print(
            "\nNote: RSE undefined when current is identical at 3.7/3.75/3.8 V "
            f"(cannot fit slope). Excluded from Fisher test: {len(undef)} device(s)."
        )
        print(undef[["device_id", "sheet"]].to_string(index=False))

    fisher_df = out[out["category"].isin(["ideal", "non-ideal"])].copy()

    # Fisher exact: Type x Ideal category
    ct = pd.crosstab(fisher_df["material_type"], fisher_df["category"])
    for c in ["ideal", "non-ideal"]:
        if c not in ct.columns:
            ct[c] = 0
    ct = ct[["ideal", "non-ideal"]]

    print("\n=== Contingency table (rows=material_type, cols=category; undefined excluded) ===")
    print(ct)

    # Need 2x2 for Type1 vs Type2 — drop if only one type present
    if ct.shape[0] < 2:
        print("\nFisher exact test needs both Type1 and Type2; only one row present.")
        return

    table = ct.loc[["Type1", "Type2"]].values.astype(np.int64)

    # Pearson chi-square test of independence (asymptotic p-value; standard for "独立性检验")
    chi2_stat, p_chi2, dof, expected = chi2_contingency(table, correction=False)
    chi2_yates, p_yates, _, _ = chi2_contingency(table, correction=True)

    print("\n=== Pearson chi-square test of independence (Type1 vs Type2 x ideal vs non-ideal) ===")
    print(f"chi2 statistic: {chi2_stat:.6g}   df: {dof}")
    print(f"p-value (recommended for independence): {p_chi2:.10g}")
    print("Expected counts under independence:")
    print(expected)
    print(f"\n(With Yates continuity correction for 2x2: chi2={chi2_yates:.6g}, p={p_yates:.10g})")

    odds, p_fisher = fisher_exact(table)
    print("\n=== Fisher exact test (same 2x2 table; exact but conservative two-sided often hits 1 when observed table is the mode) ===")
    print(f"odds ratio: {odds:.6g}")
    print(f"p-value (two-sided): {p_fisher:.10g}")


if __name__ == "__main__":
    main()
