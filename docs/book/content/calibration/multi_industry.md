(Chap_MultiIndustry)=
# Multi-Industry Calibration

`OG-PHL` ships a multi-industry version alongside the single-industry model: eight industries and six consumption goods, built from the IFPRI 2023 social accounting matrix for the Philippines ({cite}`IFPRI:2025`) brought to PSA's 2025 national accounts. It is an overlay, `ogphl/ogphl_multi_industry_parameters.json`, loaded on top of the packaged parameters: everything economy-wide (demographics, earnings, preferences, taxes, the fiscal path, the foreign accounts) is the single model's, except the foreign-capital setting `zeta_K` (below), and the overlay holds only that and what varies by industry or good.

```
python examples/run_og_phl_multi_industry.py   # baseline and reform
python -m ogphl.input_output                   # rebuild the overlay
```

The overlay needs OG-Core's multi-industry features: government consumption, infrastructure and private capital supplied by several industries, foreign trade by industry, and import shares by consumption good (open pull requests on `PSLmodels/OG-Core`, in the build OG-PHL pins).

## Industries and goods

| Industry | Table activities | Why it is separate |
|---|---|---|
| Agriculture | crops, livestock, forestry, fishing | a large employer; food |
| Electronics and machinery | machinery and equipment (`amach`) | a third of exports, import-intensive |
| Other manufacturing and mining | food processing, beverages, textiles, wood, chemicals and petroleum, minerals, metals, other; mining | mining is 1% of GDP |
| Electricity | electricity, gas and steam (`aelec`) | coupling with CLEWs (below); steam is 2% of it |
| Trade, transport and hotels | trade, transport, accommodation and food | |
| Business services | business services (`absrv`), the IT-BPM industry | a third of exports, labour-intensive |
| Other services | finance, real estate, communication, public administration, education, health, other services, water and waste | water is 0.6% of GDP |
| Construction | construction | two-thirds of investment spending |

Goods: Food, Electricity, Fuels, Other non-durables, Durables and Services. Electricity is its own good. Fuels are the household purchases of LPG, kerosene and motor fuels: 26% of their purchases of chemicals and petroleum products, from PSA's CPI weights (household budget shares of LPG 1.27%, kerosene 0.04%, gasoline 1.77%, diesel 0.60% and lubricants 0.02%, against 14.3% for chemicals and petroleum in the table). Water is in Services.

**Coupling with CLEWs.** The OG-CLEWS link (MUIOGO) needs electricity as one industry holding only the table's electricity account, and one good holding only electricity; `ogphl/constants.py` holds the two maps, where the link reads them. It reads each industry's electricity costs from the package's social accounting matrix, so the package ships the rebalanced 2025 table (`ogphl/data/SAM_PHL_2025.csv`) with the electricity sales below. CLEWs prices electricity generation, while the industry covers the whole chain to retail, including transmission and distribution.

**Which industry is last.** With the features above, the last industry in OG-Core's order no longer supplies investment or the foreign balance, and the capital good, not the last industry, is the numeraire. The same steady state, solved with construction last and with other services last (foreign capital switched off, below), is the same to within $10^{-11}$ in every variable. With foreign capital on, the result no longer depends on the order either: OG-Core values the capital demanded at the world interest rate at the wage at which the capital good, made by several industries, costs one, not at the last industry's wage (the OG-Core build pinned here).

## Data

| File in `ogphl/data` | Source | Used for |
|---|---|---|
| `IFPRI_PHL_2023_social_accounting_matrix.csv` | IFPRI 2023 social accounting matrix ({cite}`IFPRI:2025`; data paper {cite}`IFPRI:2025paper`), CC BY 4.0 | what each industry buys and sells, household spending, wages and profits |
| `psa_gva_by_industry.csv`, `psa_gdp_by_expenditure.csv` | PSA OpenStat, national accounts, current prices, 2023–2025 (`scripts/fetch_psa_national_accounts.py`) | industry sizes and the split of GDP in 2025 |
| `ilo_status_by_industry_PHL_2025.csv` | ILOSTAT, Labour Force Survey 2025 (`scripts/fetch_ilo_status_by_industry.py`) | self-employed per employee in each industry |
| Figures in `ogphl/input_output.py` | DOE electricity sales by customer class, 2023–2024; Meralco average retail rates, Sustainability Report 2024; PSA CPI weights (2018-based) | electricity sales; the fuels share |
| `SAM_PHL_2025.csv` | written by the builder | the rebalanced table, read by the OG-CLEWS link |

## Bringing the table to 2025

The 2023 table matches PSA's 2023 accounts for most industries, exports and imports, but it counts taxes on products twice: its factor incomes already equal PSA's GDP, which includes them, and it adds ₱1.9 trillion of product taxes on top, so its GDP is 7.6% too high, the excess in household consumption. Within services, finance is about 6 points of GDP smaller than in PSA's accounts, and real estate and business services about 3 points larger each.

The builder adjusts the table to 2025 as little as it can, each industry keeping its pattern of costs and sales as far as the totals allow, so that it matches:

- value added by industry from PSA's 2025 accounts, at PSA's detail (crops, livestock, the manufacturing divisions, electricity and steam apart from water and waste), scaled to GDP less taxes on products;
- household consumption, government consumption, fixed investment, exports and imports from PSA's 2025 expenditure accounts, with the table's pattern of inventory changes at PSA's total;
- taxes on products at the single model's 7.39% of GDP ({ref}`Chap_Tax`);
- electricity sales from the utilities, below.

**Electricity.** The table books ₱634 billion of household electricity in 2023, 3.4% of household consumption, and no tax on it. DOE's residential sales (41,205 GWh in 2024, the latest) at Meralco's 2025 average residential rate (₱13.42 per kWh) give 2.58% of 2025 household consumption; the electric cooperatives charge ₱1–2 less (2.2–2.4%), and if the rates exclude VAT the share is 2.89%. The builder takes 2.6%, with 12% VAT. Producers' and government purchases are DOE's 2024 sales to industrial (31,074 GWh), commercial (28,033 GWh) and other users (3,596 GWh), at Meralco's 2025 rates, midway between the rates with and without VAT (producers credit the VAT). In 2025:

```{include} tables/multi_electricity.md
```

Electricity's value added is then 0.68 of its sales, close to the 0.64 that fuel costs for about 120 TWh of mostly coal and gas generation imply; the table's 0.54 implied sales that were too high. Manufacturing's electricity costs are 1.5–1.7% of its output, against about 1.8% in PSA's survey of establishments.

## How each parameter is set

| Parameter | What it is | How it is set |
|---|---|---|
| `alpha_c` | share of each good in household spending | household purchases plus own production, from the 2025 table |
| `io_matrix` | how much of each industry's value added goes into each good, government consumption, public infrastructure and private capital | followed back through the table to the industries whose value added it contains: the good's own industry, the industries that make its inputs, and trade and transport for its margins; taxes and imports are taken out |
| `import_shares` | imported share of each good, of government consumption, infrastructure and private capital | the imports in each, direct and in domestic inputs, from the table |
| `export_shares` | each industry's share of exports | exports traced to value added by industry |
| `tau_c` | consumption tax by good | the table's tax rate on each good (taxes over sales before tax, which the table books at one rate for every buyer), except electricity, whose 12% VAT households pay; then every good's rate is raised by the same number of points, so the average is the single model's rate: the lift carries the product taxes the table books on producers and government, which the model collects from households only, and puts electricity above 12% |
| `gamma` | private capital's share of income by industry | the single model's pieces by industry (`ogphl/factor_shares.py`, {ref}`Chap_FirmCalib`): labor including the self-employed (ILOSTAT 2025), and in crops family labor, which the table books as capital (labor, hired and family, half of crop value added, from rice farm surveys); rents where they arise, profits in corporate industries; they average the single model's $\gamma$ at the table's industry mix |
| `gamma_g` | public capital's share | the single model's, in every industry |
| `Z` | productivity by industry | set so every industry's price is one in 2025 (below) |
| `zeta_K` | foreign-owned capital | fitted to the measured foreign-owned share (below) |

**Infrastructure and private capital.** The table has one investment column. Government construction (4.8% of GDP in 2025, PSA) is more than all public investment (4.45%), so public infrastructure is the column's construction, and private capital the rest of the column after public investment is taken out of construction.

**Why prices are one in 2025.** The table is in pesos, while OG-Core reads its rows as quantities; the two agree only when every industry's price is one. Productivity is first set at the single model's first-year capital, labor and public capital, then rescaled by each industry's first-year price in the multi-industry baseline, round by round, until prices are within 1% of one. Only productivity across industries moves; the economy's average is the single model's.

**Goods units.** The `io_matrix` rows for the six goods are scaled by a common factor so the single model's preference parameters (`chi_n`, `chi_b`) carry over unchanged.

**Foreign-owned capital.** OG-Core sets foreign-owned capital at a share, `zeta_K`, of the gap between the capital firms would use at the world interest rate and what domestic savers own. With several industries it values that demand at the wage at which the capital good costs one at the world rate (with capital and labor only), not the single model's, so the single model's `zeta_K` (0.117) gives a different foreign-owned share. `zeta_K` is fitted to the measured share again: 0.219. Foreign investment is an inflow in every year, as in the data.

By industry:

```{include} tables/multi_by_industry.md
```

By good:

```{include} tables/multi_by_good.md
```

Where each good's and each final demand's value added comes from:

```{include} tables/multi_io.md
```

## Fit in 2025

The multi-industry baseline meets the single model's 2025 targets with the single model's settings, except `zeta_K` (above):

```{figure} ./images/multi_fit_2025.png
---
height: 330px
name: FigMultiFit2025
---
Multi-industry baseline: 2025 targets, model as a percentage of the data.
```

```{include} tables/multi_dashboard_2025.md
```

Industry sizes and the split of GDP:

```{figure} ./images/multi_structure.png
---
height: 330px
name: FigMultiStructure
---
Multi-industry baseline, 2025: value added by industry against the 2025 table, and GDP by expenditure against PSA's accounts.
```

```{include} tables/multi_industries.md
```

```{include} tables/multi_checks_2025.md
```

```{figure} ./images/multi_macro_paths.png
---
height: 420px
name: FigMultiMacroPaths
---
Multi-industry baseline: main macro paths, 2025–2075, with the 2025 data.
```

## Limits

- **Government consumption is the single model's,** 12.0% of GDP against 15.1% in PSA's accounts ({ref}`Chap_GovCalib`), and 77% of it is other services' value added, so other services is 1.8 points smaller than in the table. Household consumption is higher than PSA's, as in the single model.
- **OG-Core has no intermediate inputs.** Industries produce value added; the table's purchases between industries enter only through the tracing above. A cost shock to one industry reaches the others in the OG-CLEWS link through its own use of the table, not through OG-Core.
- **Exports and imports** are measured in value added: exports are their domestic value added and imports those for domestic final demand, so both are smaller than PSA's gross figures; net exports compare. Imports are perfect substitutes for domestic goods, and there is no real exchange rate.
- **One wage** across industries, so employment by industry follows labor income, not headcount.
- **Each final demand's composition is fixed over time.**
- **Water and waste** are inside other services, with no industry of their own.
