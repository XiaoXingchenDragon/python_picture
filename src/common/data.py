from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np
import pandas as pd


XYSeries = tuple[np.ndarray, np.ndarray]


def finite_xy(
    x: Sequence[float] | np.ndarray,
    y: Sequence[float] | np.ndarray,
    *,
    require_positive_y: bool = False,
    min_x: float | None = None,
    max_x: float | None = None,
    min_y: float | None = None,
    max_y: float | None = None,
) -> XYSeries:
    """Return finite x/y arrays with optional range and positive-y filtering."""
    xx = np.asarray(x, dtype=float)
    yy = np.asarray(y, dtype=float)
    mask = np.isfinite(xx) & np.isfinite(yy)
    if require_positive_y:
        mask &= yy > 0
    if min_x is not None:
        mask &= xx >= float(min_x)
    if max_x is not None:
        mask &= xx <= float(max_x)
    if min_y is not None:
        mask &= yy >= float(min_y)
    if max_y is not None:
        mask &= yy <= float(max_y)
    return xx[mask], yy[mask]


def series_from_dataframe_columns(
    df: pd.DataFrame,
    *,
    x_col: int | str = 0,
    y_cols: Iterable[int | str] | None = None,
    require_positive_y: bool = False,
) -> list[XYSeries]:
    """Treat one x column plus many y columns as repeated line/scatter series."""
    x = pd.to_numeric(df[x_col], errors="coerce").to_numpy(dtype=float)
    columns = list(y_cols) if y_cols is not None else [c for c in df.columns if c != x_col]
    series: list[XYSeries] = []
    for col in columns:
        y = pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=float)
        xx, yy = finite_xy(x, y, require_positive_y=require_positive_y)
        if xx.size:
            series.append((xx, yy))
    return series


def xy_dataframe(
    x: Sequence[float] | np.ndarray,
    y: Sequence[float] | np.ndarray,
    *,
    group: str = "data",
    series: int | str = 0,
    require_positive_y: bool = False,
) -> pd.DataFrame:
    """Create a tidy export table with group, series, x and y columns."""
    xx, yy = finite_xy(x, y, require_positive_y=require_positive_y)
    return pd.DataFrame(
        {
            "group": group,
            "series": series,
            "x": xx,
            "y": yy,
        }
    )


def tidy_series_dataframe(
    items: Iterable[tuple[str, int | str, Sequence[float] | np.ndarray, Sequence[float] | np.ndarray]],
    *,
    require_positive_y: bool = False,
) -> pd.DataFrame:
    """Combine many labelled x/y series into one tidy export table."""
    frames = [
        xy_dataframe(x, y, group=group, series=series, require_positive_y=require_positive_y)
        for group, series, x, y in items
    ]
    if not frames:
        return pd.DataFrame(columns=["group", "series", "x", "y"])
    return pd.concat(frames, ignore_index=True)


def fit_line(x: Sequence[float] | np.ndarray, y: Sequence[float] | np.ndarray) -> tuple[float, float]:
    """Fit y = slope * x + intercept after dropping non-finite values."""
    xx, yy = finite_xy(x, y)
    if xx.size < 2:
        raise ValueError("At least two finite points are required for linear fitting.")
    slope, intercept = np.polyfit(xx, yy, deg=1)
    return float(slope), float(intercept)
