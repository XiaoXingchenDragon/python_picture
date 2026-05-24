from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, load_plot_style, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _read_group_values(path: str, sheet: str) -> np.ndarray:
    df = read_excel(path, sheet_name=sheet, header=None)
    vals = pd.to_numeric(df.iloc[:, 0], errors="coerce").dropna().to_numpy(dtype=float)
    if vals.size == 0:
        raise ValueError(f"No numeric data found in sheet: {sheet}")
    return vals


def _quartile_stats(values: np.ndarray) -> dict[str, float]:
    q25, q50, q75 = np.percentile(values, [25, 50, 75])
    return {
        "min": float(np.min(values)),
        "q25": float(q25),
        "q50": float(q50),
        "q75": float(q75),
        "max": float(np.max(values)),
        "n": float(values.size),
    }


def _x_tick_label(v: float, _pos: int | None) -> str:
    if np.isclose(v, 0.0, atol=1e-12, rtol=0.0):
        return "Type Ⅰ"
    if np.isclose(v, 1.0, atol=1e-12, rtol=0.0):
        return "Type Ⅱ"
    return ""


def main() -> None:
    cfg = read_yaml("configs/figures/fig1d.yaml")
    style = load_plot_style(cfg["layout"])
    pal = read_yaml("configs/plotting/colors.yaml")

    path = str(cfg["data_file"])
    t1_vals = _read_group_values(path, str(cfg["type1_sheet"]))
    t2_vals = _read_group_values(path, str(cfg["type2_sheet"]))
    t1 = _quartile_stats(t1_vals)
    t2 = _quartile_stats(t2_vals)

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 0)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 3)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    xs = np.array([0.0, 1.0], dtype=float)
    mins = np.array([t1["min"], t2["min"]], dtype=float)
    q25s = np.array([t1["q25"], t2["q25"]], dtype=float)
    meds = np.array([t1["q50"], t2["q50"]], dtype=float)
    q75s = np.array([t1["q75"], t2["q75"]], dtype=float)
    maxs = np.array([t1["max"], t2["max"]], dtype=float)
    colors = [str(pal["blue"]), str(pal["yellow"])]
    bar_w = 0.28 * 1.5
    lw = float(style.get("line_width", 0.36))
    whisker_lw = 0.9 * lw * 1.5
    cap_half_w = 0.06 * 2.5

    ax.bar(
        xs,
        q75s - q25s,
        width=bar_w,
        bottom=q25s,
        color=colors,
        edgecolor=colors,
        linewidth=0.5 * lw,
        zorder=2.0,
    )
    # 误差棒竖线仅画在 IQR 色块外：min->q25 与 q75->max
    ax.vlines(xs, mins, q25s, colors="black", linewidth=whisker_lw, zorder=3.0)
    ax.vlines(xs, q75s, maxs, colors="black", linewidth=whisker_lw, zorder=3.0)
    # 误差棒水平帽（宽度增至原先 2.5 倍）
    ax.hlines(mins, xs - cap_half_w, xs + cap_half_w, colors="black", linewidth=whisker_lw, zorder=3.1)
    ax.hlines(maxs, xs - cap_half_w, xs + cap_half_w, colors="black", linewidth=whisker_lw, zorder=3.1)
    for x, m in zip(xs, meds):
        ax.hlines(
            y=m,
            xmin=x - 0.5 * bar_w,
            xmax=x + 0.5 * bar_w,
            colors="black",
            linewidth=lw,
            zorder=3.2,
        )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.xaxis.set_major_formatter(FuncFormatter(_x_tick_label))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.tick_params(axis="x", which="major", pad=float(style.get("tick_label_pad", 0.65)) + 2.0)
    for tick in ax.get_xticklabels():
        tick.set_fontstyle("italic")
        tick.set_fontfamily("DejaVu Sans")

    # 按模板约定：轴名除单位外斜体，单位正体。
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)

    export_df = pd.DataFrame(
        [
            {"group": "Type1", "x": 0.0, **t1},
            {"group": "Type2", "x": 1.0, **t2},
        ]
    )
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
