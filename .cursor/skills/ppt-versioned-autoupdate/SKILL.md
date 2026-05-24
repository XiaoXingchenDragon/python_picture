---
name: ppt-versioned-autoupdate
description: Update PPT template images from outputs/figures/png using filename mapping and automatic date+version rollover. Use when the user asks to refresh PPT figures, rebuild PPT image mapping, list slide image positions, or apply the project rule "new date => save as next vX".
---

# PPT Versioned Auto Update

## Purpose

Keep `ppt/template/*.pptx` synced with latest PNG figures while enforcing this project version rule:

- If today is different from the latest file date, save as a new file with `v(X+1)`.
- Filename format: `YYYYMMDD<name> vX.pptx`.

## Commands

- Standard update (uses existing mapping, applies auto-version rule):
  - `python scripts/update_ppt_images.py --pptx "ppt/template/20260427figures v1.pptx" --png-dir outputs/figures/png --map "ppt/template/image_name_map.json"`

- Rebuild mapping after manual PPT re-layout:
  - `python scripts/update_ppt_images.py --pptx "ppt/template/20260427figures v1.pptx" --png-dir outputs/figures/png --map "ppt/template/image_name_map.json" --rebuild-map --list-positions`

- Optional fixed output (skip auto-version target selection):
  - `python scripts/update_ppt_images.py --pptx "ppt/template/20260427figures v1.pptx" --png-dir outputs/figures/png --map "ppt/template/image_name_map.json" --output "ppt/template/20260429figures v2.pptx"`

- **PPT 更新后 PDF**：默认在写回 `.pptx` 后，在同目录导出同名 `.pdf`（Windows 用已安装的 PowerPoint COM；其它系统若 PATH 有 `soffice` 则用 LibreOffice）。跳过 PDF：`--no-pdf`。

## Required Files

- Script: `scripts/update_ppt_images.py`
- Mapping file: `ppt/template/image_name_map.json`
- PNG source: `outputs/figures/png`

## Agent Workflow

1. If user says they manually re-arranged PPT images, run with `--rebuild-map --list-positions`.
2. Otherwise run standard update command.
3. Report:
   - Mapping mode used (loaded or rebuilt)
   - Output PPT path (especially auto-version result)
   - Replaced count (`N/N`)
   - **PDF 路径**（若成功导出；失败时 stderr 会有 `[ppt]` 提示，不阻断脚本）
4. If user asks to fill missing mappings, list all unmapped image placeholders with:
   - `slide`, `shape_id`, `media`, `x`, `y`, `w`, `h`

## Notes

- Mapping is media-part to PNG filename (e.g. `ppt/media/image18.png -> fig4d.png`).
- When mapping changes are provided by user, update `image_name_map.json` first, then rerun the script.
- If duplicate image content causes ambiguous hash matches, prefer manual mapping completion from the user.
