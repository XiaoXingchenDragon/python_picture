from __future__ import annotations

from datetime import datetime
from pathlib import Path
import csv
import pandas as pd
import matplotlib as mpl

from .io import project_path, read_yaml
from .styles import apply_axis_labelpad_from_rc, ensure_ticks_and_spines_above_artists


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def export_figure_bundle(fig, figure_id: str, data_df: pd.DataFrame, title: str, layout: str) -> None:
    paths = read_yaml("configs/paths.yaml")

    png_path = project_path(paths["outputs_png"], f"{figure_id}.png")
    svg_path = project_path(paths["outputs_svg"], f"{figure_id}.svg")
    pdf_path = project_path(paths["outputs_pdf"], f"{figure_id}.pdf")
    xlsx_path = project_path(paths["outputs_data_for_figures"], f"{figure_id}.xlsx")
    manifest_path = project_path(paths["outputs_manifest"], "figure_index.csv")

    for p in [png_path, svg_path, pdf_path, xlsx_path, manifest_path]:
        ensure_parent(p)

    apply_axis_labelpad_from_rc(fig, layout=layout, figure_id=figure_id)
    ensure_ticks_and_spines_above_artists(fig)
    pad = float(mpl.rcParams.get("savefig.pad_inches", 0.0))
    style_pl = read_yaml(f"configs/plotting/{layout}.yaml")
    png_dpi = int(
        style_pl.get("export_png_dpi", style_pl.get("dpi", 300))
    )
    save_kwargs: dict[str, object] = {"pad_inches": pad}
    # inset/special_full_width_2 图通常需要叠加到其他底图上：统一导出为透明背景，去掉白边底色。
    # layout 或 configs/figures/{figure_id}.yaml 中可显式声明 export_transparent: true。
    use_transparent = (
        str(layout).startswith("inset")
        or str(layout) == "special_full_width_2"
        or bool(style_pl.get("export_transparent", False))
    )
    fig_cfg_rel = f"configs/figures/{figure_id}.yaml"
    if project_path(fig_cfg_rel).is_file():
        fig_cfg = read_yaml(fig_cfg_rel)
        if fig_cfg and bool(fig_cfg.get("export_transparent", False)):
            use_transparent = True
    if use_transparent:
        save_kwargs["transparent"] = True
    fig.savefig(png_path, dpi=png_dpi, **save_kwargs)
    fig.savefig(svg_path, **save_kwargs)
    fig.savefig(pdf_path, **save_kwargs)
    data_df.to_excel(xlsx_path, index=False)

    write_manifest_row(
        manifest_path=manifest_path,
        figure_id=figure_id,
        title=title,
        layout=layout,
        data_file=str(xlsx_path.relative_to(project_path())),
        timestamp=datetime.now().isoformat(timespec="seconds"),
    )


def write_manifest_row(manifest_path: Path, figure_id: str, title: str, layout: str, data_file: str, timestamp: str) -> None:
    fieldnames = ["figure_id", "title", "layout", "data_file", "updated_at"]

    rows = []
    if manifest_path.exists():
        with manifest_path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

    rows = [r for r in rows if r["figure_id"] != figure_id]
    rows.append({
        "figure_id": figure_id,
        "title": title,
        "layout": layout,
        "data_file": data_file,
        "updated_at": timestamp,
    })

    with manifest_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
