from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, load_plot_style, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _read_before_after_with_error(path: str, sheet: str) -> tuple[float, float, float, float]:
    df = read_excel(path, sheet_name=sheet, header=0)
    if df.empty or df.shape[1] < 4:
        raise ValueError(f"Expected at least 4 columns in {path}:{sheet}")
    row = df.iloc[0]
    before = float(pd.to_numeric(row.iloc[0], errors="coerce"))
    before_err = float(pd.to_numeric(row.iloc[1], errors="coerce"))
    after = float(pd.to_numeric(row.iloc[2], errors="coerce"))
    after_err = float(pd.to_numeric(row.iloc[3], errors="coerce"))
    if not np.all(np.isfinite([before, before_err, after, after_err])):
        raise ValueError(f"Invalid numeric values in first row of {path}:{sheet}")
    return before, before_err, after, after_err


def main() -> None:
    cfg = read_yaml("configs/figures/fig3b_inset.yaml")
    style = load_plot_style(cfg["layout"])
    pal = read_yaml("configs/plotting/colors.yaml")

    before, before_err, after, after_err = _read_before_after_with_error(
        str(cfg["data_file"]),
        str(cfg.get("data_sheet", "Sheet1")),
    )

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=False,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 0)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 1)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    xs = np.array([0.0, 1.0], dtype=float)
    ys = np.array([before, after], dtype=float)
    yerr = np.array([before_err, after_err], dtype=float)
    colors = [
        str(pal[str(cfg.get("before_color_key", "yellow"))]),
        str(pal[str(cfg.get("after_color_key", "red"))]),
    ]

    lw = float(style.get("line_width", 0.6))
    bar_w = 0.55 * 1.1
    ax.bar(
        xs,
        ys,
        width=bar_w,
        color=colors,
        edgecolor=colors,
        linewidth=0.6 * lw,
        zorder=2.0,
    )
    ax.errorbar(
        xs,
        ys,
        yerr=yerr,
        fmt="none",
        ecolor="black",
        elinewidth=1.5 * lw,
        capsize=2.5,
        capthick=1.5 * lw,
        zorder=3.0,
    )

    ax.set_xlim(-0.5, 1.5)
    ax.set_xticks(xs)
    ax.set_xticklabels(["", ""])
    ax.xaxis.set_major_locator(MultipleLocator(1.0))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)

    export_df = pd.DataFrame(
        [
            {"group": "before", "mean": before, "error": before_err},
            {"group": "after", "mean": after, "error": after_err},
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
