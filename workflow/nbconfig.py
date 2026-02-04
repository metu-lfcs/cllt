import base64
import json
import sys
from pathlib import Path

import yaml


def _find_repo_root(marker: str = "configs/pipeline.yaml") -> Path:
    """Walk upwards from CWD to find repo root (where marker exists)."""
    cwd = Path.cwd().resolve()
    for p in [cwd] + list(cwd.parents):
        if (p / marker).exists():
            if str(p) not in sys.path:
                sys.path.insert(0, str(p))
            return p
    raise RuntimeError(f"Cannot find repo root: {marker} not found above {cwd}")


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _as_path(root: Path, v):
    if v is None:
        return None
    p = Path(v)
    return p if p.is_absolute() else (root / p)


def _rehydrate_paths(root: Path, cfg: dict) -> dict:
    cfg = dict(cfg)

    inputs = dict(cfg.get("inputs", {}))
    for k in ("raw_data", "refs_data", "whole_data"):
        if k in inputs and inputs[k] is not None:
            inputs[k] = _as_path(root, inputs[k])
    cfg["inputs"] = inputs

    outputs = dict(cfg.get("outputs", {}))
    for k, v in list(outputs.items()):
        if v is not None:
            outputs[k] = _as_path(root, v)
    cfg["outputs"] = outputs

    cfg["root"] = root
    return cfg


def load_cfg(*, analysis_key: str, cfg_b64: str = "", pipeline_path: str = "configs/pipeline.yaml") -> dict:
    root = _find_repo_root(marker=pipeline_path)

    if cfg_b64:
        raw = json.loads(base64.b64decode(cfg_b64).decode("utf-8"))
        # Optional: if you start injecting raw["root"], prefer it:
        if raw.get("root"):
            root = Path(raw["root"]).resolve()
        return _rehydrate_paths(root, raw)

    pipeline = _load_yaml(root / pipeline_path)
    spec = pipeline["analyses"][analysis_key]
    nb_params = _load_yaml(root / spec["params"]) if spec.get("params") else {}

    raw = {
        "analysis": analysis_key,
        "inputs": {
            "raw_data": pipeline["raw_data"],
            "refs_data": pipeline.get("refs_data", "data/processed/refs.parquet"),
            "whole_data": pipeline.get("whole_data", "data/processed/whole.parquet"),
        },
        "outputs": spec.get("outputs", {}) or {},
        "nb": nb_params,  # arbitrary YAML types; leave alone
    }
    return _rehydrate_paths(root, raw)

