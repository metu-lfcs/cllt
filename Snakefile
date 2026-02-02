import glob
from pathlib import Path

configfile: "configs/pipeline.yaml"

RAW = config["raw_data"]
PAPER_TEX = config["paper_tex"]

PAPER_DIR = str(Path(PAPER_TEX).parent)
PAPER_TEX_BASENAME = Path(PAPER_TEX).name
PAPER_PDF = str(Path(PAPER_TEX).with_suffix(".pdf"))

# Hand-written LaTeX sources (safe to glob)
TEX_SOURCES = (
    [PAPER_TEX]
    + glob.glob("latex/sections/**/*.tex", recursive=True)
    + glob.glob("latex/bib/**/*.bib", recursive=True)   # includes latex/bib/references.bib
    + glob.glob("latex/**/*.sty", recursive=True)
    + glob.glob("latex/**/*.cls", recursive=True)
    + glob.glob("latex/**/*.bbx", recursive=True)
    + glob.glob("latex/**/*.cbx", recursive=True)
)

def analyses():
    return config.get("analyses", {})

def enabled(name):
    return analyses().get(name, {}).get("enabled", False)

def a(name):
    return analyses()[name]

def write_manifest(out_path, paths):
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(sorted(map(str, paths))) + "\n")

rule all:
    input:
        PAPER_PDF

# Preprocess runs only when raw_data.json OR preprocess.yaml OR preprocess.py changes.
rule preprocess:
    input:
        raw=RAW,
        cfg="configs/preprocess.yaml",
        script="code/steps/preprocess.py",
    output:
        "data/processed/clean.json"
    shell:
        "python {input.script} --in {input.raw} --out {output} --cfg {input.cfg}"

# Descriptives notebook: outputs are declared in pipeline config (editable there).
# Papermill gets notebook parameters from its own YAML file (-f), plus we pass paths via -p. [web:297]
rule descriptives_nb:
    input:
        nb=lambda wc: a("descriptives")["notebook"],
        nb_cfg=lambda wc: a("descriptives")["params"],
        clean="data/processed/clean.json",
    output:
        nb_out=lambda wc: a("descriptives")["outputs"]["executed_nb"],
        tab=lambda wc: a("descriptives")["outputs"]["table"],
        fig=lambda wc: a("descriptives")["outputs"]["figure"],
    shell:
        "papermill {input.nb} {output.nb_out} "
        "-f {input.nb_cfg} "
        "-p clean_data {input.clean} "
        "-p table_out {output.tab} "
        "-p figure_out {output.fig}"

# Enabled artifacts are collected generically from pipeline config, no step-specific if-blocks.
def enabled_artifacts():
    outs = []
    for name, spec in analyses().items():
        if spec.get("enabled", False):
            o = spec.get("outputs", {})
            # Only the artifacts that LaTeX includes need to be tracked here.
            for key in ("table", "figure"):
                if key in o:
                    outs.append(o[key])
    return outs

rule artifacts_manifest:
    input:
        enabled_artifacts()
    output:
        "latex/.artifacts.manifest"
    run:
        write_manifest(output[0], list(input))

rule paper:
    input:
        TEX_SOURCES + ["latex/.artifacts.manifest"]
    output:
        PAPER_PDF
    shell:
        "latexmk -pdf -interaction=nonstopmode -halt-on-error -cd {PAPER_DIR} {PAPER_TEX_BASENAME}"
