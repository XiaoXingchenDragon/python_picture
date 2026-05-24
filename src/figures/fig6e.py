from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator, NullFormatter, NullLocator

from src.common.io import read_csv, read_yaml
from src.common.styles import create_figure, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _load_series(path: str, x_column: str, series_cfg: list[dict]) -> tuple[list[tuple[str, np.ndarray, np.ndarray]], pd.DataFrame]:
    df = read_csv(path)
    if x_column not in df.columns:
        raise ValueError(f"Missing x column {x_column!r} in {path}")

    grouped = df.groupby(x_column, as_index=False).mean(numeric_only=True)
    x0 = pd.to_numeric(grouped[x_column], errors="coerce").to_numpy(dtype=float)

    out: list[tuple[str, np.ndarray, np.ndarray]] = []
    rows: list[dict[str, float | str]] = []
    for item in series_cfg:
        col = str(item["column"])
        if col not in grouped.columns:
            raise ValueError(f"Missing series column {col!r} in {path}")
        y0 = pd.to_numeric(grouped[col], errors="coerce").to_numpy(dtype=float)
        m = np.isfinite(x0) & np.isfinite(y0)
        xx = x0[m]
        yy = y0[m]
        if xx.size == 0:
            continue
        out.append((col, xx, yy))
        for xi, yi in zip(xx, yy):
            rows.append({"series": col, "x": float(xi), "y": float(yi)})
    return out, pd.DataFrame(rows)


def _y_ticks_from_lim_step(y_min: float, y_max: float, step: float) -> np.ndarray:
    """主刻度从 y_min 起每隔 step 一道，直到不超过 y_max（避免 MultipleLocator 对齐 0 导致错位）。"""
    step = float(step)
    if step <= 0:
        raise ValueError("y_major_step must be positive")
    span = float(y_max) - float(y_min)
    n = int(np.floor(span / step + 1e-9))
    n = max(0, n)
    return float(y_min) + step * np.arange(0, n + 1, dtype=float)


def _y_ticks_from_zero_step(y_max: float, step: float) -> np.ndarray:
    """主刻度自 0 起：0、step、2·step…，不超过 y_max（不显示负半轴主刻度如 -2e21）。"""
    step = float(step)
    y_max = float(y_max)
    if step <= 0:
        raise ValueError("y_major_step must be positive")
    n = int(np.floor(y_max / step + 1e-9))
    n = max(0, n)
    return step * np.arange(0, n + 1, dtype=float)


def _filter_excluded_y_ticks(yticks: np.ndarray, exclude_raw: object) -> np.ndarray:
    """按配置去掉指定主刻度值（如去掉 y_min 处一刻，保留其它与 0）。"""
    if not exclude_raw:
        return yticks
    seq = exclude_raw if isinstance(exclude_raw, (list, tuple)) else [exclude_raw]
    exc = np.asarray([float(x) for x in seq], dtype=float)
    out: list[float] = []
    for t in np.asarray(yticks, dtype=float):
        drop = False
        for e in exc:
            ae = abs(float(e))
            # 与步长同量级的相对容差，避免大数量级时误伤相邻刻
            atol = max(1e-30, ae * 1e-12, 1e-18)
            rtol = 1e-12
            if np.isclose(t, e, rtol=rtol, atol=atol):
                drop = True
                break
        if not drop:
            out.append(float(t))
    return np.asarray(out, dtype=float)


def _scale_style_fonts(style: dict, scale: float) -> dict:
    """Copy layout style with font-related sizes multiplied (e.g. 0.8)."""
    if scale >= 1.0 - 1e-12:
        return style
    keys = ("font_size_base", "axes_labelsize", "tick_labelsize", "legend_fontsize", "title_size")
    out = dict(style)
    for k in keys:
        if k in out and out[k] is not None:
            out[k] = float(out[k]) * scale
    return out


def main(config_path: str = "configs/figures/fig6e.yaml") -> None:
    cfg = read_yaml(config_path)
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    font_scale = float(cfg.get("font_scale", 0.8))
    style = _scale_style_fonts(style, font_scale)
    pal = read_yaml("configs/plotting/colors.yaml")

    series_cfg = [dict(item) for item in cfg.get("series", [])]
    series_data, export_df = _load_series(
        str(cfg["data_file"]),
        str(cfg.get("x_column", "x coordinate")),
        series_cfg,
    )

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=max(1, int(cfg.get("x_minor_subdivisions", 1))),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )
    if "subplot_left" in cfg:
        fig.subplots_adjust(left=float(cfg["subplot_left"]))

    hl_color = str(cfg.get("x_highlight_facecolor", "#B8DCF5"))
    hl_alpha = float(cfg.get("x_highlight_alpha", 0.72))

    x_regions: list[list[float]] = []
    if cfg.get("x_highlight_count") is not None:
        spacing = float(cfg.get("x_highlight_spacing", 0.018))
        band_w = float(cfg.get("x_highlight_band_width", 0.003))
        nc = int(cfg["x_highlight_count"])
        x0 = float(cfg.get("x_highlight_first_start", 0.1465))
        for i in range(nc):
            xa = x0 + i * spacing
            x_regions.append([xa, xa + band_w])
    else:
        for pair in cfg.get("x_highlight_regions", []) or []:
            if len(pair) >= 2:
                x_regions.append([float(pair[0]), float(pair[1])])
    for pair in x_regions:
        xa, xb = pair[0], pair[1]
        span = ax.axvspan(
            xa,
            xb,
            facecolor=hl_color,
            alpha=hl_alpha,
            lw=0.0,
            zorder=0.35,
        )
        setattr(span, "_stay_below_data", True)

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    xticks_cfg = cfg.get("x_major_ticks")
    if cfg.get("x_highlight_count") is not None:
        spacing = float(cfg.get("x_highlight_spacing", 0.018))
        band_w = float(cfg.get("x_highlight_band_width", 0.003))
        nc = int(cfg["x_highlight_count"])
        x0 = float(cfg.get("x_highlight_first_start", 0.1465))
        xticks_cfg = [x0 + 0.5 * band_w + i * spacing for i in range(nc)]
    if isinstance(xticks_cfg, (list, tuple)) and xticks_cfg:
        ax.xaxis.set_major_locator(FixedLocator(np.asarray(list(xticks_cfg), dtype=float)))
    else:
        ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    ax.xaxis.set_minor_locator(NullLocator())

    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    if bool(cfg.get("y_major_ticks_from_zero", False)):
        yticks = _y_ticks_from_zero_step(float(cfg["y_max"]), float(cfg["y_major_step"]))
    else:
        yticks = _y_ticks_from_lim_step(
            float(cfg["y_min"]),
            float(cfg["y_max"]),
            float(cfg["y_major_step"]),
        )
    yticks = _filter_excluded_y_ticks(yticks, cfg.get("y_major_ticks_exclude"))
    if bool(cfg.get("y_major_ensure_zero", False)):
        z = np.asarray([0.0], dtype=float)
        yticks = np.unique(np.sort(np.concatenate([np.asarray(yticks, dtype=float), z])))
    ax.yaxis.set_major_locator(FixedLocator(yticks))

    def _fmt_y(v: float, _pos: int | None) -> str:
        if np.isclose(v, 0.0, atol=1e-30, rtol=0.0):
            return "0"
        exp = int(np.floor(np.log10(abs(v))))
        coeff = v / (10.0**exp)
        if np.isclose(coeff, round(coeff), atol=1e-6, rtol=0.0):
            coeff_s = f"{int(round(coeff))}"
        else:
            coeff_s = f"{coeff:g}"
        s = f"{coeff_s}e{exp:+d}"
        return s.replace("e+", "e")

    ax.yaxis.set_major_formatter(FuncFormatter(_fmt_y))

    ax.set_xlabel("")
    ax.xaxis.get_label().set_visible(False)
    ax.xaxis.set_major_formatter(NullFormatter())
    # 仅在 x_major_ticks 处保留内向主刻度线；无刻度数字、无 x 轴标题
    ax.tick_params(
        axis="x",
        which="major",
        bottom=True,
        top=False,
        labelbottom=False,
        labeltop=False,
    )
    ax.tick_params(axis="x", which="minor", bottom=False, top=False)

    base_lw = float(style.get("line_width", 0.36))
    lw = base_lw * float(cfg.get("line_width_scale", 1.0))
    la = float(style.get("line_alpha", 1.0))

    data_by_col = {n: (xx, yy) for n, xx, yy in series_data}
    for item in series_cfg:
        col = str(item["column"])
        if col not in data_by_col:
            continue
        xx, yy = data_by_col[col]
        color_key = str(item.get("color_key", "blue"))
        dp_raw = item.get("dash_pattern")
        if dp_raw is not None and len(dp_raw) >= 2:
            ls: str | tuple[float, tuple[float, ...]] = (
                0.0,
                tuple(float(x) for x in dp_raw),
            )
        else:
            ls = str(item.get("linestyle", "-"))
        m = np.isfinite(xx) & np.isfinite(yy)
        if np.any(m):
            ax.plot(
                xx[m],
                yy[m],
                color=str(pal[color_key]),
                linestyle=ls,
                linewidth=lw,
                alpha=la,
                zorder=2.0,
            )

    y_label = str(cfg.get("y_label_mathtext", "")).strip()
    if y_label:
        ax.set_ylabel(y_label)
    else:
        ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg.get("y_label", ""))))
    if "ylabel_labelpad" in cfg:
        ax.yaxis.labelpad = float(cfg["ylabel_labelpad"])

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
