"""
轮询 configs/**/*.yaml 与 src/figures/fig*.py 的修改时间；有变化则重跑所有出图。

用法（在项目根）: python scripts/watch_figures.py
结束: Ctrl+C

仅使用标准库。数据文件在 data/ 下变更时，请手动重跑，或把轮询范围自行扩展进 _mtimes()。
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path


def _mtimes(root: Path) -> float:
    m = 0.0
    cfg = root / "configs"
    if cfg.is_dir():
        for p in cfg.rglob("*.yaml"):
            if p.is_file():
                m = max(m, p.stat().st_mtime)
    for p in (root / "src" / "figures").glob("fig*.py"):
        if p.is_file():
            m = max(m, p.stat().st_mtime)
    return m


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    regen = root / "scripts" / "regen_all_figures.py"
    env = {**os.environ, "PYTHONPATH": str(root)}
    last = 0.0
    print(
        f"Watching {root / 'configs'} and src/figures/fig*.py (poll 1.5s). Ctrl+C to stop."
    )
    while True:
        time.sleep(1.5)
        cur = _mtimes(root)
        if last == 0.0:
            last = cur
            continue
        if cur > last + 0.01:
            last = cur
            print("Change detected, regenerating all figures…")
            r = subprocess.run(
                [sys.executable, str(regen)], cwd=root, env=env
            )
            if r.returncode != 0:
                print(f"regen exited {r.returncode}", file=sys.stderr)
            last = _mtimes(root)


if __name__ == "__main__":
    main()
