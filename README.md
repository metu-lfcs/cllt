# Quickstart

## Setup (one command)

1) Clone the repo and cd into it.

2) Run:

    make setup

What this does:
- Installs small macOS CLI tools from `Brewfile` using Homebrew Bundle (`brew bundle install`). [docs.brew](https://docs.brew.sh/Brew-Bundle-and-Brewfile)
- Creates or updates the conda env from `environment.yml`.
- Installs this repo as an editable Python package in that env (`pip install -e .`) so notebooks can import `workflow`.

## Run the workflow

Build the default target (configured in the Makefile):

    make run

Build a specific target:

    make run TARGET=latex/cllt.pdf

Dry run (shows what would run):

    make dry

## Auto-rebuild while editing

Re-run the workflow whenever a tracked file changes:

    make watch

This watches only files returned by `git ls-files` (so generated outputs under `runs/` won’t retrigger builds).

## Notebooks

Start JupyterLab inside the conda env:

    make jupyter

Open a specific notebook:

    make nb NOTEBOOK=notebooks/descriptives.ipynb

Create a new notebook scaffold + matching params YAML:

    make new-notebook KEY=my_analysis

Then add an entry under `analyses:` in `configs/pipeline.yaml`.
