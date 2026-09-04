from __future__ import annotations
from pathlib import Path
import pandas as pd
import json
import io
import re


from functools import partial


from types import SimpleNamespace

from workflow.yamlio import load_yaml
from workflow.repo import repo_root, get_pipeline_config
from workflow.paths import as_path
from workflow.tex import feature_label, tex_feature, tex_predictor, write_tex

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


def _sanitize_ident(s: str) -> str:
    s = re.sub(r"\W+", "_", s)
    if not s or s[0].isdigit():
        s = "_" + s
    return s

def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)

class VarsManager:
    def __init__(self, out_path: Path, initial: dict):
        self.out_path = Path(out_path)
        self.store = dict(initial)
        self.flush()

    def set(self, key: str, value):
        self.store[key] = value
        self.flush()
        return value

    def flush(self):
        _atomic_write_text(
            self.out_path,
            json.dumps(self.store, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        )


def make_var_setters(cfg: dict, *, strict_keys: bool = False):

    print("declared_vars =", cfg.get("declared_vars"))
    print("vars_path =", cfg.get("vars_path"))

    declared = list(cfg.get("declared_vars", []) or [])
    declared_set = set(declared)

    vars_path = (cfg.get("vars_path") or "").strip()
    if not vars_path:
        root = Path(cfg.get("root", "."))
        analysis = cfg.get("analysis", "analysis")
        vars_path = str(root / "runs" / f"{analysis}.vars.json")

    vm = VarsManager(Path(vars_path), initial={k: None for k in declared})
    setters = {}

    for varname in declared:
        public = f"set_{_sanitize_ident(varname)}"

        def _mk(vn):
            def f(value):
                if strict_keys and (vn not in declared_set):
                    raise KeyError(vn)
                return vm.set(vn, value)
            return f

        fn = _mk(varname)
        fn.__name__ = public
        fn.__qualname__ = public
        setters[public] = fn

    return vm, setters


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

    # Paper-facing feature renderers for notebook-generated prose and tables.
    ns["feature_label"] = feature_label
    ns["tex_feature"] = tex_feature
    ns["tex_predictor"] = tex_predictor


    vars_mgr, var_setters = make_var_setters(cfg, strict_keys=False)
    ns["_vars_mgr"] = vars_mgr
    for name, fn in var_setters.items():
        ns[name] = fn

    inputs_help = "\n\t\t".join(f"{k} :: {type(v).__name__}" for k, v in inputs.items())
    writers_help = "\n\t\t".join(f"{k}(<content>) " for k, v in writers.items())
    params_help = "\n\t\t".join(f"{k} :: {type(v).__name__}" for k, v in params.items())
    vars_help = "\n\t\t".join(f"{k} :: {type(v).__name__}" for k, v in var_setters.items())

    print(f"""Globals defined for this notebook:

            Inputs:

                {inputs_help}

            Writer functions:

                {writers_help}

            Other notebook parameters:

                {params_help}

            Variable setters (for tex variables):

                {vars_help}

          """
         )
