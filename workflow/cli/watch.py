import argparse
import subprocess
from pathlib import Path

from workflow.cli.common import repo_root


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", default="configs/pipeline.yaml")
    ap.add_argument("--cores", default="4")
    ap.add_argument("--target", default="latex/cllt.pdf")
    args = ap.parse_args()

    root = repo_root()

    cfg = Path(args.cfg)
    target = Path(args.target)
    if cfg.is_absolute():
        cfg = cfg.relative_to(root)
    if target.is_absolute():
        target = target.relative_to(root)

    # Producer: git ls-files (runs in repo root)
    p_ls = subprocess.Popen(
        ["git", "ls-files"],
        cwd=str(root),
        stdout=subprocess.PIPE,
        text=True,
    )

    # Consumer: entr -r snakemake ...
    p_entr = subprocess.Popen(
        [
            "entr", "-r",
            "snakemake",
            "--cores", str(args.cores),
            "--configfile", str(cfg),
            "--", str(target),
        ],
        cwd=str(root),
        stdin=p_ls.stdout,
    )

    # Let entr own the pipeline; close producer stdout in parent.
    assert p_ls.stdout is not None
    p_ls.stdout.close()

    rc = p_entr.wait()
    raise SystemExit(rc)
