from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, load_plot_style, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle

_XLABEL_VON = r"$\mathit{V}_{\mathit{ON}}\,\mathrm{(V)}$"
_YLABEL_FREQ_PCT = r"$\mathit{Freq.}\,\mathrm{(\%)}$"


def _x_tick_label(value: float, _pos: int | None) -> str:
    if np.isclose(value, 0.0, atol=1e-12, rtol=0.0):
        return ""
    return f"{value:g}"


def _read_freq_sheet(path: str, sheet: str) -> pd.DataFrame:
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[1] < 2:
        raise ValueError(f"{sheet} must have at least 2 columns: x and frequency.")
    out = pd.DataFrame(
        {
            "x": pd.to_numeric(df.iloc[:, 0], errors="coerce"),
            "frequency": pd.to_numeric(df.iloc[:, 1], errors="coerce"),
        }
    ).dropna(subset=["x", "frequency"])
    out = out.sort_values("x", kind="mergesort").reset_index(drop=True)
    return out


def main() -> None:
    cfg = read_yaml("configs/figures/fig3d.yaml")
    style = load_plot_style(cfg["layout"])

    data_file = str(cfg["data_file"])
    before = _read_freq_sheet(data_file, str(cfg["before_sheet"]))
    after = _read_freq_sheet(data_file, str(cfg["after_sheet"]))

    merged = (
        pd.merge(before, after, on="x", how="outer", suffixes=("_before", "_after"))
        .sort_values("x", kind="mergesort")
        .reset_index(drop=True)
    )
    merged["freq_pct_before"] = merged["frequency_before"] * 100.0
    merged["freq_pct_after"] = merged["frequency_after"] * 100.0

    x = merged["x"].to_numpy(dtype=float)
    x_step = float(np.nanmedian(np.diff(np.unique(x)))) if x.size > 1 else 0.2
    group_w = x_step * 0.8
    bar_w = group_w / 2.0

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )
    pal = read_yaml("configs/plotting/colors.yaml")
    c_before = str(pal[str(cfg.get("before_color_key", "purple"))])
    c_after = str(pal[str(cfg.get("after_color_key", "red"))])
    lw = float(style.get("line_width", 0.36)) * 0.5

    ax.bar(
        x - bar_w,
        merged["freq_pct_before"].to_numpy(dtype=float),
        width=bar_w,
        align="edge",
        color=c_before,
        edgecolor=c_before,
        linewidth=lw,
        label="before",
        zorder=2.0,
    )
    ax.bar(
        x,
        merged["freq_pct_after"].to_numpy(dtype=float),
        width=bar_w,
        align="edge",
        color=c_after,
        edgecolor=c_after,
        linewidth=lw,
        label="after",
        zorder=2.0,
    )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.xaxis.set_major_formatter(FuncFormatter(_x_tick_label))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))

    ax.set_xlabel(_XLABEL_VON)
    ax.set_ylabel(_YLABEL_FREQ_PCT)
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)

    export_df = merged[
        ["x", "frequency_before", "frequency_after", "freq_pct_before", "freq_pct_after"]
    ].copy()

    export_figure_bundle(
        fig=fig,
        figure_id=cfg["figure_id"],
        data_df=export_df,
        title=t_title or cfg["figure_id"],
        layout=cfg["layout"],
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
