import argparse
from pathlib import Path
import shutil

from workflow.cli.common import repo_root

LATEX_EXTS = {
    ".aux", ".log", ".toc", ".out", ".bbl", ".blg",
    ".fls", ".fdb_latexmk", ".nav", ".snm", ".bcf", ".run.xml",
}

def rm_tree(p: Path):
    if p.exists():
        shutil.rmtree(p)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--latex-dir", default="latex/.build")
    args = ap.parse_args()

    root = repo_root()

    rm_tree(root / "runs")
    rm_tree(root / ".snakemake")
    (root / "latex" / ".artifacts.manifest").unlink(missing_ok=True)

    latex = root / args.latex_dir
    if latex.exists():
        # delete common aux files
        for p in latex.rglob("*"):
            if p.is_file() and (p.suffix in LATEX_EXTS or "synctex" in p.name):
                p.unlink(missing_ok=True)
        # delete minted dirs etc.
        for p in latex.rglob("_minted*"):
            if p.is_dir():
                shutil.rmtree(p)
        for p in latex.rglob(".latexmk"):
            if p.is_dir():
                shutil.rmtree(p)
