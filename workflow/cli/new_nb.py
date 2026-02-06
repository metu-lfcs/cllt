#!/usr/bin/env python3
import argparse
from pathlib import Path

import nbformat as nbf
from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell

from workflow.cli.common import repo_root


PARAM_CELL = """\
# parameters (cell tag: "parameters")
cfg_path = ""
analysis_key = "{analysis_key}"
"""


BOOTSTRAP_CELL = """\
from workflow.nbconfig import load_cfg

# If run via papermill, cfg_path will be set; if run interactively, leave empty.
if cfg_path:
    cfg = load_cfg(analysis_key=analysis_key, cfg_path=cfg_path)
else:
    cfg = load_cfg(analysis_key=analysis_key)
"""


DEFAULT_IMPORTS = """\
# Default imports
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import json
from pathlib import Path
"""

CONVENIENCE = """\
# STARTER: cfg["root"] is the repo root (Path).
# cfg["inputs"] / cfg["outputs"] contain Path objects.
ROOT = cfg["root"]

# Commonly used inputs (Paths)
REFS_PATH = cfg["inputs"]["refs_data"]      # parquet file
WHOLE_PATH = cfg["inputs"]["whole_data"]    # parquet file
DIALOGS_PATH = cfg["inputs"]["dialogs_data"] # json file

REFS = pd.read_parquet(REFS_PATH)
WHOLE = pd.read_parquet(WHOLE_PATH)
DIALOGS = json.loads(DIALOGS_PATH.read_text(encoding="utf-8"))

# For output paths defined for this notebook check cfg["outputs"]

# Write LaTeX tables/figures by:
#
# from workflow.tex import write_tex
# write_tex(typ="table", file_name="my_table.tex", content=latex_string)
#

# Use ROOT to form other paths as needed.
# Example: some_path = ROOT / "some_dir" / "some_file.txt"

# Other notebook parameters live in cfg["nb"] (arbitrary YAML types)
# Assuming you have a "seed" parameter in cfg["nb"], you can get it like this:
# seed = cfg["nb"].get("seed", 0)
"""

DEFAULT_PARAMS_YAML = """\
seed: 0
"""

def pipeline_snippet(*, name: str, nbdir: str, paramsdir: str) -> str:
    # This is meant to be pasted under `analyses:` in configs/pipeline.yaml
    return (
        f"  {name}:\n"
        f"    enabled: false\n"
        f"    notebook: {nbdir}/{name}.ipynb\n"
        f"    params: {paramsdir}/{name}.yaml\n"
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analysis_key")
    ap.add_argument("--nbdir", default="notebooks")
    ap.add_argument("--paramsdir", default="configs/notebooks")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    root = repo_root()

    nbdir = root / args.nbdir
    nbdir.mkdir(parents=True, exist_ok=True)

    paramsdir = root / args.paramsdir
    paramsdir.mkdir(parents=True, exist_ok=True)

    nb_path = nbdir / f"{args.analysis_key}.ipynb"
    params_path = paramsdir / f"{args.analysis_key}.yaml"

    if nb_path.exists() and not args.force:
        raise SystemExit(f"{nb_path} exists (use --force)")
    if params_path.exists() and not args.force:
        raise SystemExit(f"{params_path} exists (use --force)")

    params_path.write_text(DEFAULT_PARAMS_YAML, encoding="utf-8")

    nb = new_notebook(
        cells=[
            new_markdown_cell(f"# {args.analysis_key}"),
            new_code_cell(
                PARAM_CELL.format(analysis_key=args.analysis_key),
                metadata={"tags": ["parameters"]},  # papermill uses this tag
            ),
            new_code_cell(BOOTSTRAP_CELL),
            new_code_cell(DEFAULT_IMPORTS),
            new_code_cell(CONVENIENCE),
        ]
    )

    with nb_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)

    print(f"Wrote {nb_path}")
    print(f"Wrote {params_path}")
    print()
    print("Paste into configs/pipeline.yaml under analyses:")
    print()
    print(pipeline_snippet(name=args.analysis_key, nbdir=args.nbdir, paramsdir=args.paramsdir))
    print()
    print("Next step: once the entry is added, open via 'wf-open-nb <name>'.")
    print("When you are done writing the notebook, enable it in pipeline.yaml.")
    print()
