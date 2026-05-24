from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, load_plot_style, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _mask_xy(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m = np.isfinite(x) & np.isfinite(y)
    return x[m], y[m]


def _series_from_sheet(path: str, sheet: str) -> tuple[list[tuple[np.ndarray, np.ndarray]], pd.DataFrame]:
    df = read_excel(path, sheet_name=sheet, header=0)
    x0 = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    out: list[tuple[np.ndarray, np.ndarray]] = []
    rows: list[dict] = []
    for j in range(1, df.shape[1]):
        y0 = pd.to_numeric(df.iloc[:, j], errors="coerce").to_numpy(dtype=float)
        xx, yy = _mask_xy(x0, y0)
        if xx.size == 0:
            continue
        out.append((xx, yy))
        for xi, yi in zip(xx, yy):
            rows.append(
                {
                    "sheet": sheet,
                    "series": j,
                    "x": float(xi),
                    "y": float(yi),
                }
            )
    return out, pd.DataFrame(rows)


def main() -> None:
    cfg = read_yaml("configs/figures/fig2a.yaml")
    style = load_plot_style(cfg["layout"])
    pal = read_yaml("configs/plotting/colors.yaml")

    path = str(cfg["data_file"])
    sheets: list[str] = []
    if "data_sheets" in cfg:
        sheets = [str(s).strip() for s in cfg["data_sheets"] if str(s).strip()]
    else:
        for k in ("type1_sheet_1", "type1_sheet_2", "data_sheet"):
            if k in cfg and str(cfg[k]).strip():
                sheets.append(str(cfg[k]).strip())
    # 去重并保持顺序
    sheets = list(dict.fromkeys(sheets))
    if not sheets:
        raise ValueError("No valid sheet names configured for fig2a.")

    all_series: list[tuple[np.ndarray, np.ndarray]] = []
    export_parts: list[pd.DataFrame] = []
    for s in sheets:
        series, df_part = _series_from_sheet(path, s)
        all_series.extend(series)
        export_parts.append(df_part)
    export_df = pd.concat(export_parts, ignore_index=True) if export_parts else pd.DataFrame()

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 1)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 1)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    c_blue = str(pal["blue"])
    lw = float(cfg.get("line_width", float(style.get("line_width", 0.36)) * 1.2))
    la = float(style.get("line_alpha", 1.0))
    la_left = 0.3
    for xx, yy in all_series:
        m_left = xx < 0.25
        m_right = ~m_left
        if np.any(m_left):
            ax.plot(xx[m_left], yy[m_left], color=c_blue, linewidth=lw, alpha=la_left, zorder=2.0)
        if np.any(m_right):
            ax.plot(xx[m_right], yy[m_right], color=c_blue, linewidth=lw, alpha=la, zorder=2.0)

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    y_min = float(cfg["y_min"])
    y_max = float(cfg["y_max"])
    y_step = float(cfg["y_major_step"])
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))

    def _fmt_x(v: float, _pos: int | None) -> str:
        iv = int(round(v))
        if np.isclose(v, float(iv), atol=1e-9, rtol=0.0):
            return str(iv)
        return f"{v:g}"

    ax.xaxis.set_major_formatter(FuncFormatter(_fmt_x))
    base_ticks = np.arange(y_min, y_max + 1e-12, y_step, dtype=float)
    major_ticks = np.unique(np.concatenate([base_ticks, np.array([2.0, 3.0], dtype=float)]))
    major_ticks = major_ticks[(major_ticks >= y_min - 1e-12) & (major_ticks <= y_max + 1e-12)]
    ax.yaxis.set_major_locator(FixedLocator(major_ticks.tolist()))
    # 按要求：保留 0/3 的主刻度线，但不显示其文字标签；新增显示 2。
    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda v, _p: ""
            if (np.isclose(v, 0.0, atol=1e-12, rtol=0.0) or np.isclose(v, 3.0, atol=1e-12, rtol=0.0))
            else f"{v:g}"
        )
    )
    # 强调 y=2/3/4 三条网格线（深灰色，保持网格线虚线风格）
    emph_grid_color = "#6B6B6B"
    emph_grid_lw = max(float(style.get("grid_linewidth", 0.6)), 0.8)
    emph_grid_ls = "--"
    emph_grid_alpha = 0.5
    for yv in (2.0, 3.0, 4.0):
        ax.axhline(
            yv,
            color=emph_grid_color,
            linestyle=emph_grid_ls,
            linewidth=emph_grid_lw,
            alpha=emph_grid_alpha,
            zorder=0.25,
        )

    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)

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
