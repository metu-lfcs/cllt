from __future__ import annotations
from pathlib import Path
from workflow.yamlio import load_yaml

def repo_root(*, marker: str = "configs/pipeline.yaml", start: Path | None = None) -> Path:
    start = (start or Path.cwd()).resolve()
    for p in [start] + list(start.parents):
        if (p / marker).exists():
            return p
    raise RuntimeError(f"Cannot find repo root: {marker} not found above {start}")

def get_pipeline_config() -> dict:
    return load_yaml(repo_root() / "configs/pipeline.yaml") or {}
