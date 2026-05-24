from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from matplotlib.colors import to_rgb

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _blend_hex(c0: str, c1: str, t: float) -> str:
    a = np.array(to_rgb(c0), dtype=float)
    b = np.array(to_rgb(c1), dtype=float)
    c = np.clip((1.0 - t) * a + t * b, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(
        int(round(c[0] * 255.0)),
        int(round(c[1] * 255.0)),
        int(round(c[2] * 255.0)),
    )


def _load_series(
    path: str,
    sheet: str,
    x_scale: float,
    *,
    selected_voltages: list[float] | None = None,
) -> tuple[np.ndarray, list[tuple[float, np.ndarray, np.ndarray]], pd.DataFrame]:
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[0] < 2 or df.shape[1] < 2:
        raise ValueError("Expected first row voltages and following rows data columns.")

    voltages = pd.to_numeric(df.iloc[0, 1:], errors="coerce").to_numpy(dtype=float)
    x_raw = pd.to_numeric(df.iloc[1:, 0], errors="coerce").to_numpy(dtype=float)
    x = x_raw * x_scale

    series: list[tuple[float, np.ndarray, np.ndarray]] = []
    rows: list[dict] = []
    selected_set: set[float] | None = None
    if selected_voltages:
        selected_set = {float(v) for v in selected_voltages}

    for j, v in enumerate(voltages, start=1):
        if not np.isfinite(v):
            continue
        if selected_set is not None and not any(np.isclose(v, sv, atol=1e-9, rtol=0.0) for sv in selected_set):
            continue
        y = pd.to_numeric(df.iloc[1:, j], errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(x) & np.isfinite(y)
        xx = x[m]
        yy = y[m]
        if xx.size == 0:
            continue
        series.append((float(v), xx, yy))
        for xi, yi in zip(xx, yy):
            rows.append({"voltage_V": float(v), "x": float(xi), "y": float(yi)})

    export_df = pd.DataFrame(rows)
    return voltages, series, export_df


def main() -> None:
    cfg = read_yaml("configs/figures/fig4a.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    pal = read_yaml("configs/plotting/colors.yaml")

    _, series, export_df = _load_series(
        str(cfg["data_file"]),
        str(cfg.get("data_sheet", "Sheet1")),
        float(cfg.get("x_scale", 1000.0)),
        selected_voltages=[float(v) for v in cfg.get("selected_voltages", [])],
    )

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    c_low = str(pal[str(cfg.get("low_voltage_color_key", "light_blue"))])
    c_high = str(pal[str(cfg.get("high_voltage_color_key", "blue"))])
    base_lw = float(style.get("line_width", 0.36))
    lw = base_lw * float(cfg.get("line_width_scale", 1.0))
    marker_size = float(style.get("marker_size", 1.77)) * float(cfg.get("marker_size_scale", 1.0))

    v_vals = np.array([v for v, _, _ in series], dtype=float)
    v_min = float(np.nanmin(v_vals)) if v_vals.size else 0.0
    v_max = float(np.nanmax(v_vals)) if v_vals.size else 1.0
    v_span = max(1e-12, v_max - v_min)

    for v, xx, yy in series:
        t = (v - v_min) / v_span
        color = _blend_hex(c_low, c_high, float(t))
        ax.plot(
            xx,
            yy,
            color=color,
            linewidth=lw,
            marker="o",
            markersize=marker_size,
            markerfacecolor=color,
            markeredgewidth=0.0,
            zorder=2.5,
        )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))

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
