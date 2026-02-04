#!/usr/bin/env sh
set -eu

ENV_NAME="${ENV_NAME:-cllt}"
ENV_FILE="${ENV_FILE:-environment.yaml}"

die() {
  echo "ERROR: $*" >&2
  exit 2
}

find_conda() {
  if command -v conda >/dev/null 2>&1; then
    command -v conda
    return 0
  fi

  for p in \
    "$HOME/miniforge3/bin/conda" \
    "$HOME/miniconda3/bin/conda" \
    "$HOME/anaconda3/bin/conda" \
    "$HOME/conda/bin/conda" \
    /opt/homebrew/Caskroom/miniforge/base/bin/conda \
    /usr/local/Caskroom/miniforge/base/bin/conda \
    /opt/homebrew/miniforge/bin/conda \
    /usr/local/miniforge/bin/conda
  do
    [ -x "$p" ] && { echo "$p"; return 0; }
  done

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
[ -n "$CONDA" ] || die "conda not found. Install Miniforge or add conda to PATH."

[ -f "$ENV_FILE" ] || die "Environment file not found: $ENV_FILE"

# Output candidate envs dirs (one per line). Fail if conda config fails unexpectedly.
envs_dirs() {
  if [ -n "${CONDA_ENVS_PATH:-}" ]; then
    printf "%s" "$CONDA_ENVS_PATH" | tr ':' '\n'
    return 0
  fi

  # conda config --show envs_dirs prints YAML-ish text; extract '- <dir>' lines.
  out="$("$CONDA" config --show envs_dirs 2>/dev/null || true)"
  [ -n "$out" ] || return 0

  printf "%s\n" "$out" \
    | awk '/^[[:space:]]*-[[:space:]]/ { sub(/^[[:space:]]*-[[:space:]]*/, "", $0); print $0 }'
}

conda_root() {
  # .../base/bin/conda -> .../base
  (CDPATH= cd "$(dirname "$CONDA")/.." && pwd)
}

find_env_prefix() {
  # 1) Respect configured envs_dirs / CONDA_ENVS_PATH
  dirs="$(envs_dirs || true)"
  if [ -n "$dirs" ]; then
    printf "%s\n" "$dirs" | while IFS= read -r d; do
      [ -n "$d" ] || continue
      p="$d/$ENV_NAME"
      if [ -d "$p" ]; then
        printf "%s\n" "$p"
        exit 0
      fi
    done
    # if not found, fall through
  fi

  # 2) Default under this conda installation
  root="$(conda_root)"
  p="$root/envs/$ENV_NAME"
  [ -d "$p" ] && { printf "%s\n" "$p"; return 0; }

  return 1
}

ENV_PREFIX="$(find_env_prefix || true)"

# Create or update env from YAML.
if [ -n "$ENV_PREFIX" ]; then
  # Policy: do NOT prune; allow developers to have extra local packages in the env.
  "$CONDA" env update -n "$ENV_NAME" -f "$ENV_FILE"
else
  "$CONDA" env create -n "$ENV_NAME" -f "$ENV_FILE" --yes
fi

# Install this repo into the env so console scripts get generated/updated.
"$CONDA" run -n "$ENV_NAME" python -m pip install -e .

# --- Big, always-visible activation hint ---
SHELL_NAME="${SHELL##*/}"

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

