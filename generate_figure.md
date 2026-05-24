# New Figure Checklist

Use this page as a short prompt for an agent creating a new figure in this template.

## Required Files

- Figure script: `src/figures/<figure_id>.py`
- Figure config: `configs/figures/<figure_id>.yaml`

## Config Fields

```yaml
figure_id: my_figure
title: ""
layout: full_width
x_label: Time (s)
y_label: Response (a.u.)
x_min: 0
x_max: 10
y_min: 0
y_max: 1
x_major_step: 2
y_major_step: 0.2
x_minor_subdivisions: 2
y_minor_subdivisions: 2
line_color_key: blue
```

## Implementation Notes

- Start from `src/figures/example_line_plot.py`.
- Keep raw-data preprocessing outside the template.
- Use `src.common.data` for finite x/y filtering, repeated-series extraction, tidy export tables and simple linear fitting.
- Use `src.common.styles` for consistent figure creation, labels, log-axis helpers and tick formatting.
- Use `src.common.export.export_figure_bundle` at the end.

## Commands

```bash
python src/figures/<figure_id>.py
python scripts/regen_all_figures.py
```
