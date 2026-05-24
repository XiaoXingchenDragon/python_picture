from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator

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
        # 过滤：在 x=1 处若该组曲线值 >10，则整组剔除
        at_one = np.isclose(xx, 1.0, atol=1e-9, rtol=0.0)
        if np.any(at_one) and np.nanmax(yy[at_one]) > 10.0:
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
    cfg = read_yaml("configs/figures/fig2b.yaml")
    style = load_plot_style(cfg["layout"])
    pal = read_yaml("configs/plotting/colors.yaml")

    path = str(cfg["data_file"])
    all_series, export_df = _series_from_sheet(path, str(cfg["data_sheet"]))

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 1)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 1)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    c_yellow = str(pal["yellow"])
    lw = float(cfg.get("line_width", float(style.get("line_width", 0.36)) * 1.2))
    la = float(style.get("line_alpha", 1.0))
    la_left = 0.3
    for xx, yy in all_series:
        m_left = xx < 0.25
        m_right = ~m_left
        if np.any(m_left):
            ax.plot(xx[m_left], yy[m_left], color=c_yellow, linewidth=lw, alpha=la_left, zorder=2.0)
        if np.any(m_right):
            ax.plot(xx[m_right], yy[m_right], color=c_yellow, linewidth=lw, alpha=la, zorder=2.0)

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))

    def _fmt_x(v: float, _pos: int | None) -> str:
        iv = int(round(v))
        if np.isclose(v, float(iv), atol=1e-9, rtol=0.0):
            return str(iv)
        return f"{v:g}"

    ax.xaxis.set_major_formatter(FuncFormatter(_fmt_x))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.yaxis.set_major_formatter(
        FuncFormatter(
            lambda v, _p: "" if np.isclose(v, 0.0, atol=1e-12, rtol=0.0) else f"{v:g}"
        )
    )
    # 在 ref_vline_x（默认 2.32）处添加与坐标轴同粗的点划线
    ref_x = float(cfg.get("ref_vline_x", 2.32))
    ax.axvline(
        ref_x,
        color=ax.spines["left"].get_edgecolor(),
        ls="-.",
        linewidth=float(style.get("axes_spine_width", 0.71)),
        zorder=3.0,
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
