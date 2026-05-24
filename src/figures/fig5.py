from __future__ import annotations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator
import re

from src.common.io import read_yaml, read_excel
from src.common.styles import create_figure, mathtext_italic_name_roman_unit
from src.common.export import export_figure_bundle


def _y_tick_label(value: float, _pos: int | None) -> str:
    if np.isclose(value, -4.0, atol=1e-12, rtol=0.0):
        return ""
    return f"{value:g}"


def _x_tick_label(value: float, _pos: int | None, *, divisor: float) -> str:
    if not np.isfinite(value) or divisor <= 0:
        return ""
    shown = value / divisor
    if np.isclose(shown, round(shown), atol=1e-9, rtol=0.0):
        return str(int(round(shown)))
    return f"{shown:g}"


def _load_data(path: str, sheet: str, x_scale: float) -> pd.DataFrame:
    df = read_excel(path, sheet_name=sheet, header=None)
    if df.shape[1] < 3:
        raise ValueError("Expected at least 3 columns: x, Ec, Ev.")
    out = pd.DataFrame(
        {
            "x": pd.to_numeric(df.iloc[:, 0], errors="coerce") * x_scale,
            "Ec": pd.to_numeric(df.iloc[:, 1], errors="coerce"),
            "Ev": pd.to_numeric(df.iloc[:, 2], errors="coerce"),
        }
    ).dropna(subset=["x", "Ec", "Ev"])
    return out.reset_index(drop=True)


def _parse_point_text(s: object) -> tuple[float, float] | None:
    if s is None:
        return None
    text = str(s)
    nums = re.findall(r"[-+]?\d*\.?\d+", text)
    if len(nums) < 2:
        return None
    return float(nums[0]), float(nums[1])


def _parse_line_style_text(style_text: object) -> tuple[str | None, str | None]:
    if style_text is None:
        return None, None
    s = str(style_text).strip().lower()
    if not s:
        return None, None

    color_key: str | None = None
    if ("黑" in s) or ("black" in s):
        color_key = "black"
    elif ("灰" in s) or ("gray" in s) or ("grey" in s):
        color_key = "gray"
    elif ("浅蓝" in s) or ("light blue" in s) or ("light_blue" in s):
        color_key = "light_blue"
    elif ("蓝" in s) or ("blue" in s):
        color_key = "blue"
    elif ("黄" in s) or ("yellow" in s):
        color_key = "yellow"
    elif ("红" in s) or ("red" in s):
        color_key = "red"
    elif ("紫" in s) or ("purple" in s):
        color_key = "purple"

    linestyle: str | None = None
    if ("点划" in s) or ("dash-dot" in s) or ("dot-dash" in s):
        linestyle = "-."
    elif ("虚" in s) or ("dashed" in s) or ("dash" in s):
        linestyle = "--"
    elif ("实" in s) or ("solid" in s):
        linestyle = "-"

    return color_key, linestyle


def _load_insert_segments(path: str, sheet: str) -> list[tuple[float, float, float, float, str | None, str | None]]:
    df = read_excel(path, sheet_name=sheet, header=0)
    out: list[tuple[float, float, float, float, str | None, str | None]] = []
    if df.shape[1] < 2:
        return out
    for _, row in df.iterrows():
        p0 = _parse_point_text(row.iloc[0])
        p1 = _parse_point_text(row.iloc[1])
        if p0 is None or p1 is None:
            continue
        style_cell = row.iloc[2] if df.shape[1] >= 3 else None
        style_color_key, style_linestyle = _parse_line_style_text(style_cell)
        out.append((p0[0], p0[1], p1[0], p1[1], style_color_key, style_linestyle))
    return out


def main() -> None:
    cfg = read_yaml("configs/figures/fig5.yaml")
    style = read_yaml(f"configs/plotting/{cfg['layout']}.yaml")
    pal = read_yaml("configs/plotting/colors.yaml")

    df = _load_data(
        str(cfg["data_file"]),
        str(cfg.get("data_sheet", "Sheet1")),
        float(cfg.get("x_scale", 1000.0)),
    )

    fig, ax = create_figure(
        style,
        y_mirror_both_sides=True,
        x_minor_subdivisions=int(cfg.get("x_minor_subdivisions", 2)),
        y_minor_subdivisions=int(cfg.get("y_minor_subdivisions", 2)),
        gradient_white_corner=str(cfg.get("gradient_white_corner", "top_left")),
    )

    line_color = str(pal[str(cfg.get("line_color_key", "black"))])
    line_w = float(style.get("axes_spine_width", style.get("line_width", 0.36)))
    ax.plot(df["x"].to_numpy(), df["Ec"].to_numpy(), color=line_color, linewidth=line_w, zorder=2.5)
    ax.plot(df["x"].to_numpy(), df["Ev"].to_numpy(), color=line_color, linewidth=line_w, zorder=2.5)

    insert_file = str(cfg.get("line_insert_file", "")).strip()
    if insert_file:
        insert_sheet = str(cfg.get("line_insert_sheet", "fig5"))
        for x0, y0, x1, y1, style_color_key, style_linestyle in _load_insert_segments(insert_file, insert_sheet):
            seg_color = (
                str(pal[style_color_key])
                if style_color_key and style_color_key in pal
                else line_color
            )
            seg_ls = style_linestyle if style_linestyle is not None else "-"
            ax.plot([x0, x1], [y0, y1], color=seg_color, linewidth=line_w, linestyle=seg_ls, zorder=2.6)

    ax.set_xlim(float(cfg["x_min"]), float(cfg["x_max"]))
    ax.set_ylim(float(cfg["y_min"]), float(cfg["y_max"]))
    ax.xaxis.set_major_locator(MultipleLocator(float(cfg["x_major_step"])))
    x_label_div = float(cfg.get("x_tick_label_divisor", 1.0))
    if not np.isclose(x_label_div, 1.0, rtol=0.0, atol=1e-12):
        ax.xaxis.set_major_formatter(
            FuncFormatter(lambda v, p, d=x_label_div: _x_tick_label(v, p, divisor=d))
        )
    ax.yaxis.set_major_locator(MultipleLocator(float(cfg["y_major_step"])))
    ax.yaxis.set_major_formatter(FuncFormatter(_y_tick_label))
    ax.set_xlabel(mathtext_italic_name_roman_unit(str(cfg["x_label"])))
    ax.set_ylabel(mathtext_italic_name_roman_unit(str(cfg["y_label"])))

    t_title = (cfg.get("title") or "").strip()
    if t_title:
        ax.set_title(t_title)

    export_figure_bundle(
        fig=fig,
        figure_id=str(cfg["figure_id"]),
        data_df=df,
        title=t_title or str(cfg["figure_id"]),
        layout=str(cfg["layout"]),
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
