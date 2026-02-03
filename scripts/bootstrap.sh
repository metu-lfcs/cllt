#!/usr/bin/env bash
set -euo pipefail

ENV_NAME="${ENV_NAME:-cllt}"
ENV_FILE="${ENV_FILE:-environment.yml}"

# Try PATH first, then common Homebrew Miniforge locations.
find_exe() {
  local exe="$1"
  if command -v "$exe" >/dev/null 2>&1; then
    command -v "$exe"
    return 0
  fi
  for p in \
    /opt/homebrew/Caskroom/miniforge/base/condabin \
    /usr/local/Caskroom/miniforge/base/condabin \
    /opt/homebrew/miniforge/condabin \
    /usr/local/miniforge/condabin
  do
    if [ -x "$p/$exe" ]; then
      echo "$p/$exe"
      return 0
    fi
  done
  return 1
}

CONDA="$(find_exe conda || true)"
MAMBA="$(find_exe mamba || true)"

if [ -z "${CONDA}" ]; then
  echo "ERROR: conda not found. Install Miniforge (e.g., via Brewfile: cask \"miniforge\") or put conda on PATH." >&2
  exit 2
fi

# Create/update env (use conda env commands; works even if mamba isn't available yet).
if "$CONDA" env list | awk '{print $$1}' | grep -qx "$ENV_NAME"; then
  "$CONDA" env update -n "$ENV_NAME" -f "$ENV_FILE" --yes
else
  "$CONDA" env create -n "$ENV_NAME" -f "$ENV_FILE" --yes
fi

# Use mamba run if available, otherwise conda run.
if [ -n "${MAMBA}" ]; then
  "$MAMBA" run -n "$ENV_NAME" python -m pip install -e .
else
  "$CONDA" run -n "$ENV_NAME" python -m pip install -e .
fi

