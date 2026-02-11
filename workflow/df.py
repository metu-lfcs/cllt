from __future__ import annotations
from pathlib import Path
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

def read_inputs():

