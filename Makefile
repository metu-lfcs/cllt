.PHONY: help setup run dry clean supplement

help:
	@echo "make setup   # create .venv from uv.lock (installs wf-* commands)"
	@echo "make run     # reproduce everything and build latex/cllt.pdf"
	@echo "make dry     # show what would run"
	@echo "make clean   # remove auxiliary latex files"
	@echo "make supplement # anonymous supplement.zip (no git history)"

setup:
	uv sync --locked

run:
	uv run wf-run

dry:
	uv run wf-dry

clean:
	uv run wf-clean

supplement:
	./scripts/export_supplement.sh supplement.zip
