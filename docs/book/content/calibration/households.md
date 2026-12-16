(Chap_HouseholdCalib)=
# Calibration of Household Preference Parameters

## Behavioral Assumptions

### Elasticity of labor supply

As discussed in the [OG-Core household theory documentation](https://pslmodels.github.io/OG-Core/content/theory/households.html), we use the elliptical disutility of labor function developed by {cite}`EvansPhillips:2017`, with its parameters fitted to match the marginal disutility from a constant Frisch elasticity function. `OG-PHL` users enter the constant Frisch elasticity as a parameter; its value is given in the Frisch subsection below.

### Intertemporal elasticity of substitution

The coefficient of relative risk aversion, $\sigma$, is 1.5, OG-Core's default, from {cite}`ABMW:1999`; the intertemporal elasticity of substitution is its inverse, $1/\sigma$.

### Rate of time preference and the bequest motive

Two preferences decide how much households save and when they spend it: patience, the discount factor $\beta$, and the strength of the warm-glow bequest motive, $\chi^b$. Neither has a Philippine estimate, so both are tuned, and they are set **together**, because each moves both of the facts that pin them down:

- **Patience, $\beta = 0.9345$** (annual, the same for every lifetime-income group), so that private investment averages 17.65% of GDP over 2025–29: gross fixed capital formation less general-government construction, which has held at 17.5–17.9% of GDP since 2022 (PSA national accounts, 2022–25 average; it may still hold up to half a point of government equipment, which the PSA does not split by sector). The model gives 17.58%. Private investment is the target because patience drives private saving, while public investment follows the budget; the fall in total investment in 2025 (22.7% of GDP, from 23.6%) was public construction. The average over five years is used because a single year moves with the timing of the programme.
- **Bequest weight, $\chi^b = 3.8$** (the same for every group), so that old people keep about the wealth they held at 65–74. In the National Transfer Accounts' private asset income per person by age for the Philippines, mean wealth at 75 and over is 0.65–1.09 of its level at 65–74 across the survey years 1990–2015 (`ogphl/data/nta_private_asset_income_PHL.csv`). Within a cohort the older group is richer by the income growth that separates the cohorts; taking out the realised growth of World Bank GDP per person (`NY.GDP.PCAP.KD`) over the years between them gives about 0.98, with a band of 0.74–1.22. Asset income stands in for wealth on the assumption that the return on assets does not vary much with age. On the model side (`targets.wealth_rundown`), mean steady-state wealth at 75 and over, with the age mix within that group in the NTA population (75–79 0.51, 80 and over 0.49; `ogphl/data/nta_population_PHL.csv`), is divided by mean wealth at 65–74 and multiplied by the cohort term $e^{g_y \times \text{age gap}}$. The model gives 1.02.

The bequest weight acts at old ages, because OG-Core weights the bequest motive by the chance of dying; patience acts at every age. With low patience, a weak bequest motive gives old people the right wealth but too little saving overall, and a strong one stands in for the missing patience, with old people accumulating to the end of life. With the pair above, long-run bequests are 6.1% of GDP. In the tuning, lowering the weight from 4.8 to 3.8 moved the ratio from 1.10 to 1.05 (1.02 with pensions by cohort); reaching 0.98 would need a weight near 2, a weaker motive than the biases below suggest, so the weight stops at 3.8, inside the band.

The long-run firm return on capital is 7.9%, above the 3.5% world rate, so foreign capital stays positive. The domestic owners' return is higher, 13.4% in 2025 and 12.8% in the long run, because OG-Core's return to owners includes the public-capital rent and domestic owners keep what foreign-owned capital earns above the world rate, so patience is conditional on that return ({ref}`Chap_FirmCalib`).

The data on old-age wealth have known biases: the NTA credits household asset income to the household head, widowhood concentrates it on surviving spouses, farms and businesses pass to children before death, and the model has no difference in mortality by wealth at 75 and over; old-age hours at OG-Core's bound (below) also add labor income the old do not have. Several of these push the true bequest weight up, which is why the result is reported as a band (0.74–1.22).

Patience is tuned to today rather than to the steady state because the data describe today's population: 14% of adults are 60 or older in 2025, against 43% in the steady state. With the same patience, an aged population holds more wealth relative to GDP: household wealth rises from 1.87 times GDP in 2025 to 1.93 in the steady state, while private capital stays at 1.96 ({ref}`Chap_MacroCalib`).

### Disutility of labor by age

The age profile of the disutility of labor, $\chi^n_s$, sets how much households of each age work. `OG-PHL` calibrates $\chi^n_s$ to Philippine hours, as OG-ETH does.

**The target** is weekly hours worked per person by age (`ogphl/labor.py`). It is per person rather than per worker because the model has no extensive margin: every household of working age supplies some labor, so average labor supply by age corresponds to hours per person in the data, with the non-employed counted at zero. Following OG-USA, labor supply is a share of a 16-hour waking day, seven days a week, so 32 hours a week is $n \approx 0.29$. The target is built in two steps:

- **The level** of each age band is the 2024 Labor Force Survey as published by ILOSTAT: the employment-to-population ratio (five-year bands) times mean weekly hours of the employed (ten-year bands; `scripts/fetch_ilo_hours_by_age.py`).
- **The shape** within and beyond the bands is the April 2016 Labor Force Survey public use file by single age, with the population counting overseas workers, smoothed (a three-year moving average below 25, five-year from 25, and a log-quadratic fit from age 72). Below 25 the shape is moved two years older, fading out by 28, because the K-12 reform (2016–18) kept the young in school longer: with the shift, ILOSTAT's 2024 employment ratios by band are 0.9–1.15 times the 2016 survey's, against 0.6–1.1 without it. Each band's level is ILOSTAT's value times the survey's ratio of the band's true mean to its ILOSTAT-style value, and the scale is interpolated between band midpoints.

The target never goes below 2% of the time endowment (binding from age 86). Philippine hours per person are close to US hours at prime ages (32–33 a week at 30–54) but twice as high over 65 (12 against 6) and lower under 25.

**The fit.** `python -m ogphl.labor` solves the steady state repeatedly; between solves each $\chi^n_s$ is rescaled half way (in logs) toward the exact adjustment to the household's labor first-order condition at fixed consumption and prices, and each solve starts from the previous one (`ogphl/warm_start.py`). It stops when every age from 20 to 79 is within 2% of its target (beyond 80 the survey's samples are small and hours fall below 5 a week), leaving out the ages where $\chi^n_s$ is at OG-Core's upper bound of 10,000. It accepts a file of parameter overrides and an output path, so the fit can be redone at other settings. The fit, with the calibration's other settings:

```{include} tables/hours_fit.md
```

```{figure} ./images/hours_by_age.png
---
height: 300px
name: FigHoursByAgePHL
---
Hours worked per person by age: the Labor Force Survey target, the model's steady state and the model in 2025; open circles mark ages where the disutility of work is at OG-Core's bound. Drawn by `docs/create_doc_figures.py` from the baseline.
```

The weights are about 450–650 at ages 30–54 (higher in the late twenties, where the shift of school leaving lowers hours). At 20–22 and from 74 the weights sit at the bound. The target is still met at 22 and 74 (within 2.5%), but not at the other ages: the model works 65% more than the target at 20 and 28% more at 21, and from 75 about three times the target on average (11.1 hours a week against 3.7). OG-Core's bound is kept. Two limits remain: hours per person mix the decision to work with hours conditional on working, which one intensive margin governs; and $\chi^n_s$ has no lifetime-income dimension in OG-Core, so differences in hours between formal and informal workers cannot be represented.

The fit is in the steady state, where the hours target describes a settled population; in 2025 the model's hours are within about 7% of the target at ages 25–54 and close at 65–69 (17.2 hours against 17.3). The earnings profile uses the same survey's hours ({ref}`Chap_LfEarn`), so hours are not counted twice, once in productivity and again in labor supply.

### Frisch elasticity of labor supply

The Frisch elasticity is $\theta = 0.25$, the meta-analysis value for total hours, corrected for publication bias, in {cite}`ElminejadEtAl:2023`, as in OG-ETH. There is no Philippine estimate; the Bangko Sentral model of {cite}`McNelisEtAl:2009` calibrated, rather than estimated, its value.

## Remittances

Remittances are a first-order part of Philippine household income, so the model calibrates both how large they are and how they are shared out across households. The theory is in the OG-Core chapter "[Remittances](https://pslmodels.github.io/OG-Core/content/theory/households.html#remittances)"; the level, $\alpha_{RM}$, is set in {doc}`macro`.

### Which remittance measure

Bangko Sentral ng Pilipinas (BSP) publishes two series, and they are not interchangeable. *Cash remittances* count only money sent through banks and formal courier services; *personal remittances* is the broader BPM6 concept that also captures in-kind and informal transfers. BSP's own researchers put personal remittances at 8.0–9.0% of GDP since 2017 and cash remittances at 7.0–8.0% {cite}`BayangosLubangco:2025`. The model's $RM$ enters the household budget constraint as income from abroad and the resource constraint as an inflow, so it takes the *personal* measure; BSP's press releases headline a GDP ratio only for the cash series, so quoting it directly would calibrate the model about a point of GDP too low.

### Growth path

OG-Core moves remittances along an exogenous growth path, $g_{RM}$, stated in the model's own growth units. `OG-PHL` holds remittances at a constant share of the baseline's GDP at market prices: `examples/save_remittance_path.py` reads a solved baseline, stores its detrended GDP growth in `ogphl/data/baseline_gdp_growth.csv`, and writes the $g_{RM}$ path that makes remittances grow with it (`update_baseline_demographics.gdp_share_g_RM`); beyond the stored path, remittances keep a constant share of output. In a reform, remittances start from the same share of the reform's output, follow the baseline's growth rates through 2035, and then move toward the same long-run share of the reform's output. In the baseline remittances stay between 8.07% and 8.12% of GDP, against 8.12%.

### Distribution across households

`eta_RM` allocates aggregate remittances across ages and lifetime-income groups. The split across groups is from the PSA's Family Income and Expenditure Survey 2023 public use file: cash receipts from abroad, with people ranked by per-capita family income counting half of the remittances received, and shares measured at the exact group boundaries with person weights:

| Group (lifetime income) | 0–25% | 25–50% | 50–70% | 70–80% | 80–90% | 90–99% | 99–100% |
|---|---|---|---|---|---|---|---|
| Share of remittance value | 6.6% | 14.1% | 18.5% | 12.7% | 18.4% | 24.8% | 4.9% |

Counting half the remittances is a middle course between two biases: counting all of them ranks recipients too high (the transfer itself lifts them up the distribution), and counting none ranks them too low (the migrant, often the main earner, is not a household member). The two bounds give 3/9/15/12/19/34/9% and 28/18/17/10/12/13/2%. The FIES 2000–06 split in {cite}`AngSugiyartoJha:2009` is more concentrated (top quintile 72%); on that paper's method FIES 2023 gives the top quintile 52%. The survey's cash receipts from abroad, weighted to the population, add up to only about 37% of BSP's personal remittances (computed from the FIES 2023 public use file), so the survey is used for the split, not the level.

Within a group, remittances are the same per person at every age. Surveys do record who *receives* remittances by age (the 2018 National Migration Survey: 14% of people aged 20–29 and 21% of those 60 and over), but not who consumes them, and households pool them (60% of people 60 and over live with a child; LSAHP 2018). The allocation is built from each year's population, so each group's share holds as the population ages.
