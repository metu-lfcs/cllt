import argparse, subprocess

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cfg", default="configs/pipeline.yaml")
    ap.add_argument("--cores", default="4")
    ap.add_argument("--target", default="latex/cllt.pdf")
    args = ap.parse_args()

    sh = (
        "git ls-files | "
        "entr -r snakemake --cores {cores} --configfile {cfg} -- {target}"
    ).format(cores=args.cores, cfg=args.cfg, target=args.target)

    raise SystemExit(subprocess.call(["sh", "-c", sh]))

