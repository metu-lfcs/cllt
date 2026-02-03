import argparse
from pathlib import Path

import nbformat as nbf
from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell


def find_repo_root() -> Path:
    cwd = Path.cwd().resolve()
    for p in [cwd] + list(cwd.parents):
        if (p / ".git").exists():
            return p
    raise SystemExit(f"Cannot find repo root (no .git found above {cwd}).")


PARAM_CELL = """\
# parameters (cell tag: "parameters")
cfg_b64 = ""

from workflow.nbconfig import load_cfg
cfg = load_cfg(analysis_key="{analysis_key}", cfg_b64=cfg_b64)
"""

DEFAULT_PARAMS_YAML = """\
seed: 0
"""

STARTER = """\
# Example:
# clean = cfg["inputs"]["clean_data"]
# out_table = cfg["outputs"].get("summary_table")
# seed = cfg["nb"].get("seed", 0)
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("analysis_key")
    ap.add_argument("--nbdir", default="notebooks")
    ap.add_argument("--paramsdir", default="configs/notebooks")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    root = find_repo_root()

    nbdir = (root / args.nbdir); nbdir.mkdir(parents=True, exist_ok=True)
    paramsdir = (root / args.paramsdir); paramsdir.mkdir(parents=True, exist_ok=True)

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
            new_code_cell(PARAM_CELL.format(analysis_key=args.analysis_key), metadata={"tags": ["parameters"]}),
            new_code_cell(STARTER),
        ]
    )
    with nb_path.open("w", encoding="utf-8") as f:
        nbf.write(nb, f)

    print(f"Wrote {nb_path}")
    print(f"Wrote {params_path}")


if __name__ == "__main__":
    main()

