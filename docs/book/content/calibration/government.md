(Chap_GovCalib)=
# Calibration of Government Parameters

The government in `OG-PHL` is one consolidated general government: the national government, local governments and the social security institutions (GSIS, SSS and PhilHealth), with debt one part holds on another netted out. Its debt, the debt anchor, the fiscal programme, government consumption and the interest rate on its debt are in {ref}`Chap_MacroCalib`; its taxes in {ref}`Chap_Tax`. This chapter covers cash transfers and old-age pensions to households, and public investment. Every share below is of GDP at market prices; the packaged parameters that OG-Core multiplies by its own output are 1.0798 times larger (see {ref}`Chap_MacroCalib`).

## Cash transfers

Cash transfers to households were 1.57% of GDP in 2024. They are built programme by programme (`ogphl/transfers.py`), each with the ages and lifetime-income groups its rules reach, and every eligible person in a programme receives the same amount:

| Programme | ₱ billion, 2024 | Who receives it in the model |
|---|---|---|
| 4Ps conditional cash grants (less administration) | 85.7 | parents aged 20–49, bottom 25% |
| Social pension for indigent seniors | 47.6 | 60 and over, bottom half |
| AICS crisis assistance | 34.2 | all adults, bottom half |
| AKAP assistance to near-poor workers | 26.7 | 20–64, second and third groups |
| Sustainable Livelihood Program | 7.3 | 20–64, bottom 25% |
| Food credits | 1.9 | all adults, bottom 25% |
| TUPAD emergency employment | 28.9 | 20–64, bottom half |
| Fuel subsidies | 2.5 | 20–64, bottom 70% |
| SSS benefits other than old-age pensions | 108.4 | adults, by pension coverage |
| GSIS benefits other than old-age pensions (estimated) | 60.8 | adults, by pension coverage |
| Veterans' pensions | 10.6 | 70 and over, all groups |

Sources: DSWD 2024 Annual Report (obligations); the 2024 General Appropriations Act (TUPAD, fuel subsidies); SSS 2024 audited financial statements, note 28; GSIS 2024 audited financial statements; PVAO. Old-age pensions are modelled separately (below); transfers to local governments and enterprises are not household income.

Under current policy each programme pays a set benefit per eligible person, so spending follows the number eligible: each benefit per eligible person is held at its 2024 size relative to GDP per adult, and transfers' share of GDP rises from 1.57% to about 1.9% as the eligible population (mostly the old) grows. `alpha_T` is that path, and OG-Core's allocation `eta` is built from each year's population (PSLmodels/OG-Core#1297, in the pinned OG-Core build), replacing OG-Core's US default, so a person's transfer keeps its intended size as the population ages.

**Family transfers** between living adults (OG-Core's `phi_FT`) are left at zero. Children do support their parents: 58% of people 60 and over get money from children in the country and 26% monthly (Longitudinal Study of Ageing and Health in the Philippines, 2018). But no source measures the net amount cleanly: the National Transfer Accounts' net private transfers to people 65 and over change sign across 2000–2015, because the part within households follows who heads it; the part between households is about 3–14% of older people's consumption (0.2–0.4% of GDP), and the survey's cash flows net of money given back and of money from children abroad (already in remittances) are 2–7%. `phi_FT` is also a fixed lump sum, so it could not shrink as public pensions grow, as Philippine private support does ({cite}`CoxHansenJimenez:2004`).

## Public investment

Public investment follows the infrastructure programme in the Budget of Expenditures and Sources of Financing (BESF) FY2027, Table A.2 (memo), less subsidies and equity to government corporations, which are outside general government and outside the public capital stock, and keeping infrastructure transfers to local governments: 4.45% of GDP in 2025, then 3.95%, 3.8%, 3.8% and 3.75% in 2029, held after (`alpha_I`). Not all of local governments' development transfers are fixed investment, so this is an approximation. Part of public investment does not become capital: 28% (the IMF's Public Investment Management Assessment for the Philippines, about the midpoint (28.5%) of the 34% efficiency gap and 23% quality gap; `infra_investment_leakage_rate`), and the starting public capital stock is net of the same leakage ({ref}`Chap_FirmCalib`).

## Public pensions

The Philippines has three public pension schemes: the Social Security System (SSS) for private-sector workers, the Government Service Insurance System (GSIS) for civil servants, and the uniformed-service pensions paid from the national budget's Pension and Gratuity Fund. Their old-age pensions cost 1.58% of GDP in 2024 (`ogphl/pensions.py`):

| Scheme | ₱ billion, 2024 | % of GDP | Source |
|---|---|---|---|
| SSS retirement benefits | 169.4 | 0.64 | 2024 audited financial statements, note 28 (including the 13th month, the ₱1,000 allowance and lump sums to members with fewer than 120 contributions) |
| GSIS old-age pensions | 119.0 | 0.45 | estimate (below) |
| Uniformed-service pensions | 129.8 | 0.49 | 2024 GAA, Pension and Gratuity Fund |
| **Total** | **418.2** | **1.58** | |

GSIS publishes no split of its ₱176.8 billion of 2024 social-insurance benefits; from its monthly pension payments and retirement lump sums, its old-age pensions are estimated at 0.36–0.53% of GDP, and the calibration takes 0.45%. The uniformed-service figure includes survivor pensions, which the fund does not separate. Other contributory benefits (survivor, disability, maternity and the rest) are cash transfers above.

The model uses OG-Core's defined-benefit system with the SSS rules (Republic Act 11199):

- **Pension age** 60. OG-Core counts ages as years of life, so `retirement_age` is 61 to pay the first pension at 60. Careers are 40 years (`yr_contrib`).
- **Benefit rate** `alpha_db` = 0.0217 per year of contribution: the SSS benefit is 20% of average monthly salary credit plus 2% for each credited year beyond ten, about 2% a year over a 40-year career, paid 13 times a year, so $0.02 \times 13/12$.
- **Earnings base** the last five years (`avg_earn_num_years` = 5): the SSS pays on the greater of the last 60 months' average or the career average, and with unindexed salary credits the last five years is the larger. The formula's flat ₱1,000 and ₱300 components are not modelled.
- **Coverage and the ceiling** by lifetime-income group, in `replacement_rate_adjust`: the informal groups (the bottom half) draw no pension, the third group half, the rest fully: coverage of 40% of people in all. SSS benefits use salary credits of at most ₱20,000 a month, which binds for the higher groups; weighted by SSS's 40.5% share of old-age spending (GSIS and uniformed pensions have no ceiling), the mature adjustment per covered person falls from 0.65 in the third group to 0.41 in the top 1%.

**Maturity.** OG-Core pays every retiree as if the system had always existed, so its steady state is a mature system in the long-run population, while today's 1.58% comes from a young population and a young system. The long-run target is today's spending times the rise in covered retirees per covered worker between 2025 and the steady state, 4.79 (from the model's own population, weighted by coverage): 7.57% of GDP. The benefit scale is set to it; the model pays 7.46%, within 2% of the target ({ref}`Chap_MacroCalib`).

**Phase-in.** Today's retirees built their entitlements when coverage was lower, so a mature system from the first year would overpay them. The scale starts at 67% of its mature value in 2025, set so 2025 outlays match today's 1.58% (the model pays 1.58%), and rises linearly to the mature value over 17 years, the life expectancy at 60 of the covered groups. The solved baseline pays 1.6% of GDP in 2025, 2.0% in 2030, 2.7% in 2040, 3.4% in 2050 and 6.0% in 2075, as the population ages into the steady state.

Contributions are in {ref}`Chap_Tax`: only the covered groups pay, at one rate set to collections.

**A long-run fiscal consequence.** With tax rates held at today's collections, the mature pension system squeezes the rest of the budget in the long run: government consumption falls to 4.5% of GDP in the steady state, against 12.0% in 2025 ({ref}`Chap_MacroCalib`).
