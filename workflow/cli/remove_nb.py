import argparse
from pathlib import Path

from workflow.cli.common import repo_root


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name", help="Notebook/analysis key (e.g., aloha)")
    ap.add_argument("--nbdir", default="notebooks")
    ap.add_argument("--paramsdir", default="configs/notebooks")
    ap.add_argument("--force", action="store_true", help="Do not error if files are missing")
    args = ap.parse_args()

    root = repo_root()

    nb_path = root / args.nbdir / f"{args.name}.ipynb"
    params_path = root / args.paramsdir / f"{args.name}.yaml"

    missing = [p for p in (nb_path, params_path) if not p.exists()]
    if missing and not args.force:
        raise SystemExit("Refusing to proceed; missing:\n" + "\n".join(f"  - {p}" for p in missing))

    nb_path.unlink(missing_ok=True)
    params_path.unlink(missing_ok=True)

    print(f"Removed {nb_path}")
    print(f"Removed {params_path}")

