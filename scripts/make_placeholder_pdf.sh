#!/usr/bin/env bash
set -euo pipefail

out="$1"
label="${2:-PLACEHOLDER}"

tmpdir="$(mktemp -d)"
tex="$tmpdir/placeholder.tex"

# LaTeX-escape the label in Bash (text-mode safe)
safe_label=$(
  printf '%s' "$label" \
  | sed -e 's/\\/\\\\/g' \
        -e 's/&/\\&/g' \
        -e 's/%/\\%/g' \
        -e 's/\$/\\$/g' \
        -e 's/#/\\#/g' \
        -e 's/_/\\_/g' \
        -e 's/{/\\{/g' \
        -e 's/}/\\}/g'
)

cat >"$tex" <<TEX
\\documentclass[varwidth=true]{standalone}
\\usepackage{tikz}
\\newcommand{\\PlaceholderLabel}{${safe_label}}
\\begin{document}
\\begin{tikzpicture}
  \\draw[very thick] (0,0) rectangle (12,7);
  \\draw[very thick] (0,0) -- (12,7);
  \\draw[very thick] (0,7) -- (12,0);
  \\node[align=center] at (6,3.5) {\\Large UNDER CONSTRUCTION\\\\[4pt]\\normalsize \\PlaceholderLabel};
\\end{tikzpicture}
\\end{document}
TEX

mkdir -p "$(dirname "$out")"
latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir="$tmpdir" "$tex"
cp "$tmpdir/placeholder.pdf" "$out"
rm -rf "$tmpdir"

