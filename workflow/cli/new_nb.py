#!/usr/bin/env python3
import argparse
from pathlib import Path

import nbformat as nbf
from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell

from workflow.cli.common import repo_root


PARAM_CELL = """\
# parameters (cell tag: "parameters")
# RUN and IGNORE
cfg_path = ""
analysis_key = "{analysis_key}"
"""


BOOTSTRAP_CELL = """\
# RUN and IGNORE
from workflow.nbconfig import load_cfg
cfg = load_cfg(analysis_key=analysis_key, cfg_path=cfg_path)
"""


DEFAULT_IMPORTS = """\
# Default imports, edit as needed.
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import json
from pathlib import Path
"""


CONVENIENCE = lambda analysis_key: f"""\
# RUN and INSPECT the output
# All inputs and outputs must be defined in configs/pipeline.yaml
# All parameters must be defined in configs/notebooks/{analysis_key}.yaml

from workflow.io import set_globals
set_globals(cfg, globals())
"""

DEFAULT_PARAMS_YAML = """\
seed: 0
"""

def pipeline_snippet(*, name: str, nbdir: str, paramsdir: str) -> str:
    # This is meant to be pasted under `analyses:` in configs/pipeline.yaml
    return (
        f"  {name}:\n"
        f"    enabled: false\n"
        f"    outputs: # list your outputs as <type,name,suffix> triples."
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
            new_code_cell(CONVENIENCE(args.analysis_key)),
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
