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

    # Allow absolute paths too (convert to repo-relative if inside repo)
    if cfg.is_absolute():
        cfg = cfg.relative_to(root)
    if target.is_absolute():
        target = target.relative_to(root)

    cmd = [
        "snakemake",
        "-n",
        "--cores", str(args.cores),
        "--configfile", str(cfg),
        "--", str(target),
    ]
    raise SystemExit(subprocess.call(cmd, cwd=str(root)))
