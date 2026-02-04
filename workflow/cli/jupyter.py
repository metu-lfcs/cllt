import subprocess, sys

def main():
    raise SystemExit(subprocess.call([sys.executable, "-m", "jupyterlab"]))

