from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import (
    apply_y_axis_engineering_magnitude,
    load_plot_style,
    create_figure,
    mathtext_italic_name_roman_unit,
    set_log_axis_minor_within_decade,
    setup_log_y_right_twin_per_decade_no_minor,
)
from src.common.export import export_figure_bundle


def _mask_xy(
    x: np.ndarray, y: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    m = (
        np.isfinite(x)
        & np.isfinite(y)
        & (y > 0)
    )
    return x[m], y[m]


def _series_from_sheet_columns(df: pd.DataFrame) -> list[tuple[np.ndarray, np.ndarray]]:
    out: list[tuple[np.ndarray, np.ndarray]] = []
    x0 = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    for j in range(1, df.shape[1]):
        y0 = pd.to_numeric(df.iloc[:, j], errors="coerce").to_numpy(dtype=float)
        x0c, y0c = _mask_xy(x0, y0)
        if x0c.size:
            out.append((x0c, y0c))
    return out


def _load_fig1a_iv_data() -> tuple[list[tuple[np.ndarray, np.ndarray]], list[tuple[np.ndarray, np.ndarray]], pd.DataFrame]:
    path = "data/processed/iv before RHCS.xlsx"
    t1 = read_excel(path, sheet_name="Type 1", header=0)
    t1_2 = read_excel(path, sheet_name="Type1_2", header=0)
    t2 = read_excel(path, sheet_name="Type 2", header=None)
    t2_2 = read_excel(path, sheet_name="Type 2_2", header=0)

    # Type 2: 列 0/1 与 2/3 为重复 x–y 对，仅取 0 与 1,4,5,6
    t2_use = t2[[0, 1, 4, 5, 6]].copy()

    left: list[tuple[np.ndarray, np.ndarray]] = []
    for src in (t1, t1_2):
        left.extend(_series_from_sheet_columns(src))
    right: list[tuple[np.ndarray, np.ndarray]] = []
    right.extend(_series_from_sheet_columns(t2_use))
    right.extend(_series_from_sheet_columns(t2_2))

    rows: list[dict] = []
    for label, ser in (("Type1+Type1_2", left), ("Type2+Type2_2", right)):
        for i, (xx, yy) in enumerate(ser, start=1):
            for xi, yi in zip(xx, yy):
                rows.append(
                    {
                        "group": label,
                        "series": i,
                        "x": xi,
                        "y": yi,
                    }
                )
    out_df = pd.DataFrame(rows)

    return left, right, out_df


def _plot_cascade(
    ax: mpl.axes.Axes,
    series: list[tuple[np.ndarray, np.ndarray]],
    *,
    color: str,
    linestyle: str,
    linewidth: float,
    alpha: float,
) -> None:
    for xx, yy in series:
        ax.plot(
            xx,
            yy,
            color=color,
            linestyle=linestyle,
            linewidth=linewidth,
            alpha=alpha,
        )


def main() -> None:
    cfg = read_yaml("configs/figures/fig1a.yaml")
    style = load_plot_style(cfg["layout"])
    left, right, export_df = _load_fig1a_iv_data()

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=False,
        x_minor_subdivisions=2,
        y_minor_subdivisions=2,
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )
    y_min = float(cfg["y_log_min"])
    y_max = float(cfg["y_log_max"])
    x_min, x_max = float(cfg["x_min"]), float(cfg["x_max"])
    x_maj = float(cfg["x_major_step"])

    ax.set_xlim(x_min, x_max)
    ax.xaxis.set_major_locator(MultipleLocator(x_maj))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])
    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(mathtext_italic_name_roman_unit(t_title))
    else:
        ax.set_title(None)

    ax.set_yscale("log", base=10)
    ax.set_ylim(y_min, y_max)
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0,), numticks=100))
    if cfg.get("y_use_engineering_magnitude", True):
        u = str(cfg.get("y_engineering_unit", ""))
        raw = cfg.get("y_log_label_at_values")
        label_at: list[float] | None = None
        if raw is not None and len(raw) > 0:
            label_at = [float(x) for x in raw]
        raw_ov = cfg.get("y_log_tick_label_overrides")
        ov_dict: dict[float, str] | None = None
        if raw_ov:
            ov_dict = {float(item["value"]): str(item["label"]) for item in raw_ov}
        apply_y_axis_engineering_magnitude(
            ax, unit=u, label_at_values=label_at, label_text_overrides=ov_dict
        )
    set_log_axis_minor_within_decade(ax, axis="y")
    ax.axhline(
        1.0e-9,
        color=ax.spines["left"].get_edgecolor(),
        ls="-.",
        linewidth=float(style.get("axes_spine_width", 0.71)),
        zorder=3.0,
    )

    ax2 = ax.twinx()
    setup_log_y_right_twin_per_decade_no_minor(ax, ax2)

    pal = read_yaml("configs/plotting/colors.yaml")
    t1c = str(pal["blue"])
    t2c = str(pal["yellow"])
    lw = float(cfg.get("line_width", float(style.get("line_width", 0.6)) * 1.2))
    la = float(style.get("line_alpha", 1.0))
    _plot_cascade(
        ax, right, color=t2c, linestyle="-", linewidth=lw, alpha=la
    )
    _plot_cascade(
        ax, left, color=t1c, linestyle="-", linewidth=lw, alpha=la
    )

    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))

    export_figure_bundle(
        fig=fig,
        figure_id=cfg["figure_id"],
        data_df=export_df,
        title=t_title or cfg.get("figure_id", "fig1a"),
        layout=cfg["layout"],
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
