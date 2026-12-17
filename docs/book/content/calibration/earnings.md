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

(Chap_LfEarn)=
# Lifetime Earnings Profiles

Among households in `OG-PHL`, we model variations in the labor productivity over the lifecycle and between households of different skill groups. Together, these variations in productivity generate a distribution of earnings that is calibrated to match the level of inequality in the Philippines. This chapter describes the calibration of the lifecycle earnings profiles and the distribution of earnings in the model.

Differences among workers' productivity is one of the key dimensions of heterogeneity to model in a micro-founded macroeconomy. In this chapter, we characterize this heterogeneity as deterministic lifetime productivity paths to which new cohorts of agents in the model are randomly assigned. In `OG-PHL`, households' labor income comes from the equilibrium wage and the agent's endogenous quantity of labor supply. In this section, we augment the labor income expression with an individual productivity $e_{j,s}$, where $j$ is the index of the ability type or path of the individual and $s$ is the age of the individual with that ability path.

```{math}
:label: EqLaborIncome
  \text{labor income:}\quad x_{j,s,t}\equiv w_t e_{j,s}n_{j,s,t} \quad\forall j,t \quad\text{and}\quad E+1\leq s\leq E+S
```

In this specification, $w_t$ is an equilibrium wage representing a portion of labor income that is common to all workers. Individual quantity of labor supply is $n_{j,s,t}$, and $e_{j,s}$ represents a labor productivity factor that augments or diminishes the productivity of a worker's labor supply relative to average productivity.

Since the distribution of income and wealth are key aspects of the model, we calibrate these processes so that we can represent earners in the top 1 percent of the distribution of lifetime income.

We calibrate deterministic productivity paths such that each lifetime income group has a different life-cycle profile of earnings. The distribution of income and wealth are often focal components of macroeconomic models. These calibrations require microeconomic data on earnings over whole lifetimes by income group, which no Philippine source provides. To overcome this, we start with the proposition that estimated productivity curves calibrated for the [OG-USA](https://pslmodels.github.io/OG-USA/content/calibration/earnings.html) model, generated from micro-level earnings data, represent a generalized relationship between age and lifetime income {cite}`DeBackerEtAl:2017`. As such, our objective is to generate the curves for the U.S. and then adjust their generalized shapes to produce those for the Philippines. The adjustment has two halves: first reshape the US curves to the Philippine *age* pattern of earnings, then tilt the gaps between income groups to the Philippine level of inequality.

**The age shape.** Each US curve is multiplied, age by age, by the ratio of the Philippine to the US labor income *per hour worked* by age (`ogphl/income.py`). Labor income comes from the National Transfer Accounts (NTA, "Labor Income", smoothed): the Philippines' latest profile, for 2015 (prepared by Michael Abrigo), against the nearest US year, 2011.

- **Domestic labor income.** Since the revised 2007 accounts the Philippine NTA counts overseas Filipino workers as members of their home households, so their foreign pay (about a third of NTA labor income in 2015) is in the profile. The model brings remittances in separately and its hours are hours worked in the Philippines, so overseas pay is taken out: NTA's own 2011 profile of overseas pay per person by age (PIDS Discussion Paper 2015-45, Figure 14), moved three years older (the shift that best matches the 2015 split by broad age and the 2015 Survey on Overseas Filipinos), scaled to the 2015 totals by age band (PIDS Discussion Paper 2018-43, Table 1B: ₱186 billion under 25, ₱2,870 billion at 25–64, ₱6 billion at 65 and over), with the scaling blended across ages 22–28 and 58–68 so there is no step at the band edges.
- **Per hour.** NTA labor income is per person at each age, so it carries hours and participation as well as pay; each country's profile is divided by its hours worked per person in the same year (`ogphl/data/hours_by_age_nta_years.csv`). For the Philippines these are the April 2016 Labor Force Survey's single-age hours, smoothed and scaled to ILOSTAT's 2015 level (the same survey shape as the hours target, {ref}`Chap_HouseholdCalib`, without the target's K-12 shift); for the US, employment ratios from the Current Population Survey 2011 by five-year band (with the CPS's hours to split 16–19 from 20–24) times ILOSTAT's mean hours of the employed (held at their 65-and-over level above 65). The model's labor supply is calibrated to Philippine hours separately, so without the division hours would count twice.
- Each profile is normalized by its own average over ages 20–64, since only the shape transfers across currencies, and the ratio is held flat from age 67, where both labor-income profiles approach zero and their ratio becomes noise.

The shapes differ sharply. Philippine domestic labor income per person peaks at age 39, against 49 in the US, and Filipinos over 65 work twice the US hours per person. The factor is 2.22 at age 20, 1.19 at 30, 0.91 at 55, 0.80 at 60, 0.53 at 65 and 0.44 from 67, reflecting earlier entry into work, informality and a pension age of 60. The NTA profiles are fetched by `scripts/fetch_nta_age_profiles.py`, and the method is ported from OG-JPN. The reconstruction of overseas pay by single age is the least certain step. The OG-USA curves are read from OG-USA's published parameter file on its GitHub `master` branch when `e` is rebuilt (so a rebuild uses OG-USA's current curves), interpolated from its ten groups to `OG-PHL`'s seven and normalized to a mean of one. The earnings matrix `e` is rebuilt with the demographics by `python -m ogphl.update_baseline_demographics`.

**The inequality tilt.** The reshaped curves are then tilted toward the Philippine level of inequality by finding the value of $a$ such that

```{math}
  :label: eqnEarningsCalib
    e^{PHL} = e^{USA} \exp\left(a\, e^{USA}\right)
```

gives a Gini coefficient of earnings ability that stands to the Gini of the age-reshaped US curves (both computed with OG-USA's population and group weights) as the Philippines' income Gini stands to the US one: 39.3 against 41.5 (World Bank, `SI.POV.GINI`). The Philippine value is the World Bank Poverty and Inequality Platform's 2023 income Gini (from the FIES; PSA reports 39.16), the same income concept as the US reference, rather than the platform's consumption Gini of 35.2.

```{figure} ./images/ability_profiles.png
---
height: 350px
name: FigLogAbil
---
Earnings ability by age, $e_{j,s}$ (log scale), for the seven lifetime-income groups, from the packaged parameters; drawn by `docs/create_doc_figures.py`. At the youngest ages the bottom group sits above the next three, a feature of the US curves it starts from.
```

{numref}`Figure %s <FigLogAbil>` shows a calibration for $J=7$ deterministic lifetime ability paths $e_{j,s}$ corresponding to lifetime-income group shares $\boldsymbol{\lambda}=[0.25, 0.25, 0.20, 0.10, 0.10, 0.09, 0.01]$. Because there are few individuals above age 80 in the US data, {cite}`DeBackerEtAl:2017` extrapolate those estimates for model ages 80–100 using an arctan function.
