(Chap_Tax)=
# Taxes in OG-PHL

The government in `OG-PHL` levies taxes on personal income, payroll (social security contributions), corporate income, consumption, household wealth and bequests. With these resources it pays transfers and pensions, invests, consumes, and from 2036 adjusts its spending by a rule to keep debt at its anchor (before that, its spending follows a path for the primary balance) ({ref}`Chap_MacroCalib`, {ref}`Chap_GovCalib`). The household budget constraint and the tax functions are documented in the [OG-Core government chapter](https://pslmodels.github.io/OG-Core/content/theory/government.html).

**The organizing principle is effective, not statutory, rates.** A large share of Philippine economic activity is informal, exempt or below filing thresholds, so statutory rates applied to the model's whole tax base would collect far more than the government does. Each instrument is set so the model's collections in **2025**, the first year of the transition, match actual collections as a share of GDP, from the OECD's *Revenue Statistics in Asia and the Pacific 2025* for 2023, the most recent standardized accounting of Philippine revenue by instrument {cite}`OECDRevStatsAP:2025`. They are scored in 2025, not in the steady state, because the data describe today's economy; with the rates fixed, collections then move with their tax bases as the population ages.

All shares are of GDP at market prices, the basis the OECD publishes; the model's collections are divided by its output plus the consumption tax before comparing ({ref}`Chap_MacroCalib`).

```{include} tables/revenue.md
```

The model columns are from the baseline solved by `examples/run_og_phl.py`. What the model does not carry is netted against government spending, which is tuned to the primary balance ({ref}`Chap_MacroCalib`): non-tax revenue (Treasury income from government capital, fees and charges), the documentary stamp tax (0.74% of GDP, a duty on documents such as loans, share issues and deeds) and miscellaneous taxes (0.12%). These items do not change when a reform changes their bases.

## Personal income taxes

Personal income taxes use the Gouveia-Strauss (GS) functional form (`tax_func_type = "GS"`), which represents a progressive schedule with three parameters $(\phi_0, \phi_1, \phi_2)$: the effective rate is zero at the bottom and rises smoothly toward $\phi_0$ at the top. This matches the shape of the Philippine schedule under the TRAIN Law (Republic Act No. 10963, schedule effective 2023): income below ₱250,000 is exempt, and marginal rates step through 15%, 20%, 25% and 30% before reaching 35% above ₱8 million.

- $\phi_0 = 0.35$ is the statutory top rate, which the GS effective rate approaches.
- $\phi_1 = 1.196$ and $\phi_2 = 5.0 \times 10^{-8}$ are fitted by least squares to the schedule's true effective rate over incomes from ₱100,000 to ₱30 million (within 4 percentage points, the largest gaps near the ₱250,000 exemption).

The statutory schedule applied to every peso of model income would collect about 1.7 times actual collections, so what keeps collections below it is modelled as **non-compliance by lifetime-income group** (OG-Core's `labor_income_tax_noncompliance_rate`). The informal groups, the bottom half of lifetime income, which draw no pension, pay no tax on their labor income; the third group is half covered; the covered groups pay a share of their statutory liability on labor income, one setting tuned to collections: 0.490, reflecting exemptions, under-reporting and withholding gaps; capital income pays the full statutory rate. The resulting non-compliance rates are [1, 1, 0.755, 0.51, 0.51, 0.51, 0.51] by group.

Tax functions are evaluated in pesos through OG-Core's `factor`, which scales the model's steady-state average income per person aged 20 and over to `mean_income_data`, ₱290,348. It is set so that the model's 2025 GDP per adult equals the data's, ₱380,203 (PSA GDP of ₱28.01 trillion over 73.67 million people aged 20 and over, UN World Population Prospects 2024), so incomes sit where they do in the 2025 tax brackets. Individual income tax was the same share of GDP in 2023 and 2025 (2.88% and 2.89%, DOF collections in the budget, BESF Table C.3), so the 2023 collections target still applies. The 2025 income tax is 3.12% of GDP, as in the data.

## Taxes on saving

The marginal tax on the return to saving is separate from the effective tax paid (OG-Core's `mtry_params`, which enter only the household's saving decision): a flat 8% for every group, with no non-compliance on top (`informality.capital_mtry_params`; a GS function that is flat at 8% except at incomes near zero). Philippine interest pays a 20% final tax withheld by banks whatever the saver's formality, dividends 10%, owner-occupied housing nothing, and unincorporated business income the income-tax schedule or an 8% option, with low compliance. Weighted by an assumed mix of household capital income (housing and land 35%, untaxed; unincorporated business 25%, at 5–10%; the personal layer on equity 20%, at about 5%; interest-bearing assets 20%, at 20% of the nominal return, a higher rate on the real return the model uses), the effective marginal rate is about 8%, range 6–12%: an approximation. The tax actually paid on capital income still comes from the TRAIN effective-rate function on total income, so the informal groups pay it on their capital income.

## Social security contributions

Contributions (SSS, GSIS, PhilHealth, Pag-IBIG) are OG-Core's payroll tax, `tau_payroll`, on labor income on top of the income tax. Only the groups the pension covers pay: one rate, 8.06%, on the covered groups (half of it on the half-covered third group, none on the informal groups; `pensions.payroll_tax_by_group`), set to collections (2.81% of GDP in 2025, against 2.78%). The statutory SSS rate is 15% of the monthly salary credit, employer and employee combined, but salary credits are capped and coverage is partial. The model has no contribution ceiling; the ₱20,000 monthly salary-credit ceiling enters benefits only ({ref}`Chap_GovCalib`). `frac_tax_payroll` (0.4712, contributions over contributions plus income tax) splits household tax revenue between income tax and contributions only when contributions are part of the income-tax function; with `tau_payroll` set, OG-Core computes payroll revenue directly and does not use it.

## Corporate income tax

The statutory corporate rate is 25% under the CREATE Act (Republic Act No. 11534; 20% for small corporations), held in `cit_rate`. OG-Core composes the effective business-tax rate as `cit_rate` × `c_corp_share_of_assets` × `adjustment_factor_for_cit_receipts`:

- `c_corp_share_of_assets` = 0.634, corporations' share of non-government value added (₱13.87 of ₱21.86 trillion in 2023, PSA income and outlay accounts), a proxy for their share of capital. It only scales the rate with the factor below, so it has no effect on its own.
- `adjustment_factor_for_cit_receipts` = 0.721, set so the business-tax line collects the OECD's taxes on corporate income, 3.20% of GDP (3.20% in 2025): corporate income taxes (2.93%, OECD code 1200) and income taxes not allocable between persons and corporations (0.27%, code 1300), all of it taken as corporate. The effective rate is $0.25 \times 0.634 \times 0.721 = 11.4\%$ of business income.

**Incentives.** Registered business enterprises under CREATE (Republic Act No. 11534, amended by CREATE MORE, Republic Act No. 12066) can take an income-tax holiday and then a 5% special corporate income tax on gross income instead of the regular rate, or enhanced deductions. The income-tax holiday and the 5% special rate cost ₱85.7 billion, 0.35% of GDP, in 2023 (BESF 2026, Table J.1.a). The single factor tuned to collections averages over these reliefs: the model's corporate rate is the average effective rate, not the rate a firm outside the incentive regime pays.

**The tax base.** OG-Core lets firms deduct tax depreciation, `delta_tau_annual` = 0.055: straight-line allowances on historical cost under assumed tax lives (structures 25 years, machinery 10, transport and other 5), weighted by the Penn World Table's 2023 private asset mix, with 4% real investment growth and 3.5% inflation eroding historical cost; range 0.047–0.062, an approximation, since Philippine rules (NIRC Sec. 34(F)) have no general schedule of useful lives. The investment tax credit, `inv_tax_credit`, is zero: Philippine law has no general credit on investment, and the reliefs tied to investment (enhanced-deduction depreciation, duty exemptions on imported capital goods) are small, at most about 0.5% of investment.

## Taxes on goods and services

`tau_c` covers all taxes on products: VAT, excises (fuel, tobacco, alcohol, automobiles, sweetened beverages) and customs duties, 7.39% of GDP in 2023. The rate is tuned so 2025 collections match: `tau_c` = 0.103. It lands below the 12% statutory VAT rate, as an economy-wide effective rate should, with exemptions and informality narrowing the VAT base and excises and customs adding revenue on top. Government fees and charges are not taxes on products and are netted against spending. In the long run consumption-tax collections rise to 8.0% of GDP with the rate fixed, because consumption rises relative to output as the population ages.

## Wealth taxes: taxes on property held

OG-Core's wealth tax carries the taxes levied on property people hold, 0.485% of GDP in 2023: the recurrent real property tax collected by local governments (0.392%, OECD code 4100), other local taxes (0.061%) and the stock transaction tax (0.032%, code 4400), a tax on trades rather than holdings, kept here because it is small. Household wealth is the model's nearest base. Setting `h_wealth` = 1 and `m_wealth` = 0.001 makes the effective rate essentially flat at `p_wealth` for any positive wealth and zero at zero wealth; `p_wealth` = 0.0026, a 0.26% annual effective rate on household wealth, is tuned to 2025 collections. Recurrent property taxes are a real distortion on the saving margin, so the instrument fits. The documentary stamp tax (0.74%) is a duty on documents, not an annual tax on wealth, so it is netted against spending rather than carried here, where it would tax every peso saved. Collections are 0.49% of GDP in the long run relative to output.

## Estate and donor's taxes

The bequest tax `tau_bq` is 1.36%, an effective rate, against the 6% statutory estate tax under the TRAIN Law. Estate and donor's taxes together collected 0.043% of GDP in 2023 (the estate tax about 0.015%, the donor's tax about 0.027%; OECD codes 4310 and 4320; 0.042% in 2024); OG-Core has no gifts, so its bequests stand for all transfers between generations. The gap to the statutory rate is the ₱5 million standard deduction, the family-home exemption and widespread non-filing of small estates. The rate is tuned to 2025 collections because bequests rise from 3.2% of GDP in 2025 to 6.3% in the long run as the population ages; a rate fitted to the steady state would miss today's collections.

## What the tax side does not capture

- **The wage base is too large.** OG-Core has no land and no pure profits, so land rents (about 3.8% of GDP) and profits (about 5%) are paid as wages ({ref}`Chap_FirmCalib`): the model's wage bill is 0.58 of its output against 0.49 measured, about 20% larger. Collections match the data, so marginal tax rates on labor income (income tax and contributions) are understated by about that much.
- **Payments abroad are untaxed.** OG-Core does not tax what it pays foreign owners; in the data, dividends and interest paid abroad pay withholding taxes (20–25% under the National Internal Revenue Code, less under tax treaties). The balance-of-payments comparison ({ref}`Chap_MacroCalib`) is before these taxes in both model and data.
