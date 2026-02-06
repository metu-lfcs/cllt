from __future__ import annotations
from pathlib import Path
from typing import Any

def as_path(root: Path, v: Any) -> Path | None:
    if v is None:
        return None
    p = Path(v)
    return p if p.is_absolute() else (root / p)

def rehydrate_path_map(root: Path, d: Any) -> dict:
    if d is None:
        return {}
    if not isinstance(d, dict):
        raise TypeError(f"Expected mapping/dict of paths, got {type(d).__name__}")
    out = dict(d)
    for k, v in list(out.items()):
        if v is not None:
            out[k] = as_path(root, v)
    return out

