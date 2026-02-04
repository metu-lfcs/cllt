ENV_NAME ?= cllt
ENV_FILE ?= environment.yaml

.PHONY: help setup brew

help:
	@echo "make setup   # brew deps + create/update env + pip install -e . (installs wf-* commands)"
	@echo "Then:"
	@echo "  mamba activate $(ENV_NAME)"
	@echo "  wf-run / wf-dry / wf-watch / wf-jupyter / wf-open-nb / wf-new-nb / wf-clean"

brew:
	HOMEBREW_NO_AUTO_UPDATE=1 brew bundle install --file Brewfile --no-upgrade

setup: brew
	ENV_NAME=$(ENV_NAME) ENV_FILE=$(ENV_FILE) ./scripts/bootstrap.sh

