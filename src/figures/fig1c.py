from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, load_plot_style
from src.common.export import export_figure_bundle

_XLABEL_RSE = r"$\mathit{R}_{\mathit{SE}}\,\mathrm{(\Omega)}$"
_YLABEL_FREQ_PCT = r"$\mathit{Freq.}\,\mathrm{(\%)}$"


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
    cfg = read_yaml("configs/figures/fig1c.yaml")
    style = load_plot_style(cfg["layout"])

    data_file = str(cfg["data_file"])
    type1 = _read_freq_sheet(data_file, str(cfg["type1_sheet"]))
    type2 = _read_freq_sheet(data_file, str(cfg["type2_sheet"]))

    merged = (
        pd.merge(type1, type2, on="x", how="outer", suffixes=("_type1", "_type2"))
        .sort_values("x", kind="mergesort")
        .reset_index(drop=True)
    )
    merged["freq_pct_type1"] = merged["frequency_type1"] * 100.0
    merged["freq_pct_type2"] = merged["frequency_type2"] * 100.0

    x = merged["x"].to_numpy(dtype=float)
    x_step = float(np.nanmedian(np.diff(np.unique(x)))) if x.size > 1 else 25.0
    group_w = x_step * 0.8
    bar_w = group_w / 2.0

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 0)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 4)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )
    pal = read_yaml("configs/plotting/colors.yaml")
    c_type1 = str(pal["blue"])
    c_type2 = str(pal["yellow"])
    lw = float(style.get("line_width", 0.36)) * 0.5

    ax.bar(
        x - bar_w,
        merged["freq_pct_type1"].to_numpy(dtype=float),
        width=bar_w,
        align="edge",
        color=c_type1,
        edgecolor=c_type1,
        linewidth=lw,
        label="Type1",
        zorder=2.0,
    )
    ax.bar(
        x,
        merged["freq_pct_type2"].to_numpy(dtype=float),
        width=bar_w,
        align="edge",
        color=c_type2,
        edgecolor=c_type2,
        linewidth=lw,
        label="Type2",
        zorder=2.0,
    )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))

    if "ref_vline_x" in cfg:
        ax.axvline(
            float(cfg["ref_vline_x"]),
            color=ax.spines["left"].get_edgecolor(),
            ls="-.",
            linewidth=float(style.get("axes_spine_width", 0.71)),
            zorder=3.0,
        )

    ax.set_xlabel(_XLABEL_RSE)
    ax.set_ylabel(_YLABEL_FREQ_PCT)
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)
    else:
        ax.set_title(None)

    export_df = merged[
        ["x", "frequency_type1", "frequency_type2", "freq_pct_type1", "freq_pct_type2"]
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
