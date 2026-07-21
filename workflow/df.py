from __future__ import annotations
from pathlib import Path
import numpy as np
import pandas as pd

from workflow.repo import get_pipeline_config
from workflow.yamlio import load_yaml
from workflow.paths import as_path

cfg = get_pipeline_config()
pandas_type_schema = cfg.get('type_schema', {}).get('pandas', {}) or {}

def read_parquet(path: Path) -> pd.DataFrame:
    df = pd.read_parquet(path)
    for col, typ in pandas_type_schema.items():
        if col in raw.columns:
            raw[col] = raw[col].astype(typ)
    return df

def add_group_keys(df: pd.DataFrame) -> pd.DataFrame:
    """Add hierarchical grouping keys for mixed-effects modelling / grouped CV.

    Requires columns produced by preprocessing: 'dialog', 'speaker', 'rentity'.
      subject     : participant/session cluster = dialog name with trailing digits stripped
      speaker_id  : subject x role (provisional person-within-session id)
      entity_gid  : dialog x rentity = globally-unique referent / coreference chain
    """
    out = df.copy()
    out["subject"] = out["dialog"].astype(str).str.replace(r"\d+$", "", regex=True)
    out["speaker_id"] = out["subject"].astype(str) + ":" + out["speaker"].astype(str)
    out["entity_gid"] = out["dialog"].astype(str) + ":" + out["rentity"].astype(str)
    return out


FORM_ORDER = ["fullnp", "overt", "zero"]
CAT_PREDICTORS = ["aform", "arole", "rrole", "speaker", "tt_mention"]
LOG1P_PREDICTORS = ["wdist", "mcomp3"]           # skewed counts -> log1p
STD_PREDICTORS = ["wdist", "mcomp3", "mdensity_a", "mdensity_m", "awo"]  # standardized (after log1p where applicable)
# Reference (baseline) levels overriding the default (first, alphabetical). For arole the
# default would be the "none" anchor level, against which zero-contrast ORs blow up; subject
# is the canonical, interpretable baseline. Other predictors keep their sorted-first reference.
CAT_REFERENCE = {"arole": "subj"}


def model_frame(df: pd.DataFrame, reference: str = "fullnp", standardize: bool = True):
    """Prepare the refs frame for the hierarchical multinomial models.

    - adds grouping keys (dialog/subject/speaker_id/entity_gid);
    - log1p-transforms skewed count predictors (wdist, mcomp3) -> <name>_l;
    - standardizes continuous predictors -> <name>_z (mean 0, sd 1);
    - sets rform as an ordered categorical with `reference` as the first level;
    - casts categorical predictors to pandas 'category'.

    Returns (frame, meta) where meta records the transforms and standardization
    stats so predictions can be back-transformed.
    """
    out = add_group_keys(df).copy()

    # outcome: reference level first
    order = [reference] + [f for f in FORM_ORDER if f != reference]
    out["rform"] = pd.Categorical(out["rform"].astype("object"), categories=order, ordered=False)

    # categorical predictors; missing levels made explicit ("none") so that
    # complete-case dropping does not silently shrink N. For arole, "none" =
    # antecedent is a scene-introduced anchor (no grammatical role). The reference
    # (first) level is the sorted-first value unless CAT_REFERENCE overrides it.
    meta = {"reference": reference, "log1p": {}, "standardize": {},
            "filled_none": [], "cat_reference": {}}
    for c in CAT_PREDICTORS:
        if c in out.columns:
            s = out[c].astype("object")
            if s.isna().any():
                s = s.fillna("none")
                meta["filled_none"].append(c)
            s = s.astype(str)
            cats = sorted(pd.unique(s))
            ref = CAT_REFERENCE.get(c)
            if ref in cats:
                cats = [ref] + [x for x in cats if x != ref]
                meta["cat_reference"][c] = ref
            out[c] = pd.Categorical(s, categories=cats)

    # log1p for skewed counts
    for c in LOG1P_PREDICTORS:
        if c in out.columns:
            out[f"{c}_l"] = np.log1p(out[c].astype(float))
            meta["log1p"][c] = f"{c}_l"

    # standardize continuous (use log1p version where it exists)
    if standardize:
        for c in STD_PREDICTORS:
            src = f"{c}_l" if c in LOG1P_PREDICTORS else c
            if src in out.columns:
                x = out[src].astype(float)
                mu, sd = float(x.mean()), float(x.std(ddof=0))
                sd = sd if sd > 0 else 1.0
                out[f"{c}_z"] = (x - mu) / sd
                meta["standardize"][c] = {"src": src, "mean": mu, "sd": sd}

    return out, meta


def read_inputs():
    pass

