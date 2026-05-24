from __future__ import annotations

import re
from typing import Mapping, Sequence

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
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
    """Convert plain labels like "I (A)" to italic quantity + roman unit."""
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
    gradient = style.get("background_gradient", _default_background_gradient())
    return gradient.get("from", "#FFFFFF"), gradient.get("to", "#E8F3F9")


def _add_diagonal_gradient_background(
    ax: plt.Axes,
    color_white_corner: str,
    color_opposite_corner: str,
    *,
    white_corner: str = "top_left",
) -> None:
    """Add an axes-relative diagonal gradient background."""
    c0 = np.array(mpl.colors.to_rgb(color_white_corner))
    c1 = np.array(mpl.colors.to_rgb(color_opposite_corner))
    h, w = 256, 256
    u = np.linspace(0.0, 1.0, w)
    v = np.linspace(0.0, 1.0, h)
    y_grid, x_grid = np.meshgrid(v, u, indexing="ij")
    corner = white_corner.strip().lower()
    if corner == "top_right":
        t = ((1.0 - x_grid) + (1.0 - y_grid)) / 2.0
    elif corner == "bottom_left":
        t = (x_grid + y_grid) / 2.0
    elif corner == "bottom_right":
        t = ((1.0 - x_grid) + y_grid) / 2.0
    else:
        t = (x_grid + (1.0 - y_grid)) / 2.0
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
            "grid.linewidth": float(style.get("grid_linewidth", 0.6)),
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
    """Apply layout label padding, with per-figure YAML overrides when present."""
    if layout:
        style = read_yaml(f"configs/plotting/{layout}.yaml")
        xlp = float(style.get("xlabel_labelpad", style.get("axes_labelpad", 0.0)))
        ylp = float(style.get("ylabel_labelpad", style.get("axes_labelpad", 0.0)))
    else:
        xlp = ylp = float(mpl.rcParams.get("axes.labelpad", 0.0))
    if figure_id and project_path("configs/figures", f"{figure_id}.yaml").is_file():
        cfg = read_yaml(f"configs/figures/{figure_id}.yaml")
        if "xlabel_labelpad" in cfg:
            xlp = float(cfg["xlabel_labelpad"])
        if "ylabel_labelpad" in cfg:
            ylp = float(cfg["ylabel_labelpad"])
    for ax in fig.get_axes():
        ax.xaxis.labelpad = xlp
        ax.yaxis.labelpad = ylp


def _set_minor_subdivisions(ax: plt.Axes, *, x_subdiv: int, y_subdiv: int) -> None:
    """Use AutoMinorLocator(n); values below 2 disable minor ticks."""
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
    _set_minor_subdivisions(ax, x_subdiv=x_minor_subdivisions, y_subdiv=y_minor_subdivisions)
    t_pad = float(style.get("tick_label_pad", 1.0))
    ax.tick_params(axis="both", which="both", direction="in", pad=t_pad)
    ax.tick_params(axis="x", which="both", bottom=True, top=True, labelbottom=True, labeltop=False)
    ax.tick_params(
        axis="y",
        which="both",
        left=True,
        right=y_mirror_to_right,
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
    """Create a styled Matplotlib figure with template ticks and background."""
    apply_plot_style(style)
    fig = plt.figure(figsize=tuple(style["figsize"]))
    ax = fig.add_subplot(111)
    if bool(style.get("background_gradient_enabled", True)):
        c0, c1 = _gradient_colors(style)
        _add_diagonal_gradient_background(ax, c0, c1, white_corner=gradient_white_corner)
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
    ax.xaxis.labelpad = float(style.get("xlabel_labelpad", style.get("axes_labelpad", 0.0)))
    ax.yaxis.labelpad = float(style.get("ylabel_labelpad", style.get("axes_labelpad", 0.0)))
    adj: dict[str, float] = {}
    for key in ("left", "right", "top", "bottom"):
        style_key = f"subplot_{key}"
        if style_key in style:
            adj[key] = float(style[style_key])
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
    """Add log-axis minor ticks inside each decade."""
    if axis == "y" and ax.get_yscale() != "log":
        return
    if axis == "x" and ax.get_xscale() != "log":
        return
    target = ax.yaxis if axis == "y" else ax.xaxis
    values = np.array([np.sqrt(10.0)], dtype=float) if subs is None else np.asarray(subs, dtype=float)
    target.set_minor_locator(LogLocator(base=10, subs=tuple(values), numticks=100))


def setup_log_y_right_twin_per_decade_no_minor(ax: plt.Axes, ax2: plt.Axes) -> None:
    """Style a right twin y-axis as unlabeled mirrored log ticks."""
    ax2.set_yscale("log", base=10)
    y0, y1 = ax.get_ylim()
    ax2.set_ylim(y0, y1)
    ax2.yaxis.set_major_locator(ax.yaxis.get_major_locator())
    ax2.yaxis.set_minor_locator(ax.yaxis.get_minor_locator())
    ax2.set_facecolor("none")
    ax2.patch.set_alpha(0.0)
    for spine in "top", "left", "bottom":
        ax2.spines[spine].set_visible(False)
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
    """Keep ticks, labels and spines above data artists during export."""
    for text in fig.texts:
        text.set_zorder(_FRAME_Z + 0.5)
    for ax in fig.get_axes():
        for line in list(ax.get_xgridlines()) + list(ax.get_ygridlines()):
            line.set_zorder(0.2)
        for line in ax.get_lines():
            line.set_zorder(_DATA_Z)
        for collection in ax.collections:
            collection.set_zorder(_DATA_Z)
        for patch in ax.patches:
            if getattr(patch, "_stay_below_data", False):
                continue
            patch.set_zorder(_DATA_Z)
        for spine in ax.spines.values():
            spine.set_zorder(_FRAME_Z)
        ax.xaxis.set_zorder(_FRAME_Z)
        ax.yaxis.set_zorder(_FRAME_Z)
        for line in list(ax.get_xticklines()) + list(ax.get_yticklines()):
            line.set_zorder(_FRAME_Z)
        for text in list(ax.get_xticklabels()) + list(ax.get_yticklabels()):
            text.set_zorder(_FRAME_Z)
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
    """Format engineering magnitudes such as p, n, u, k on x or y ticks."""
    eng = EngFormatter(places=0, unit=unit, sep="")

    def _in_label_set(value: float) -> bool:
        if label_at_values is None:
            return True
        for target in label_at_values:
            if target > 0 and np.isfinite(target) and np.isclose(value, target, rtol=1e-9, atol=0):
                return True
        return False

    def _fmt(value: float, _pos: int) -> str:
        if not np.isfinite(value) or value == 0 or not _in_label_set(value):
            return ""
        if label_text_overrides is not None:
            for key, text in label_text_overrides.items():
                if np.isclose(value, float(key), rtol=1e-9, atol=0):
                    return text
        return eng(value)

    target_axis = ax.yaxis if axis == "y" else ax.xaxis
    target_axis.set_major_formatter(FuncFormatter(_fmt))
    if axis == "y" and ax.get_yscale() == "log":
        ax.yaxis.set_minor_formatter(NullFormatter())
    if axis == "x" and ax.get_xscale() == "log":
        ax.xaxis.set_minor_formatter(NullFormatter())
