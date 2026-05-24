from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _load_multiseries(path: str, sheet: str) -> tuple[list[tuple[np.ndarray, np.ndarray]], pd.DataFrame]:
    # 此处数据无列名，首列为 x，后续每列为一条 y 曲线。
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[1] < 2:
        return [], pd.DataFrame(columns=["group", "series", "x", "y"])

    x = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    series_list: list[tuple[np.ndarray, np.ndarray]] = []
    rows: list[dict[str, float | str | int]] = []
    for j in range(1, df.shape[1]):
        y = pd.to_numeric(df.iloc[:, j], errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(x) & np.isfinite(y)
        xx = x[m]
        yy = y[m]
        if xx.size == 0:
            continue
        series_list.append((xx, yy))
        for xi, yi in zip(xx, yy):
            rows.append({"group": sheet, "series": j, "x": float(xi), "y": float(yi)})

    return series_list, pd.DataFrame(rows)


def main() -> None:
    cfg = read_yaml("configs/figures/fig6a.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    pal = read_yaml("configs/plotting/colors.yaml")

    data_file = str(cfg["data_file"])
    electron_series, electron_df = _load_multiseries(data_file, str(cfg.get("electron_sheet", "electron")))
    hole_series, hole_df = _load_multiseries(data_file, str(cfg.get("hole_sheet", "hole")))
    export_df = pd.concat([electron_df, hole_df], ignore_index=True)

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    base_lw = float(style.get("line_width", 0.36))
    line_w = base_lw * float(cfg.get("line_width_scale", 1.0))
    electron_color = str(pal[str(cfg.get("electron_color_key", "blue"))])
    hole_color = str(pal[str(cfg.get("hole_color_key", "red"))])

    for xx, yy in electron_series:
        ax.plot(xx, yy, color=electron_color, linewidth=line_w, alpha=1.0, zorder=2.2)
    for xx, yy in hole_series:
        ax.plot(xx, yy, color=hole_color, linewidth=line_w, alpha=1.0, zorder=2.2)

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))

    t_title = str(cfg.get("title", "")).strip()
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
