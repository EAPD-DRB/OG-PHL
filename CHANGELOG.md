# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

A full recalibration of the Philippine baseline to current data, documented chapter by chapter at https://eapd-drb.github.io/OG-PHL. The packaged parameters are the calibration, and every value is sourced, tuned to a named Philippine figure, or an OG-Core default with a stated reason.

### Changed

- **One consolidated general government.** Debt starts at 53.9% of GDP at end-2024 (FY2026 Fiscal Risks Statement), the government's "below 60%" anchor is 53.2% in those terms, and the primary balance follows the 2025 outturn and the government's programme for 2026-2030 (BESF FY2027, 193rd DBCC), then a gradual phase-in to OG-Core's budget rule, which takes over in 2036, with government consumption as the budget's residual. External debt is modelled as such, at its own interest rate (PSLmodels/OG-Core#1279), along the budget's projections to 21.7% of GDP.
- **Interest rate on government debt** from the government's own debt data: a rollover of the effective domestic rate at the DBCC's bill-rate assumptions, made real by the GDP deflator, instead of a cross-country fit; a small debt premium at the anchor.
- **Taxes scored on today's collections.** Every tax setting is tuned so 2025 collections match the 2023 OECD revenue statistics (each within about 3%). Income-tax compliance is set by income group (the informal half of households pays no tax on labour income); capital income faces a flat 6% marginal tax; the wealth tax carries only taxes on property held; the documentary stamp tax and non-tax revenue are netted against spending.
- **Transfers and pensions from programme rules.** Cash transfers (1.98% of GDP, uniformed-service pensions included: indexed by law to active pay, they are paid as a transfer that grows with GDP per adult) are built programme by programme and follow the eligible population. SSS and GSIS old-age pensions follow the SSS rules with the salary-credit ceiling by group and coverage by birth cohort, fitted to PSA's pensioners aged 60 and over, counted over a consistent population (11% of people 60 and over in 2000, 21% in 2018): 1.13% of GDP in 2025, as in the data, and 5.4% in the long run, as better-covered cohorts retire. Pensions in payment are fixed in real terms; the SSS 2025-27 increases go to those already pensioners.
- **Capital on one price basis.** The capital stock and depreciation come from the Penn World Table at current pesos; the capital share counts only reproducible capital (net of land rents and profits); public capital's output share is 0.12 from the literature, with 28% of public investment lost (IMF PIMA).
- **Households.** Patience and the bequest weight are set together, to average private investment in 2025-29 (PSA national accounts) and to how much wealth old people keep; starting wealth by age follows the BSP Consumer Finance Survey 2021; hours by age are fitted to the Labor Force Survey; earnings by age use domestic labour income; remittances are shared by income group from FIES 2023.
- **Demographics** run on UN projections to 2098, with fertility and mortality differing by income group (DHS 2022 and the Demographic-Gradients library).
- **Growth** is World Bank GDP per person employed, entered as a log rate.
- **Foreign-owned capital is paid the world rate**, 3.5%, the realised real return on the foreign-owned claims in 2023-25, instead of the households' pooled return (OG-Core's `foreign_capital_paid_world_rate`, PSLmodels/OG-Core#1279): payments abroad are 2.2% of GDP in 2025, against 2.8% in the data in current prices (about 2.0% without the inflation part of interest).
- **GDP at market prices.** Every share is scored against market-price GDP, the basis the data are published on.
- **Needs an unreleased OG-Core build**, pinned in `pyproject.toml`: an integration branch combining OG-Core master with the open pull requests the calibration uses. Released OG-Core cannot load the packaged parameters.

### Added

- **A multi-industry model**: eight industries and six consumption goods from the IFPRI 2023 social accounting matrix brought to PSA's 2025 national accounts, with electricity as its own industry and good for coupling with CLEWs, electricity sales from DOE and Meralco data, capital shares by industry from the single model's pieces, productivity that makes every industry's price one in 2025, government, infrastructure and private capital bought from the industries that supply them, and trade by industry with import shares by good. An overlay (`ogphl/ogphl_multi_industry_parameters.json`, built by `python -m ogphl.input_output`, run by `examples/run_og_phl_multi_industry.py`); it meets the single model's 2025 targets. Replaces the two-industry demonstration example.
- Builders that write the sourced values from their sources (`python -m ogphl.market_basis`, `ogphl/capital.py`, `ogphl/pensions.py`, `ogphl/transfers.py`, `ogphl/informality.py`, `ogphl/initial_wealth.py`, `ogphl/demographic_gradients.py`) and the calibration dashboard (`ogphl/targets.py`, printed by `examples/tune_ss.py`).
- The hours refit tool (`python -m ogphl.labor`), warm-start seeds for the steady state of the single- and multi-industry models, and the remittance growth path from the solved baseline (`examples/save_remittance_path.py`).
- Documentation tables and figures written from the packaged parameters and the solved baseline (`docs/create_doc_tables.py`, `docs/create_doc_figures.py`, `scripts/plot_fiscal_paths.py`).

### Known gaps

- Household consumption (78.7% of GDP in 2025 against 76.4%), net exports and the current account: government consumption is net of non-tax revenue, and the model has no foreign assets owned by Filipinos.
- The domestic owners' return includes OG-Core's public-capital rent (13.4% in 2025), and peso government debt held abroad is paid it.
- Hours worked at 20 and 21 and from 75 sit above the survey, where OG-Core's bound on the disutility of work binds.

## [0.1.1] - 2026-07-27 12:00:00

### Added

- Enabled a debt-elastic sovereign premium in `ogphl_default_parameters.json`, the crowding-out-via-risk channel that OG-Core's defaults and the other country calibrations leave off (`r_gov_DY = r_gov_DY2 = 0`). It is a *centered* convex form, `r_gov_DY2 * (D/Y - 0.6)^2`, flat at the 0.60 debt target and steepening only as debt rises away — `r_gov_DY2 = 0.04`, `r_gov_DY = -0.048`, with `r_gov_shift` recentered from -0.0338 to -0.0482 so the premium is exactly zero at the target and the steady state is unchanged. This matches Philippine experience (stable spreads at 40-70% debt, blowouts only at 1980s-crisis levels). See the macro calibration chapter for the lineage and sources.
- `ogphl/update_baseline.py`: regenerates the packaged single-industry JSON from the live calibration (UN demographics, World Bank `g_y_annual`), so the offline default reproduces the connected run (`uv run python -m ogphl.update_baseline`). The packaged values are refreshed with it.
- `ogphl/update_baseline_demographics.py`: regenerates only the packaged demographic arrays and the demographics-derived earnings profile `e` under the installed ogcore (`uv run python -m ogphl.update_baseline_demographics`), for use after an ogcore bump that changes the demographics convention. Everything else in the JSON is left byte-for-byte unchanged, enforced by a clobber guard that aborts the write if any non-demographic key would differ.

### Changed

- Require `ogcore>=0.18.0` and Python 3.12+, and migrate the calibration to ogcore's income-group-varying demographics (PSLmodels/OG-Core#1165). The floor keeps the packaged parameters and the installed ogcore from drifting apart: the demographic seed parameters do not exist in older ogcore schemas. The packaged demographic arrays (`omega`, `omega_SS`, `rho`, `imm_rates` and their period-0 seeds `g_n_preTP`, `imm_rates_preTP`, and `rho_preTP`) are regenerated in the new age-by-income shape with `update_baseline_demographics` (macro and industry parameters untouched, enforced by the tool's clobber guard), and both `get_pop_objs` call sites pass `income_percentiles=p.lambdas` as 0.18 requires (from PR #78). The regenerated arrays also carry ogcore 0.16.3's earlier demographics rework (PSLmodels/OG-Core#1073), which realigns the transition arrays by one period and adds those period-0 seeds that the aggregation code now uses. OG-PHL's demographics do not vary by income group, so the new arrays are the old ones spread across groups by `lambdas`: the age distribution and the regenerated earnings matrix reproduce the previous values to machine precision, and model results are unchanged. `income.get_e_interp` now reads the OG-USA snapshot's raw JSON values instead of loading them through a `Specifications` object, which decouples it from the installed ogcore's array schema (the 0.18 schema rejects OG-USA's not-yet-migrated shapes) and accepts age weights in either the 1-D or the new age-by-income shape.
- Recalibrated the open-economy block to Philippine data, in `ogphl_default_parameters.json`. Capital openness `zeta_K` 0.9 -> 0.4 (normalized Chinn-Ito index; the old value implied a ~96% foreign-owned capital stock vs. the ~20% in the BSP International Investment Position, and also kept domestic capital so thin that the transition path failed the resource constraint). World interest rate `world_int_rate_annual` 0.04 -> 0.05, adding a ~100 bp Philippine sovereign country-risk premium to the global risk-free rate. Steady-state debt target `debt_ratio_ss` 1.10 -> 0.60, matching the Philippine debt-to-GDP ratio (and the model's initial ratio) instead of the US-style placeholder. These are economy-wide values, so they live in the base JSON and the single- and multi-industry models both inherit them; the macro calibration chapter documents the anchors.
- Macro parameters are no longer clobbered by wrong-source API pulls: `get_macro_params` now refreshes only `g_y_annual` (World Bank, its documented source). The IMF GFS pull for `alpha_T`/`alpha_G` is removed — the Philippine central-government social-benefit series it differenced are zero, which set `alpha_T = 0` and made the steady-state solve divide by zero — as are the World Bank external-debt pull for `initial_foreign_debt_ratio`/`zeta_D` and the ILOSTAT `gamma` and `r_gov_*` overrides; those parameters are held at their documented values in the packaged JSON.
- Retuned the packaged steady-state initial guesses to the recalibrated economy (`initial_guess_r_SS` 0.048 -> 0.0708, `initial_guess_TR_SS` 0.35 -> 0.1289, `initial_guess_factor_SS` 153064 -> 179355). The old values pointed at the pre-recalibration steady state; starting that far away, the solver either crawled through ogcore's initial-guess sweep or exhausted it without converging, which is what kept breaking the example run. From the retuned guesses the baseline steady state solves in seconds. The recalibrated steady state they encode: r = 0.0708, w = 2.760, debt-to-GDP exactly at the 0.60 target, and a 26% foreign-owned capital share — against ~20% in the BSP International Investment Position, where the old calibration implied ~96%.

### Fixed

- Brought all installation instructions in line with the uv workflow the project migrated to in 0.1.0, matching the same fix in OG-ZAF. The README now documents two supported paths, each as per-platform copy-paste blocks verified end to end: the OG family's universal installer (`install.sh --repo og-phl`, from PSLmodels/OG-Core) and a manual install (install uv, clone, `uv run python examples/run_og_phl.py`). The PyPI install section is dropped: `pip install ogphl` on a Python older than 3.12, including the one that ships with macOS, silently installs an outdated release with an old OG-Core, and even on a supported Python the PyPI route does not pin the tested `ogcore` version. The contributor guide and the UN tutorial no longer instruct readers to build the deleted `ogphl-dev` conda environment (those steps failed outright: `environment.yml` was removed in 0.1.0); both now use `uv sync --extra dev` and `uv run`, the contributor guide's test command matches CI (`pytest -m "not local"`), and stale `master`-branch references now say `main`.

## [0.1.0] - 2026-06-02 12:00:00

### Changed

- Migrated the project from conda to uv. Install with `uv sync --extra dev`; `pyproject.toml` is the single source of truth for dependencies and `uv.lock` pins exact versions.
- CI uses `astral-sh/setup-uv`, and ruff replaces black for formatting and linting (`check_format.yml` -> `check_ruff.yml`).
- Updated the README, `AGENTS.md`, and the Makefile to the uv workflow.

### Removed

- `setup.py`, `environment.yml`, and `pytest.ini` (their settings moved into `pyproject.toml`).

## [0.0.15] - 2026-01-14 22:00:00

### Added

- the initial values `initial_guess_r_SS`, `initial_guess_TR_SS`, and `initial_guess_factor_SS` in `ogphl_default_parameters.json` in order to make the steady-state in the baseline solve faster.
- Adds 5-day training files to documentation

## [0.0.14] - 2026-01-05 12:00:00

### Added

- Updates the remittances default calibration values in `ogphl_default_parameters.json`
- Updates the initial values `initial_guess_r_SS`, `initial_guess_TR_SS`, and `initial_guess_factor_SS` in `ogphl_default_parameters.json` in order to make the steady-state in the baseline solve faster.
- Updates the `ogcore` package requirement in `environment.yml` and `setup.py` to `ogcore>=0.14.5`
- Updates the `RC_TPI=0.01` temporarily.

## [0.0.13] - 2025-08-15 21:00:00

### Added

- Updates for Python 3.13 compatibility
- Removes the deprecated `initial_guess_w_SS` parameter from the default parameters file

## [0.0.12] - 2025-06-18 12:00:00

### Added

- Updates the `.gitignore` file to ignore output from the `run_og_phl_multi_industry.py` example script in the `/OG-PHL-MultiExample/` directory
- Updates calibration in `ogphl_default_parameters.json` for `alpha_G`, `debt_ratio_ss`, `alpha_RM_1`, `alpha_RM_T`, `g_RM`, `gamma`, and `gamma_g`
- Updates the corresponding documentation in `households.md`, `firms.md`, and `government.md`
- Fixes a missing equation reference in `taxes.md` and changes it to a footnote, and adds footnote section heading in `demographics.md`
- Updates the Python range in `environment.yml`
- Updates the `python_requires` range in `setup.py` to between 3.11 and 3.12

## [0.0.11] - 2025-06-12 12:30:00

### Added

- Updates `environment.yml` to pin to `paramtools` version >= 0.20.0

## [0.0.10] - 2025-04-25 12:30:00

### Added

- Updates `environment.yml` to pin to `marshmallow` version < 4.0.0
- Removes unused imports in example scripts

## [0.0.9] - 2025-02-11 16:30:00

### Added

- Added `import setuptools` to `publish_to_pypi.yml`

## [0.0.8] - 2025-02-11 14:00:00

### Added

- Updated Python 3.12 in GH Actions
- Replaced miniforge and mambaforge with miniconda and "latest" in `deploy_docs.yml` and `docs_check.yml`
- Updated Python 3.11 and 3.12 in `README.md`
- Adds `PSL_Catalog.json`

## [0.0.7] - 2024-12-06 11:00:00

### Added

- Testing on Python 3.12
- Updated local currency units in `constants.py`

## [0.0.6] - 2024-10-24 11:00:00

### Added

- Updated `alpha_G` and `alpha_I`

## [0.0.5] - 2024-10-20 22:00:00

### Added

- Updated Frisch elasticity of labor supply parameter value to 0.25
- Added multi industry example run script

## [0.0.4] - 2024-10-20 22:00:00

### Added

- Added UN tutorial section to documentation
- Updated some Sphinx packages in `environment.yml`

## [0.0.3] - 2024-08-11 12:00:00

### Added

- Updates the calibration of `OG-PHL`
- Updates the documentation

## [0.0.0] - 2024-06-20 12:00:00

### Added

- This version is a pre-release alpha. The example run script `OG-PHL/examples/run_og_phl.py` runs, but the model is not currently calibrated to represent the Philippines economy and population.


[0.1.1]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.15...v0.1.0
[0.0.15]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.14...v0.0.15
[0.0.14]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.13...v0.0.14
[0.0.13]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.12...v0.0.13
[0.0.12]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.11...v0.0.12
[0.0.11]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.10...v0.0.11
[0.0.10]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.9...v0.0.10
[0.0.9]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.8...v0.0.9
[0.0.8]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.7...v0.0.8
[0.0.7]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.6...v0.0.7
[0.0.6]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.4...v0.0.6
[0.0.5]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.4...v0.0.5
[0.0.4]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.3...v0.0.4
[0.0.3]: https://github.com/EAPD-DRB/OG-PHL/compare/v0.0.0...v0.0.3
