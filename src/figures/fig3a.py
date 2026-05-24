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


def _mask_xy(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m = np.isfinite(x) & np.isfinite(y) & (y > 0)
    return x[m], y[m]


def _series_from_sheet(path: str, sheet: str) -> list[tuple[np.ndarray, np.ndarray]]:
    df = read_excel(path, sheet_name=sheet, header=None)
    x0 = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    out: list[tuple[np.ndarray, np.ndarray]] = []
    for j in range(1, df.shape[1]):
        y0 = pd.to_numeric(df.iloc[:, j], errors="coerce").to_numpy(dtype=float)
        xx, yy = _mask_xy(x0, y0)
        if xx.size:
            at_15 = np.isclose(xx, 1.5, atol=1e-9, rtol=0.0)
            if np.any(at_15) and np.nanmax(yy[at_15]) > 1.0e-9:
                continue
            out.append((xx, yy))
    return out


def _hide_top_n_at_x(
    series: list[tuple[np.ndarray, np.ndarray]],
    *,
    x_target: float,
    n_hide: int,
) -> list[tuple[np.ndarray, np.ndarray]]:
    if n_hide <= 0 or not series:
        return series
    candidates: list[tuple[float, int]] = []
    for i, (xx, yy) in enumerate(series):
        at_x = np.isclose(xx, x_target, atol=1e-9, rtol=0.0)
        if np.any(at_x):
            candidates.append((float(np.nanmax(yy[at_x])), i))
    if not candidates:
        return series
    candidates.sort(key=lambda t: t[0], reverse=True)
    hidden_idx = {idx for _, idx in candidates[:n_hide]}
    return [s for i, s in enumerate(series) if i not in hidden_idx]


def _load_data(cfg: dict) -> tuple[list[tuple[np.ndarray, np.ndarray]], list[tuple[np.ndarray, np.ndarray]], pd.DataFrame]:
    path = str(cfg["data_file"])
    after_sheet = str(cfg.get("after_sheet", "after"))
    before_sheet = str(cfg.get("before_sheet", "before"))

    after_series = _series_from_sheet(path, after_sheet)
    before_series = _series_from_sheet(path, before_sheet)
    # 仅针对 after：在已应用基础过滤后，再隐藏 x=1.5 处 y 最大的两组
    after_series = _hide_top_n_at_x(after_series, x_target=1.5, n_hide=2)

    rows: list[dict] = []
    for group, series in (("after", after_series), ("before", before_series)):
        for i, (xx, yy) in enumerate(series, start=1):
            for xi, yi in zip(xx, yy):
                rows.append({"group": group, "series": i, "x": xi, "y": yi})
    out_df = pd.DataFrame(rows)
    return after_series, before_series, out_df


def _plot_cascade(
    ax: mpl.axes.Axes,
    series: list[tuple[np.ndarray, np.ndarray]],
    *,
    color: str,
    linewidth: float,
    alpha: float,
) -> None:
    for xx, yy in series:
        ax.plot(xx, yy, color=color, linestyle="-", linewidth=linewidth, alpha=alpha)


def main() -> None:
    cfg = read_yaml("configs/figures/fig3a.yaml")
    style = load_plot_style(cfg["layout"])
    pal = read_yaml("configs/plotting/colors.yaml")
    after, before, export_df = _load_data(cfg)

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=False,
        x_minor_subdivisions=2,
        y_minor_subdivisions=2,
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(mathtext_italic_name_roman_unit(t_title))

    ax.set_yscale("log", base=10)
    ax.set_ylim(float(cfg["y_log_min"]), float(cfg["y_log_max"]))
    ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1.0,), numticks=100))
    if cfg.get("y_use_engineering_magnitude", True):
        unit = str(cfg.get("y_engineering_unit", ""))
        raw = cfg.get("y_log_label_at_values")
        label_at: list[float] | None = None
        if raw is not None and len(raw) > 0:
            label_at = [float(x) for x in raw]
        raw_ov = cfg.get("y_log_tick_label_overrides")
        ov_dict: dict[float, str] | None = None
        if raw_ov:
            ov_dict = {float(item["value"]): str(item["label"]) for item in raw_ov}
        apply_y_axis_engineering_magnitude(
            ax, unit=unit, label_at_values=label_at, label_text_overrides=ov_dict
        )
    set_log_axis_minor_within_decade(ax, axis="y")
    ax2 = ax.twinx()
    setup_log_y_right_twin_per_decade_no_minor(ax, ax2)

    lw = float(cfg.get("line_width", float(style.get("line_width", 0.6)) * 1.2))
    la = float(style.get("line_alpha", 1.0))
    _plot_cascade(ax, before, color=str(pal["blue"]), linewidth=lw, alpha=la)
    _plot_cascade(ax, after, color=str(pal["red"]), linewidth=lw, alpha=la)

    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))

    export_figure_bundle(
        fig=fig,
        figure_id=cfg["figure_id"],
        data_df=export_df,
        title=t_title or cfg.get("figure_id", "fig3a"),
        layout=cfg["layout"],
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
