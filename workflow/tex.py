from __future__ import annotations
from pathlib import Path

from workflow.repo import repo_root  # or repo_root_or_marker
from workflow.yamlio import load_yaml
from workflow.paths import as_path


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

def write_tex(typ: str, file_name: str, content: str):
    out_path = tex_cfg()[f"{typ}_out"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path = out_path / file_name
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
