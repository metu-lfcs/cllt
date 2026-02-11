from __future__ import annotations
from pathlib import Path

from workflow.repo import repo_root, get_pipeline_config
from workflow.yamlio import load_yaml
from workflow.paths import as_path

from icecream import ic

pipeline_cfg = get_pipeline_config()
ROOT = repo_root()

def tex_cfg(*, root: Path | None = None, pipeline_path: str = "configs/pipeline.yaml") -> dict:
    root = (root.resolve() if root else repo_root())
    pipeline = load_yaml(root / pipeline_path) or {}
    if not isinstance(pipeline, dict):
        raise TypeError("pipeline.yaml did not parse to a mapping/dict")

    tex = pipeline.get("tex", {}) or {}
    if not isinstance(tex, dict):
        raise TypeError("pipeline.yaml: 'tex' must be a mapping/dict")

    tex = dict(tex)
    tex["table_out"] = as_path(root, tex.get("table_out", "latex/tables"))
    tex["figure_out"] = as_path(root, tex.get("figure_out", "latex/figures"))
    tex["root"] = root
    return tex

def write_table(name: str, content: str, analysis_key: str):
    outputs = pipeline_cfg.get('analyses', {}).get(analysis_key, {}).get('outputs', {})
    out_path = as_path(ROOT, pipeline_cfg.get('tex', {}).get('table_out', "latex/tables"))

    try:
        table = [output for output in outputs if output.get('type') == 'table' and output.get('name') == name][0]
        if not table:
            raise Error(f"You have not defined {name} in pipeline.yaml as an output.")
        out_path = out_path / f"{table['name']}.{table['suffix']}"
    except KeyError as e:
        raise KeyError(f"Each output dict in analyses.{a}.outputs must have 'type', 'name', and 'suffix' keys. Missing key: {e}")

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)

def write_figure(name: str, content: bytes, analysis_key: str):
    outputs = pipeline_cfg.get('analyses', {}).get(analysis_key, {}).get('outputs', {})
    out_path = as_path(ROOT, pipeline_cfg.get('tex', {}).get('figure_out', "latex/figures"))
    try:
        figure = [output for output in outputs if output.get('type') == 'figure' and output.get('name') == name][0]
        if not figure:
            raise Error(f"You have not defined {name} in pipeline.yaml as an output.")
        out_path = out_path / f"{figure['name']}.{figure['suffix']}"
    except KeyError as e:
        raise KeyError(f"Each output dict in analyses.{a}.outputs must have 'type', 'name', and 'suffix' keys. Missing key: {e}")
    with open(out_path, "wb") as f:
        f.write(content)

def write_tex(content: str | bytes, name: str,  analysis_key: str):
    outputs = pipeline_cfg.get('analyses', {}).get(analysis_key, {}).get('outputs', {})

    artifact = [output for output in outputs if output.get('name') == name][0]
    if not artifact:
        raise Error(f"You have not defined {name} in pipeline.yaml as an output for {analysis_key}.")
    try:
        out_path = as_path(ROOT, pipeline_cfg.get('tex', {}).get(f'{artifact["type"]}_out'))
        out_path = out_path / f"{artifact['name']}.{artifact['suffix']}"
    except KeyError as e:
        raise KeyError(f"Each output dict in analyses.{a}.outputs must have 'type', 'name', and 'suffix' keys. Missing key: {e}")

    with open(out_path, "w" + ("b" if artifact["type"]=="figure" else "")) as f:
        f.write(content)

