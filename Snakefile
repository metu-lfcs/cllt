import glob
import json
import os
import platform
from pathlib import Path
from typing import Dict

from icecream import ic

import yaml

configfile: "configs/pipeline.yaml"

# --------------------
# Global config values
# --------------------
REPO_ROOT = str(Path(workflow.basedir).resolve())
NOTEBOOK_CONFIGS_DIR = str(Path(REPO_ROOT, "configs/notebooks").resolve())
NOTEBOOKS_DIR = str(Path(REPO_ROOT, "notebooks").resolve())

# macOS: pytensor (PyMC backend) passes `-ld64` to clang++, which recent Xcode
# linkers reject. Route compilation through a wrapper that drops that flag.
# Inherited by the notebook kernels. Respects a user-set PYTENSOR_FLAGS.
if platform.system() == "Darwin" and "PYTENSOR_FLAGS" not in os.environ:
    os.environ["PYTENSOR_FLAGS"] = f"cxx={REPO_ROOT}/scripts/clangxx-no-ld64"

INPUTS = config["inputs"]
RAW = INPUTS["raw_data"]
REFS_DATA = INPUTS["refs_data"]
WHOLE_DATA = INPUTS["whole_data"]
DIALOGS_DATA = INPUTS["dialogs_data"]

PAPER_TEX = config["paper_tex"]
PAPER_DIR = str(Path(PAPER_TEX).parent.resolve())
PAPER_TEX_BASENAME = Path(PAPER_TEX).name
PAPER_PDF_MAIN = str(Path(PAPER_TEX).with_suffix(".pdf"))
PAPER_FIGURES_DIR = str(Path(PAPER_DIR, "figures").resolve())
PAPER_TABLES_DIR = str(Path(PAPER_DIR, "tables").resolve())
PAPER_TEX_DIR = str(Path(PAPER_DIR, "tex").resolve())

PAPER_MACROS_DIR = str(Path(PAPER_DIR, "macros").resolve())
PAPER_MACROS_GEN_DIR = str(Path(PAPER_MACROS_DIR, "generated").resolve())

# Generated stuff
GLOBAL_VARS_JSON = "runs/global.vars.json"
VARS_TEX = str(Path(PAPER_MACROS_GEN_DIR, "vars.tex").resolve())

TEX_SOURCES = (
    [PAPER_TEX]
    + glob.glob("latex/sections/**/*.tex", recursive=True)
    + glob.glob("latex/bib/**/*.bib", recursive=True)
    + glob.glob("latex/**/*.sty", recursive=True)
    + glob.glob("latex/**/*.cls", recursive=True)
    + glob.glob("latex/**/*.bbx", recursive=True)
    + glob.glob("latex/**/*.cbx", recursive=True)
    + glob.glob("latex/tables/**/*.tex", recursive=True)
    + glob.glob("latex/figures/**/*.png", recursive=True)
    + glob.glob("latex/figures/**/*.pdf", recursive=True)
    + glob.glob("latex/tex/**/*.tex", recursive=True)
)

PREPROCESS_CFG_SUBSET = "runs/preprocess.cfg.yaml"

# --------------------
# Analysis helpers
# --------------------

def ensure_placeholder(out_dict: Dict):
    """
    Ensure the artifact described by out_dict exists.
    If missing, generate a placeholder based on suffix.
    """
    p_str = output_path_to_str(out_dict)
    p = Path(p_str)
    if p.exists():
        return

    p.parent.mkdir(parents=True, exist_ok=True)
    suffix = str(out_dict.get("suffix", "")).lower()
    name = str(out_dict.get("name", p.stem))

    if suffix == "pdf":
        # Generates a valid vector placeholder PDF (recommended for LaTeX).
        shell(f"bash scripts/make_placeholder_pdf.sh '{p_str}' '{name}'")
    elif suffix == "png":
        # Generates a valid PNG placeholder (needs Pillow).
        shell(f"python scripts/make_placeholder_png.py {p_str} {name}")
    elif suffix == "tex":
        p.write_text(f"% PLACEHOLDER (not generated yet): {p.name}\n", encoding="utf-8")
    else:
        # Fallback: create an empty file to satisfy the pipeline contract.
        # (You can change this to raise if you prefer strictness.)
        p.write_bytes(b"")

def analyses():
    return config.get("analyses", {}) or {}

def enabled_analyses():
    return [k for k, v in analyses().items() if (v or {}).get("enabled", False)]

def analysis_spec(name):
    return analyses()[name]

def output_paths(analysis_name):
    return analysis_spec(analysis_name).get("outputs", []) or []

def output_path_to_str(output_path: Dict) -> str:
    try:
        typ, name, suffix = output_path["type"], output_path["name"], output_path["suffix"]
    except KeyError as e:
        raise KeyError(
            f"Each output dict in analyses.*.outputs must have 'type', 'name', and 'suffix'. Missing key: {e}"
        )

    dir_path = {
        "figure": PAPER_FIGURES_DIR,
        "table": PAPER_TABLES_DIR,
        "tex": PAPER_TEX_DIR,
    }.get(typ)

    if dir_path is None:
        raise ValueError(f"Unknown output type '{typ}'. Expected one of: figure, table, tex.")

    return str(Path(dir_path, f"{name}.{suffix}").resolve())

def enabled_artifact_paths():
    paths = []
    for a in enabled_analyses():
        paths += [output_path_to_str(op) for op in output_paths(a)]
    return paths

def notebook_path(name):
    return str(Path(NOTEBOOKS_DIR, f"{name}.ipynb").resolve())

def notebook_params_dict(name):
    p = Path(NOTEBOOK_CONFIGS_DIR, f"{name}.yaml").resolve()
    if not p.exists():
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}

def write_manifest(out_path, paths):
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(sorted(map(str, paths))) + "\n", encoding="utf-8")

def validate_unique_artifacts():
    seen = {}
    dups = []
    for a in enabled_analyses():
        outs = output_paths(a)
        if not isinstance(outs, list) or (outs and not isinstance(outs[0], dict)):
            raise ValueError(f"analyses.{a}.outputs must be a list of dicts.")
        for out_dict in outs:
            p = output_path_to_str(out_dict)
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


# --------------------
# Rules
# --------------------
rule all:
    input:
        PAPER_PDF_MAIN


rule preprocess_cfg_subset:
    input:
        "configs/pipeline.yaml"
    output:
        PREPROCESS_CFG_SUBSET
    run:
        full = yaml.safe_load(Path(input[0]).read_text(encoding="utf-8")) or {}
        subset = {
            "preprocess": full.get("preprocess", {}) or {},
            "type_schema": full.get("type_schema", {}) or {},
        }
        outp = Path(output[0])
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(yaml.safe_dump(subset, sort_keys=True), encoding="utf-8")


rule preprocess:
    input:
        raw=RAW,
        cfg=PREPROCESS_CFG_SUBSET,
        script="code/steps/preprocess.py",
    output:
        refs=REFS_DATA,
        whole=WHOLE_DATA,
        dialogs=DIALOGS_DATA,
    shell:
        "python {input.script} "
        "--in {input.raw} "
        "--refs-out {output.refs} --whole-out {output.whole} --dialogs-out {output.dialogs} "
        "--cfg {input.cfg}"

rule run_notebook:
    input:
        nb=lambda wc: notebook_path(wc.analysis),
        refs=REFS_DATA,
        whole=WHOLE_DATA,
    output:
        nb_out="runs/{analysis}.executed.ipynb",
        done="runs/{analysis}.done",
        cfg_json="runs/{analysis}.cfg.json",
        pm_yaml="runs/{analysis}.papermill.yaml",
        vars_json="runs/{analysis}.vars.json",   # NEW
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

            # NEW: vars contract
            "vars_path": str(output.vars_json),
            "declared_vars": analysis_spec(wildcards.analysis).get("vars", []) or [],
        }
        Path(output.cfg_json).write_text(json.dumps(cfg, sort_keys=True, indent=2) + "\n", encoding="utf-8")

        pm_params = {"cfg_path": str(output.cfg_json)}
        Path(output.pm_yaml).write_text(yaml.safe_dump(pm_params), encoding="utf-8")

        shell(
            "papermill {input.nb} {output.nb_out} -f {output.pm_yaml} && "
            "python -c \"from pathlib import Path; Path('{output.done}').touch()\""
        )

rule merge_vars:
    input:
        expand("runs/{analysis}.vars.json", analysis=enabled_analyses())
    output:
        GLOBAL_VARS_JSON
    run:
        merged = {}
        origin = {}
        for p_str in input:
            p = Path(p_str)
            analysis = p.name.split(".")[0]  # counts.vars.json -> counts
            d = json.loads(p.read_text(encoding="utf-8") or "{}")

            for k, v in d.items():
                if k in merged:
                    # duplicate var name is a real ambiguity; keep this strict
                    raise ValueError(f"Duplicate var '{k}' from {origin[k]} and {analysis}")
                merged[k] = v
                origin[k] = analysis

        Path(output[0]).write_text(
            json.dumps(merged, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

rule vars_tex:
    input:
        GLOBAL_VARS_JSON
    output:
        VARS_TEX
    run:
        import json2latex

        data = json.loads(Path(input[0]).read_text(encoding="utf-8"))
        outp = Path(output[0])
        outp.parent.mkdir(parents=True, exist_ok=True)

        with open(outp, "w", encoding="utf-8") as f:
            json2latex.dump("vars", data, f)

rule artifacts_manifest:
    input:
        done=expand("runs/{analysis}.done", analysis=enabled_analyses()),
    output:
        "latex/.artifacts.manifest"
    run:
        # Create placeholders for any declared outputs that don't exist yet.
        for a in enabled_analyses():
            for out_dict in output_paths(a):
                ensure_placeholder(out_dict)

        expected = enabled_artifact_paths()
        write_manifest(output[0], expected)


rule paper:
    input:
        TEX_SOURCES
        + ["latex/.artifacts.manifest"]
        + [VARS_TEX]
        + expand("runs/{analysis}.executed.ipynb", analysis=enabled_analyses())
    output:
        PAPER_PDF_MAIN
    shell:
        "bash scripts/build_paper.sh {PAPER_TEX_BASENAME} && "
        f"cd {PAPER_DIR} && cp .build/{Path(PAPER_TEX_BASENAME).with_suffix('.pdf')} {Path(PAPER_TEX_BASENAME).with_suffix('.pdf')}"
