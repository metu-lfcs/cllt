# Enforce compilation with lualatex
$pdf_mode = 1;
# $lualatex = 'lualatex -interaction=nonstopmode -file-line-error %O %S';
$lualatex = 'lualatex';
$pdflatex = $lualatex;

# Define the root of your local texmf tree.
# The trailing '//' means Kpathsea will search subdirectories recursively.
# my $local_texmf = './texmf//';

# TEXINPUTS covers .sty, .cls, .tex
# ensure_path('TEXINPUTS', $local_texmf);

# LUAINPUTS covers Lua modules loaded via require()
# ensure_path('LUAINPUTS', $local_texmf);
