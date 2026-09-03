from __future__ import annotations
from pathlib import Path

from workflow.repo import repo_root, get_pipeline_config
from workflow.yamlio import load_yaml
from workflow.paths import as_path

from icecream import ic

pipeline_cfg = get_pipeline_config()
ROOT = repo_root()

# Keep dataset column names internal. Generated paper artifacts should use
# these LaTeX macros, which are defined in latex/macros/preamble.tex.
FEATURE_TEX = {
    "rform": r"\RForm",
    "aform": r"\AForm",
    "arole": r"\ARole",
    "rrole": r"\RRole",
    "mcomp0": r"\MCompRef",
    "mcomp1": r"\MCompRefTwo",
    "mcomp2": r"\MCompAnt",
    "mcomp3": r"\MCompAntRef",
    "ecomp0": r"\ECompRef",
    "ecomp1": r"\ECompRefTwo",
    "ecomp2": r"\ECompAnt",
    "ecomp3": r"\ECompAntRef",
    "mdensity_a": r"\GloMDen",
    "mdensity_as": r"\GloSDen",
    "mdensity_m": r"\LocMDen",
    "mdensity_s": r"\LocSDen",
    "wdist": r"\WDist",
    "sdist": r"\SDist",
    "awo": r"\AWO",
    "rwo": r"\RWO",
    "tt_mention": r"\TTMen",
    "tt_sentence": r"\TTSen",
    "speaker": r"\Speaker",
}

# Matplotlib cannot expand the document's custom LaTeX commands, so figures use
# these matching, paper-facing labels instead.
FEATURE_LABEL = {
    "rform": "RForm",
    "aform": "AForm",
    "arole": "ARole",
    "rrole": "RRole",
    "mcomp0": "MCompRef",
    "mcomp1": "MCompRef2",
    "mcomp2": "MCompAnt",
    "mcomp3": "MCompAntRef",
    "ecomp0": "ECompRef",
    "ecomp1": "ECompRef2",
    "ecomp2": "ECompAnt",
    "ecomp3": "ECompAntRef",
    "mdensity_a": "GloMDen",
    "mdensity_as": "GloSDen",
    "mdensity_m": "LocMDen",
    "mdensity_s": "LocSDen",
    "wdist": "WDist",
    "sdist": "SDist",
    "awo": "ATop",
    "rwo": "RWO",
    "tt_mention": "TTMen",
    "tt_sentence": "TTSen",
    "speaker": "Speaker",
}


def tex_feature(name: str) -> str:
    """Return the paper-facing LaTeX name for a dataset feature."""
    key = str(name)
    return FEATURE_TEX.get(key, r"\feature{" + key.replace("_", r"\_") + "}")


def feature_label(name: str) -> str:
    """Return the matching paper-facing label for a figure."""
    key = str(name)
    if key.endswith("_z") and key[:-2] in FEATURE_LABEL:
        return FEATURE_LABEL[key[:-2]] + "_z"
    return FEATURE_LABEL.get(key, key)


def tex_predictor(name: str) -> str:
    """Render a feature name, preserving the standardized ``_z`` suffix."""
    key = str(name)
    if key.endswith("_z") and key[:-2] in FEATURE_TEX:
        return tex_feature(key[:-2]) + r"\_z"
    return tex_feature(key)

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

def write_tex(content: str | bytes, *, name: str,  analysis_key: str):
    outputs = pipeline_cfg.get('analyses', {}).get(analysis_key, {}).get('outputs', {})

    artifact = [output for output in outputs if output.get('name') == name][0]
    if not artifact:
        raise Error(f"You have not defined {name} in pipeline.yaml as an output for {analysis_key}.")
    try:
        out_path = as_path(ROOT, pipeline_cfg.get('tex', {}).get(f'{artifact["type"]}_out'))
        out_path = out_path / f"{artifact['name']}.{artifact['suffix']}"
    except KeyError as e:
        raise KeyError(f"Each output dict in analyses.{a}.outputs must have 'type', 'name', and 'suffix' keys. Missing key: {e}")

    with open(out_path, "w") as f:
        f.write(content)
