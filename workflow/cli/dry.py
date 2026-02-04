import argparse, subprocess

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", default="configs/pipeline.yaml")
    ap.add_argument("--cores", default="4")
    ap.add_argument("--target", default="latex/cllt.pdf")
    args = ap.parse_args()
    cmd = ["snakemake", "-n", "--cores", str(args.cores), "--configfile", args.cfg, "--", args.target]
    raise SystemExit(subprocess.call(cmd))

