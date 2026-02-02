import base64
import json
import sys
from pathlib import Path

import yaml

def _find_repo_root(marker: str = "configs/pipeline.yaml") -> Path:
    """Walk upwards from CWD to find the repo root (where marker exists)."""
    cwd = Path.cwd().resolve()
    for p in [cwd] + list(cwd.parents):
        if (p / marker).exists():
            # Make imports like `import workflow...` work even if CWD is notebooks/
            if str(p) not in sys.path:
                sys.path.insert(0, str(p))
            return p
    raise RuntimeError(f"Cannot find repo root: {marker} not found above {cwd}")

def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}

def load_cfg(*, analysis_key: str, cfg_b64: str = "", pipeline_path: str = "configs/pipeline.yaml") -> dict:
    """
    Returns one dict:
      cfg["inputs"]   : paths like raw_data, clean_data
      cfg["outputs"]  : output paths from pipeline.yaml
      cfg["nb"]       : notebook-only params from configs/notebooks/<key>.yaml
    """
    root = _find_repo_root(marker=pipeline_path)

    # Pipeline run: cfg injected as base64 JSON (ignore analysis_key)
    if cfg_b64:
        return json.loads(base64.b64decode(cfg_b64).decode("utf-8"))

    pipeline = _load_yaml(root / pipeline_path)
    spec = pipeline["analyses"][analysis_key]

    nb_params = _load_yaml(root / spec["params"]) if spec.get("params") else {}

    return {
        "analysis": analysis_key,
        "inputs": {
            "raw_data": pipeline["raw_data"],
            "clean_dat": pipeline.get("clean_data", "data/processed/clean.parquet"),
        },
        "outputs": spec.get("outputs", {}),
        "nb": nb_params,
    }

