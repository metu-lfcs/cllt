import base64
import glob
import json
from pathlib import Path

import yaml

configfile: "configs/pipeline.yaml"

REPO_ROOT = str(Path(workflow.basedir).resolve())
RAW = config["inputs"]["raw_data"]
REFS_DATA = config["inputs"]["refs_data"]
WHOLE_DATA = config["inputs"]["whole_data"]
DIALOGS_DATA = config["inputs"]["dialogs_data"]

PAPER_TEX = config["paper_tex"]
PAPER_PDF = str(Path(PAPER_TEX).with_suffix(".pdf"))
PAPER_DIR = str(Path(PAPER_TEX).parent.resolve())
PAPER_TEX_BASENAME = Path(PAPER_TEX).name



TEX_SOURCES = (
    [PAPER_TEX]
    + glob.glob("latex/sections/**/*.tex", recursive=True)
    + glob.glob("latex/bib/**/*.bib", recursive=True)
    + glob.glob("latex/**/*.sty", recursive=True)
    + glob.glob("latex/**/*.cls", recursive=True)
    + glob.glob("latex/**/*.bbx", recursive=True)
    + glob.glob("latex/**/*.cbx", recursive=True)
)

def analyses():
    return config.get("analyses", {})

def enabled_analyses():
    return [k for k, v in analyses().items() if v.get("enabled", False)]

def analysis_spec(name):
    return analyses()[name]

def notebook_params_dict(name):
    p = analysis_spec(name).get("params")
    if not p:
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def output_paths(name):
    # dict {logical_name: path}
    return analysis_spec(name).get("outputs", {}) or {}

def enabled_artifact_paths():
    paths = []
    for name in enabled_analyses():
        paths += list(output_paths(name).values())
    return paths

def merged_cfg(name, clean_path):
    return {
        "analysis": name,
        "inputs": {
            "raw_data": config["raw_data"],
            "clean_data": clean_path,
        },
        "outputs": output_paths(name),
        "nb": notebook_params_dict(name),
    }

def write_manifest(out_path, paths):
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(sorted(map(str, paths))) + "\n")

rule all:
    input:
        PAPER_PDF

rule preprocess:
    input:
        raw=RAW,
        cfg="configs/preprocess.yaml",
        script="code/steps/preprocess.py",
    output:
        refs=REFS_DATA,
        whole=WHOLE_DATA,
        dialogs=DIALOGS_DATA,
    shell:
        "python {input.script} --in {input.raw} --refs-out {output.refs} --whole-out {output.whole} --dialogs-out {output.dialogs} --cfg {input.cfg}"

rule run_notebook:
    input:
        nb=lambda wc: analysis_spec(wc.analysis)["notebook"],
        refs=REFS_DATA,
        whole=WHOLE_DATA,
    output:
        nb_out="runs/{analysis}.executed.ipynb"
    params:
        cfg_b64=lambda wc: base64.b64encode(
            json.dumps({
                "root": REPO_ROOT,
                "analysis": wc.analysis,
                "inputs": {
                    "raw_data": RAW,
                    "refs_data": REFS_DATA,      # parquet
                    "whole_data": WHOLE_DATA,      # parquet
                },
                "outputs": output_paths(wc.analysis),
                "nb": notebook_params_dict(wc.analysis),
            }).encode("utf-8")
        ).decode("ascii")
    shell:
        "papermill {input.nb} {output.nb_out} -p cfg_b64 {params.cfg_b64}"


rule artifacts_manifest:
    input:
        outs=lambda wc: enabled_artifact_paths(),
        execs=lambda wc: expand("runs/{analysis}.executed.ipynb", analysis=enabled_analyses()),
    output:
        "latex/.artifacts.manifest"
    run:
        write_manifest(output[0], list(input.outs))

rule paper:
    input:
        TEX_SOURCES + ["latex/.artifacts.manifest"]
    output:
        str(Path(config["paper_tex"]).with_suffix(".pdf"))
    shell:
        "cd {PAPER_DIR} && latexmk -pdf -interaction=nonstopmode -halt-on-error {PAPER_TEX_BASENAME}"


