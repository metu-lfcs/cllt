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

# %% [markdown]
# **ANALYSIS OF FEATURES**

# %%
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.ticker import PercentFormatter
from scipy.stats import skew, kurtosis

# %% editable=true slideshow={"slide_type": ""}
refs = pd.read_excel(
    "report-2025-12-16-1637.xlsx",
    sheet_name="refs"
)

# Convert columns to categorical
categorical_cols = [
    "rform", "rrole",
    "aform", "arole",
    "speaker"
]

for col in categorical_cols:
    refs[col] = refs[col].astype("category")


refs.head()

# %% [markdown]
# **Overall counts**

# %%
rform_count = refs["rform"].value_counts().reset_index()
rform_count.columns = ["rform", "n"]

rform_count

# %%
sns.set_theme(style="whitegrid")  

plt.figure()
sns.countplot(data=refs, x="rform", hue="rform")

plt.xlabel("rform")
plt.ylabel("count")
plt.legend(title="rform")
plt.show()

# %% [markdown]
# **Speaker role:**

# %%
srole = (
    refs
    .groupby(["speaker", "rform"], observed=True)
    .size()
    .reset_index(name="n")
)

srole["pct"] = (
    srole["n"]
    / srole.groupby("speaker", observed=True)["n"].transform("sum")
    * 100
).round(2)

srole


# %%
speaker_order = ["presenter", "operator"]
refs["speaker"] = pd.Categorical(refs["speaker"], categories=speaker_order, ordered=True)

# Count per speaker x rform 
df = (
    refs
    .groupby(["speaker", "rform"], observed=True)
    .size()
    .reset_index(name="count")
)

# Within-speaker proportions
df["pct"] = df["count"] / df.groupby("speaker", observed=True)["count"].transform("sum")

# Pivot for stacked bar plotting
wide = df.pivot(index="speaker", columns="rform", values="pct").fillna(0)

# Speaker order
wide = wide.reindex(speaker_order)

# Plot: 100% stacked bars with labels
fig, ax = plt.subplots()

bottom = pd.Series(0, index=wide.index)
for col in wide.columns:
    ax.bar(wide.index.astype(str), wide[col], bottom=bottom, label=str(col))

    # Centered percent labels (accuracy=1% like R code)
    for i, speaker in enumerate(wide.index):
        val = wide.loc[speaker, col]
        if val > 0:  # avoid cluttering with 0%
            ax.text(
                i,
                float(bottom.loc[speaker] + val / 2),
                f"{val:.0%}",
                ha="center",
                va="center",
                fontsize=12
            )
    bottom += wide[col]

# Y axis as percent
ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
ax.set_ylabel("Pct")
ax.set_xlabel("")
ax.legend(title="rform")

# Minimal look
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

plt.show()


# %% [markdown]
# **Correlation matrix**

# %%
numeric_features = (
    refs
    .select_dtypes(include="number")
    .drop(columns=["aid", "rid", "aentity", "rentity"], errors="ignore")
)

# %%
corr = numeric_features.corr(method="pearson")

# %%
plt.figure(figsize=(10, 8))

sns.heatmap(
    corr,
    cmap="coolwarm",
    center=0,
    vmin=-1,
    vmax=1,
    square=True,
    linewidths=0.5
)
plt.show()


# %% [markdown]
# **Distance**

# %% [markdown]
# **Sentence distance**

# %%
df = refs.loc[refs["sdist"] < 6]

rform_distance= (
    df
    .groupby("rform", observed=True)["sdist"]
    .agg(
        n="count",
        mean="mean",
        sd="std",
        median="median",
        min="min",
        max="max",
        skew=lambda x: skew(x, bias=False),
        kurtosis=lambda x: kurtosis(x, bias=False),
        se=lambda x: x.std(ddof=1) / np.sqrt(x.count())
    )
    .reset_index()
)

rform_distance

# %%
sns.set_theme(style="ticks")

plt.figure()
sns.boxplot(data=refs, x="rform", y="sdist")

plt.xlabel("rform")
plt.ylabel("sdist")

sns.despine()
plt.show()

# %%
g = sns.displot(
    data=refs,
    x="sdist",
    col="rform",
    bins="auto",
    facet_kws={"sharey": False}
)
g.set_axis_labels("sdist", "count")
plt.show()


# %%
x = refs["sdist"].dropna()

sdist_desc = pd.DataFrame({
    "n": [x.count()],
    "mean": [x.mean()],
    "sd": [x.std(ddof=1)],
    "median": [x.median()],
    "min": [x.min()],
    "max": [x.max()],
    "skew": [skew(x, bias=False)],
    "kurtosis": [kurtosis(x, bias=False)],
    "se": [x.std(ddof=1) / np.sqrt(x.count())]
})

sdist_desc = sdist_desc[
    ["mean", "sd", "median", "min", "skew", "kurtosis", "se"]
]

sdist_desc

# %%
sns.set_theme(style="whitegrid")  # closest to theme_minimal()

plt.figure()

# Histogram with density normalization
sns.histplot(
    data=refs,
    x="sdist",
    bins=30,
    stat="density",
    color="blue",
    alpha=0.25
)

# Density curve
sns.kdeplot(
    data=refs,
    x="sdist",
    color="red"
)

plt.xlabel("sdist")
plt.ylabel("density")

plt.show()

# %%
from scipy.stats import kruskal

groups = [
    g["sdist"].dropna()
    for _, g in refs.groupby("rform", observed=True)
    if len(g) > 1
]

kruskal(*groups)


# %%
kruskal_chi2 = 501.85
N = refs["sdist"].notna().sum()
epsilon_sq = kruskal_chi2 / (N - 1)

print(f"Epsilon Kare (ε²): {epsilon_sq:.3f}")


# %%
import scikit_posthocs as sp

dunn_results = sp.posthoc_dunn(
    refs,
    val_col="sdist",
    group_col="rform",
    p_adjust="bonferroni"
)

dunn_results


# %% [markdown]
# **Word distance:**

# %%
df = refs.loc[refs["wdist"]]

rform_distance= (
    df
    .groupby("rform", observed=True)["wdist"]
    .agg(
        n="count",
        mean="mean",
        sd="std",
        median="median",
        min="min",
        max="max",
        skew=lambda x: skew(x, bias=False),
        kurtosis=lambda x: kurtosis(x, bias=False),
        se=lambda x: x.std(ddof=1) / np.sqrt(x.count())
    )
    .reset_index()
)

rform_distance

# %%
sns.set_theme(style="ticks")

plt.figure()
sns.boxplot(data=refs, x="rform", y="wdist")

plt.xlabel("rform")
plt.ylabel("wdist")

sns.despine()
plt.show()

# %%
g = sns.displot(
    data=refs,
    x="wdist",
    col="rform",
    bins="auto",
    facet_kws={"sharey": False}
)
g.set_axis_labels("wdist", "count")
plt.show()

# %%
x = refs["wdist"].dropna()

wdist_desc = pd.DataFrame({
    "n": [x.count()],
    "mean": [x.mean()],
    "sd": [x.std(ddof=1)],
    "median": [x.median()],
    "min": [x.min()],
    "max": [x.max()],
    "skew": [skew(x, bias=False)],
    "kurtosis": [kurtosis(x, bias=False)],
    "se": [x.std(ddof=1) / np.sqrt(x.count())]
})

wdist_desc = wdist_desc[
    ["mean", "sd", "median", "min", "skew", "kurtosis", "se"]
]

wdist_desc

# %%
sns.set_theme(style="whitegrid")  # closest to theme_minimal()

plt.figure()

# Histogram with density normalization
sns.histplot(
    data=refs,
    x="wdist",
    bins=30,
    stat="density",
    color="blue",
    alpha=0.25
)

# Density curve
sns.kdeplot(
    data=refs,
    x="wdist",
    color="red"
)

plt.xlabel("wdist")
plt.ylabel("density")

plt.show()

# %%
from scipy.stats import kruskal

groups = [
    g["wdist"].dropna()
    for _, g in refs.groupby("rform", observed=True)
    if len(g) > 1
]

kruskal(*groups)


# %%
kruskal_chi2 = 443.95
N = refs["wdist"].notna().sum()   # equivalent to length(refs$sdist) if there are no NAs; safer if there are
epsilon_sq = kruskal_chi2 / (N - 1)

print(f"Epsilon Kare (ε²): {epsilon_sq:.3f}")


# %%
import scikit_posthocs as sp

dunn_results = sp.posthoc_dunn(
    refs,
    val_col="wdist",
    group_col="rform",
    p_adjust="bonferroni"
)

dunn_results

