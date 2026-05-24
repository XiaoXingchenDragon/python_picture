"""Run every src/figures/fig*..py from project root with PYTHONPATH set."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    figs = sorted((root / "src" / "figures").glob("fig*.py"))
    if not figs:
        print("No src/figures/fig*.py found", file=sys.stderr)
        sys.exit(1)
    env = {**os.environ, "PYTHONPATH": str(root)}
    for p in figs:
        r = subprocess.run(
            [sys.executable, str(p)],
            cwd=root,
            env=env,
        )
        if r.returncode != 0:
            sys.exit(r.returncode)
    print(f"OK: {len(figs)} figure script(s) finished.")


if __name__ == "__main__":
    main()
