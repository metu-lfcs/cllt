#!/usr/bin/env python4
import argparse
from pathlib import Path

import nbformat as nbf
from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell

PARAM_CELL = """\
# parameters (cell tag: "parameters")
cfg_b64 = ""

from workflow.nbconfig import load_cfg
cfg = load_cfg(analysis_key="{analysis_key}", cfg_b64=cfg_b64)
"""

STARTER = """\
# Use cfg throughout:
# cfg["inputs"]["clean_data"]
# cfg["outputs"]["summary_table"]
# cfg["nb"]["seed"]
"""

DEFAULT_PARAMS_YAML = """\
seed: 0
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analysis_key")
    ap.add_argument("--nbdir", default="notebooks")
    ap.add_argument("--paramsdir", default="configs/notebooks")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    nbdir = Path(args.nbdir)
    paramsdir = Path(args.paramsdir)
    nbdir.mkdir(parents=True, exist_ok=True)
    paramsdir.mkdir(parents=True, exist_ok=True)

    nb_path = nbdir / f"{args.analysis_key}.ipynb"
    params_path = paramsdir / f"{args.analysis_key}.yaml"

    if nb_path.exists() and not args.force:
        raise SystemExit(f"{nb_path} exists (use --force to overwrite)")
    if params_path.exists() and not args.force:
        raise SystemExit(f"{params_path} exists (use --force to overwrite)")

    # Write params yaml (only notebook-specific params)
    params_path.write_text(DEFAULT_PARAMS_YAML, encoding="utf-8")

    # Write notebook
    nb = new_notebook(
        cells=[
            new_markdown_cell(f"# {args.analysis_key}"),
            new_code_cell(PARAM_CELL.format(analysis_key=args.analysis_key), metadata={"tags": ["parameters"]}),
            new_code_cell(STARTER),
        ],
        metadata={
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"},
            "jupytext": {"formats": "ipynb,py:percent"}
        },
    )
    with nb_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)

    print(f"Wrote {nb_path}")
    print(f"Wrote {params_path}")
