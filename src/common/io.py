from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def project_path(*parts: str) -> Path:
    return PROJECT_ROOT.joinpath(*parts)


def read_yaml(relative_path: str) -> dict:
    path = project_path(relative_path)
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}


def read_csv(relative_path: str, **kwargs) -> pd.DataFrame:
    return pd.read_csv(project_path(relative_path), **kwargs)


def read_excel(relative_path: str, **kwargs) -> pd.DataFrame:
    return pd.read_excel(project_path(relative_path), **kwargs)
