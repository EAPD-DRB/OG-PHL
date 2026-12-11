(Chap_matchingLWI)=
# Matching Labor, Wealth, and Income Moments

Three sets of household parameters are set to match distributional moments of Philippine data.

- **Income inequality.** The lifetime earnings profiles are tilted so the model's Gini coefficient of earnings ability stands to the US model's as the Philippines' income Gini, 39.3 (World Bank Poverty and Inequality Platform, 2023), stands to the US one, 41.5 ({ref}`Chap_LfEarn`).
- **Hours by age.** The disutility of work by age, $\chi^n_s$, is fitted to weekly hours per person by age (the 2024 Labor Force Survey levels with the 2016 survey's single-age shape); the model is within 1.4% of the target at every age from 22 to 73 ({ref}`Chap_HouseholdCalib`).
- **Saving and wealth by age.** Patience, $\beta$ = 0.965, and the bequest weight, $\chi^b$ = 4.8, the same for every lifetime-income group, are set together: patience to average investment of 23.6% of GDP over 2025–29, and the bequest weight so that, within a cohort, wealth at 75 and over is about what it was at 65–74 (0.98 in the National Transfer Accounts; the model gives 1.01). Household wealth at the start is anchored to data, 1.87 times GDP, and spread across ages from the National Transfer Accounts and the households' own first-year choices ({ref}`Chap_MacroCalib`).

No Philippine survey reports wealth by lifetime income, so patience and the bequest weight are not set separately by group, and the distribution of wealth across groups is an outcome of the model.
