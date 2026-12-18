#!/usr/bin/env sh
# Build an anonymous supplementary-material archive from the committed tree.
# Uses `git archive`, so no git history (author names/emails) is included,
# and ignored/untracked files are left out.
set -eu
OUT="${1:-supplement.zip}"
git archive --format=zip --prefix=supplement/ -o "$OUT" HEAD
echo "Wrote $OUT"
