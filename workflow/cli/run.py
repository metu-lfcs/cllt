import argparse, subprocess

from workflow.cli.common import repo_root

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", default="configs/pipeline.yaml")
    ap.add_argument("--cores", default="4")
    ap.add_argument("target", nargs="?", default="latex/cllt.pdf")
    args = ap.parse_args()
    cmd = ["snakemake", "--cores", str(args.cores), "--configfile", args.cfg, "--", args.target]
    root = repo_root()
    raise SystemExit(subprocess.call(cmd, cwd=str(root)))
