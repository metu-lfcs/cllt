# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.1
#   kernelspec:
#     display_name: Python 3 (ipykernel)
#     language: python
#     name: python3
# ---

# %% editable=true slideshow={"slide_type": ""}
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import PercentFormatter
from scipy.stats import skew, kurtosis

# %% editable=true slideshow={"slide_type": ""} tags=["parameters"]
data_file="../data/processed/data.xlsx"

categorical_cols = [
    "rform", "rrole",
    "aform", "arole",
    "speaker"
]


# %%
def data_to_dataframe(data_file=data_file, categorical_cols=categorical_cols, sheet_name='refs'):
    """return a dataframe of the sheet_name sheet of the data_file"""
    df = pd.read_excel(data_file, sheet_name=sheet_name) 
    df[categorical_cols]=df[categorical_cols].astype("category")
    return df


# %%
refs = data_to_dataframe()
refs.head()
# %ls

# %%
# %pwd
