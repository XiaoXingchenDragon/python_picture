"""Watch configs and figure scripts; regenerate all figures when they change.

Usage from the project root:

    python scripts/watch_figures.py

Stop with Ctrl+C. The watcher intentionally ignores external raw data folders;
rerun manually or extend _mtimes() in a concrete project if data files should
trigger regeneration.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path


def _mtimes(root: Path) -> float:
    latest = 0.0
    cfg = root / "configs"
    if cfg.is_dir():
        for p in cfg.rglob("*.yaml"):
            if p.is_file():
                latest = max(latest, p.stat().st_mtime)
    for p in (root / "src" / "figures").glob("*.py"):
        if p.is_file():
            latest = max(latest, p.stat().st_mtime)
    return latest


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    regen = root / "scripts" / "regen_all_figures.py"
    env = {**os.environ, "PYTHONPATH": str(root)}
    last = 0.0
    print(f"Watching {root / 'configs'} and src/figures/*.py. Ctrl+C to stop.")
    while True:
        time.sleep(1.5)
        cur = _mtimes(root)
        if last == 0.0:
            last = cur
            continue
        if cur > last + 0.01:
            last = cur
            print("Change detected, regenerating all figures...")
            result = subprocess.run([sys.executable, str(regen)], cwd=root, env=env)
            if result.returncode != 0:
                print(f"regen exited {result.returncode}", file=sys.stderr)
            last = _mtimes(root)


if __name__ == "__main__":
    main()
