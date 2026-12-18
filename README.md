### CLLT Workflow

Supplementary material for the paper "Referential form selection in situated
dialogs". This repository contains the data, the preprocessing code, the
analysis notebooks, and the LaTeX sources. A single command reproduces every
table, figure, and reported number and builds the paper.

#### Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/). uv also fetches
  the right Python (3.12) if you don't have it.
- A TeX distribution with `latexmk` and `biber` (e.g. TeX Live or MacTeX). You
  only need this to build the PDF.
- macOS only: the OpenMP runtime for xgboost, `brew install libomp`. On Linux,
  `libgomp` is normally already present.
- A C++ compiler, which PyMC's backend (pytensor) uses to compile model code.
  On macOS, install the Xcode Command Line Tools (`xcode-select --install`). On
  Linux, install `g++`.
- Optional: `entr`, only for `wf-watch` (`brew install entr` or your package
  manager).

#### Quick start

From the repository root:

    uv sync          # create .venv with the exact versions in uv.lock
    uv run wf-run    # run preprocessing + all analyses, build latex/cllt.pdf

If you have `make`, `make setup` and `make run` do the same thing. On macOS,
`brew bundle` installs the Homebrew prerequisites listed in `Brewfile`.

A full run takes about 30 minutes on a recent laptop, mostly for fitting the
Bayesian models.

The output is written to `latex/cllt.pdf`. Executed notebooks are saved under
`runs/`, and generated tables and figures go under `latex/`.

All dependencies are listed in `pyproject.toml`, and the exact versions are
pinned in `uv.lock`. You don't need to activate an environment. `uv run <cmd>`
always uses the project environment. If you'd rather activate it:
`source .venv/bin/activate`, then run the `wf-*` commands directly.

#### Commands

Preview what would run, without running it:

    uv run wf-dry

Run a target (the default is `latex/cllt.pdf`):

    uv run wf-run <target>

Re-run continuously as files change (needs `entr`):

    uv run wf-watch <target>

Clean the auxiliary LaTeX files (useful when LaTeX gets stuck):

    uv run wf-clean

#### Working with notebooks

The interactive tools (JupyterLab and its extensions) are in the `dev`
dependency group. `uv sync` installs them by default. To reproduce the results
without them, use `uv sync --no-dev`.

    uv run wf-jupyter          # open JupyterLab
    uv run wf-open-nb <name>   # open notebooks/<name>.ipynb (no extension)
    uv run wf-new-nb <name>    # create a notebook and its config
    uv run wf-remove-nb <name> # remove a notebook and its config
    uv run wf-list-nb          # list notebooks

After you create a notebook, add it to `configs/pipeline.yaml` (the existing
entries show how). Then set its parameters in its own config file,
`configs/notebooks/<name>.yaml`.

#### Layout

- `data/`: raw and processed corpus data
- `code/steps/`: preprocessing scripts
- `notebooks/`: analysis notebooks, run with papermill
- `configs/`: pipeline and per-notebook parameters
- `workflow/`: helper package providing the `wf-*` commands
- `Snakefile`: pipeline definition
- `latex/`: paper sources

#### Adding dependencies

    uv add <package>

This updates both `pyproject.toml` and `uv.lock`. Commit both files.
