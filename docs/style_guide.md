# Style Guide

- Prefer semantic color keys from `configs/plotting/colors.yaml`.
- Use `create_figure()` for consistent background, ticks, grid, spine width and rcParams.
- Use `mathtext_italic_name_roman_unit()` for simple labels like `Voltage (V)` when journal-style italic quantities and roman units are desired.
- Put minor tick subdivision choices in the figure config or figure script, not in global layout files.
- Keep labels and annotations in the figure script when they describe the figure's scientific content.
- Keep reusable rendering mechanics in `src/common/`.
