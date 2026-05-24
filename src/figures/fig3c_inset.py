from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure
from src.common.export import export_figure_bundle

_XLABEL_RSE = r"$\mathit{R}_{\mathit{SE}}\,\mathrm{(\Omega)}$"
_YLABEL_DRSE = r"$\mathit{\Delta R}_{\mathit{SE}}\,\mathrm{(\Omega)}$"


def _read_xy_sheet(path: str, sheet: str) -> pd.DataFrame:
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[1] < 2:
        raise ValueError(f"{sheet} must contain at least 2 columns (x, y).")
    out = pd.DataFrame(
        {
            "x": pd.to_numeric(df.iloc[:, 0], errors="coerce"),
            "y": pd.to_numeric(df.iloc[:, 1], errors="coerce"),
        }
    ).dropna(subset=["x", "y"])
    return out.reset_index(drop=True)


def _fit_line(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    if x.size < 2:
        raise ValueError("At least two data points are required for linear fitting.")
    slope, intercept = np.polyfit(x, y, deg=1)
    return float(slope), float(intercept)


def main() -> None:
    cfg = read_yaml("configs/figures/fig3c_inset.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    palette = read_yaml("configs/plotting/colors.yaml")

    data_file = str(cfg["data_file"])
    type1 = _read_xy_sheet(data_file, str(cfg.get("type1_sheet", "Type1")))
    type2 = _read_xy_sheet(data_file, str(cfg.get("type2_sheet", "Type2")))

    all_xy = pd.concat(
        [
            type1.assign(group="Type1"),
            type2.assign(group="Type2"),
        ],
        ignore_index=True,
    )
    x_all = all_xy["x"].to_numpy(dtype=float)
    y_all = all_xy["y"].to_numpy(dtype=float)
    slope, intercept = _fit_line(x_all, y_all)

    x_min = float(cfg["x_min"])
    x_max = float(cfg["x_max"])
    x_fit = np.linspace(x_min, x_max, 200, dtype=float)
    y_fit = slope * x_fit + intercept

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    type1_color = str(palette[str(cfg.get("type1_color_key", "blue"))])
    type2_color = str(palette[str(cfg.get("type2_color_key", "yellow"))])
    fit_color = str(cfg.get("fit_line_color", "#000000"))
    alpha = float(cfg.get("scatter_alpha", 0.5))
    edge_color = str(cfg.get("scatter_edge_color", "#000000"))
    edge_scale = float(cfg.get("scatter_edge_width_scale", 0.8))
    marker_size = float(style.get("marker_size", 1.8))
    marker_diameter_scale = float(cfg.get("scatter_diameter_scale", 1.0))
    line_width = float(style.get("line_width", 0.36))
    fit_width_scale = float(cfg.get("fit_line_width_scale", 1.0))

    ax.scatter(
        type1["x"].to_numpy(dtype=float),
        type1["y"].to_numpy(dtype=float),
        s=(marker_size * 5.0 * marker_diameter_scale) ** 2,
        c=type1_color,
        alpha=alpha,
        edgecolors=edge_color,
        linewidths=max(0.2, line_width * edge_scale),
        zorder=2.0,
    )
    ax.scatter(
        type2["x"].to_numpy(dtype=float),
        type2["y"].to_numpy(dtype=float),
        s=(marker_size * 5.0 * marker_diameter_scale) ** 2,
        c=type2_color,
        alpha=alpha,
        edgecolors=edge_color,
        linewidths=max(0.2, line_width * edge_scale),
        zorder=2.0,
    )
    fit_line, = ax.plot(
        x_fit,
        y_fit,
        color=fit_color,
        linestyle=str(cfg.get("fit_linestyle", "--")),
        linewidth=max(0.3, line_width * fit_width_scale),
        zorder=3.0,
    )
    fit_dashes = cfg.get("fit_line_dashes")
    if fit_dashes:
        fit_line.set_dashes([float(x) for x in fit_dashes])

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.set_xlabel(_XLABEL_RSE)
    ax.set_ylabel(_YLABEL_DRSE)
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)

    export_df = all_xy.copy()
    export_df["fit_slope"] = slope
    export_df["fit_intercept"] = intercept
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
