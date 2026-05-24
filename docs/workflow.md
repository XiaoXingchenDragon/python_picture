# Workflow

## Add A New Figure

1. Copy `src/figures/example_line_plot.py` to a new file under `src/figures/`.
2. Copy `configs/figures/example_line_plot.yaml` and change `figure_id`, labels, ranges and style keys.
3. Keep project-specific data cleaning outside this template. If a cleaning step becomes reusable, move the small generic part into `src/common/`.
4. Run the figure script directly, then run `python scripts/regen_all_figures.py`.

## Figure Script Shape

Each figure script should stay thin:

- read YAML config and plotting style;
- load or generate already-clean data;
- call helpers from `src.common`;
- set axes, locators, labels and annotations;
- call `export_figure_bundle`.

## Outputs

`export_figure_bundle` writes:

- `outputs/figures/png/{figure_id}.png`
- `outputs/figures/svg/{figure_id}.svg`
- `outputs/figures/pdf/{figure_id}.pdf`
- `outputs/data_for_figures/{figure_id}.xlsx`
- `outputs/manifests/figure_index.csv`

These outputs are ignored by Git by default.
