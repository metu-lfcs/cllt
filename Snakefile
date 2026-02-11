import glob
import json
from pathlib import Path

from icecream import ic

import yaml

configfile: "configs/pipeline.yaml"

# --------------------
# Global config values
# --------------------
REPO_ROOT = str(Path(workflow.basedir).resolve())
NOTEBOOK_CONFIGS_DIR = str(Path(REPO_ROOT, "configs/notebooks").resolve())
NOTEBOOKS_DIR = str(Path(REPO_ROOT, "notebooks").resolve())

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
    + glob.glob("latex/tex/**/*.tex", recursive=True)
)

# This is the *only* config-derived file that preprocess depends on.
# It changes iff pipeline.yaml's preprocess/type_schema values change.
PREPROCESS_CFG_SUBSET = "runs/preprocess.cfg.yaml"


# --------------------
# Analysis helpers
# --------------------
def analyses():
    return config.get("analyses", {}) or {}


def enabled_analyses():
    return [k for k, v in analyses().items() if (v or {}).get("enabled", False)]


def analysis_spec(name):
    return analyses()[name]


def output_paths(name):
    return analysis_spec(name).get("outputs", []) or []


def output_path_to_str(output_path: Dict) -> str:
    try:
        typ, name, suffix = output_path['type'], output_path['name'], output_path['suffix']
    except KeyError as e:
        raise KeyError(f"Each output dict in analyses.{name}.outputs must have 'type', 'name', and 'suffix' keys. Missing key: {e}")

    dir_path = {
        "figure": PAPER_FIGURES_DIR,
        "table": PAPER_TABLES_DIR,
        "tex": PAPER_TEX_DIR,
    }.get(typ)

    return str(Path(dir_path, f"{name}.{suffix}").resolve())


def enabled_artifact_paths():
    paths = []
    for name in enabled_analyses():
        paths += [output_path_to_str(op) for op in output_paths(name)]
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
        if not isinstance(outs, list) or not isinstance(outs[0], dict):
            raise ValueError(f"analyses.{a}.outputs must be a list of dicts, got {type(outs).__name__} and {type(outs[0]).__name__}")
        for out_dict in outs:
#             try:
#                 typ, name, suffix = out_dict['type'], out_dict['name'], out_dict['suffix']
#             except KeyError as e:
#                 raise KeyError(f"Each output dict in analyses.{a}.outputs must have 'type', 'name', and 'suffix' keys. Missing key: {e}")
#             p = f"{typ}s/{name}.{suffix}"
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
    """
    Emit only the YAML keys preprocess and type_schema from configs/pipeline.yaml.

    This file is then used as the config input for preprocess.py so that the preprocess
    rule reruns only when those keys change (not when other pipeline keys change).
    """
    input:
        "configs/pipeline.yaml"
    output:
        PREPROCESS_CFG_SUBSET
    run:
        full = yaml.safe_load(Path(input[0]).read_text(encoding="utf-8")) or {}

        # Keep top-level keys so preprocess.py can do p.set_defaults(**cfg)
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
        Path(output.cfg_json).write_text(json.dumps(cfg, sort_keys=True, indent=2) + "\n", encoding="utf-8")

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
        "bash scripts/build_paper.sh {PAPER_TEX_BASENAME} && "
        f"cd {PAPER_DIR} && cp .build/{Path(PAPER_TEX_BASENAME).with_suffix('.pdf')} {Path(PAPER_TEX_BASENAME).with_suffix('.pdf')}"
