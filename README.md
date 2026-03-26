# Attention Lab

Attention Lab is a hands-on repo for learning attention mechanisms deeply enough to implement them from memory, reason about their variants, and map them to autonomous driving systems.

This repo is intentionally split into:

- `core/` for clean learning code
- `tests/` for correctness checks
- `experiments/` for orchestration later
- `infra/` for scaling later
- `notebooks/` for guided drills with timers, hints, and tracked solution reveals

## Before You Start

Read this once before running anything.

### What `setup.sh` does

`setup.sh` is the one-command bootstrap for this repo on Ubuntu-based Linux machines. It will:

1. install Ubuntu packages needed to compile Python with `pyenv` if they are missing
2. install `pyenv` with `curl` if it is missing
3. install Python `3.11.15` with `pyenv`
4. install `uv` with `curl` if it is missing
5. create `.venv` with `uv venv`
6. install the project dependencies into `.venv`
7. install the notebook stack (`jupyterlab`, `ipykernel`, `ipywidgets`)
8. run a short verification pass so you can see whether Python, PyTorch, and CUDA are working

### What `setup.sh` does not do

`setup.sh` does not:

- install or repair NVIDIA drivers
- install a full CUDA toolkit
- configure your shell startup files for you
- fix machine-specific GPU issues

If `nvidia-smi` is broken on your machine, the Python setup can still complete, but CUDA verification may fail until your driver installation is fixed.

## Supported Environment

- Ubuntu-based Linux
- Bash shell
- `sudo` access
- Internet access

This repo is written for students, PhD students, and junior engineers. If you are new to Linux or Python environments, use the commands below exactly as written.

## One-Command Setup

Clone the repo, then run:

```bash
./setup.sh
```

The script is safe to re-run. If a tool is already installed, it will reuse it.
If your machine is already prepared, it may finish without prompting for `sudo`.

## Activate the Environment

After setup finishes:

```bash
source .venv/bin/activate
```

You can then run commands like:

```bash
python --version
uv run --no-sync pytest
```

## Quick Verification

### Python and env

```bash
.venv/bin/python --version
```

Expected result: Python `3.11.x`

### PyTorch import

```bash
.venv/bin/python -c "import torch; print(torch.__version__)"
```

### CUDA check

```bash
.venv/bin/python -c "import torch; print(torch.cuda.is_available())"
```

If this prints `False`, the most common reason is a host NVIDIA driver issue, not a Python packaging issue.

### Optional direct GPU check

```bash
nvidia-smi
```

If `nvidia-smi` fails, fix the host driver before expecting CUDA inside PyTorch to work.

## Common Problems

### `pyenv: command not found`

This usually means your current shell has not picked up the `pyenv` path yet.

Run:

```bash
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$HOME/.local/bin:$PATH"
eval "$(pyenv init -)"
```

Then re-run:

```bash
./setup.sh
```

### Python build fails during `pyenv install`

This usually means the required Ubuntu build packages were missing before the script ran, or `apt` was interrupted.

Try:

```bash
sudo apt-get update
./setup.sh
```

### `uv: command not found`

Run:

```bash
export PATH="$HOME/.local/bin:$PATH"
./setup.sh
```

### `.venv` exists but seems broken

Delete only the local environment, then rebuild it:

```bash
rm -rf .venv
./setup.sh
```

### `nvidia-smi` fails

This repo does not repair GPU drivers. Fix the host driver first, then re-run:

```bash
./setup.sh
```

### `torch.cuda.is_available()` is `False`

Check in this order:

1. `nvidia-smi` works
2. the machine has an NVIDIA GPU
3. the driver version is compatible with the installed PyTorch CUDA wheels

## Project Layout

```text
attention-lab/
├── core/
│   └── attention/
├── tests/
├── experiments/
├── infra/
├── notebooks/
└── benchmarks/
```

## First Commands After Setup

```bash
source .venv/bin/activate
uv run --no-sync pytest
```

The repo starts small on purpose. The learning loop matters more than the scaffolding.

## Notebook Coach Workflow

The repo now includes a notebook coach that tracks:

- whether you viewed an exercise cell
- whether you used the timer
- how long timed solves took
- when you revealed hints
- when you revealed full solutions

That memory is persisted under `.attention_lab/progress.json`, and a cumulative HTML summary is regenerated at `report.html`.

To open the first guided notebook:

```bash
source .venv/bin/activate
uv run --no-sync jupyter lab notebooks/day1_vanilla_attention.ipynb
```

Inside the notebook:

1. run the setup cell to create a `NotebookCoach` session
2. use each exercise widget to start the timer, reveal hints, or reveal the solution
3. run the final cell to close the session and refresh `report.html`

You can also regenerate the HTML report manually:

```bash
source .venv/bin/activate
attention-lab-report
```
