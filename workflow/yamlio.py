from __future__ import annotations
from pathlib import Path
import yaml

def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))

