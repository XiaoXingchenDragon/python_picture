from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import (
    create_figure,
    load_plot_style,
    mathtext_italic_name_roman_unit,
)
from src.common.export import export_figure_bundle

# y 轴含 “(%)” 时 mathtext 须写 \% ，此处用手写式避免转义问题
_YLABEL_FREQ_PCT = r"$\mathit{Freq.}\,\mathrm{(\%)}$"

# 次刻度由本图显式设置（不写在 layout yaml 中）。与 matplotlib AutoMinorLocator(n) 同义
X_MINOR_SUBDIV = 5
Y_MINOR_SUBDIV = 5


def _x_tick_label(value: float, _pos: int | None) -> str:
    if np.isclose(value, 0.0, atol=1e-12, rtol=0.0):
        return "0"
    return f"{value:g}"


def _load_von_frequency(path: str, sheet: str) -> pd.DataFrame:
    df = read_excel(path, sheet_name=sheet, header=0)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def main() -> None:
    cfg = read_yaml("configs/figures/fig1b.yaml")
    style = load_plot_style(cfg["layout"])

    data_path = str(cfg["data_file"])
    sheet = str(cfg["data_sheet"])
    fr = _load_von_frequency(data_path, sheet)

    bin_lo = pd.to_numeric(fr["bin_start"], errors="coerce")
    bin_hi = pd.to_numeric(fr["bin_end"], errors="coerce")
    freq = pd.to_numeric(fr["frequency"], errors="coerce")
    w_arr = (bin_hi - bin_lo).to_numpy(dtype=float)
    w = float(np.nanmedian(w_arr)) if w_arr.size and np.all(np.isfinite(w_arr)) else 0.1
    x0 = bin_lo.to_numpy(dtype=float)
    h_pct = (freq * 100.0).to_numpy(dtype=float)
    # 柱间留空：空档宽度 = 柱宽的 10%（即 w = 柱宽 + 空档 = 1.1×柱宽）
    bar_w = w / 1.1
    x_bar = x0 + (w - bar_w) / 2.0

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=X_MINOR_SUBDIV,
        y_minor_subdivisions=Y_MINOR_SUBDIV,
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    pal = read_yaml("configs/plotting/colors.yaml")
    c_yellow = str(pal["yellow"])
    c_blue = str(pal["blue"])
    lw = float(style.get("line_width", 0.36))
    w_spine = float(style.get("axes_spine_width", 0.71))
    bar_colors = [c_yellow if lo < 1.5 else c_blue for lo in x0]

    ax.bar(
        x_bar,
        h_pct,
        width=bar_w,
        align="edge",
        color=bar_colors,
        edgecolor=bar_colors,
        linewidth=0.5 * lw,
        zorder=2.0,
    )

    x_min, x_max = float(cfg["x_min"]), float(cfg["x_max"])
    x_maj = float(cfg["x_major_step"])
    y_min, y_max = float(cfg["y_min"]), float(cfg["y_max"])
    y_maj = float(cfg["y_major_step"])

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.xaxis.set_major_locator(MultipleLocator(x_maj))
    ax.xaxis.set_major_formatter(FuncFormatter(_x_tick_label))
    ax.yaxis.set_major_locator(MultipleLocator(y_maj))

    ax.axvline(
        1.5,
        color=ax.spines["left"].get_edgecolor(),
        ls="-.",
        linewidth=w_spine,
        zorder=3.0,
    )

    # 量名斜体；单位 (V) 正体
    ax.set_xlabel(r"$\mathit{V}_{\mathit{ON}}\,\mathrm{(V)}$")
    ax.set_ylabel(_YLABEL_FREQ_PCT)
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(mathtext_italic_name_roman_unit(t_title))
    else:
        ax.set_title(None)

    ax.xaxis.set_label_coords(0.5, -0.09, transform=ax.transAxes)

    export_df = fr.assign(
        bar_left=pd.Series(x_bar, index=fr.index),
        bar_width=pd.Series(bar_w, index=fr.index),
        y_plotted_pct=pd.Series(h_pct, index=fr.index),
    )

    export_figure_bundle(
        fig=fig,
        figure_id=cfg["figure_id"],
        data_df=export_df,
        title=t_title or cfg.get("figure_id", "fig1b"),
        layout=cfg["layout"],
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
