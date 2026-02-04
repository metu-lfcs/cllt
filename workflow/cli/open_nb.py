import argparse
import subprocess
from pathlib import Path

from workflow.cli.common import repo_root


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "name",
        help="Notebook stem (aloha) or path under notebooks/ (exploratory/aloha or exploratory/aloha.ipynb)",
    )
    ap.add_argument("--nbdir", default="notebooks")
    ap.add_argument("--notebook", action="store_true", help="Use classic jupyter notebook (default: lab)")
    args = ap.parse_args()

    root = repo_root()
    nbdir = root / args.nbdir
    if not nbdir.exists():
        raise SystemExit(f"Notebooks dir not found: {nbdir}")

    q = args.name.strip()

    # Case A: user passed a nested path (contains a slash/backslash)
    if ("/" in q) or ("\\" in q):
        rel = Path(q)
        if rel.suffix == "":
            rel = rel.with_suffix(".ipynb")
        nb_path = (nbdir / rel).resolve()

        # Safety: ensure it stays under notebooks/
        nbdir_resolved = nbdir.resolve()
        if nbdir_resolved not in nb_path.parents:
            raise SystemExit(f"Refusing path outside {nbdir}: {nb_path}")

        if not nb_path.exists():
            raise SystemExit(f"Notebook not found: {nb_path}")

    # Case B: stem lookup (recursive)
    else:
        name = q
        pattern = f"{name}.ipynb"
        matches = sorted(p for p in nbdir.rglob(pattern) if p.is_file())

        if not matches:
            raise SystemExit(f"No notebook named {pattern} under {nbdir}")

        if len(matches) > 1:
            listing = "\n".join(f"  - {p.relative_to(root)}" for p in matches[:20])
            more = "" if len(matches) <= 20 else f"\n  ... and {len(matches) - 20} more"
            raise SystemExit(
                f"Multiple notebooks named {pattern} found.\n"
                f"Use a relative path under notebooks/ to disambiguate, e.g.:\n"
                f"  wf-open-nb subdir/{name}\n\n"
                f"Matches:\n{listing}{more}"
            )

        nb_path = matches[0]

    cmd = ["jupyter", ("notebook" if args.notebook else "lab"), str(nb_path)]
    subprocess.run(cmd, cwd=str(root), check=True)
