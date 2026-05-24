from __future__ import annotations

import re
from typing import Mapping, Sequence

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import (
    AutoMinorLocator,
    EngFormatter,
    FuncFormatter,
    LogLocator,
    NullFormatter,
    NullLocator,
)

from .io import project_path, read_yaml


def load_plot_style(layout_name: str) -> dict:
    return read_yaml(f"configs/plotting/{layout_name}.yaml")


def _mathtext_escape_latexish(s: str) -> str:
    return s.replace("%", r"\%").replace("_", r"\_").replace("#", r"\#").replace("&", r"\&")


_MATHIT_NAME_RE = re.compile(r"^[\s\w\-\.]+$", re.ASCII)


def mathtext_italic_name_roman_unit(label: str) -> str:
    """平文 ``I (A)`` / ``V (V)`` → mathtext（量名斜体、单位正体）。须保留 (单位)。"""
    s = label.strip()
    if not s:
        return s
    if "(" in s and s.endswith(")"):
        i = s.rindex("(")
        if i > 0:
            name, unit = s[:i].strip(), s[i:].strip()
            if not name and unit.startswith("(") and unit.endswith(")"):
                return f"$\\mathrm{{{unit}}}$"
            if name and _MATHIT_NAME_RE.fullmatch(name):
                return f"$\\mathit{{{_mathtext_escape_latexish(name)}}}\\,\\mathrm{{{unit}}}$"
    if _MATHIT_NAME_RE.fullmatch(s):
        return f"$\\mathit{{{_mathtext_escape_latexish(s)}}}$"
    return s


def _default_background_gradient() -> dict[str, str]:
    return {"from": "#FFFFFF", "to": "#E8F3F9"}


def _gradient_colors(style: dict) -> tuple[str, str]:
    g = style.get("background_gradient", _default_background_gradient())
    return g.get("from", "#FFFFFF"), g.get("to", "#E8F3F9")


def _add_diagonal_gradient_background(
    ax: plt.Axes,
    color_white_corner: str,
    color_opposite_corner: str,
    *,
    white_corner: str = "top_left",
) -> None:
    """transAxes 对角渐变底。white_corner 指定白色角位置。"""
    c0 = np.array(mpl.colors.to_rgb(color_white_corner))
    c1 = np.array(mpl.colors.to_rgb(color_opposite_corner))
    h, w = 256, 256
    u = np.linspace(0.0, 1.0, w)
    v = np.linspace(0.0, 1.0, h)
    Y, X = np.meshgrid(v, u, indexing="ij")
    wc = white_corner.strip().lower()
    if wc == "top_right":
        t = ((1.0 - X) + (1.0 - Y)) / 2.0
    elif wc == "bottom_left":
        t = (X + Y) / 2.0
    elif wc == "bottom_right":
        t = ((1.0 - X) + Y) / 2.0
    else:
        # 默认 top_left：左上白色，向右下过渡。
        t = (X + (1.0 - Y)) / 2.0
    t = np.clip(t, 0.0, 1.0)[:, :, np.newaxis]
    rgb = c0[None, None, :] * (1.0 - t) + c1[None, None, :] * t
    ax.imshow(
        rgb,
        extent=(0, 1, 0, 1),
        transform=ax.transAxes,
        aspect="auto",
        zorder=-10,
        interpolation="bilinear",
        origin="lower",
    )
    ax.set_facecolor("none")
    ax.patch.set_alpha(0.0)
    ax.set_axisbelow(True)


def apply_plot_style(style: dict) -> None:
    ff = str(style.get("font_family", "Arial"))
    w_axes = float(style.get("axes_spine_width", 1.0))
    w_minor = float(style.get("axes_tick_minor_width", max(0.6, w_axes * 0.55)))
    t_major = float(style.get("tick_major_size", 4.8))
    t_minor = float(style.get("tick_minor_size", 2.4))
    t_pad = float(style.get("tick_label_pad", 1.0))
    axes_edgecolor = str(style.get("axes_edgecolor", "black"))
    xtick_color = str(style.get("xtick_color", axes_edgecolor))
    ytick_color = str(style.get("ytick_color", axes_edgecolor))
    xtick_labelcolor = str(style.get("xtick_labelcolor", xtick_color))
    ytick_labelcolor = str(style.get("ytick_labelcolor", ytick_color))
    axes_labelcolor = str(style.get("axes_labelcolor", "black"))
    text_color = str(style.get("text_color", "black"))
    mpl.rcParams.update(
        {
            "font.sans-serif": [ff, "DejaVu Sans", "Liberation Sans", "Arial", "Helvetica", "sans-serif"],
            "font.family": "sans-serif",
            "font.size": style["font_size_base"],
            "axes.labelsize": style["axes_labelsize"],
            "axes.titlesize": style["title_size"],
            "axes.titlepad": float(style.get("title_pad", 0.0)),
            "xtick.labelsize": style["tick_labelsize"],
            "ytick.labelsize": style["tick_labelsize"],
            "legend.fontsize": style["legend_fontsize"],
            "mathtext.fontset": "dejavusans",
            "mathtext.default": "regular",
            "axes.linewidth": w_axes,
            "axes.edgecolor": axes_edgecolor,
            "axes.labelcolor": axes_labelcolor,
            "xtick.major.width": w_axes,
            "ytick.major.width": w_axes,
            "xtick.minor.width": w_minor,
            "ytick.minor.width": w_minor,
            "xtick.color": xtick_color,
            "ytick.color": ytick_color,
            "xtick.labelcolor": xtick_labelcolor,
            "ytick.labelcolor": ytick_labelcolor,
            "text.color": text_color,
            "lines.linewidth": style["line_width"],
            "figure.dpi": style["dpi"],
            "savefig.dpi": style["dpi"],
            "savefig.bbox": "tight",
            "axes.labelpad": float(style.get("axes_labelpad", 0.0)),
            "savefig.pad_inches": float(style.get("savefig_pad_inches", 0.0)),
            "axes.grid": True,
            "grid.alpha": style["grid_alpha"],
            "grid.linestyle": "--",
            "grid.linewidth": float(
                style.get("grid_linewidth", 0.6)
            ),
            "xtick.direction": "in",
            "ytick.direction": "in",
            "xtick.major.pad": t_pad,
            "xtick.minor.pad": t_pad,
            "ytick.major.pad": t_pad,
            "ytick.minor.pad": t_pad,
            "xtick.top": True,
            "xtick.bottom": True,
            "xtick.major.size": t_major,
            "xtick.minor.size": t_minor,
            "ytick.major.size": t_major,
            "ytick.minor.size": t_minor,
            "axes.unicode_minus": False,
        }
    )


def apply_axis_labelpad_from_rc(
    fig: plt.Figure,
    layout: str | None = None,
    *,
    figure_id: str | None = None,
) -> None:
    """
    有 layout 时从 configs/plotting 读 x/y labelpad；若 ``figure_id`` 为真且
    ``configs/figures/{figure_id}.yaml`` 含 ``xlabel_labelpad``/``ylabel_labelpad``，则按图覆盖（仅该图作微调）。
    """
    if layout:
        s = read_yaml(f"configs/plotting/{layout}.yaml")
        xlp = float(s.get("xlabel_labelpad", s.get("axes_labelpad", 0.0)))
        ylp = float(s.get("ylabel_labelpad", s.get("axes_labelpad", 0.0)))
    else:
        xlp = ylp = float(mpl.rcParams.get("axes.labelpad", 0.0))
    if figure_id and project_path("configs/figures", f"{figure_id}.yaml").is_file():
        c = read_yaml(f"configs/figures/{figure_id}.yaml")
        if "xlabel_labelpad" in c:
            xlp = float(c["xlabel_labelpad"])
        if "ylabel_labelpad" in c:
            ylp = float(c["ylabel_labelpad"])
    for ax in fig.get_axes():
        ax.xaxis.labelpad = xlp
        ax.yaxis.labelpad = ylp


def _set_minor_subdivisions(
    ax: plt.Axes, *, x_subdiv: int, y_subdiv: int
) -> None:
    """
    次刻度：在相邻主刻之间均匀插入若干段。``n`` 与 ``AutoMinorLocator(n)`` 相同。
    ``n<2`` 表示该轴不画次刻。
    """
    if x_subdiv >= 2:
        ax.xaxis.set_minor_locator(AutoMinorLocator(x_subdiv))
    else:
        ax.xaxis.set_minor_locator(NullLocator())
    if y_subdiv >= 2:
        ax.yaxis.set_minor_locator(AutoMinorLocator(y_subdiv))
    else:
        ax.yaxis.set_minor_locator(NullLocator())


def _apply_inward_mirrored_ticks(
    ax: plt.Axes,
    style: dict,
    *,
    y_mirror_to_right: bool,
    x_minor_subdivisions: int,
    y_minor_subdivisions: int,
) -> None:
    _set_minor_subdivisions(
        ax, x_subdiv=x_minor_subdivisions, y_subdiv=y_minor_subdivisions
    )
    t_pad = float(style.get("tick_label_pad", 1.0))
    ax.tick_params(
        axis="both",
        which="both",
        direction="in",
        pad=t_pad,
    )
    ax.tick_params(
        axis="x",
        which="both",
        bottom=True,
        top=True,
        labelbottom=True,
        labeltop=False,
    )
    if y_mirror_to_right:
        ax.tick_params(
            axis="y",
            which="both",
            left=True,
            right=True,
            labelleft=True,
            labelright=False,
        )
    else:
        ax.tick_params(
            axis="y",
            which="both",
            left=True,
            right=False,
            labelleft=True,
            labelright=False,
        )
    ax.grid(
        True,
        which="major",
        linestyle="--",
        alpha=float(style.get("grid_alpha", 0.15)),
        linewidth=float(style.get("grid_linewidth", 0.6)),
    )
    ax.grid(False, which="minor")


def create_figure(
    style: dict,
    *,
    y_mirror_both_sides: bool = True,
    x_minor_subdivisions: int = 2,
    y_minor_subdivisions: int = 2,
    gradient_white_corner: str = "top_left",
) -> tuple[plt.Figure, plt.Axes]:
    """
    统一风格、渐变底、内刻度、上下 x 刻；y_mirror_both_sides 为 True 时左右对称 y 刻、仅左标字。
    次刻度由 ``x_minor_subdivisions`` / ``y_minor_subdivisions`` 指定（各图脚本中填写，不按 layout 写死）。
    双 y 轴：取 False，再对 ``ax.twinx()`` 调用 ``setup_log_y_right_twin_per_decade_no_minor``。
    """
    apply_plot_style(style)
    fig = plt.figure(figsize=tuple(style["figsize"]))
    ax = fig.add_subplot(111)
    if bool(style.get("background_gradient_enabled", True)):
        c0, c1 = _gradient_colors(style)
        _add_diagonal_gradient_background(
            ax,
            c0,
            c1,
            white_corner=gradient_white_corner,
        )
    else:
        ax.set_facecolor("none")
        ax.patch.set_alpha(0.0)
        ax.set_axisbelow(True)
    _apply_inward_mirrored_ticks(
        ax,
        style,
        y_mirror_to_right=y_mirror_both_sides,
        x_minor_subdivisions=x_minor_subdivisions,
        y_minor_subdivisions=y_minor_subdivisions,
    )
    xlp = float(style.get("xlabel_labelpad", style.get("axes_labelpad", 0.0)))
    ylp = float(style.get("ylabel_labelpad", style.get("axes_labelpad", 0.0)))
    ax.xaxis.labelpad = xlp
    ax.yaxis.labelpad = ylp
    adj: dict[str, float] = {}
    for k in ("left", "right", "top", "bottom"):
        sk = f"subplot_{k}"
        if sk in style:
            adj[k] = float(style[sk])
    if adj:
        fig.subplots_adjust(**adj)
    return fig, ax


_DATA_Z = 1.0
_FRAME_Z = 5.0


def set_log_axis_minor_within_decade(
    ax: plt.Axes,
    *,
    axis: str = "y",
    subs: np.ndarray | list[float] | None = None,
) -> None:
    """log 轴：相邻 10^ᵏ 间次刻，默认每段 √10 处一条；可传 subs 为其它倍率。"""
    if axis == "y" and ax.get_yscale() != "log":
        return
    if axis == "x" and ax.get_xscale() != "log":
        return
    target = ax.yaxis if axis == "y" else ax.xaxis
    s_arr: np.ndarray = (
        np.array([np.sqrt(10.0)], dtype=float) if subs is None else np.asarray(subs, dtype=float)
    )
    target.set_minor_locator(LogLocator(base=10, subs=tuple(s_arr), numticks=100))


def setup_log_y_right_twin_per_decade_no_minor(
    ax: plt.Axes,
    ax2: plt.Axes,
) -> None:
    """twinx 右 y：与左同 log 限、同主/次 locator、脊线在右、无 y 字。"""
    ax2.set_yscale("log", base=10)
    y0, y1 = ax.get_ylim()
    ax2.set_ylim(y0, y1)
    ax2.yaxis.set_major_locator(ax.yaxis.get_major_locator())
    ax2.yaxis.set_minor_locator(ax.yaxis.get_minor_locator())
    ax2.set_facecolor("none")
    ax2.patch.set_alpha(0.0)
    for s in "top", "left", "bottom":
        ax2.spines[s].set_visible(False)
    ax2.spines["right"].set_visible(True)
    ax2.grid(False, which="both")
    ax2.tick_params(
        axis="y",
        which="both",
        direction="in",
        left=False,
        right=True,
        labelleft=False,
        labelright=False,
        pad=float(mpl.rcParams.get("ytick.major.pad", 1.0)),
    )


def ensure_ticks_and_spines_above_artists(fig: plt.Figure) -> None:
    """导出前：网格在下，数据在中，轴/刻/字在上。"""
    for t in fig.texts:
        t.set_zorder(_FRAME_Z + 0.5)
    for ax in fig.get_axes():
        for line in list(ax.get_xgridlines()) + list(ax.get_ygridlines()):
            line.set_zorder(0.2)
        for line in ax.get_lines():
            line.set_zorder(_DATA_Z)
        for c in ax.collections:
            c.set_zorder(_DATA_Z)
        for p in ax.patches:
            if getattr(p, "_stay_below_data", False):
                continue
            p.set_zorder(_DATA_Z)
        for s in ax.spines.values():
            s.set_zorder(_FRAME_Z)
        ax.xaxis.set_zorder(_FRAME_Z)
        ax.yaxis.set_zorder(_FRAME_Z)
        for line in list(ax.get_xticklines()) + list(ax.get_yticklines()):
            line.set_zorder(_FRAME_Z)
        for t in list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
            t.set_zorder(_FRAME_Z)
        for axis in (ax.xaxis, ax.yaxis):
            for tick in axis.get_major_ticks() + axis.get_minor_ticks():
                for part in (tick.tick1line, tick.tick2line, tick.label1, tick.label2):
                    if part is not None and hasattr(part, "set_zorder"):
                        part.set_zorder(_FRAME_Z)
        ax.xaxis.get_label().set_zorder(_FRAME_Z)
        ax.yaxis.get_label().set_zorder(_FRAME_Z)
        ax.title.set_zorder(_FRAME_Z)


def apply_y_axis_engineering_magnitude(
    ax: plt.Axes,
    *,
    unit: str = "",
    axis: str = "y",
    label_at_values: Sequence[float] | None = None,
    label_text_overrides: Mapping[float, str] | None = None,
) -> None:
    """
    工程 y/x 刻（1p、1n…）。log 时次刻无字。
    ``label_at_values`` 非空则仅这些位置出字，其余主刻无字；None 则全主刻有字。
    ``label_text_overrides`` 可对个别主刻值强制显示为指定字符串（如 1e-2 → “10”）。
    """
    eng = EngFormatter(places=0, unit=unit, sep="")

    def _in_label_set(value: float) -> bool:
        if label_at_values is None:
            return True
        for t in label_at_values:
            if t <= 0 or not np.isfinite(t):
                continue
            if np.isclose(value, t, rtol=1e-9, atol=0):
                return True
        return False

    def _fmt(value: float, _pos: int) -> str:
        if not np.isfinite(value) or value == 0:
            return ""
        if not _in_label_set(value):
            return ""
        if label_text_overrides is not None:
            for k, text in label_text_overrides.items():
                if np.isclose(value, float(k), rtol=1e-9, atol=0):
                    return text
        return eng(value)

    target = ax.yaxis if axis == "y" else ax.xaxis
    target.set_major_formatter(FuncFormatter(_fmt))
    if axis == "y" and ax.get_yscale() == "log":
        ax.yaxis.set_minor_formatter(NullFormatter())
    if axis == "x" and ax.get_xscale() == "log":
        ax.xaxis.set_minor_formatter(NullFormatter())
