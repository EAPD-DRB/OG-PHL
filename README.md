# OG-PHL

| | |
| --- | --- |
| Org | [![United Nations DESA](https://img.shields.io/badge/United%20Nations%20DESA-blue)](https://www.un.org/en/desa) [![PSL cataloged](https://img.shields.io/badge/PSL-cataloged-a0a0a0.svg)](https://www.PSLmodels.org) [![OS License: CC0-1.0](https://img.shields.io/badge/OS%20License-CC0%201.0-yellow)](https://github.com/EAPD-DRB/OG-PHL/blob/main/LICENSE) [![Jupyter Book Badge](https://raw.githubusercontent.com/jupyter-book/jupyter-book/next/docs/media/images/badge.svg)](https://eapd-drb.github.io/OG-PHL) |
| Package | [![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3129/) [![Python 3.13](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/release/python-3137/) [![PyPI Latest Release](https://img.shields.io/pypi/v/ogphl.svg)](https://pypi.org/project/ogphl/) [![PyPI Downloads](https://img.shields.io/pypi/dm/ogphl.svg?label=PyPI%20downloads)](https://pypi.org/project/ogphl/) [![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff) |
| Testing | ![example event parameter](https://github.com/EAPD-DRB/OG-PHL/actions/workflows/build_and_test.yml/badge.svg?branch=main) ![example event parameter](https://github.com/EAPD-DRB/OG-PHL/actions/workflows/deploy_docs.yml/badge.svg?branch=main) ![example event parameter](https://github.com/EAPD-DRB/OG-PHL/actions/workflows/check_ruff.yml/badge.svg?branch=main) [![Codecov](https://codecov.io/gh/EAPD-DRB/OG-PHL/branch/main/graph/badge.svg)](https://codecov.io/gh/EAPD-DRB/OG-PHL) |

OG-PHL is an overlapping-generations (OG) model that allows for dynamic general equilibrium analysis of fiscal policy for the Philippines. OG-PHL is built on the OG-Core framework. The model output includes changes in macroeconomic aggregates (GDP, investment, consumption), wages, interest rates, and the stream of tax revenues over time. Regularly updated documentation of the model theory--its output, and solution method--and the Python API is available at https://pslmodels.github.io/OG-Core and documentation of the specific Philippines calibration of the model is available at https://eapd-drb.github.io/OG-PHL.


## Using and contributing to OG-PHL

Install and run OG-PHL by cloning this GitHub repository and installing the `ogphl` package with its dependencies using [`uv`](https://docs.astral.sh/uv/), as detailed below. Installing the `ogphl` package from [PyPI](https://pypi.org/project/ogphl/) with `pip` is not recommended: it does not pin the `ogcore` build the repository needs, while the `uv` workflow installs the exact tested versions of every dependency, including a compatible Python interpreter.

**This calibration needs an OG-Core build that is not released yet.** It uses OG-Core changes that are still open pull requests on PSLmodels/OG-Core, among them government debt contracted abroad ([#1279](https://github.com/PSLmodels/OG-Core/pull/1279)), income-group allocations by year (#1297), holding the population from a later period (#1293) and solver fixes; the full list is in `pyproject.toml`. They are combined on one integration branch of OG-Core, and `pyproject.toml` pins its commit under `[tool.uv.sources]`, so the `uv` workflow below installs the right build automatically. Released OG-Core (0.25.4 and earlier) and a plain `pip install` cannot load the packaged parameters: they stop with `Unknown field: alpha_D_ext`. (The pinned build reports itself as ogcore 0.25.5, a development version.)

### Installation

There are two ways to install OG-PHL: the easy way, using the OG model family's universal installer, and a manual install that runs the same steps one command at a time. Both start from a terminal, put the model in a new OG-PHL folder inside your current directory (a freshly opened terminal starts in your home folder), and need git.

#### Before you start: git

On a Mac where you have never used git before, run this line first and accept the dialog that appears:

```
xcode-select --install
```

On Windows, install Git first (skip this if you already have it):

```
winget install --id Git.Git -e --source winget
```

#### The easy way: the universal installer

The OG model family has a [universal installer](https://github.com/PSLmodels/OG-Core/blob/master/scripts/QUICK_INSTALL.md) that installs the uv tool, downloads the model, builds its environment, and verifies it — for OG-PHL or any of its sibling country models.

On macOS and Linux, paste:

```
curl -fsSL https://raw.githubusercontent.com/PSLmodels/OG-Core/master/scripts/install.sh -o og-install.sh
bash og-install.sh --repo og-phl --yes
```

On Windows (PowerShell), paste:

```
$f = "$env:TEMP\og-install.ps1"; irm https://raw.githubusercontent.com/PSLmodels/OG-Core/master/scripts/install.ps1 -OutFile $f; powershell -ExecutionPolicy Bypass -File $f -Repo og-phl -Yes
```

When the installer finishes, run the example. On macOS and Linux, paste:

```
source $HOME/.local/bin/env
cd OG-PHL
uv run python examples/run_og_phl.py
```

On Windows, open a new PowerShell window (so the just-installed tools are found) and paste:

```
cd OG-PHL
uv run python examples/run_og_phl.py
```

#### Manual install

The same setup as individual commands. On macOS and Linux, paste:

```
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.local/bin/env
git clone https://github.com/EAPD-DRB/OG-PHL.git
cd OG-PHL
uv run python examples/run_og_phl.py
```

The second line makes the just-installed uv available in the current terminal; from your next terminal session it is available automatically.

On Windows (PowerShell), install uv:

```
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then open a new PowerShell window (so the just-installed tools are found) and paste:

```
git clone https://github.com/EAPD-DRB/OG-PHL.git
cd OG-PHL
uv run python examples/run_og_phl.py
```

#### What happens

The first `uv run` creates the project environment if it does not exist yet — downloading a compatible Python interpreter if needed and installing the exact locked dependencies — and then runs the example. A full baseline-plus-reform run takes about 11 minutes on a 10-core laptop with 4 performance cores (6 for the baseline, 4.5 for the reform), with the OG-Core build this repo pins (see above). When it finishes, its plots and tables are saved under `./examples/OG-PHL-Example/` (see the list of outputs below).

### Installing for development or contributing

* Fork this repository and clone your fork to a directory on your computer.
* From the terminal, navigate to the cloned directory and run `uv sync --extra dev` to create a local `.venv` and install OG-PHL with its development dependencies (`uv` downloads a compatible Python if you don't already have one).
* For docs/Jupyter Book work, also run `uv sync --extra dev --extra docs`.
* Run commands in the environment with `uv run <command>`, or activate it first with `source .venv/bin/activate` (macOS/Linux) or `.\.venv\Scripts\Activate.ps1` (Windows).

### Run an example of the model

* From the repository root, run the model with an example reform: `uv run python examples/run_og_phl.py`.
* You can adjust the `./examples/run_og_phl.py` by modifying model parameters specified in the dictionary passed to the `p.update_specifications()` calls.
* Model outputs will be saved in the following files:
  * `./examples/OG-PHL-Example/OG-PHL_example_plots`
    * This folder will contain a number of plots generated from OG-Core to help you visualize the output from your run
  * `./examples/OG-PHL-Example/OG-PHL_example_output.csv`
    * This is a summary of the percentage changes in macro variables over the first ten years and in the steady-state.
  * `./examples/OG-PHL-Example/OUTPUT_BASELINE/model_params.pkl`
    * Model parameters used in the baseline run
    * See [`ogcore.execute.py`](https://github.com/PSLmodels/OG-Core/blob/master/ogcore/execute.py) for items in the dictionary object in this pickle file
  * `./examples/OG-PHL-Example/OUTPUT_BASELINE/SS/SS_vars.pkl`
    * Outputs from the model steady state solution under the baseline policy
    * See [`ogcore.SS.py`](https://github.com/PSLmodels/OG-Core/blob/master/ogcore/SS.py) for what is in the dictionary object in this pickle file
  * `./examples/OG-PHL-Example/OUTPUT_BASELINE/TPI/TPI_vars.pkl`
    * Outputs from the model timepath solution under the baseline policy
    * See [`ogcore.TPI.py`](https://github.com/PSLmodels/OG-Core/blob/master/ogcore/TPI.py) for what is in the dictionary object in this pickle file
  * An analogous set of files in the `./examples/OG-PHL-Example/OUTPUT_REFORM` directory, which represent objects from the simulation of the reform policy

If you run into errors running the example script, please open a new issue in the OG-PHL repo with a description of the issue and any relevant tracebacks you receive.

The calibration is the packaged parameter file, `ogphl/ogphl_default_parameters.json`. The example loads it and makes no live data calls, so a run gives the same results online or offline. To change a parameter for your own run, update the `Specifications` object after loading the file, the way the example sets up its reform:

```
p.update_specifications({"cit_rate": [[0.20]]})
```

**Multi-industry model.** `uv run python examples/run_og_phl_multi_industry.py` runs the same reform with eight industries and six consumption goods (electricity on its own, for coupling with CLEWs), loading `ogphl/ogphl_multi_industry_parameters.json` on top of the packaged parameters; outputs go to `./examples/OG-PHL-MultiIndustry/`. `python -m ogphl.input_output` rebuilds that file from the IFPRI 2023 social accounting matrix and PSA's 2025 accounts. See the [multi-industry chapter](https://eapd-drb.github.io/OG-PHL/content/calibration/multi_industry.html).

### Updating the calibration

The calibration is documented chapter by chapter at https://eapd-drb.github.io/OG-PHL, with every value's method and sources. To update it to new data, work in this order, reviewing the changes to the parameter file at each step; later steps are built on the earlier ones:

1. **Data from public services**: the UN population data with the income gradients, the earnings profile and World Bank growth (`g_y_annual`):
   ```
   uv run python -m ogphl.update_baseline
   ```
2. **Everything built from the population**: earnings ability, the transfer and remittance allocations by year and the remittance growth path:
   ```
   uv run python -m ogphl.update_baseline_demographics
   ```
3. **The sourced values**, converted to the model's output, from their sources in `ogphl/market_basis.py`, `ogphl/capital.py`, `ogphl/pensions.py`, `ogphl/transfers.py` and `ogphl/informality.py`:
   ```
   uv run python -m ogphl.market_basis
   ```
   and the starting wealth by age, from the Consumer Finance Survey (`ogphl/initial_wealth.py`):
   ```
   uv run python -m ogphl.initial_wealth
   ```
4. **The tuned values**, against the targets in `ogphl/targets.py`: the tax settings, the pension benefit scale, government consumption for the years of the fiscal path (`ogphl/data/fiscal_program_PHL.csv`), the foreign-capital share, patience and the bequest weight. `examples/tune_ss.py --tpi`, given a file of parameter overrides, solves the model and prints each target against the model, and how far households' first-year wealth is from the starting wealth; hours by age are refitted with `python -m ogphl.labor`.
5. **From the solved baseline**: the remittance growth path (`examples/save_remittance_path.py`, then solve again), the end point of the fiscal phase-in (the budget rule's first balance, in `ogphl/data/fiscal_program_PHL.csv`), the solver's warm-start seeds, one for each model (`examples/save_warm_start.py`, given each model's baseline), and the documentation's tables and figures (`docs/create_doc_tables.py`, `docs/create_doc_figures.py`, `scripts/plot_fiscal_paths.py`), each given the baseline's output folder.

## Disclaimer
The `OG-PHL/examples/run_og_phl.py` script is kept up to date to run with the `main` branch of this repo.

## Core Maintainers

The core maintainers of the OG-PHL repository are:

* Marcelo LaFleur (GitHub handle: [@SeaCelo](https://github.com/SeaCelo)), Senior Economist, Department of Economic and Social Affairs (DESA), United Nations
* [Richard W. Evans](https://sites.google.com/site/rickecon/) (GitHub handle: [@rickecon](https://github.com/rickecon)), Senior Economist, Abundance Institute; President, Open Research Group, Inc.
* [Jason DeBacker](https://jasondebacker.com) (GitHub handle: [@jdebacker](https://github.com/jdebacker)), Associate Professor, University of South Carolina; Vice President of Research, Open Research Group, Inc.

## Citing OG-PHL

OG-PHL (Version #.#.#)[Source code], https://github.com/EAPD-DRB/OG-PHL.
