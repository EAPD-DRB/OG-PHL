---
jupytext:
  formats: md:myst
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  display_name: Python 3
  language: python
  name: python3
---

(Chap_Exog)=
# Exogenous Parameters

The packaged JSON file [`ogphl_default_parameters.json`](https://github.com/EAPD-DRB/OG-PHL/blob/main/ogphl/ogphl_default_parameters.json) holds the values of all the model's parameters; it is the calibration, and the example scripts run it with no live data calls. The table below lists the main ones, written from that file by `docs/create_doc_tables.py` with OG-Core's `parameter_tables`. Shares of GDP in it (transfers, spending, public investment, remittances, the debt and initial-wealth ratios) are shares of the model's output $Y$, which excludes the consumption tax; a share of GDP at market prices is 1.0798 times larger in these units ({ref}`Chap_MacroCalib`). Paths show their first and last values. The debt-to-GDP rows are market (peso) debt only; debt contracted abroad is the separate external-debt row, and the two together are the 53.9% of GDP at the start and the 53.2% anchor.

Each value is one of three kinds, and the chapters say which:

- **Sourced** from data or the literature, with its method and sources in the chapters, written into the parameter file by the repository's builders (`ogphl/market_basis.py` and the demographic and earnings builders).
- **Tuned** to a named moment in the data: the tax settings ({ref}`Chap_Tax`), the pension scale and phase-in ({ref}`Chap_GovCalib`), government consumption for 2025–2035 and $\zeta_K$ ({ref}`Chap_MacroCalib`), and patience, the bequest weight and the disutility of work by age ({ref}`Chap_HouseholdCalib`).
- **Defaulted** to OG-Core's value with a stated reason, such as $\sigma$ and $\rho_G$.

```{include} tables/param_table.md
```

The tax settings not in the table (the corporate rate and its collections factor, the income-tax schedule, non-compliance by group, the peso scale `mean_income_data`, tax depreciation and the investment tax credit) are given with their sources in {ref}`Chap_Tax`.
