"""Run every figure script from project root with PYTHONPATH set."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    figs = sorted(
        p
        for p in (root / "src" / "figures").glob("*.py")
        if p.name != "__init__.py" and not p.name.startswith("_")
    )
    if not figs:
        print("No runnable src/figures/*.py found", file=sys.stderr)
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
