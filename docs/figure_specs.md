# Figure Spec Notes

Use `configs/figures/*.yaml` for per-figure decisions:

- `figure_id`
- `layout`
- axis labels and axis ranges
- major tick steps
- minor tick subdivisions
- color palette keys
- per-figure export flags such as `export_transparent`

Use `configs/plotting/*.yaml` for reusable layout decisions:

- figure size and DPI
- font sizes
- spine, tick, marker and line defaults
- subplot margins
- gradient background colors

Avoid storing raw-data file names or one-off preprocessing details in the template. Concrete projects can add their own config keys when needed.
