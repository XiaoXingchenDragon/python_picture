from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from src.common.data import fit_line, tidy_series_dataframe
from src.common.export import export_figure_bundle
from src.common.io import read_yaml
from src.common.styles import create_figure, mathtext_italic_name_roman_unit


def _example_data() -> pd.DataFrame:
    """Small synthetic dataset so a fresh clone can render a figure immediately."""
    x = np.linspace(0.0, 10.0, 21)
    y = 1.0 - np.exp(-x / 3.0)
    y += 0.035 * np.sin(1.7 * x)
    return tidy_series_dataframe([("synthetic", 1, x, y)])


def main() -> None:
    cfg = read_yaml("configs/figures/example_line_plot.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    palette = read_yaml("configs/plotting/colors.yaml")
    data = _example_data()

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    x = data["x"].to_numpy(dtype=float)
    y = data["y"].to_numpy(dtype=float)
    line_color = str(palette[str(cfg.get("line_color_key", "blue"))])
    marker_color = str(palette[str(cfg.get("marker_color_key", "yellow"))])
    fit_color = str(palette[str(cfg.get("fit_color_key", "red"))])
    ref_color = str(palette[str(cfg.get("reference_line_color_key", "gray"))])

    ax.plot(
        x,
        y,
        color=line_color,
        linewidth=float(style.get("line_width", 0.6)) * 1.5,
        zorder=2.0,
    )
    ax.scatter(
        x,
        y,
        s=(float(style.get("marker_size", 2.0)) * 5.0) ** 2,
        c=marker_color,
        edgecolors=str(cfg.get("marker_edge_color", "#000000")),
        linewidths=max(0.2, float(style.get("line_width", 0.6))),
        zorder=3.0,
    )

    slope, intercept = fit_line(x, y)
    x_fit = np.linspace(float(cfg["x_min"]), float(cfg["x_max"]), 200)
    ax.plot(
        x_fit,
        slope * x_fit + intercept,
        color=fit_color,
        linestyle="--",
        linewidth=float(style.get("line_width", 0.6)),
        zorder=2.5,
    )
    ax.axhline(
        1.0,
        color=ref_color,
        linestyle="-.",
        linewidth=float(style.get("axes_spine_width", 0.7)),
        zorder=1.5,
    )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))
    ax.set_title(str(cfg.get("title", "")))

    export_df = data.copy()
    export_df["fit_slope"] = slope
    export_df["fit_intercept"] = intercept
    export_figure_bundle(
        fig=fig,
        figure_id=str(cfg["figure_id"]),
        data_df=export_df,
        title=str(cfg.get("title") or cfg["figure_id"]),
        layout=str(cfg["layout"]),
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
