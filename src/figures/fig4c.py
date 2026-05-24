from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _load_series(path: str, sheet: str, use_abs_x: bool) -> tuple[list[tuple[np.ndarray, np.ndarray]], pd.DataFrame]:
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[1] < 2:
        raise ValueError("Expected at least 2 columns: x and one y series.")

    x0 = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    if use_abs_x:
        x0 = np.abs(x0)

    series: list[tuple[np.ndarray, np.ndarray]] = []
    rows: list[dict] = []
    for j in range(1, df.shape[1]):
        y0 = pd.to_numeric(df.iloc[:, j], errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(x0) & np.isfinite(y0) & (x0 > 0.0)
        xx = x0[m]
        yy = y0[m]
        if xx.size == 0:
            continue
        series.append((xx, yy))
        for xi, yi in zip(xx, yy):
            rows.append({"series": j, "x": float(xi), "y": float(yi)})
    return series, pd.DataFrame(rows)


def main() -> None:
    cfg = read_yaml("configs/figures/fig4c.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    pal = read_yaml("configs/plotting/colors.yaml")

    series, export_df = _load_series(
        str(cfg["data_file"]),
        str(cfg.get("data_sheet", "Sheet1")),
        bool(cfg.get("x_use_abs", True)),
    )

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    base_lw = float(style.get("line_width", 0.36))
    lw = base_lw * float(cfg.get("line_width_scale", 1.0))
    alpha = float(cfg.get("line_alpha", 1.0))
    line_color = str(pal[str(cfg.get("line_color_key", "yellow"))])
    for xx, yy in series:
        ax.plot(xx, yy, color=line_color, linewidth=lw, alpha=alpha, zorder=2.5)

    ref_xs = [float(v) for v in cfg.get("ref_vlines_x", [1.25, 2.75])]
    ref_color = str(pal[str(cfg.get("ref_vlines_color_key", "gray"))])
    ref_ls = str(cfg.get("ref_vlines_linestyle", "-."))
    ref_lw = float(style.get("axes_spine_width", base_lw))
    for xv in ref_xs:
        ax.axvline(x=xv, color=ref_color, linestyle=ref_ls, linewidth=ref_lw, zorder=2.6)

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))
    y_math = str(cfg.get("y_label_mathtext", "")).strip()
    if y_math:
        ax.set_ylabel(y_math)
    else:
        ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg.get("y_label", ""))))
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)

    export_figure_bundle(
        fig=fig,
        figure_id=str(cfg["figure_id"]),
        data_df=export_df,
        title=t_title or str(cfg["figure_id"]),
        layout=str(cfg["layout"]),
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
