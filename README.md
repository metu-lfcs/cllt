### CLLT Workflow

A workflow that brings together preprocessing, analyses and latex'ing for the
paper "Title not fixed yet".


#### Prerequisites:

- `conda`
- `brew`
- `make`
- `latex`

#### Setup:

One time command to set up the environment and install dependencies. You need to
be at the root of the repository to run this:

    make setup

Re-run this after pulling changes to make sure your
environment is up to date with the latest dependencies.

If you add packages to the environment, add them to `environment.yaml` and
commit those changes.

#### Activate:

    conda activate cllt

If this fails, do `make setup` again, and follow the instructions there.

#### Usage:

To see what will get run without executing:

    wf-dry

One-shot run, default is `latex/cllt.pdf`:

    wf-run <target>

Continuous run with Snakemake watching changes:

    wf-watch <target>

Open jupyter lab:

    wf-jupyter

Open an existing notebook, no extension `.ipynb` in `nb` commands:

    wf-open-nb <name>

Create a new notebook:

    wf-new-nb <name>

Remove a notebook with its configs:

    wf-remove-nb

List notebooks:

    wf-list-nb

Once you create a notebook, enter it into `configs/pipeline.yaml` (see the
previous ones for examples), and edit the
notebook's dedicated config file generated in `configs/<name>.yaml` for setting
parameters as needed.

Clean the auixilary files (useful when latex gets jammed):

    wf-clean
