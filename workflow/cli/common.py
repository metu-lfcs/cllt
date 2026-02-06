from __future__ import annotations
from pathlib import Path
from workflow.repo import repo_root as _repo_root

def repo_root() -> Path:
    return _repo_root()
