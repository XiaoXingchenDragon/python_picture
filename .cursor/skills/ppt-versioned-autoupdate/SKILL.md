---
name: ppt-versioned-autoupdate
description: Update a concrete project's PPT template images from outputs/figures/png using filename mapping and optional date/version rollover.
---

# PPT Versioned Auto Update

Use this only when a downstream project has real PPT files under `ppt/`.

## Commands

```bash
python scripts/update_ppt_images.py --help
```

Typical usage:

```bash
python scripts/update_ppt_images.py --pptx "ppt/template/source.pptx" --png-dir outputs/figures/png --map "ppt/template/image_name_map.json"
```

Rebuild mapping after manual PPT layout changes:

```bash
python scripts/update_ppt_images.py --pptx "ppt/template/source.pptx" --png-dir outputs/figures/png --map "ppt/template/image_name_map.json" --rebuild-map --list-positions
```

The base template intentionally does not track PPT files.
