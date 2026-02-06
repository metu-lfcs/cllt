import argparse
from pathlib import Path

import yaml

from workflow.cli.common import repo_root


OK = "✓"
NO = "·"


def load_pipeline(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"{path} did not parse to a mapping/dict.")
    return data

def pad(s: str, w: int) -> str:
    return s + " " * max(0, w - len(s))

def csv_list(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nbdir", default="notebooks")
    ap.add_argument("--paramsdir", default="configs/notebooks")
    ap.add_argument("--pipeline", default="configs/pipeline.yaml")
    ap.add_argument("--missing-only", action="store_true", help="Show only rows with any missing piece")
    ap.add_argument("--verbose", action="store_true", help="Also print notebook/params paths")

    ap.add_argument(
        "--ignore-dirs",
        type=csv_list,
        default=[".ipynb_checkpoints", "runs", ".snakemake", ".virtual_documents"],
        help="Comma-separated dir names to ignore when scanning (default: .ipynb_checkpoints,runs,.snakemake,.virtual_documents)",
    )
    args = ap.parse_args()

    root = repo_root()
    nbdir = root / args.nbdir
    paramsdir = root / args.paramsdir
    pipeline_path = root / args.pipeline

    if not nbdir.exists():
        raise SystemExit(f"Notebooks dir not found: {nbdir}")
    if not pipeline_path.exists():
        raise SystemExit(f"Pipeline config not found: {pipeline_path}")

    pipeline = load_pipeline(pipeline_path)
    analyses = pipeline.get("analyses", {}) or {}
    if not isinstance(analyses, dict):
        raise SystemExit(f"{pipeline_path}: 'analyses' is not a mapping/dict.")

    ignore = set(args.ignore_dirs)

    notebooks = sorted(
        p for p in nbdir.rglob("*.ipynb")
        if p.is_file() and not (ignore & set(p.parts))
    )
    if not notebooks:
        print(f"No notebooks found under {nbdir.relative_to(root)}")
        return

    rows = []
    for nb in notebooks:
        rel_nb = nb.relative_to(root)
        name = nb.stem
        params = paramsdir / f"{name}.yaml"
        rel_params = params.relative_to(root)

        nb_ok = True
        params_ok = params.exists()
        pipeline_ok = name in analyses

        if args.missing_only and (nb_ok and params_ok and pipeline_ok):
            continue

        rows.append((name, nb_ok, params_ok, pipeline_ok, str(rel_nb), str(rel_params)))

    name_w = max(len("name"), *(len(r[0]) for r in rows)) if rows else len("name")

    header = (
        f"{pad('name', name_w)}  nb  params  pipeline"
        + ("  notebook_path  params_path" if args.verbose else "")
    )
    print(header)
    print(f"{'-'*name_w}  --  ------  --------" + ("  ------------  ----------" if args.verbose else ""))

    for name, nb_ok, params_ok, pipeline_ok, nb_path, params_path in rows:
        line = (
            f"{pad(name, name_w)}  "
            f"{OK if nb_ok else NO}   "
            f"{OK if params_ok else NO}      "
            f"{OK if pipeline_ok else NO}"
        )
        if args.verbose:
            line += f"  {nb_path}  {params_path}"
        print(line)

    if args.missing_only and not rows:
        print("(Nothing missing.)")
