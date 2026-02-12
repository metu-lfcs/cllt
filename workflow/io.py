from __future__ import annotations
from pathlib import Path
import pandas as pd
import json
import io

from functools import partial


from types import SimpleNamespace

from workflow.yamlio import load_yaml
from workflow.repo import repo_root, get_pipeline_config
from workflow.paths import as_path
from workflow.tex import write_tex

from icecream import ic

pipeline_cfg = get_pipeline_config()
pandas_type_schema = pipeline_cfg.get('type_schema', {}).get('pandas', {}) or {}
root = repo_root()
tex_table_path = as_path(root, pipeline_cfg.get('tex', {}).get('table_out', "latex/tables"))
tex_figure_path = as_path(root, pipeline_cfg.get('tex', {}).get('figure_out', "latex/figures"))


def read_parquet(path: Path) -> pd.DataFrame:

    df = pd.read_parquet(as_path(root, path))
    for col, typ in pandas_type_schema.items():
        if col in df.columns:
            df[col] = df[col].astype(typ)
    return df

def read_inputs() -> Dict:
    paths = {k:p for k, v in pipeline_cfg.get("inputs", {}).items()
             if 'processed' in (p:= as_path(root, v)).parent.parts}
    for k, v in paths.items():
        if v.suffix == ".parquet":
            paths[k] = read_parquet(v)
        elif v.suffix == ".json":
            paths[k] = json.loads(v.read_text(encoding="utf-8"))
        else:
            raise ValueError(f"Unsupported input file type: {v}")
    return paths

def get_params(cfg: Dict) -> SimpleNamespace:
    return cfg.get("nb", {})


def fig_to_bytes(fig, *, fmt="png", **savefig_kwargs) -> bytes:
    ic(fmt)
    buf = io.BytesIO()
    fig.savefig(buf, format=fmt, **savefig_kwargs)  # fname can be a binary file-like
    return buf.getvalue()

def make_writers(cfg: Dict):
    outputs = cfg.get("outputs", [])
    writers = {}

    for output in outputs:
        t = output.get("type")
        name = output["name"]              # <-- fix
        suffix = output.get("suffix")

        if t not in ["tex", "table", "figure"]:
            raise ValueError(f"Unsupported output type: {t}")
        elif suffix not in ["tex", "pdf", "png", "jpg", "jpeg"]:
            raise ValueError(f"Unsupported output suffix: {suffix} for output type: {t}")

        if t in ("tex", "table"):
            analysis_key = cfg.get("analysis", "")
            def func(content, _name=name, _analysis_key=analysis_key):
                return write_tex(content, name=_name, analysis_key=_analysis_key)
            writers[f"write_{name}"] = func

        elif t == "figure":
            outpath = Path(tex_figure_path, f"{name}.{suffix}")
            def func(fig, _suffix=suffix, _outpath=outpath, **savefig_kwargs):
                ic(_outpath, _suffix, savefig_kwargs)
                return _outpath.write_bytes(fig_to_bytes(fig, fmt=_suffix, **savefig_kwargs))
            writers[f"write_{name}"] = func
        else:
            raise ValueError(f"Unsupported output type: {t}")

    return writers

def set_globals(cfg: Dict, ns) -> None:
    inputs = read_inputs()
    writers = make_writers(cfg)
    params = get_params(cfg)

    for k, v in inputs.items():
        ns[k] = v

    for public_name, writer in writers.items():
        writer.__name__ = public_name
        writer.__qualname__ = public_name
        ns[public_name] = writer

    for k, v in params.items():
        ns[k] = v

    inputs_help = "\n\t\t".join(f"{k} :: {type(v).__name__}" for k, v in inputs.items())
    writers_help = "\n\t\t".join(f"{k}(<content>) " for k, v in writers.items())
    params_help = "\n\t\t".join(f"{k} :: {type(v).__name__}" for k, v in params.items())

    print(f"""Globals defined for this notebook:

            Inputs:

                {inputs_help}

            Writer functions:

                {writers_help}

            Other parameters:

                {params_help}

          """
         )
