(Chap_MacroCalib)=
# Calibration of Macroeconomic Parameters

This chapter covers the economy-wide settings: the start year, growth, the conversion to GDP at market prices, the open economy, government debt and spending, the starting wealth of households and the interest rate on government debt. It ends with the calibration dashboard, the model against Philippine data, and the gaps that remain with their causes. `docs/create_doc_tables.py` writes the tables of model results from the packaged parameters and the baseline solved by `examples/run_og_phl.py`; the tables of data inputs give each source.

## Economic Assumptions

### Start year

The model's first period is **2025** (`start_year`), the last year the calibration can observe: the 2025 budget outturn, the 2025 remittance ratio and end-2024 debt all line up with it. The demographic arrays are built for this start year by `ogphl.update_baseline_demographics`.

### Productivity growth

As the rate of labor-augmenting technological change, $g_y$ (`g_y_annual`), we use 0.030632: the mean annual log growth of World Bank GDP per person employed (constant 2021 PPP dollars, `SL.GDP.PCAP.EM.KD`) for the Philippines over 2000–2019, computed by `ogphl.macro_params`. OG-Core grows productivity by $e^{g_y}$ each year, so $g_y$ is entered as a log rate; this is 3.11% a year compounded. The pre-pandemic window avoids COVID-era swings.

The series is output per person employed, not per person, because the model's demographics already generate the rising share of the population at work. With long-run population growth of −0.91% a year (UN projections to 2098), long-run GDP growth is $e^{g_y}(1+g_n) - 1 = 2.17\%$ a year: the steady state describes the long run after the demographic dividend.

### GDP at market prices

Every ratio in this calibration is a share of GDP at market prices, the GDP the Philippine data are published against, and the model is scored on the same basis. OG-Core's output $Y$ is the sum of factor incomes: households pay $(1+\tau^c)$ times the producer price of consumption and the tax goes to the government on top of $Y$. GDP at market prices is therefore $Y$ plus consumption-tax revenue, the standard mapping between a model with consumption taxes and the national accounts ({cite}`Prescott:2004`, following {cite}`MendozaRazinTesar:1994`). Taxes on products (VAT, excises and customs) were 7.39% of market-price GDP in 2023 (OECD), so market-price GDP is $1/(1-0.0739) = 1.0798$ times $Y$ (`ogphl/targets.py`, `MODEL_PER_MARKET_GDP`).

Two things follow. The dashboard divides every model ratio by $Y$ plus the consumption tax before comparing it with the data. And the sourced parameters OG-Core multiplies by its own $Y$ (transfers $\alpha_T$, public investment $\alpha_I$, remittances $\alpha_{RM}$, external debt $\alpha_{D,ext}$, the debt ratios, initial household wealth and initial public capital, the last also net of the share of public investment that does not become capital) are the data share times 1.0798, so each one is the published share of market-price GDP; `python -m ogphl.market_basis` writes them from their sources. Government spending, $\alpha_G$, is tuned to the budget (below) and expressed the same way.

The conversion uses today's consumption-tax share. As the population ages, consumption rises relative to output and consumption-tax collections rise from 7.3% to 8.0% of GDP with the rate fixed, so market-price GDP becomes 1.087 times $Y$ in the steady state. Long-run ratios converted at 1.0798 therefore land slightly below their targets: debt settles at 52.9% of GDP against the 53.2% anchor.

## Open Economy Parameters

### Government debt contracted abroad

The Bureau of the Treasury splits national-government debt by where it was contracted: domestic debt is peso government securities sold at home, and external debt is loans from foreign lenders and bonds issued abroad. At the end of 2024 external debt was ₱5,120.9 billion, 19.4% of GDP ([BTr Debt Indicators, December 2025](https://www.treasury.gov.ph/wp-content/uploads/2026/03/Debt-Indicator-December-2025-wDS_2.25.2026-1.pdf)). By creditor it is half bonds (US dollar, euro, yen and peso global bonds), 38.5% multilateral loans (World Bank, ADB, AIIB) and 11.0% bilateral loans (mostly JICA); by currency, 78% US dollars, 10% yen and 10% euro.

OG-Core models this debt with `alpha_D_ext` and `r_D_ext_annual` (PSLmodels/OG-Core#1279, included in the OG-Core build `OG-PHL` pins but not yet in a release): a stock held only by foreigners, paying its own interest rate, outside the domestic bond market and households' portfolio. It enters the government budget, the spending rule and the resource constraint.

- **Stock.** `alpha_D_ext` is a path: 19.36% of GDP at the end of 2024, then the national government's external debt in the Budget of Expenditures and Sources of Financing (BESF) FY2027, Table D.3 (₱5,591.6 billion, ₱6,536.5 billion and ₱7,197.5 billion at the ends of 2025 to 2027) over the DBCC's nominal GDP (National Budget Memorandum No. 158): 19.96%, 21.46% and 21.66%, held at 21.66% after 2027.
- **Rate.** `r_D_ext_annual` is 2.44% real, in units of the model's output. The Treasury's effective rate on external debt (interest paid over the average stock) was 4.60% in 2024 and 4.28% in 2025, 4.44% on average, in foreign-currency terms (Treasury data as reported by BusinessWorld and the Manila Bulletin). The real cost in pesos is that rate plus expected peso depreciation less Philippine inflation; with the real exchange rate held constant, depreciation is the inflation gap, so the real rate is the foreign-currency rate less foreign inflation, 2% for each currency's central bank. The rate includes concessional loans; new dollar bonds cost about 3–3.5% real, so the range is 2–3.5%.

The stock is a path set outside the model, so in a reform all additional borrowing is market debt, and its rate does not respond to debt (the debt premium below applies to $r_{gov}$). Exchange-rate valuation effects are not modelled.

### Foreign holding of government debt in the initial period

OG-Core's foreign-held debt $D^f$ is the part of market debt, peso government securities, held by non-residents; debt the government contracts abroad is modelled separately (above). Non-residents held 4.2% of the national government's peso securities at the end of 2024 (Bureau of the Treasury investor profile, in ADB, *Asia Bond Monitor*, March 2026, [Philippines market summary](https://asianbondsonline.adb.org/philippines/market_summary/ph_market_summary_202603.pdf)). Model market debt is consolidated general-government debt (below), which nets out the government's holdings of its own securities, so we set `initial_foreign_debt_ratio` to 4.2% of national-government peso debt over general-government market debt: 0.0503.

### Foreign purchases of newly issued debt

$\zeta_D$ is the share of new market debt bought by non-residents. Non-residents held 4.8% of national-government peso securities at the end of 2025 (same source); on the same consolidated basis, $\zeta_D$ is 0.0575.

### Foreign holdings of excess capital

$\zeta_K$ governs the share of the gap between domestically supplied capital and the capital demanded at the world interest rate that foreign investors fill. It is a marginal fill share, not a measured quantity, so it is set by the level it produces: $\zeta_K = 0.117$ puts the foreign-owned share of private capital in 2025 at the data's 21.3%: the foreign claims that finance private firms' capital at the end of 2024 (inward direct investment, equity US\$59.8 billion and intercompany debt US\$69.5 billion; portfolio equity, US\$37.6 billion; non-bank private loans and debt securities, US\$23.0 billion; Bangko Sentral ng Pilipinas International Investment Position as reported to the IMF), converted at the end-2024 rate of ₱58.014 per dollar, over private capital at its 2023 share of 2024 GDP (`ogphl/capital.py`; the series are in `ogphl/data/imf_external_PHL.csv`). Banks' foreign borrowing (US\$19.2 billion) is left out, because it funds government bonds and household credit as well as firms' capital. The share is gross, not net of residents' foreign assets, because household wealth in OG-Core holds only domestic capital and debt. The model gives 21.3%. The foreign share rises to about 23.5% by 2030 and stays there into the 2040s, then falls to 16.7% in the steady state, where an aged population owns more of the capital itself.

### World interest rate

`world_int_rate_annual` is 3.5%: the real return foreign owners earn on the capital they own in the Philippines. OG-PHL sets `foreign_capital_paid_world_rate`, so this is both the rate at which foreign capital is supplied and what it is paid ({ref}`Chap_FirmCalib`); the households' pooled return, which includes the rent on public capital, is not paid abroad.

The evidence is realised income on exactly the claims behind the foreign-owned share of capital (direct investment, equity and intercompany debt; portfolio equity; non-bank private loans and bonds), from the IMF's balance of payments and investment position, with US inflation taken off the interest part. The real return was 3.1% in 2023, 3.4% in 2024 and 3.7% in 2025. Interest on non-bank private debt is not published separately and is estimated from the stock and the average rate on other external debt; the World Bank's debt statistics give about 0.2 points more. Direct investment alone earned 3.9–4.2%. The expected return, a cost of capital of about 6% real, is an upper bound: it includes a risk premium these claims have not earned. The range is 3.2–3.8%.

### Remittances as a share of GDP

$\alpha_{RM,1}$ and $\alpha_{RM,T}$ are both 8.12% of GDP at market prices (0.08768 of the model's $Y$). The level is *personal* remittances, the BPM6 measure of household income from abroad, which is the concept the model's $RM$ represents: BSP reports 2025 personal remittances of US\$39.62 billion and cash remittances of US\$35.63 billion, the latter 7.3% of GDP, so personal remittances are $0.073 \times 39.62/35.63 = 8.12\%$, inside the 8.0–9.0% band BSP research reports since 2017 {cite}`BayangosLubangco:2025`. The growth path $g_{RM}$ holds remittances at a constant share of the baseline's GDP (see {doc}`households`); in the baseline they stay between 8.07% and 8.12% of GDP.

### Payments abroad

Foreign-owned capital is 42% of GDP in 2025. By default OG-Core pays it the households' pooled return on capital and government debt, 11.6% in 2025 at this calibration: the firm's return on capital (7.9%) plus a rent on public capital (5.0 points; {ref}`Chap_FirmCalib`), blended with the lower rate on government debt. That would send 5.5% of GDP abroad, twice the data. OG-PHL instead sets `foreign_capital_paid_world_rate` (PSLmodels/OG-Core#1279, in the OG-Core build `OG-PHL` pins): foreign owners are paid the 3.5% world rate, close to what they earn in the data (above), and domestic owners keep the rest. Peso government debt held abroad is paid the domestic owners' return (13.4% in 2025, below), and external government debt its own rate.

```{include} tables/payments_abroad.md
```

```{figure} ./images/payments_abroad.png
---
height: 300px
name: FigPaymentsAbroadPHL
---
Payments abroad in 2025, model and data, and what the model would pay without the world-rate option. Drawn by `docs/create_doc_figures.py` from the baseline.
```

The model pays 2.2% of GDP abroad in 2025 against 2.8% in the data. The data are in current prices, so their interest includes compensation for inflation, about 0.75% of GDP on the foreign-owned claims and on government debt; without it they are about 2.0%. On foreign-owned capital alone the model pays 1.46% of GDP and the data, in real terms, about 1.4%. Peso government debt held abroad is paid the domestic owners' return, 13.4% in 2025, so the model pays it 0.23% of GDP, more than it earns.

Household consumption is 78.7% of GDP in 2025 against 76.4% in the data, net exports −10.9% against −13.7%, and the current account −4.9% against −3.5% (World Bank, 2025). Part of the gap is government consumption, which is net of non-tax revenue in the model (below), and the model has no foreign assets owned by Filipinos, so it receives no investment income from abroad.

## Government Debt, Spending and Transfers

### Government debt

OG-Core has one government and no government assets. Its revenue targets are general government (national government, local governments and the social security institutions: GSIS, SSS and PhilHealth), so its debt is general-government debt too, consolidated: debt one part of government holds on another is netted out. General-government debt was 53.9% of GDP at the end of 2024 (FY2026 Fiscal Risks Statement, para. 53): national-government gross debt of 60.7%, less 2.8 points the national government holds on itself (the Bureau of the Treasury's sinking fund) and 4.9 points held by GSIS, SSS and PhilHealth, plus local governments' debt of 0.9 points. All the netting is peso market debt, so market debt starts at 34.5% of GDP and external debt at 19.4%. `initial_debt_ratio` is the market part, 0.3729 of the model's $Y$ (`ogphl/capital.py`).

**The anchor.** The government's anchor is national-government debt below 60% of GDP (Medium-Term Fiscal Framework, midterm update 2025). The framework's footnote describes 60% as a threshold for general-government debt, the international benchmark, but the target the government sets and reports is national-government debt, so the calibration converts it to consolidated terms. In consolidated terms that is 60% less the 2.8 and 4.9 points held inside government plus local debt of 0.9: 53.2% of GDP (`market_basis.DEBT_ANCHOR`). As the social security funds draw down their reserves with ageing, the gap may narrow toward about 3 points, which would put the consolidated anchor at 56–57%, the range for sensitivity analysis. `debt_ratio_ss` is the market part, 53.2% less the external debt held after 2027 (21.66%): 31.54% of GDP, 0.3406 of the model's $Y$.

### Aggregate transfers

Cash transfers to households are 1.57% of GDP in 2024, built programme by programme (`ogphl/transfers.py`): social assistance of 0.89% (DSWD obligations for 4Ps less its administration, the social pension, AICS, AKAP and livelihood grants, food credits; DOLE's TUPAD; DOTr fuel subsidies) and contributory benefits other than old-age pensions of 0.68% (SSS survivor, disability, maternity, sickness, funeral and unemployment benefits, 0.41%, audited; GSIS benefits other than old-age pensions, about 0.23%; veterans' pensions, 0.04%). Old-age pensions are modelled separately ({ref}`Chap_GovCalib`); transfers to local governments and enterprises are not household income. Each benefit per eligible person is held relative to GDP per adult, so $\alpha_T$ is a path that rises from 1.57% to about 1.9% of GDP as the eligible population grows (0.01695 to 0.02054 of the model's $Y$). The split across ages and groups is in {ref}`Chap_GovCalib`.

### Government expenditures

Government consumption, $\alpha_G$, is not set to an observed spending share. It is set, year by year, to the residual of the budget at a path for the primary balance: the 2025 outturn, the government's programme for 2026–2030 and a phase-in to the budget rule for 2031–2035, given the model's revenue, transfers, pensions and public investment in each year. From 2036 (`tG1` = 11) OG-Core's budget rule takes over: each year it closes `rho_G` = 0.1 of the gap between market debt and its anchor (OG-Core's default).

**The programme.** The primary balance is the national government's deficit less interest, from the Budget of Expenditures and Sources of Financing (BESF) FY2027, Table A.2 (2025 actual, 2026–2029 programme), and for 2030 from the 193rd DBCC meeting (National Budget Memorandum No. 158), with the DBCC's nominal GDP:

| Year | Deficit, ₱ billion | Interest, ₱ billion | GDP, ₱ billion | National primary balance, % of GDP | Adjustment | Model target |
|---|---|---|---|---|---|---|
| 2025 (actual) | 1,576.8 | 864.1 | 28,009.9 | −2.54 | +0.04 | −2.51 |
| 2026 | 1,658.9 | 995.6 | 30,454.7 | −2.18 | +0.21 | −1.97 |
| 2027 | 1,694.9 | 1,114.3 | 33,233.9 | −1.75 | +0.24 | −1.51 |
| 2028 | 1,722.1 | 1,237.0 | 35,877.4 | −1.35 | +0.15 | −1.20 |
| 2029 | 1,620.6 | 1,377.5 | 38,586.1 | −0.63 | +0.14 | −0.49 |
| 2030 | 1,458.4 | (estimate) | 41,669.3 | +0.07 | +0.17 | +0.24 |

Figures may not add because of rounding. The 2030 deficit is the DBCC's 3.5% of GDP; 2030 interest is not published, so it is held at its 2029 share of GDP, an estimate. Because the model has no government assets, the general government's balance adds the rest of government's net purchases of national-government debt (the sinking fund and the social security institutions hold 6.8% of GDP of it, net of local-government debt) less the interest it earns on it, $0.068 \times$ (nominal GDP growth $-$ the national government's effective interest rate on its debt, interest over the previous year's debt): the adjustment column. The IMF's general-government primary balance is higher than the national government's mainly because it counts the surpluses of the social security institutions, most of which they invest in assets other than government debt; the model has no government assets, so only their purchases of government debt reduce its consolidated debt, which is what the adjustment captures. For reference, the IMF's general-government primary balance was −2.1% of GDP in 2023 and −1.9% in 2024 (Country Report 25/333, Table 3), against national-government balances of −3.63% (a deficit of ₱1,512.1 billion less interest of ₱628.3 billion; BESF FY2025, Table A.2) and −2.81% (BESF FY2026, Table A.2). The path is in `ogphl/data/fiscal_program_PHL.csv`.

**The phase-in, 2031–2035.** The programme ends in 2030 with a primary surplus. In these years the interest rate on debt is well below growth, so holding debt at the anchor needs a primary deficit, and switching straight to the budget rule would make government consumption jump in 2031. The baseline therefore assumes the government eases off consolidation gradually once its programme ends: the primary balance moves in equal steps of about 0.28 points of GDP a year from the programme's 2030 surplus toward −1.41% in 2036, the balance the budget rule set when it took over in the tuned baseline; in the final run the rule opens at −1.44%. This phase-in is an assumption of the baseline, not published policy. The rule starts in 2036 (`tG1` = 11).

```{include} tables/fiscal_programme.md
```

The model reproduces the target in every year. Government consumption falls from 12.0% of GDP in 2025 to 9.4% in 2030 as the programme consolidates, rises to 10.8% in 2036 over the phase-in, and then follows the rule. Debt rises to 55.5% of GDP in 2026, falls to 49.8% in 2036 and returns slowly to the anchor, slightly above it around 2080 (53.5%), before settling at 52.9% in the steady state, because real GDP grows faster than the real interest rate on debt for several decades: in the 2030s growth is 4.3–5.0% a year and the rate 2.6–2.8%, so the debt ratio falls by about 1 point a year at a balanced primary budget.

**Netting.** Non-tax revenue (Treasury income from government capital, fees and charges), the documentary stamp tax and miscellaneous taxes (the last two 0.86% of GDP) are not model taxes; they are netted against spending, so model government consumption is net of them. That is the main reason it is below the national accounts' 15.1% of GDP (World Bank, 2025).

**The long run.** With tax rates held at today's collections, a mature pension system in an aged population squeezes the rest of the budget: pensions rise from 1.6% of GDP to 7.5%, and in the steady state the budget rule sets government consumption at 4.5% of GDP, against 12.0% in 2025. This is the model's answer to "current tax and pension policy, maintained in the long-run population", not a fitting error.

### Initial household wealth

Household wealth at the start is anchored to data with `initial_wealth_ratio`, the ratio of initial aggregate household wealth to initial-period GDP (OG-Core 0.22.0 and later). In OG-Core households own the domestically owned private capital and the market debt held at home, $B(0) = K_d(0) + D_d(0)$, so the anchor is built the same way, each piece from its source (`ogphl/capital.py`):

| Piece | Value, times GDP | Source |
|---|---|---|
| All capital, current pesos | 2.418 | Penn World Table 11, capital detail, 2023 |
| less public capital | −0.460 | IMF Investment and Capital Stock Dataset, government share 19.0% (2019) |
| Private capital | 1.957 | |
| × domestically owned share | × 0.787 | foreign-owned share 21.3% (above) |
| + market debt held at home | + 0.328 | general-government market debt 34.5% × (1 − 0.050) |
| **Household wealth, 2025** | **1.869** | 2.018 of the model's $Y$ |

Household net-worth estimates that value land and dwellings at market prices would be higher; OG-Core has no land.

**How the initial wealth is spread across ages.** OG-Core also needs how that wealth is divided across ages and lifetime-income groups, `initial_hhwealth_dist`. `ogphl/initial_wealth.py` takes it from the BSP Consumer Finance Survey 2021, the one Philippine survey of household wealth. It has no table of wealth by age, but two of its tables give mean net worth by the age of the household's decision maker (Appendix Tables VII.D-2 and VII.D-3), and spread over everyone of that age, net worth per person relative to the mean for adults is about 0.13 at 21–24, 0.75 at 25–44, 1.4 at 45–64 and 1.7 at 65 and over. Who counts as owning a household's wealth is the main uncertainty: crediting it to the registered head, often the elderly owner of the home, raises 65 and over to about 2.2. Wealth at single ages is the smoothest curve with those band averages, with people 75 and over holding on average what people 65–74 hold, as in the National Transfer Accounts and home ownership by age (LSAHP 2018). The NTA's private asset income by age would put people 65 and over at 2.4–3.6 times the adult mean, but it measures income, and older people earn more on what they own (land rents, family businesses). Each age is split across groups by the model's own steady-state pattern; the survey's split by current income (0.75, 0.88 and 1.41 times the mean for the bottom 30, middle 40 and top 30 percent) is close to it.

```{figure} ./images/wealth_by_age.png
---
height: 300px
name: FigWealthByAgePHL
---
Starting wealth per person by age, relative to the adult mean, against the Consumer Finance Survey's age bands (scaled up about 5% so the adult mean is one, as in the model's start) and the NTA's asset income by age. Drawn by `docs/create_doc_figures.py` from the packaged parameters.
```

### The transition path

```{include} tables/transition.md
```

```{figure} ./images/macro_paths.png
---
height: 480px
name: FigMacroPathsPHL
---
The baseline's main macro paths, 2025–2075, with the 2025 data as open circles. Drawn by `docs/create_doc_figures.py` from the baseline.
```

Investment rises from 20.3% of GDP in 2025 to 23.2% in 2030, as private investment rises with the young workforce, from 15.8% to 19.5% (public investment falls with the programme, from 4.5% to 3.8%), then falls slowly as the population ages; the foreign share of capital rises to about 23.5% and holds there into the 2040s, then falls; household wealth relative to GDP dips to 1.69 around 2040 and then rises to 1.93 in the steady state. The owners' return $r_p$ is well above the firm's return because it includes the public-capital rent and what domestic owners keep from foreign-owned capital above the world rate ({ref}`Chap_FirmCalib`).

### Fiscal paths against actuals and the programme

```{figure} ./images/fiscal_paths_vs_program.png
---
height: 500px
name: FigFiscalPathsPHL
---
Baseline transition paths, as shares of GDP at market prices, against the data in `ogphl/data/fiscal_program_PHL.csv`; drawn by `scripts/plot_fiscal_paths.py`. **Debt:** consolidated general government, 53.9% at end-2024 (FY2026 Fiscal Risks Statement); the model starts at 53.9%, peaks at 55.5% in 2026, falls to 49.8% in 2036 and returns slowly toward the 53.2% anchor. **Primary balance:** the programme for 2025 (actual) to 2030 (BESF FY2027, 193rd DBCC, plus the rest-of-government adjustment), then the baseline's phase-in to the budget rule for 2031–2035; the 2023–24 points are the IMF's general-government balance (Country Report 25/333, Table 3), shown for reference only. **Tax revenue:** the model's taxes against the 2023 OECD total of the taxes the model carries (17.0% of GDP); non-tax revenue, the documentary stamp tax and miscellaneous taxes are netted against spending. With rates fixed, collections rise as the population ages. **Public investment:** the BESF FY2027 infrastructure programme less subsidies and equity to government corporations, 4.45% of GDP in 2025 falling to 3.75% in 2029, held after.
```

### Interest rate on government debt

In OG-Core the government pays

$$r_{gov,t} = \max\Big(r_{gov,scale,t} \cdot r_t - r_{gov,shift,t} + r_{gov,DY} \cdot \tfrac{D_t}{Y_t} + r_{gov,DY2} \cdot \big(\tfrac{D_t}{Y_t}\big)^2,\; r_{gov,floor}\Big)$$

on its whole stock of market (domestic) debt each year, so $r_{gov,t}$ is an *average effective* rate, and its data counterpart is interest paid over the average debt stock. Debt contracted abroad pays its own rate (open-economy section above).

**Slope: zero.** OG-PHL sets $r_{gov,scale} = 0$: the government's rate does not track the model's return on capital. This is an assumption, not an estimate. Government paper has captive domestic buyers (banks' liquidity holdings, GSIS and SSS), and the return on capital is partly tied to the world rate. OG-USA makes the same choice. Other OG-Core country models (OG-ZAF, OG-IDN, OG-BRA, OG-ETH) use 0.245, a straight line fitted through the cross-country curve of corporate on sovereign dollar bond yields in Li, Magud, Werner and Witte (2021, [IMF WP/21/155](https://www.imf.org/en/Publications/WP/Issues/2021/06/04/The-Long-Run-Impact-of-Sovereign-Yields-on-Corporate-Yields-in-Emerging-Markets-50224)) and inverted. That number is not an estimate of how the government's rate moves with the return on capital: its value depends on the range of yields the line is fitted over, it reverses the paper's direction (sovereign yields driving corporate yields), and it mixes nominal dollar yields with the model's real return. A slope of 1 (full arbitrage, the shift refitted) is the sensitivity case.

**Level: a path from the government's own debt data.** The nominal effective rate on domestic debt follows a rollover: each year a share $s$ of the stock is repriced at the 364-day Treasury bill rate plus a term premium,

$$i_t = (1 - s)\, i_{t-1} + s\, (\text{bill}_t + \text{premium}),$$

and the real rate divides by the GDP deflator, since debt relative to GDP moves with nominal GDP: $(1 + i_t)/(1 + \pi_t) - 1$.

| Input | Value | Source |
|---|---|---|
| Effective rate, 2025 | 5.51% | Domestic interest ₱634.8bn over average domestic debt (BESF 2027 Tables B.17, D.3, actual) |
| Share repriced a year, $s$ | 0.22 | New bonds plus the T-bill stock over the average stock: 21.9% (2026), 24.6% (2027), BESF 2027 Table D.4; consistent with an average time to maturity of 7.4 years (Medium-Term Debt Management Strategy) plus net new borrowing |
| 364-day bill rate | 5.5% (2026-27), 4.5% from 2028 | DBCC assumptions, 193rd meeting (National Budget Memorandum No. 158), midpoints |
| Term premium | 1.3 points | 2015-25 average gap of the effective domestic rate over the 364-day bill (DBCC Fiscal Statistics Handbook, tables G-I); 1.1-1.3 backed out of the rollover |
| GDP deflator | 1.43% (2025, actual), 5.05% (2026), 3.65% (2027), then 3% | PSA for 2025; Fiscal Statistics Handbook projections for 2026–27; then the BSP inflation target |

The rule reproduces the budget's implied effective domestic rates for 2026 and 2027 (5.85% and 5.91%) within about 0.1 point. The real rate is 4.0% in 2025, 0.7% in 2026 (when the oil shock lifts the deflator), 2.3% in 2027 and 2.9% in 2028, and settles at about 2.7%. The long run agrees with two independent checks: the 2010-25 historical mean real effective rate against the deflator (2.8%) and real new-issue rates (2.8%). `r_gov_shift` is this path, net of the debt premium at the starting debt (below).

Sensitivities: the term premium $\pm 0.5$ points (long run 2.2–3.2%); the upper end of the DBCC bill range (+0.3 to 0.45 points); a 2026 deflator at mid-range growth (1.2% real in 2026).

With the long-run rate above steady-state growth ($g \approx 2.2\%$), the debt-stabilizing primary balance is a small surplus, 0.2% of GDP in the solved steady state (debt 52.9%); along the transition, growth stays well above the rate for decades.

**Debt premium.** The $r_{gov,DY}$ and $r_{gov,DY2}$ terms let the government's rate rise with debt, the risk channel a debt-financed reform would otherwise miss. In terms of $d_t$, all government debt (market and external) as a share of GDP at market prices, the premium is $a\, d_t + 0.04\, d_t^2$, with $a$ set so it rises 3 basis points per point of debt at the 53.2% anchor. Jaramillo and Weber ([2012, IMF WP/12/198](https://www.imf.org/external/pubs/ft/wp/2012/wp12198.pdf)) find about 4 basis points on local 10-year yields, and 6 when global risk aversion is high; the model's value is set lower because OG-Core reprices the whole debt stock at once, while the evidence is on new issues. OG-Core measures debt against its own output, $D_t/Y_t = 1.0798\, d_t$, so the packaged terms are $r_{gov,DY} = a/1.0798$ and $r_{gov,DY2} = 0.04/1.0798^2$. The shift nets the premium at the starting debt, so the premium moves $r_{gov,t}$ only as debt moves away from today's level: about +0.4 points for a reform that adds 12 points of debt, such as the example's move to 65% of GDP.

## Validation: the calibration dashboard

Most parameters are only weakly identified on their own, so the real test is whether the economy they jointly produce resembles the Philippines. The tables compare the packaged calibration, solved by `examples/run_og_phl.py`, with Philippine data, every ratio to GDP at market prices. `ogphl/targets.py` holds each target and its source, and `examples/tune_ss.py` prints the same rows (with `--tpi` for 2025).

**2025, where the calibration is set.** The data describe the Philippines today, whose population is far younger than the steady state's, so the settings that match observed quantities are scored in 2025, the first year of the transition: the six tax settings against 2023 collections, transfers, the pension phase-in against today's pensions, government consumption year by year against the programme's primary balance, patience against average private investment over 2025–29 (together with the bequest weight; {ref}`Chap_HouseholdCalib`) and $\zeta_K$ against the foreign share of capital.

```{include} tables/dashboard_2025.md
```

```{figure} ./images/fit_2025.png
---
height: 330px
name: FigFit2025PHL
---
The 2025 targets: the model as a percentage of the data, with both values at right. Drawn by `docs/create_doc_figures.py` from the baseline.
```

**2025, other moments.** Debt, the interest rate on it and remittances are data inputs the model reproduces. Payments abroad, consumption, net exports and the current account are discussed under payments abroad above; government consumption is net of non-tax revenue, and total investment is below the data in 2025 because private investment starts low and rises over 2025–29 (its average is the target).

```{include} tables/checks_2025.md
```

**The long run.** The settings that describe the long run are scored in the steady state: the mature pension system (today's 1.58% of GDP times 4.79, the rise in covered retirees per covered worker), the debt anchor, public investment held at its last programme year, remittances, and the bequest weight's target (wealth at 75 and over relative to 65–74 within a cohort; {ref}`Chap_HouseholdCalib`). The long-run real rate on government debt is a check on the data path, not a setting.

```{include} tables/dashboard_ss.md
```

**Outcomes, long run and 2025.** With rates fixed at 2025 collections, revenue moves with the tax bases as the population ages: consumption taxes rise from 7.3% to 8.0% of GDP. Government consumption is the budget's residual (see the long-run discussion above).

```{include} tables/outcomes_ss.md
```

Hours worked by age are scored in {ref}`Chap_HouseholdCalib`: the model is within 2.5% of the target at every age from 22 to 73.

**Gaps that remain, and why.**

- *Household consumption, net exports and the current account*: government consumption is net of non-tax revenue, and the model has no foreign assets owned by Filipinos (payments abroad, above).
- *Peso government debt held abroad* is paid the domestic owners' return, more than it earns (payments abroad, above).
- *The return to domestic owners*: 13.4% in 2025, the firm's return (7.9%) plus the public-capital rent, blended with government debt, plus what they keep from foreign-owned capital above the world rate. OG-Core's return to owners includes the public-capital rent ({ref}`Chap_FirmCalib`).
- *Long-run debt 52.9% against the 53.2% anchor*: long-run ratios are converted at today's consumption-tax share (above).
- *Hours at 20 and 21 and from 75*: the disutility of work is at OG-Core's upper bound there ({ref}`Chap_HouseholdCalib`).
- *Smaller long-run gaps*: public investment (3.73% against 3.75%) and remittances (8.07% against 8.12%), from the conversion of long-run ratios at today's consumption-tax share (above); mature pensions (7.46% against 7.57%), about half from that conversion and half because the benefit scale, set before this retune, now pays slightly less; and the old-age wealth ratio (1.05 against 0.98).

**Resource constraint and solution.** The baseline transition's resource-constraint error is below $10^{-6}$ of output in every period but the last, where it is $1.6 \times 10^{-5}$, within OG-Core's tolerance (`RC_TPI` = $10^{-4}$); the largest error in the households' saving conditions is $3 \times 10^{-12}$.
