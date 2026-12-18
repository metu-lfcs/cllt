#!/usr/bin/env bash
set -euo pipefail

MAIN_TEX="${1:-cllt.tex}"     # allow override
LATEX_DIR="latex"
OUTDIR=".build"
LOG="${LATEX_DIR}/${OUTDIR}/latexmk.log"
mkdir -p "${LATEX_DIR}/${OUTDIR}"

run_latexmk () {
  ( cd "$LATEX_DIR" &&
    mkdir -p "$OUTDIR" &&
    latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$OUTDIR" "$MAIN_TEX"
  ) >"$LOG" 2>&1
}

if run_latexmk; then
  exit 0
fi

# Auto-recover only for the PAR unpack-cache crash pattern
if grep -qE '/var/folders/.*/par-|PAR::Packer|Biber/Internals\.pm' "$LOG"; then
  rm -rf "$(biber --cache)"
  # after cache clear, force a more thorough rebuild
  ( cd "$LATEX_DIR" && latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$OUTDIR" -gg "$MAIN_TEX" ) >>"$LOG" 2>&1
  exit 0
fi

# Otherwise, surface the log and fail normally
tail -n 200 "$LOG" >&2
exit 1
