import base64
import json
import sys
from pathlib import Path

import yaml


def _find_repo_root(marker: str = "configs/pipeline.yaml") -> Path:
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

    # inputs: convert every value to Path
    inputs = dict(cfg.get("inputs", {}) or {})
    for k, v in list(inputs.items()):
        if v is not None:
            inputs[k] = _as_path(root, v)
    cfg["inputs"] = inputs

    # outputs: convert every value to Path
    outputs = dict(cfg.get("outputs", {}) or {})
    for k, v in list(outputs.items()):
        if v is not None:
            outputs[k] = _as_path(root, v)
    cfg["outputs"] = outputs

    cfg["root"] = root
    return cfg


def load_cfg(*, analysis_key: str, cfg_b64: str = "", pipeline_path: str = "configs/pipeline.yaml") -> dict:
    root = _find_repo_root(marker=pipeline_path)

    # 1) If injected, decode and normalize (and prefer injected root if present)
    if cfg_b64:
        raw = json.loads(base64.b64decode(cfg_b64).decode("utf-8"))
        if raw.get("root"):
            root = Path(raw["root"]).resolve()
        return _rehydrate_paths(root, raw)

    # 2) Local notebook run: read pipeline.yaml
    pipeline = _load_yaml(root / pipeline_path)

    # project-wide inputs live here
    pipeline_inputs = pipeline.get("inputs", {}) or {}
    if not isinstance(pipeline_inputs, dict):
        raise TypeError("pipeline.yaml: 'inputs' must be a mapping like inputs: {refs_data: data/...}")

    spec = pipeline["analyses"][analysis_key]
    nb_params = _load_yaml(root / spec["params"]) if spec.get("params") else {}

    raw = {
        "analysis": analysis_key,
        "inputs": pipeline_inputs,
        "outputs": spec.get("outputs", {}) or {},
        "nb": nb_params,
    }
    return _rehydrate_paths(root, raw)

