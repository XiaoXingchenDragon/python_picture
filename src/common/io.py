from __future__ import annotations

from pathlib import Path
import shutil
import yaml
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def project_path(*parts: str) -> Path:
    return PROJECT_ROOT.joinpath(*parts)


def read_yaml(relative_path: str) -> dict:
    path = project_path(relative_path)
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def read_csv(relative_path: str) -> pd.DataFrame:
    path = _resolve_data_path(relative_path)
    return pd.read_csv(path)


def read_excel(relative_path: str, **kwargs) -> pd.DataFrame:
    path = _resolve_data_path(relative_path)
    return pd.read_excel(path, **kwargs)


def _resolve_data_path(relative_path: str) -> Path:
    """
    Resolve data paths robustly after data folder reorganization.
    If a file under data/processed is missing, search by filename under
    data/processed and rebuild a link at the original expected location.
    """
    path = project_path(relative_path)
    if path.exists():
        return path

    rel = relative_path.replace("\\", "/")
    if not rel.startswith("data/processed/"):
        return path

    processed_root = project_path("data", "processed")
    candidates = [p for p in processed_root.rglob(path.name) if p.is_file()]
    if not candidates:
        return path

    candidate = candidates[0]
    if len(candidates) > 1:
        # Prefer shortest relative depth when duplicate names exist.
        candidate = min(
            candidates,
            key=lambda p: len(p.relative_to(processed_root).parts),
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        try:
            path.hardlink_to(candidate)
            print(f"[io] relinked missing file via hardlink: {path} -> {candidate}")
        except OSError:
            shutil.copy2(candidate, path)
            print(f"[io] recreated missing file via copy: {path} <- {candidate}")

    return path
