#!/usr/bin/env sh
set -eu

ENV_NAME="${ENV_NAME:-cllt}"
ENV_FILE="${ENV_FILE:-environment.yaml}"

find_conda() {
  # 1) On PATH
  if command -v conda >/dev/null 2>&1; then
    command -v conda
    return 0
  fi

  # 2) Common user installs (no init needed; direct executable)
  for p in \
    "$HOME/miniforge3/bin/conda" \
    "$HOME/miniconda3/bin/conda" \
    "$HOME/anaconda3/bin/conda" \
    "$HOME/conda/bin/conda"
  do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done

  # 3) Common Homebrew Miniforge locations
  for p in \
    /opt/homebrew/Caskroom/miniforge/base/bin/conda \
    /usr/local/Caskroom/miniforge/base/bin/conda \
    /opt/homebrew/miniforge/bin/conda \
    /usr/local/miniforge/bin/conda
  do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done

  # 4) If brew exists, try to discover prefix (best-effort)
  if command -v brew >/dev/null 2>&1; then
    for prefix in \
      "$(brew --prefix miniforge 2>/dev/null || true)" \
      "$(brew --prefix --cask miniforge 2>/dev/null || true)"
    do
      [ -n "$prefix" ] || continue
      [ -x "$prefix/base/bin/conda" ] && { echo "$prefix/base/bin/conda"; return 0; }
      [ -x "$prefix/bin/conda" ] && { echo "$prefix/bin/conda"; return 0; }
    done
  fi

  return 1
}

CONDA="$(find_conda || true)"
if [ -z "$CONDA" ]; then
  echo "ERROR: conda not found." >&2
  echo "Install Miniforge (recommended) or ensure conda is on PATH." >&2
  echo "If you installed Miniforge manually, common location is ~/miniforge3/bin/conda." >&2
  exit 2
fi


env_exists() {
  "$CONDA" env list --json 2>/dev/null \
    | "$CONDA" run -n base python -c 'import json,sys; n=sys.argv[1]; d=json.load(sys.stdin); print(any(p.endswith("/"+n) for p in d.get("envs", [])))' \
        "$ENV_NAME" \
    | grep -qx 'True'
}



# Create or update env from YAML.
if env_exists; then
  # Policy: do NOT --prune; allow developers to have extra local packages in the env.
  "$CONDA" env update -n "$ENV_NAME" -f "$ENV_FILE"
else
  "$CONDA" env create -n "$ENV_NAME" -f "$ENV_FILE" --yes
fi

# Install this repo into the env so wf-* console scripts get generated/updated.
"$CONDA" run -n "$ENV_NAME" python -m pip install -e .

# --- Big, always-visible activation hint ---
SHELL_NAME="${SHELL##*/}"  # often 'zsh' or 'bash', may be empty in CI/IDE

echo ""
echo "========================================================================"
echo "NEXT STEP: interactive activation (recommended)"
echo ""
echo "Environment name: $ENV_NAME"
echo ""

case "$SHELL_NAME" in
  zsh|bash)
    echo "If 'conda activate' doesn't work yet, run (one-time) and restart terminal:"
    echo "  \"$CONDA\" init \"$SHELL_NAME\""
    ;;
  *)
    echo "If 'conda activate' doesn't work yet, run ONE of these (one-time) and restart terminal:"
    echo "  \"$CONDA\" init zsh"
    echo "  \"$CONDA\" init bash"
    ;;
esac

echo ""
echo "Activate:"
echo "  conda activate \"$ENV_NAME\""
echo "========================================================================"
echo ""

