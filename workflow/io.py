from __future__ import annotations
from pathlib import Path
import pandas as pd
import json

from functools import partial


from types import SimpleNamespace

from workflow.yamlio import load_yaml
from workflow.repo import repo_root, get_pipeline_config
from workflow.paths import as_path
from workflow.tex import write_tex

from icecream import ic
ic.disable()

pipeline_cfg = get_pipeline_config()
pandas_type_schema = pipeline_cfg.get('type_schema', {}).get('pandas', {}) or {}
root = repo_root()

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

def make_writers(cfg: Dict):
    outputs = cfg.get("outputs", [])
    writers = {}
    for output in outputs:
        func = partial(write_tex,
                       name=output['name'],
                       analysis_key=cfg.get("analysis", ""))
        public_name = f"write_{output['name']}"
        writers[public_name] = func
    return writers

def get_params(cfg: Dict) -> SimpleNamespace:
    return cfg.get("nb", {})

def set_globals(cfg: Dict, ns) -> None:
    inputs = read_inputs()
    writers = make_writers(cfg)
    params = get_params(cfg)

    for k, v, in inputs.items():
        ns[k] = v

    for public_name, writer in writers.items():

        ic(public_name, writer)
        def f(*args, _p=writer, **kwargs):
            return _p(*args, **kwargs)

        f.__name__ = public_name
        f.__qualname__ = public_name
        ns[public_name] = f

    for k,v in params.items():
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
