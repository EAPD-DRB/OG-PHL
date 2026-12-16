(Chap_FirmCalib)=
# Calibration of Firms Parameters

The [OG-Core firm theory documentation](https://pslmodels.github.io/OG-Core/content/theory/firms.html) describes the constant returns to scale, constant elasticity of substitution (CES) production function used by the representative firm in each of the model's $M$ production industries.

## Aggregate Production Function and Capital Accumulation

The production function for industry $m$ is given as:

```{math}
:label: EqFirmsCESprodfun
  \begin{split}
    Y_{m,t} &= F(K_{m,t}, K_{g,m,t}, L_{m,t}) \\
    &\equiv Z_{m,t}\biggl[(\gamma_m)^\frac{1}{\varepsilon_m}(K_{m,t})^\frac{\varepsilon_m-1}{\varepsilon_m} + (\gamma_{g,m})^\frac{1}{\varepsilon_m}(K_{g,m,t})^\frac{\varepsilon_m-1}{\varepsilon_m} + \\
    &\quad\quad\quad\quad\quad(1-\gamma_m-\gamma_{g,m})^\frac{1}{\varepsilon_m}(e^{g_y t}L_{m,t})^\frac{\varepsilon_m-1}{\varepsilon_m}\biggr]^\frac{\varepsilon_m}{\varepsilon_m-1} \quad\forall m,t
  \end{split}
```

This production function has the following parameters:
* $\varepsilon_m$ is the elasticity of substitution between private capital, government capital, and labor in industry $m$.
* $\gamma_m$ is the share of private capital in industry $m$.
* $\gamma_{g,m}$ is the share of government (infrastructure) capital in industry $m$.
* $Z_{m,t}$ is total factor productivity in industry $m$ at time $t$.

`OG-PHL` ships a single-industry calibration ($M=1$), whose parameters are described below, and a multi-industry one ($M=8$, {ref}`Chap_MultiIndustry`).

### Elasticity of substitution

`OG-PHL` uses an elasticity of substitution of $\varepsilon=1.0$, a Cobb-Douglas production function. No Philippine estimate of the capital-labor substitution elasticity is available, and $\varepsilon=1$ is the OG-Core default and the value the sibling country models use.

### Factor shares of output

OG-Core's capital stock is a perpetual-inventory stock of structures and equipment, with no land and no market power, so its capital share is the share of **reproducible** capital: GDP less labor income, taxes on products, rents to land and natural resources and pure profits ({cite}`CaselliFeyrer:2007`; {cite}`MongeNaranjoEtAl:2019`; {cite}`Barkai:2020`), split between private and public capital. Each piece, as a share of GDP at market prices (`ogphl/market_basis.py`):

| Piece | Share of GDP | Share of model output | Source |
|---|---|---|---|
| Labor | 0.450 | 0.486 | compensation of employees 35.5% plus the labor part of self-employed mixed income (households' operating surplus less owner-occupied dwellings, 21.1% of GDP, split by the employees' share of factor income, Cororaton 2002, PIDS DP 2002-01), PSA accounts, 2023: 44.6%; the ILO series gives 44.7%; rounded to 0.45 |
| Rents to land and resources | 0.038 | 0.041 | farm land 1.4% (IFPRI's 2018 social accounting matrix; PSA's palay and corn costs and returns give 0.3%, a floor); urban land about 2.0% across dwellings (2.77% of GDP) and real estate (2.86%), with land half to two-thirds of home values in the BSP Consumer Finance Survey 2021 and 21–43% of prime Makati values; minerals and energy 0.43% (PSA accounts); range 2.5–4.1%. The World Bank's forest rents (0.2% of GDP) are left out: they value wood removals, mostly fuelwood, that measured forestry value added does not contain |
| Pure profits | 0.050 | 0.054 | listed-firm markups of 1.50–1.70 ({cite}`DeLoeckerEeckhout:2018`; Lizares and Bautista 2025), scaled as in {cite}`Barkai:2020` and applied to the corporate part of the economy; range 2–10% |
| Reproducible capital | | 0.419 | the rest |
| of which public, $\gamma_g$ | | 0.120 | {cite}`BomLigthart:2014`, long-run central government |
| of which private, $\gamma$ | | 0.299 | |

Shares of model output are the market-price shares times 1.0798, because the model's output excludes taxes on products ({ref}`Chap_MacroCalib`).

**Public capital.** No Philippine estimate of public capital's output elasticity exists. The statistical evidence is Bom and Ligthart's meta-analysis of 578 estimates from 68 studies: 0.106 on average, and for central-government capital 0.083 in the short run and 0.122 in the long run. `OG-PHL` takes 0.12, the long-run value, the concept closest to the model's long-run paths; earlier versions of the same work give 0.08 to 0.146. The studies are mostly of OECD economies. Part of public investment is assumed not to become capital: 28% (`infra_investment_leakage_rate`), about the midpoint (28.5%) of the two gaps the IMF's Public Investment Management Assessment (mission 2018, published 2019) reports for the Philippines against the most efficient emerging markets, 34% overall and 23% by perceived quality. Those compare infrastructure output with public capital, not spending with the capital it buys, so the 28% is an assumption.

**What OG-Core does with the shares, and what it costs.** OG-Core pays labor $1 - \gamma - \gamma_g = 0.581$ of output, against the 0.486 measured, because it has no land and no profits: rents and profits are paid as wages, the better choice inside OG-Core than counting them as capital, which would raise the return to private capital owners ($r_K$, below) further. Two costs follow. The wage base is about 20% larger than measured, so marginal tax rates on labor are understated ({ref}`Chap_Tax`); and rents and profits are paid by earnings ability, so retirees get none of them. Separately, OG-Core passes public capital's product to the owners of private capital, as measured operating surplus does: the owners' return $r_K$ is the firm's return plus a public-capital rent, $(1-\tau_b)\gamma_g Y/K$, 5.0 points in 2025. The return to private capital is therefore 13.0% in 2025, against a realised real return to foreign investors of about 3.4% and a cost of capital of about 6% ({ref}`Chap_MacroCalib`). Blended with the lower rate on government debt it is 11.6% in 2025, which OG-Core would pay foreign owners too; OG-PHL pays them the 3.5% world rate instead, and domestic owners keep the difference, so their return is 13.4% ({ref}`Chap_MacroCalib`). The firm's own return on capital is 7.9% in 2025 and in the long run.

The multi-industry calibration builds the same shares industry by industry from the 2025 social accounting matrix (labor including the self-employed, rents where they arise, profits in corporate industries; `ogphl/factor_shares.py`), aggregating to the single-industry $\gamma$ ({ref}`Chap_MultiIndustry`).

### Capital stock and depreciation

All capital is valued on one basis: current prices in pesos, as shares of GDP at market prices (`ogphl/capital.py`). The Penn World Table 11 capital detail puts the Philippine capital stock at ₱58.8 trillion in 2023, 2.418 times GDP. (PWT's headline ratio, 3.96, divides a capital stock and an output valued at different PPP price levels, so it is not a ratio of two peso values.) The IMF's Investment and Capital Stock Dataset puts government capital at 19.0% of the total (2019, the latest year), so public capital is 0.460 times GDP and private capital 1.957.

- **Public capital depreciates at 2.1% a year** (`delta_g_annual` = 0.021): public capital is nearly all structures, which PWT depreciates at 2.10% for the Philippines. The ICSD's generic middle-income rate (3.52%) would force private structures to depreciate at an implausible 1.7% for PWT's structures total to add up. Range 2–2.5%.
- **Private capital depreciates at 5.2% a year** (`delta_annual` = 0.052): PWT's depreciation, ₱2.71 trillion in 2023 (11.15% of GDP, 4.61% of the stock), less public capital's (2.1% of 0.460 of GDP), over private capital (1.957 of GDP).
- **Initial public capital** (`initial_Kg_ratio`) is the measured 0.460 of GDP times $1 - 0.28$: 0.331 of GDP, 0.358 of the model's output. OG-Core accumulates public capital as $(1-0.28)$ times public investment, so the starting stock is measured the same way.

In 2025 the model's private capital is 1.96 times GDP against 1.957 in the data, and it stays at 1.96 in the long run.

### Productivity growth

The production function's labor-augmenting technology grows at $g_y = 0.030632$ a year in logs (3.11% compounded), the mean log growth of World Bank GDP per person employed over 2000–2019 ({ref}`Chap_MacroCalib`). $Z$ is 1.
