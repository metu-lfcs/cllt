# Makefile
CFG ?= configs/pipeline.yaml
CORES ?= 4
ENV_NAME ?= cllt
ENV_FILE ?= environment.yaml
TARGET ?= latex/cllt.pdf
NOTEBOOK ?=
KEY ?= descriptives

.PHONY: help setup readme run dry watch clean jupyter open-nb new-nb brew

# Positional-arg helper: allow "make <cmd> <arg>" as shorthand for "<VAR>=<arg>"
define POSARG
ifeq ($(1),$(firstword $(MAKECMDGOALS)))
  $(2) := $(word 2,$(MAKECMDGOALS))
  $$(eval $$($(2)):;@:)
endif
endef

$(eval $(call POSARG,new-nb,KEY))
$(eval $(call POSARG,open-nb,NOTEBOOK))
$(eval $(call POSARG,run,TARGET))



help:
	@echo "make setup                      # brew bundle + create/update env + pip install -e . + write README_collaborator.md"
	@echo "make run                        # run snakemake (default TARGET)"
	@echo "make run TARGET=...             # run snakemake for a specific target"
	@echo "make dry                        # snakemake dry-run"
	@echo "make watch                      # rerun on changes to tracked files (git ls-files + entr)"
	@echo "make jupyter                    # start JupyterLab in the env"
	@echo "make open-nb NOTEBOOK=...       # open a specific notebook"
	@echo "make new-nb KEY=foo             # scaffold notebooks/foo.ipynb + configs/notebooks/foo.yaml"
	@echo "make new-nb foo                 # same as above (positional KEY)"
	@echo "make clean                      # remove runs + manifest"

brew:
	HOMEBREW_NO_AUTO_UPDATE=1 brew bundle install --file Brewfile --no-upgrade

setup: brew
	ENV_NAME=$(ENV_NAME) ENV_FILE=$(ENV_FILE) ./scripts/bootstrap.sh
	$(MAKE) readme

readme:
	python - <<'PY'
	from pathlib import Path

	content = """# CLLT pipeline quickstart

	## Setup (one command)

	1) Clone the repo and cd into it.

	2) Run:

	    make setup

	What this does:
	- Installs small macOS CLI tools from `Brewfile` using Homebrew Bundle (`brew bundle install`).
	- Creates or updates the conda env from `environment.yaml`.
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

	    make open-nb NOTEBOOK=notebooks/descriptives.ipynb

	Create a new notebook scaffold + matching params YAML:

	    make new-nb KEY=my_analysis
	    make new-nb my_analysis

	Then add an entry under `analyses:` in `configs/pipeline.yaml`.
	"""
	Path("README_collaborator.md").write_text(content, encoding="utf-8")
	print("Wrote README_collaborator.md")
	PY

run:
	mamba run -n $(ENV_NAME) snakemake --cores $(CORES) --configfile $(CFG) -- $(TARGET)

dry:
	mamba run -n $(ENV_NAME) snakemake -n --cores $(CORES) --configfile $(CFG) -- $(TARGET)

watch:
	git ls-files | entr -r mamba run -n $(ENV_NAME) snakemake --cores $(CORES) --configfile $(CFG) -- $(TARGET)

jupyter:
	mamba run -n $(ENV_NAME) jupyter lab

open-nb:
	@if [ -z "$(NOTEBOOK)" ]; then echo "Set NOTEBOOK=notebooks/<name>.ipynb"; exit 2; fi
	mamba run -n $(ENV_NAME) jupyter lab $(NOTEBOOK)

new-nb:
	@if [ -z "$(KEY)" ]; then echo "Usage: make new-nb KEY=name  (or: make new-nb name)"; exit 2; fi
	mamba run -n $(ENV_NAME) new-notebook $(KEY)

clean:
	rm -rf runs
	rm -f latex/.artifacts.manifest

