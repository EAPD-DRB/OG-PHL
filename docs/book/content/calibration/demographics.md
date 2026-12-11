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

(Chap_Demog)=
# Demographics

Demographics are a key component of the macroeconomic model. {cite}`Nishiyama:2015` and {cite}`DeBackerEtAl:2019` have shown that demographic dynamics are likely the biggest influence on macroeconomic time series, exhibiting more influence than fiscal variables or household preference parameters.

In this chapter, we characterize the equations and parameters that govern the transition dynamics of the population distribution by age. In `OG-PHL`, we take the approach of taking mortality rates and fertility rates from outside estimates. But we estimate our immigration rates as residuals using the mortality rates, fertility rates, and at least two consecutive periods of population distribution data. The UN publishes no immigration rates by age, and the residual makes the population path consistent with the UN's own population projections.

We define $\omega_{s,t}$ as the number of households of age $s$ alive at time $t$. A measure $\omega_{1,t}$ of households is born in each period $t$ and live for up to $E+S$ periods, with $S\geq 4$.[^calibage_note] Households are termed "youth", and do not participate in market activity during ages $1\leq s\leq E$. The households enter the workforce and economy in period $E+1$ and remain in the workforce until they unexpectedly die or live until age $s=E+S$. We model the population with households age $s\leq E$ outside of the workforce and economy in order to most closely match the empirical population dynamics.

The population of agents of each age in each period $\omega_{s,t}$ evolves according to the following function,
```{math}
  :label: EqPopLawofmotion
    \omega_{1,t+1} &= (1 - \rho_{0,t})\sum_{s=1}^{E+S} f_{s,t}\omega_{s,t} + i_1\omega_{1,t}\quad\forall t \\
    \omega_{s+1,t+1} &= (1 - \rho_{s,t})\omega_{s,t} + i_{s+1,t}\omega_{s+1,t}\quad\forall t\quad\text{and}\quad 1\leq s \leq E+S-1
```

where $f_{s,t}\geq 0$ is an age-specific fertility rate, $i_{s,t}$ is an age-specific net immigration rate, $\rho_{s,t}$ is an age-specific mortality hazard rate, and $\rho_{0,t}$ is an infant mortality rate.[^houseprob_note] The total population in the economy $N_t$ at any period is simply the sum of households in the economy, the population growth rate in any period $t$ from the previous period $t-1$ is $g_{n,t}$, $\tilde{N}_t$ is the working age population, and $\tilde{g}_{n,t}$ is the working age population growth rate in any period $t$ from the previous period $t-1$.

```{math}
  :label: EqPopN
  N_t\equiv\sum_{s=1}^{E+S} \omega_{s,t} \quad\forall t
```

```{math}
  :label: EqPopGrowth
  g_{n,t+1} \equiv \frac{N_{t+1}}{N_t} - 1 \quad\forall t
```

```{math}
  :label: EqPopNtil
  \tilde{N}_t\equiv\sum_{s=E+1}^{E+S} \omega_{s,t} \quad\forall t
```

```{math}
  :label: EqPopGrowthTil
  \tilde{g}_{n,t+1} \equiv \frac{\tilde{N}_{t+1}}{\tilde{N}_t} - 1 \quad\forall t
```

We discuss the approach to estimating fertility rates $f_{s,t}$, mortality rates $\rho_{s,t}$, and immigration rates $i_{s,t}$ in Sections {ref}`SecDemogFert`, {ref}`SecDemogMort`, and {ref}`SecDemogImm`.

(SecDemogFert)=
## Fertility rates

Fertility, mortality and population by age come from the United Nations World Population Prospects through OG-Core's `ogcore.demographics` (country code 608; variables 47 for population, 68 for fertility and 80 for mortality), read from the UN Data Portal API or, without a token, from the EAPD-DRB [Population-Data](https://github.com/EAPD-DRB/Population-Data) archive.[^un_data_portal] The rates are read for every year from 2023 to 2098 and held at their 2098 values after, so the projections, not one year's rates, set the long-run population. The packaged parameters are the offline baseline; `python -m ogphl.update_baseline_demographics` rebuilds them, together with what depends on the population (earnings ability, the remittance and transfer allocations and the remittance growth path).

```{figure} ./images/fert_rates.png
---
height: 400px
name: FigFertRatesPHL
---
UN fertility rates by age for the calendar years 2025, 2050 and 2075, in OG-Core's units: births per person of both sexes (half the rate per woman), before they are spread across lifetime-income groups (below). Drawn by `docs/create_doc_figures.py`.
```

(SecDemogMort)=
## Mortality rates

The mortality rates $\rho_{s,t}$ are one-year hazard rates: the probability of dying within the year for someone alive at its start at age $s$, from the UN's both-sexes series, with infant mortality from the UN's rate at age 0. The maximum age is 100, where the rate is set to one. Rates vary by year to 2098 and by lifetime-income group (below).

```{figure} ./images/mort_rates.png
---
height: 400px
name: FigMortRatesPHL
---
Mortality rates by age (log scale) for the lowest income group, the average across lifetime-income groups (weighted by group size) and the top 1%, in 2025 and in the long run, from the packaged parameters. Drawn by `docs/create_doc_figures.py`.
```

(SecDemogImm)=
## Immigration rates

  Because of the difficulty in getting accurate immigration rate data by age, we estimate the immigration rates by age in our model $i_s$ as the residual that reconciles the current-period population distribution with next period's population distribution given fertility rates $f_s$ and mortality rates $\rho_{s,t}$. Solving equations {eq}`EqPopLawofmotion` for the immigration rate $i_s$ gives the following characterization of the immigration rates in given population levels in any two consecutive periods $\omega_{s,t}$ and $\omega_{s,t+1}$ and the fertility rates $f_s$ and mortality rates $\rho_{s,t}$.

  ```{math}
  :label: EqPopImmRates
      i_{1,t} &= \frac{\omega_{1,t+1} - (1 - \rho_{0,t})\sum_{s=1}^{E+S}f_{s,t}\omega_{s,t}}{\omega_{1,t}}\quad\forall t \\
      i_{s+1,t} &= \frac{\omega_{s+1,t+1} - (1 - \rho_{s,t})\omega_{s,t}}{\omega_{s+1,t}}\qquad\qquad\forall t\quad\text{and}\quad 1\leq s \leq E+S-1
  ```

  ```{figure} ./images/imm_rates.png
  ---
  height: 400px
  name: FigImmRatesPHL
  ---
  Net immigration rates by age in 2025, 2050 and 2075, averaged across income groups, from the packaged parameters. Drawn by `docs/create_doc_figures.py`.
  ```

  The immigration rates are the residuals of {eq}`EqPopImmRates` for each year of UN data, 2023 to 2098, held after. They absorb whatever the UN's population, fertility and mortality series do not reconcile, not only migration: at the oldest ages they rise steeply (23% at 99 in 2025, 15% in 2075), where the UN's population counts are larger than its mortality rates imply. At working ages they are small and slightly negative.

(SecDemogGradients)=
## Differences across lifetime-income groups

OG-Core lets fertility and mortality differ across the model's lifetime-income groups, and `OG-PHL` uses that: poorer Filipino households have more children and higher mortality at every age up to 75, and leaving that out would overstate how long low-income households live and understate how many children they have. The gradients follow the EAPD-DRB [Demographic-Gradients](https://github.com/EAPD-DRB/Demographic-Gradients) library's calibration guide (`ogphl/demographic_gradients.py`). A gradient is the slope of the log rate on wealth rank from 0 to 1. OG-Core reads a log-odds slope per centered percentile point, so each gradient is passed as $\text{gradient}/(100\,(1-p))$, with $p$ OG-Core's own rate at that age and year; without the division by $1-p$, fertility gradients come out 3–7% too flat.

- **Fertility, infant and child mortality** use the Philippines' own measurements, the DHS 2022 wealth-quintile gradients: fertility $-0.99$ (3.1 children per woman in the poorest quintile against 1.4 in the richest), infant mortality $-1.60$ (24 against 6 deaths per 1,000) and child mortality at ages 1–4 $-2.95$ (11 against 1 per 1,000). Fertility goes in by age, because the rich-poor gap is mostly one of timing: the library's pooled age offsets are added to the Philippine gradient, so poorer women have their children earlier.
- **Adult mortality** has no Philippine measurement (the Philippine DHS has no module on deaths at all ages), so it comes from the library's general gradient on income: $\text{gradient}(_{45}q_{15}) = 2.975 - 0.432 \ln(\text{GDP per capita, PPP, 2021 \$})$, $-1.04$ at the Philippines' \$10,748 in 2025 (95% prediction interval $-1.75$ to $-0.33$), spread across ages with the library's offsets for ages 15–59: $-1.45$ at 5–29 (ages 5–14 take the 15–29 value), $-1.22$ at 30–44 and $-0.83$ at 45–59, falling in a straight line to zero at 75, with none after; the straight line replaces the library's 60–74 offset so that the gradient fades out rather than dropping to zero at 75. The rule steepens with income, so the gradient follows GDP per head along the model's growth path, held at the rule's upper end of \$18,000 (as in OG-ETH).

The result: at age 50 the poorest group's mortality rate is about twice the richest group's in 2025 (1.08% against 0.53%), widening to 2.5 times by the early 2040s, when GDP per head reaches the rule's \$18,000 upper end; at 70 the gap is 1.3 times. Aggregate fertility and mortality still match the UN totals; the gradients only redistribute them across groups. The adult gradient is the least certain piece: an extrapolation from other countries, with a wide prediction interval.

(SecDemogPopSSTP)=
## Population steady-state and transition path

  This model requires information about mortality rates $\rho_{s,t}$ in order to solve for the household's problem each period. It also requires the steady-state stationary population distribution $\bar{\omega}_{s}$ and population growth rate $\bar{g}_n$ as well as the full transition path of the stationary population distribution $\hat{\omega}_{s,t}$ and population growth rate $\tilde{g}_{n,t}$ from the current state to the steady state. The theory below counts ages as years of life, $s = 1$ to $100$; the tables and figures label model ages 20–99, the age at the start of each year. To solve for the steady-state and the transition path of the stationary population distribution, we write the stationary population dynamic equations {eq}`EqPopLawofmotionStat` and their matrix representation {eq}`EqPopLOMstatmat`.

  ```{math}
  :label: EqPopLawofmotionStat
      \hat{\omega}_{1,t+1} &= \frac{(1-\rho_{0,t})\sum_{s=1}^{E+S} f_{s,t}\hat{\omega}_{s,t} + i_{1,t}\hat{\omega}_{1,t}}{1+\tilde{g}_{n,t+1}}\quad\forall t \\
      \hat{\omega}_{s+1,t+1} &= \frac{(1 - \rho_{s,t})\hat{\omega}_{s,t} + i_{s+1,t}\hat{\omega}_{s+1,t}}{1+\tilde{g}_{n,t+1}}\qquad\quad\:\forall t\quad\text{and}\quad 1\leq s \leq E+S-1
  ```

  ```{math}
  :label: EqPopLOMstatmat
      & \begin{bmatrix}
        \hat{\omega}_{1,t+1} \\ \hat{\omega}_{2,t+1} \\ \hat{\omega}_{3,t+1} \\ \vdots \\ \hat{\omega}_{E+S-1,t+1} \\ \hat{\omega}_{E+S,t+1}
      \end{bmatrix}= \frac{1}{1 + \tilde{g}_{n,t+1}} \times ... \\
      & \begin{bmatrix}
        (1-\rho_0)f_1+i_1 & (1-\rho_0)f_2 & (1-\rho_0)f_3 & \cdots & (1-\rho_0)f_{E+S-1} & (1-\rho_0)f_{E+S} \\
        1-\rho_1 & i_2 & 0 & \cdots & 0 & 0 \\
        0 & 1-\rho_2 & i_3 & \cdots & 0 & 0 \\
        \vdots & \vdots & \vdots & \ddots & \vdots & \vdots \\
        0 & 0 & 0 & \cdots & i_{E+S-1} & 0 \\
        0 & 0 & 0 & \cdots & 1-\rho_{E+S-1} & i_{E+S}
      \end{bmatrix}
      \begin{bmatrix}
        \hat{\omega}_{1,t} \\ \hat{\omega}_{2,t} \\ \hat{\omega}_{3,t} \\ \vdots \\ \hat{\omega}_{E+S-1,t} \\ \hat{\omega}_{E+S,t}
      \end{bmatrix}
  ```

  We can write system {eq}`EqPopLOMstatmat` more simply in the following way.

  ```{math}
  :label: EqPopLOMstatmat2
    \boldsymbol{\hat{\omega}}_{t+1} = \frac{1}{1+\tilde{g}_{n,t+1}}\boldsymbol{\Omega}\boldsymbol{\hat{\omega}}_t \quad\forall t
 ```

  The stationary steady-state population distribution $\boldsymbol{\bar{\omega}}$ is the eigenvector $\boldsymbol{\omega}$ with eigenvalue $(1+\bar{g}_n)$ of the matrix $\boldsymbol{\Omega}$ that satisfies the following version of {eq}`EqPopLOMstatmat2`.

  ```{math}
  :label: EqPopLOMss
    (1+\bar{g}_n)\boldsymbol{\bar{\omega}} = \boldsymbol{\Omega}\boldsymbol{\bar{\omega}}
  ```

  ```{admonition} Proposition
  :class: tip
  If the age $s=1$ immigration rate is $i_1>-(1-\rho_0)f_1$ and the other immigration rates are strictly positive $i_s>0$ for all $s\geq 2$ such that all elements of $\boldsymbol{\Omega}$ are nonnegative, then there exists a unique positive real eigenvector $\boldsymbol{\bar{\omega}}$ of the matrix $\boldsymbol{\Omega}$, and it is a stable equilibrium.

  **Proof:**
  First, note that the matrix $\boldsymbol{\Omega}$ is square and non-negative.  This is enough for a general version of the Perron-Frobenius Theorem to state that a positive real eigenvector exists with a positive real eigenvalue. This is not yet enough for uniqueness. For it to be unique by a version of the Perron-Fobenius Theorem, we need to know that the matrix is irreducible. This can be easily shown. The matrix is of the form

  $$
  \boldsymbol{\Omega} =
    \begin{bmatrix}
      * & *  & * & \cdots & * & * & *\\
      * & * & 0 & \cdots & 0 & 0 & 0 \\
      0 & * & * & \cdots & 0 & 0 & 0 \\
      \vdots & \vdots & \vdots & \ddots & \vdots & \vdots & \vdots \\
      0 & 0 & 0 & \cdots & *  & * & 0 \\
      0 & 0 & 0 & \cdots & 0 & * & *
    \end{bmatrix}
  $$

  Where each * is strictly positive. It is clear to see that taking powers of the matrix causes the sub-diagonal positive elements to be moved down a row and another row of positive entries is added at the top. None of these go to zero since the elements were all non-negative to begin with.

  $$
  \boldsymbol{\Omega}^2 =
    \begin{bmatrix}
      * & *  & * & \cdots & * & * & *\\
      * & * & * & \cdots & * & * & * \\
      0 & * & * & \cdots & 0 & 0 & 0 \\
      \vdots & \vdots & \vdots & \ddots & \vdots & \vdots & \vdots \\
      0 & 0 & 0 & \cdots & *  & * & 0 \\
      0 & 0 & 0 & \cdots & 0 & * & *
    \end{bmatrix}; ~~~
    \boldsymbol{\Omega}^{S+E-1} =
    \begin{bmatrix}
      * & *  & * & \cdots & * & * & *\\
      * & * & * & \cdots & * & * & * \\
      * & * & * & \cdots & * & * & * \\
      \vdots & \vdots & \vdots & \ddots & \vdots & \vdots & \vdots \\
      * & * & * & \cdots & *  & * & * \\
      0 & 0 & 0 & \cdots & 0 & * & *
    \end{bmatrix}
    $$

  $$
  \boldsymbol{\Omega}^{S+E} =
      \begin{bmatrix}
      * & *  & * & \cdots & * & * & *\\
      * & * & * & \cdots & * & * & * \\
      * & * & * & \cdots & * & * & * \\
      \vdots & \vdots & \vdots & \ddots & \vdots & \vdots & \vdots \\
      * & * & * & \cdots & * & * & * \\
      * & * & * & \cdots & * & * & *
    \end{bmatrix}
  $$

  Existence of an $m \in \mathbb{N}$ such that $\left(\bf\Omega^m\right)_{ij} \neq 0 ~~ ( > 0)$ is one of the definitions of an irreducible (primitive) matrix. It is equivalent to saying that the directed graph associated with the matrix is strongly connected. Now the Perron-Frobenius Theorem for irreducible matrices gives us that the equilibrium vector is unique.

  We also know from that theorem that the eigenvalue associated with the positive real eigenvector will be real and positive. This eigenvalue, $p$, is the Perron eigenvalue, and it equals one plus the steady-state population growth rate of the model, $1+\bar{g}_n$. By the PF Theorem for irreducible matrices, $| \lambda_i | \leq p$ for all eigenvalues $\lambda_i$ and there will be exactly $h$ eigenvalues that are equal, where $h$ is the period of the matrix. Since our matrix $\bf\Omega$ is aperiodic, the steady state growth rate is the unique largest eigenvalue in magnitude. This implies that almost all initial vectors will converge to this eigenvector under iteration.
  ```

  The Philippine immigration rates are slightly negative at some working ages, so the proposition's premise does not hold exactly for them; OG-Core imposes the stationary distribution at the end of the time path instead (below).

  For a full treatment and proof of the Perron-Frobenius Theorem, see {cite}`Suzumura:1983`. Because the population growth process is exogenous to the model, we calibrate it to annual age data for age years $s=1$ to $s=100$.

  Population growth converges slowly, so OG-Core imposes that the population reaches its steady state at a fixed period. `OG-PHL` sets that period at the end of the time path, $T-1$ (period 319), by which the projected population has converged, rather than OG-Core's default of $1.5S$; the immigration rates of that last period are adjusted to make it exact.

  The model's first period, 2025, starts from the UN's population for 2024 (OG-Core takes the population at the start of the first model year from the previous year's data). {numref}`Figure %s <FigPopDistPath>` shows the population by age along the transition and in the steady state, and {numref}`Figure %s <FigGrowthPath>` the growth of the population aged 20–99, from 1.95% a year in 2025 to −0.91% in the steady state. The population ages fast: people 60 and over are 14% of adults in 2025 and 43% in the steady state. That ageing drives the long-run paths of pensions, transfers and wealth ({ref}`Chap_GovCalib`, {ref}`Chap_HouseholdCalib`).

  ```{figure} ./images/pop_distribution.png
  ---
  height: 500px
  name: FigPopDistPath
  ---
  Population by age (share of people aged 20–99) in 2025, 2050, 2075 and 2125, and in the steady state, from the packaged parameters. Drawn by `docs/create_doc_figures.py`.
  ```

  ```{figure} ./images/population_growth_rates.png
  ---
  height: 500px
  name: FigGrowthPath
  ---
  Growth of the population aged 20–99, $\tilde{g}_{n,t}$, and its steady-state value. Drawn by `docs/create_doc_figures.py`.
  ```



[^calibage_note]: Theoretically, the model works without loss of generality for $S\geq 3$. However, because we are calibrating the ages outside of the economy to be one-fourth of $S$ (e.g., ages 21 to 100 in the economy, and ages 1 to 20 outside of the economy), it is convenient for $S$ to be at least 4.
[^houseprob_note]: The parameter $\rho_s$ is the probability that a household of age $s$ dies before age $s+1$.
[^un_data_portal]: Note that you might need a UN Data Portal API token to download the data directly from the United Nations Data Portal site. But the [`demographics.py`](https://github.com/PSLmodels/OG-Core/blob/master/ogcore/demographics.py) module will take the data from a pre-downloaded site if the API token is missing or fails.
