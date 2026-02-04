import argparse, subprocess, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("notebook")
    args = ap.parse_args()
    raise SystemExit(subprocess.call([sys.executable, "-m", "jupyterlab", args.notebook]))
