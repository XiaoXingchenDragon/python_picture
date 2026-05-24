from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _should_hide_group(xx: np.ndarray, yy: np.ndarray, *, x_target: float, y_threshold: float) -> bool:
    at_x = np.isclose(xx, x_target, atol=1e-9, rtol=0.0)
    if not np.any(at_x):
        return False
    return bool(np.any(yy[at_x] < y_threshold))


def _excel_header_from_cfg(cfg: dict) -> int | None:
    raw = cfg.get("excel_header", 0)
    if raw is None or (isinstance(raw, str) and raw.strip().lower() in ("none", "null")):
        return None
    return int(raw)


def _load_type1_series(
    path: str,
    sheet: str,
    *,
    hide_x: float,
    hide_y_below: float,
    header: int | None = 0,
) -> tuple[list[tuple[np.ndarray, np.ndarray]], pd.DataFrame]:
    df = read_excel(path, sheet_name=sheet, header=header)
    x0 = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    series_list: list[tuple[np.ndarray, np.ndarray]] = []
    rows: list[dict] = []
    for j in range(1, df.shape[1]):
        y0 = pd.to_numeric(df.iloc[:, j], errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(x0) & np.isfinite(y0) & (x0 >= 0.0)
        xx = x0[m]
        yy = y0[m]
        if xx.size == 0:
            continue
        if _should_hide_group(xx, yy, x_target=hide_x, y_threshold=hide_y_below):
            continue
        series_list.append((xx, yy))
        for xi, yi in zip(xx, yy):
            rows.append({"group": "Type1", "series": j, "x": float(xi), "y": float(yi)})
    export_df = pd.DataFrame(rows)
    return series_list, export_df


def _load_avg(
    path: str,
    sheet: str,
    *,
    hide_x: float,
    hide_y_below: float,
    header: int | None = 0,
) -> tuple[np.ndarray, np.ndarray, pd.DataFrame]:
    df = read_excel(path, sheet_name=sheet, header=header)
    x = pd.to_numeric(df.iloc[:, 0], errors="coerce").to_numpy(dtype=float)
    y = pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(dtype=float)
    m = np.isfinite(x) & np.isfinite(y) & (x >= 0.0)
    xx = x[m]
    yy = y[m]
    if _should_hide_group(xx, yy, x_target=hide_x, y_threshold=hide_y_below):
        xx = np.array([], dtype=float)
        yy = np.array([], dtype=float)
    export_df = pd.DataFrame({"group": "avg", "series": 0, "x": xx, "y": yy})
    return xx, yy, export_df


def main() -> None:
    cfg = read_yaml("configs/figures/fig03.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    pal = read_yaml("configs/plotting/colors.yaml")

    hide_x = float(cfg.get("hide_group_at_x", 1.5))
    hide_y_below = float(cfg.get("hide_group_y_below", 0.2))
    excel_header = _excel_header_from_cfg(cfg)
    type1_series, type1_df = _load_type1_series(
        str(cfg["data_file"]),
        str(cfg.get("type1_sheet", "Type1")),
        hide_x=hide_x,
        hide_y_below=hide_y_below,
        header=excel_header,
    )
    x_avg, y_avg, avg_df = _load_avg(
        str(cfg["data_file"]),
        str(cfg.get("avg_sheet", "avg")),
        hide_x=hide_x,
        hide_y_below=hide_y_below,
        header=excel_header,
    )
    export_df = pd.concat([type1_df, avg_df], ignore_index=True)

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    base_lw = float(style.get("line_width", 0.36))
    lw_type1 = base_lw * float(cfg.get("type1_linewidth_scale", 1.5))
    lw_avg = base_lw * float(cfg.get("avg_linewidth_scale", 2.0))
    type1_color = str(pal[str(cfg.get("type1_color_key", "light_blue"))])
    avg_color = str(pal[str(cfg.get("avg_color_key", "blue"))])

    for xx, yy in type1_series:
        ax.plot(xx, yy, color=type1_color, linewidth=lw_type1, alpha=1.0, zorder=2.0)

    # Keep avg line on top as requested.
    if x_avg.size > 0:
        ax.plot(x_avg, y_avg, color=avg_color, linewidth=lw_avg, alpha=1.0, zorder=3.5)

    ref_xs = [float(v) for v in cfg.get("ref_vlines_x", [1.25, 2.75])]
    ref_color = str(pal[str(cfg.get("ref_vlines_color_key", "gray"))])
    ref_ls = str(cfg.get("ref_vlines_linestyle", "-."))
    ref_lw = float(style.get("axes_spine_width", base_lw))
    for xv in ref_xs:
        ax.axvline(x=xv, color=ref_color, linestyle=ref_ls, linewidth=ref_lw, zorder=2.6)
    extra_ref_xs = [float(v) for v in cfg.get("ref_vlines_extra_x", [])]
    if extra_ref_xs:
        extra_ref_color = str(pal[str(cfg.get("ref_vlines_extra_color_key", "red"))])
        extra_ref_ls = str(cfg.get("ref_vlines_extra_linestyle", ref_ls))
        segment = "ref_vlines_extra_y_min" in cfg and "ref_vlines_extra_y_max" in cfg
        if segment:
            y_lo = float(cfg["ref_vlines_extra_y_min"])
            y_hi = float(cfg["ref_vlines_extra_y_max"])
            for xv in extra_ref_xs:
                ax.vlines(
                    xv,
                    y_lo,
                    y_hi,
                    colors=extra_ref_color,
                    linestyles=extra_ref_ls,
                    linewidth=ref_lw,
                    zorder=2.7,
                )
        else:
            for xv in extra_ref_xs:
                ax.axvline(
                    x=xv,
                    color=extra_ref_color,
                    linestyle=extra_ref_ls,
                    linewidth=ref_lw,
                    zorder=2.7,
                )

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    x_major_step = float(cfg["x_major_step"])
    x_min = float(cfg["x_min"])
    x_max = float(cfg["x_max"])
    extra_ticks = np.array([float(v) for v in cfg.get("x_major_ticks_extra", [])], dtype=float)
    if extra_ticks.size:
        base_ticks = np.arange(x_min, x_max + 1e-12, x_major_step, dtype=float)
        major_ticks = np.unique(np.concatenate([base_ticks, extra_ticks]))
        major_ticks = major_ticks[(major_ticks >= x_min - 1e-12) & (major_ticks <= x_max + 1e-12)]
        ax.xaxis.set_major_locator(FixedLocator(major_ticks.tolist()))
    else:
        ax.xaxis.set_major_locator(MultipleLocator(x_major_step))
    _special_x = [float(v) for v in cfg.get("x_major_ticks_extra", [])]

    def _fmt_x(v: float, _pos: int | None) -> str:
        for sx in _special_x:
            if np.isclose(v, sx, atol=1e-9, rtol=0.0):
                return f"{sx:.2f}"
        iv = int(round(v))
        if np.isclose(v, float(iv), atol=1e-9, rtol=0.0):
            return str(iv)
        return f"{v:g}"

    ax.xaxis.set_major_formatter(FuncFormatter(_fmt_x))
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))
    y_label_math = str(cfg.get("y_label_mathtext", "")).strip()
    if y_label_math:
        ax.set_ylabel(y_label_math)
    else:
        ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])
    if "ylabel_position_data_y" in cfg:
        y_min = float(cfg["y_min"])
        y_max = float(cfg["y_max"])
        y_data = float(cfg["ylabel_position_data_y"])
        y_frac = 0.5 if np.isclose(y_max, y_min) else (y_data - y_min) / (y_max - y_min)
        y_frac = float(np.clip(y_frac, 0.0, 1.0))
        x_pos, _ = ax.yaxis.get_label().get_position()
        ax.yaxis.set_label_coords(float(x_pos), y_frac)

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
