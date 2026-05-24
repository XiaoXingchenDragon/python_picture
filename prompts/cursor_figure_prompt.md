Please create a new plotting script based on this reusable template.

Requirements:

1. Put the new script in `src/figures/<figure_id>.py`.
2. Put per-figure settings in `configs/figures/<figure_id>.yaml`.
3. Use helpers from `src/common/styles.py`, `src/common/data.py` and `src/common/export.py`.
4. Keep project-specific raw-data cleaning outside this template.
5. Do not hard-code absolute paths.
6. The script should run directly from the repository root.
7. Export PNG, SVG, PDF, XLSX data and manifest through `export_figure_bundle`.

Start from `src/figures/example_line_plot.py` unless the user specifies another structure.
