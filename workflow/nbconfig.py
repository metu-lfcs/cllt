import base64
import json
from pathlib import Path

from workflow.repo import repo_root
from workflow.yamlio import load_yaml
from workflow.paths import rehydrate_path_map, as_path


def _rehydrate_cfg(root: Path, cfg: dict) -> dict:
    cfg = dict(cfg)

    cfg["inputs"] = rehydrate_path_map(root, cfg.get("inputs"))
#     cfg["outputs"] = rehydrate_path_map(root, cfg.get("outputs"))

    tex = cfg.get("tex", {}) or {}
    if not isinstance(tex, dict):
        raise TypeError("'tex' must be a mapping/dict")
    tex = dict(tex)
    tex["table_out"] = as_path(root, tex.get("table_out", "latex/tables"))
    tex["figure_out"] = as_path(root, tex.get("figure_out", "latex/figures"))
    cfg["tex"] = tex

    cfg["root"] = root
    return cfg


def load_cfg(
    *,
    analysis_key: str,
    cfg_b64: str = "",
    cfg_path: str = "",
    pipeline_path: str = "configs/pipeline.yaml",
) -> dict:
    root = repo_root()

    # injected mode (preferred): pass a path to a JSON file
    if cfg_path:
        raw = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
        if raw.get("root"):
            root = Path(raw["root"]).resolve()
        return _rehydrate_cfg(root, raw)

    # injected mode (legacy): base64-encoded JSON blob
    if cfg_b64:
        raw = json.loads(base64.b64decode(cfg_b64).decode("utf-8"))
        if raw.get("root"):
            root = Path(raw["root"]).resolve()
        return _rehydrate_cfg(root, raw)

    # normal mode: read pipeline.yaml
    pipeline = load_yaml(root / pipeline_path) or {}
    if not isinstance(pipeline, dict):
        raise TypeError("pipeline.yaml did not parse to a mapping/dict")

    inputs = pipeline.get("inputs", {}) or {}
    if not isinstance(inputs, dict):
        raise TypeError("pipeline.yaml: 'inputs' must be a mapping like inputs: {refs_data: data/...}")

    tex = pipeline.get("tex", {}) or {}
    if not isinstance(tex, dict):
        raise TypeError("pipeline.yaml: 'tex' must be a mapping/dict")

    analyses = pipeline.get("analyses", {}) or {}
    spec = analyses[analysis_key]

    nb_params = load_yaml(root / "configs/notebooks" / f"{analysis_key}.yaml") or {}

    raw = {
        "analysis": analysis_key,
        "inputs": inputs,
        "outputs": spec.get("outputs", []) or [],
        "tex": tex,
        "nb": nb_params,
        "vars_path": str(root / "runs" / f"{analysis_key}.vars.json"),
        "declared_vars": spec.get("vars", []) or [],
    }
    return _rehydrate_cfg(root, raw)

