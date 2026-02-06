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
PAPER_TEX_BASENAME = Path(PAPER_TEX).name
PAPER_PDF = "latex/.build/" + str(Path(PAPER_TEX_BASENAME).with_suffix(".pdf"))
PAPER_PDF_MAIN = str(Path(config["paper_tex"]).with_suffix(".pdf"))  # latex/cllt.pdf
PAPER_DIR = str(Path(PAPER_TEX).parent.resolve())



TEX_SOURCES = (
    [PAPER_TEX]
    + glob.glob("latex/sections/**/*.tex", recursive=True)
    + glob.glob("latex/bib/**/*.bib", recursive=True)
    + glob.glob("latex/**/*.sty", recursive=True)
    + glob.glob("latex/**/*.cls", recursive=True)
    + glob.glob("latex/**/*.bbx", recursive=True)
    + glob.glob("latex/**/*.cbx", recursive=True)
)

def artifact_outputs(name):
    return list(output_paths(name).values())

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

def write_manifest(out_path, paths):
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\\n".join(sorted(map(str, paths))) + "\\n")

def validate_unique_artifacts():
    seen = {}
    dups = []
    for a in enabled_analyses():
        outs = output_paths(a) or {}
        if not isinstance(outs, dict):
            raise ValueError(f"analyses.{a}.outputs must be a dict, got {type(outs).__name__}")
        for logical, p in outs.items():
            if not p.startswith("latex/"):
                raise ValueError(f"Artifact output must be under latex/: analyses.{a}.outputs.{logical} = {p}")
            if not p:
                raise ValueError(f"analyses.{a}.outputs.{logical} is empty")
            p = str(Path(p))
            if p in seen:
                dups.append((p, seen[p], a))
            else:
                seen[p] = a
    if dups:
        msg = ["Duplicate artifact outputs detected:"]
        for p, a1, a2 in dups:
            msg.append(f"  - {p}: {a1} and {a2}")
        raise ValueError("\n".join(msg))

validate_unique_artifacts()

rule all:
    input:
        PAPER_PDF_MAIN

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
        nb_out="runs/{analysis}.executed.ipynb",
        done="runs/{analysis}.done",
        cfg_json="runs/{analysis}.cfg.json",
        pm_yaml="runs/{analysis}.papermill.yaml",
    run:
        cfg = {
            "root": REPO_ROOT,
            "analysis": wildcards.analysis,
            "inputs": {
                "raw_data": RAW,
                "refs_data": REFS_DATA,
                "whole_data": WHOLE_DATA,
                "dialogs_data": DIALOGS_DATA,
            },
            "outputs": output_paths(wildcards.analysis),
            "nb": notebook_params_dict(wildcards.analysis),
        }
        Path(output.cfg_json).write_text(json.dumps(cfg), encoding="utf-8")

        # Papermill parameters file (YAML)
        pm_params = {"cfg_path": str(output.cfg_json)}
        Path(output.pm_yaml).write_text(yaml.safe_dump(pm_params), encoding="utf-8")

        shell(
            "papermill {input.nb} {output.nb_out} -f {output.pm_yaml} && "
            "python -c \"from pathlib import Path; Path('{output.done}').touch()\""
        )


rule artifacts_manifest:
    input:
        done=expand("runs/{analysis}.done", analysis=enabled_analyses()),
    output:
        "latex/.artifacts.manifest"
    run:
        expected = enabled_artifact_paths()
        missing = [p for p in expected if not Path(p).exists()]
        if missing:
            raise ValueError("Missing expected artifacts:\n" + "\n".join(missing))
        write_manifest(output[0], expected)



rule paper:
    input:
        TEX_SOURCES
        + ["latex/.artifacts.manifest"]
        + expand("runs/{analysis}.executed.ipynb", analysis=enabled_analyses())
    output:
        PAPER_PDF_MAIN
    shell:
        "cd {PAPER_DIR} && mkdir -p .build && "
        "latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=.build {PAPER_TEX_BASENAME} && "
        f"cp .build/{Path(PAPER_TEX_BASENAME).with_suffix('.pdf')} {Path(PAPER_TEX_BASENAME).with_suffix('.pdf')}"
