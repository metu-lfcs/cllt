### Setup


First time:

```
mamba env create -f environment.yml
mamba shell init --shell zsh
mamba activate cllt
pip install -e .
```

### Creating a new notebook

```
new-notebook <notebook_name>
```

For all parameter changes edit the appropriate file in `configs/` folder.

Usage:
```
make run                       # uses configs/pipeline.yaml
make run CFG=configs/pipeline_fast.yaml # alternative pipeline
make watch                  # monitor the progress
make dry                    # dry run
```
