from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from matplotlib.ticker import FixedLocator
from matplotlib.ticker import FuncFormatter

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _load_main_xy(path: str, sheet: str) -> tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[1] < 2:
        return (
            np.array([], dtype=float),
            np.array([], dtype=float),
            pd.DataFrame(columns=["group", "series", "x", "y"]),
        )
    x = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    y = pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(dtype=float)
    m = np.isfinite(x) & np.isfinite(y)
    xx = x[m]
    yy = y[m]
    export_df = pd.DataFrame({"group": "Type2 after", "series": 1, "x": xx, "y": yy})
    return xx, yy, export_df


def _load_selected_series(
    path: str,
    sheet: str,
    y_series_indices_1based: list[int],
) -> tuple[list[tuple[int, np.ndarray, np.ndarray]], pd.DataFrame]:
    # ??? x?y_series_indices_1based ??y???????1 ???1? y ???????2???
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[1] < 2:
        return [], pd.DataFrame(columns=["group", "series", "x", "y"])

    x = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    out: list[tuple[int, np.ndarray, np.ndarray]] = []
    rows: list[dict[str, float | str | int]] = []
    for idx1 in y_series_indices_1based:
        col_idx = int(idx1)
        if col_idx <= 0 or col_idx >= df.shape[1]:
            continue
        y = pd.to_numeric(df.iloc[:, col_idx], errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(x) & np.isfinite(y)
        xx = x[m]
        yy = y[m]
        if xx.size == 0:
            continue
        out.append((col_idx, xx, yy))
        for xi, yi in zip(xx, yy):
            rows.append({"group": sheet, "series": col_idx, "x": float(xi), "y": float(yi)})
    return out, pd.DataFrame(rows)


def main() -> None:
    cfg = read_yaml("configs/figures/fig6c.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    pal = read_yaml("configs/plotting/colors.yaml")

    x_main, y_main, df_main = _load_main_xy(
        str(cfg["main_data_file"]),
        str(cfg.get("main_data_sheet", "Type1 before")),
    )
    hole_series, df_hole = _load_selected_series(
        str(cfg["overlay_data_file"]),
        str(cfg.get("overlay_hole_sheet", "hole")),
        [int(v) for v in cfg.get("overlay_hole_series_indices", [7, 8, 9, 10])],
    )
    electron_series, df_electron = _load_selected_series(
        str(cfg["overlay_data_file"]),
        str(cfg.get("overlay_electron_sheet", "electron")),
        [int(v) for v in cfg.get("overlay_electron_series_indices", [6, 7, 8])],
    )
    export_df = pd.concat([df_main, df_hole, df_electron], ignore_index=True)

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    base_lw = float(style.get("line_width", 0.36))
    lw_main = base_lw * float(cfg.get("main_linewidth_scale", 1.2))
    lw_overlay = base_lw * float(cfg.get("overlay_linewidth_scale", 1.0))
    main_color = str(pal[str(cfg.get("main_color_key", "black"))])
    electron_color = str(pal[str(cfg.get("electron_color_key", "blue"))])
    hole_color = str(pal[str(cfg.get("hole_color_key", "red"))])

    electron_bold = {int(v) for v in cfg.get("overlay_electron_bold_series_indices", [])}
    hole_bold = {int(v) for v in cfg.get("overlay_hole_bold_series_indices", [])}
    bold_scale = float(cfg.get("overlay_bold_linewidth_scale", 2.0))
    nonbold_alpha = float(cfg.get("overlay_nonbold_alpha", 0.5))
    for col_idx, xx, yy in electron_series:
        is_bold = col_idx in electron_bold
        lw = lw_overlay * (bold_scale if col_idx in electron_bold else 1.0)
        alpha = 1.0 if is_bold else nonbold_alpha
        ax.plot(xx, yy, color=electron_color, linewidth=lw, alpha=alpha, zorder=2.1)
    for col_idx, xx, yy in hole_series:
        is_bold = col_idx in hole_bold
        lw = lw_overlay * (bold_scale if col_idx in hole_bold else 1.0)
        alpha = 1.0 if is_bold else nonbold_alpha
        ax.plot(xx, yy, color=hole_color, linewidth=lw, alpha=alpha, zorder=2.1)
    if x_main.size > 0:
        ax.plot(x_main, y_main, color=main_color, linewidth=lw_main, alpha=1.0, zorder=3.0)

    ref_lw = float(style.get("axes_spine_width", base_lw))
    ref_ls = str(cfg.get("ref_vlines_linestyle", "-."))
    for xv in [float(v) for v in cfg.get("ref_vlines_gray_x", [])]:
        ax.axvline(
            x=xv,
            color=str(pal[str(cfg.get("ref_vlines_gray_color_key", "gray"))]),
            linestyle=ref_ls,
            linewidth=ref_lw,
            zorder=2.8,
        )
    for xv in [float(v) for v in cfg.get("ref_vlines_black_x", [])]:
        ax.axvline(
            x=xv,
            color=str(pal[str(cfg.get("ref_vlines_black_color_key", "black"))]),
            linestyle=ref_ls,
            linewidth=ref_lw,
            zorder=2.9,
        )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    x_major_step = float(cfg["x_major_step"])
    x_min = float(cfg["x_min"])
    x_max = float(cfg["x_max"])
    base_ticks = np.arange(x_min, x_max + 1e-12, x_major_step, dtype=float)
    extra_ticks = np.array([float(v) for v in cfg.get("x_major_ticks_extra", [])], dtype=float)
    major_ticks = np.unique(np.concatenate([base_ticks, extra_ticks])) if extra_ticks.size else base_ticks
    remove_ticks = np.array([float(v) for v in cfg.get("x_major_ticks_remove", [])], dtype=float)
    if remove_ticks.size:
        keep_mask = np.ones_like(major_ticks, dtype=bool)
        for rv in remove_ticks:
            keep_mask &= ~np.isclose(major_ticks, rv, atol=1e-12, rtol=0.0)
        major_ticks = major_ticks[keep_mask]
    major_ticks = major_ticks[(major_ticks >= x_min - 1e-12) & (major_ticks <= x_max + 1e-12)]
    ax.xaxis.set_major_locator(FixedLocator(major_ticks.tolist()))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    y_hide = [float(v) for v in cfg.get("y_major_labels_hide", [])]
    if y_hide:
        def _fmt_y(v: float, _pos: int | None) -> str:
            for hv in y_hide:
                if np.isclose(v, hv, atol=1e-12, rtol=0.0):
                    return ""
            return f"{v:g}"
        ax.yaxis.set_major_formatter(FuncFormatter(_fmt_y))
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
