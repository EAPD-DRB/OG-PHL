(Chap_GovCalib)=
# Calibration of Government Parameters

The government in `OG-PHL` is one consolidated general government: the national government, local governments and the social security institutions (GSIS, SSS and PhilHealth), with debt one part holds on another netted out. Its debt, the debt anchor, the fiscal programme, government consumption and the interest rate on its debt are in {ref}`Chap_MacroCalib`; its taxes in {ref}`Chap_Tax`. This chapter covers cash transfers and old-age pensions to households, and public investment. Every share below is of GDP at market prices; the packaged parameters that OG-Core multiplies by its own output are 1.0798 times larger (see {ref}`Chap_MacroCalib`).

## Cash transfers

Cash transfers to households were 1.98% of GDP in 2024, uniformed-service pensions included. They are built programme by programme (`ogphl/transfers.py`), each with the ages and lifetime-income groups its rules reach, and every eligible person in a programme receives the same amount:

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
| GSIS benefits other than old-age pensions (estimated) | 57.8 | adults, by pension coverage |
| Military and uniformed-service pensions | 111.5 | 56 and over, by pension coverage |
| Veterans' pensions | 10.6 | 70 and over, all groups |

Sources: DSWD 2024 Annual Report (obligations); the 2024 General Appropriations Act (TUPAD, fuel subsidies); SSS 2024 audited financial statements, note 28; GSIS 2024 audited financial statements (its ₱176.8 billion of social-insurance benefits less the old-age estimate below); BESF FY2026 Table B.1, 2024 actual (uniformed-service pensions; the appropriation was ₱129.8 billion); PVAO. SSS and GSIS old-age pensions are modelled separately (below); transfers to local governments and enterprises are not household income.

Uniformed-service pensions are paid from the national budget, without contributions, and rise by law with the pay of active personnel (Presidential Decree 1638 section 17, Republic Act 8551 section 34). A transfer that grows with GDP per adult follows that rule; OG-Core's defined-benefit pension, fixed in real terms once paid, would not. They start at 56, the compulsory retirement age of officers below general and of enlisted personnel (Republic Act 11709) and of the police (Republic Act 8551), and go to the groups with pension coverage.

Under current policy each programme pays a set benefit per eligible person, so spending follows the number eligible: each benefit per eligible person is held at its 2024 size relative to GDP per adult, and transfers' share of GDP rises from 1.98% in 2025 to 2.3% in 2050 and 3.0% in the long run as the eligible population (mostly the old) grows. `alpha_T` is that path, and OG-Core's allocation `eta` is built from each year's population (PSLmodels/OG-Core#1297, in the pinned OG-Core build), replacing OG-Core's US default, so a person's transfer keeps its intended size as the population ages.

**Family transfers** between living adults (OG-Core's `phi_FT`) are left at zero. Children do support their parents: 58% of people 60 and over get money from children in the country and 26% monthly (Longitudinal Study of Ageing and Health in the Philippines, 2018). But no source measures the net amount cleanly: the National Transfer Accounts' net private transfers to people 65 and over change sign across 2000–2015, because the part within households follows who heads it; the part between households is about 3–14% of older people's consumption (0.2–0.4% of GDP), and the survey's cash flows net of money given back and of money from children abroad (already in remittances) are 2–7%. `phi_FT` is also a fixed lump sum, so it could not shrink as public pensions grow, as Philippine private support does ({cite}`CoxHansenJimenez:2004`).

## Public investment

Public investment follows the infrastructure programme in the Budget of Expenditures and Sources of Financing (BESF) FY2027, Table A.2 (memo), less subsidies and equity to government corporations, which are outside general government and outside the public capital stock, and keeping infrastructure transfers to local governments: 4.45% of GDP in 2025, then 3.95%, 3.8%, 3.8% and 3.75% in 2029, held after (`alpha_I`). Not all of local governments' development transfers are fixed investment, so this is an approximation. Part of public investment is assumed not to become capital: 28% (`infra_investment_leakage_rate`), about the midpoint (28.5%) of the two gaps the IMF's Public Investment Management Assessment reports for the Philippines against the most efficient emerging markets, 34% overall and 23% by perceived quality; these compare infrastructure output with public capital, so the conversion is an assumption, and the starting public capital stock is net of the same leakage ({ref}`Chap_FirmCalib`).

## Public pensions

Two contributory schemes pay old-age pensions: the Social Security System (SSS) for private-sector workers and the Government Service Insurance System (GSIS) for civil servants. Their old-age pensions cost 1.13% of GDP in 2025 (`ogphl/pensions.py`):

| Scheme | ₱ billion, 2025 | % of GDP | Source |
|---|---|---|---|
| SSS retirement benefits | 191.2 | 0.68 | 2025 annual report, note 27 (including the 13th month, the ₱1,000 allowance, lump sums and the first 2025–27 increase) |
| GSIS old-age pensions | 126.0 | 0.45 | estimate (below) |
| **Total** | **317.3** | **1.13** | |

GSIS publishes no split of its ₱176.8 billion of 2024 social-insurance benefits; from its monthly pension payments and retirement lump sums, its old-age pensions are estimated at 0.36–0.53% of GDP, and the calibration takes 0.45% (no 2025 figure is published). Other contributory benefits (survivor, disability, maternity and the rest) and uniformed-service pensions are cash transfers above.

The model uses OG-Core's defined-benefit system with the SSS rules (Republic Act 11199):

- **Pension age** 60. OG-Core counts ages as years of life, so `retirement_age` is 61 to pay the first pension at 60. Careers are 40 years (`yr_contrib`).
- **Benefit rate** `alpha_db` = 0.0217 per year of contribution: the SSS benefit is 20% of average monthly salary credit plus 2% for each credited year beyond ten, about 2% a year over a 40-year career, paid 13 times a year, so $0.02 \times 13/12$.
- **Earnings base** the last five years (`avg_earn_num_years` = 5): the SSS pays on the greater of the last 60 months' average or the career average, and with unindexed salary credits the last five years is the larger. The formula's flat ₱1,000 and ₱300 components are not modelled.
- **The ceiling** by lifetime-income group, in `replacement_rate_adjust`: SSS benefits use salary credits of at most ₱20,000 a month, which binds for the higher groups at 2025 earnings; weighted by SSS's 60% share of old-age spending (GSIS has no ceiling in the model), the adjustment per covered person falls from 1.00 in the third group to 0.45 in the top 1%.
- **Pensions in payment** are fixed in real terms, OG-Core's rule and the OECD's long-run assumption for the Philippines' ad hoc increases. The SSS increases of 10% in September 2025, June 2026 and September 2027 (SSS Circular 2026-002) go to those who were already pensioners, in real terms with the GDP deflator: a 2025 pensioner's SSS pension is 14% higher in real terms from 2028.

**Coverage by birth cohort.** A cohort keeps for life the coverage it earned while working. The share of people aged 60 and over drawing an SSS or GSIS retirement pension rose from 11% in 2000 to 21% in 2018, as better-covered cohorts reached 60, while the share of the economically active contributing rose from 27% to 41% (PSA OpenSTAT). PSA's published shares are over the Labor Force Survey's population, which was reweighted in 2016 (the population aged 60 and over jumps from 6.8 to 8.1 million); the pensioners are counted over one consistent population (the NTA's, and the UN's for 2020). A straight line in birth year fits that series within about a point (2000–2018), and cohorts reach today's coverage of workers, 40% of people weighted by group, from birth year 1982. In OG-Core, `pension_regimes` set `alpha_db` by cohort: each cohort's coverage times the groups' coverage (the informal groups, the bottom half, draw no pension; the third group half; the rest fully). The model's share of people 60 and over with a pension is 26% in 2025, 29% in 2030, 35% in 2040 and 41% in 2050.

**The benefit scale** is set so the model pays 2025's 1.13% of GDP (it pays 1.13%). With coverage measured, no phase-in of the benefit is needed: today's retirees keep the pensions they have. The solved baseline pays 1.4% of GDP in 2030, 1.8% in 2040, 2.4% in 2050, 4.3% in 2075 and 5.4% in the steady state, as better-covered cohorts retire and the population ages.

Contributions are in {ref}`Chap_Tax`: only the covered groups pay, at one rate set to collections.

**A long-run fiscal consequence.** With tax rates held at today's collections, old-age pensions and transfers to an aged population squeeze the rest of the budget in the long run: government consumption falls to 5.4% of GDP in the steady state, against 11.9% in 2025 ({ref}`Chap_MacroCalib`).
