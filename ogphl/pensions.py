"""
Public old-age pensions (SSS and GSIS): what they cost today, who is
covered, cohort by cohort, and the SSS rules a pension follows.

OG-Core's defined-benefit system pays old-age pensions only. Survivor,
disability, maternity, sickness and other contributory cash benefits, and
the pensions of military and uniformed personnel, are household transfers in
this calibration (ogphl/transfers.py), so nothing the paying institutions
spend is dropped or counted twice. Uniformed-service pensions are not
contributory and rise by law with the pay of active personnel (PD 1638 sec.
17, RA 8551 sec. 34), which a transfer that grows with GDP per adult
follows and a defined-benefit pension fixed in real terms would not.

Coverage matures by birth cohort. A cohort keeps for life the coverage it
earned while working: the share of people aged 60 and over drawing an SSS
or GSIS retirement pension rose from 8% in 2000 to 20% in 2018 (PSA) as
better-covered cohorts reached 60, while the share of workers contributing
rose from 27% to 41%. Coverage by birth year is fitted to the PSA series,
and younger cohorts reach today's coverage of workers. Benefits then follow
the SSS rules: each covered person's pension is set at retirement from their
own earnings and held fixed in real terms, the OECD's long-run assumption
for the Philippines' ad hoc increases.
"""

import csv
from importlib.resources import files

import numpy as np
from scipy.optimize import least_squares

# Old-age and retirement pensions, PHP billion
# SSS: retirement benefits paid in 2025, SSS 2025 Annual Report, Note 27
# Benefit payments (2024 as restated: 170.11). Includes the 13th month, the
# PHP 1,000 allowance and lump sums to members with fewer than 120
# contributions, and the first 2025-27 pension increase (September 2025).
SSS_RETIREMENT_2025 = 191.23
# GSIS: old-age pensions. GSIS publishes no split of its 2024 social-
# insurance benefits (PHP 176.83 billion, audited FS note 24; COA 2024
# audit report). Monthly pensions of all types were about PHP 96 billion
# (~P8 billion a month to 580,000 pensioners, GMA April 2024), of which
# old-age about 84% by value (72.6% of pensioners, survivors at half);
# retirement lump sums (the five-year guaranteed advance) add up to PHP 58
# billion (72% of pending claims are retirement). Range PHP 96-139 billion
# (0.36-0.53% of 2024 GDP); the midpoint, 0.45% of GDP, an estimate. The
# rest of the audited total, PHP 57.8 billion, is a transfer
# (ogphl/transfers.py). No 2025 figures are published; the 2024 share of
# GDP is held.
GSIS_OLD_AGE_2024 = 119.0
GSIS_SOCIAL_INSURANCE_2024 = 176.83
GDP_2024 = 26_446.4  # PHP billion
GDP_2025 = 28_009.935  # PHP billion, PSA
GSIS_OLD_AGE_2025 = GSIS_OLD_AGE_2024 / GDP_2024 * GDP_2025

# Coverage by lifetime-income group of today's workers: the informal
# groups contribute nothing, the third group half. 0.40 of people weighted
# by group size (lambdas), against 41% of the economically active
# contributing to SSS or GSIS in 2018 (PSA OpenSTAT 0823K3E1001) and 39.8%
# contributing to SSS alone in 2025 (SSS 2025 performance scorecard).
COVERAGE = np.array([0.0, 0.0, 0.5, 1.0, 1.0, 1.0, 1.0])
LAMBDAS = np.array([0.25, 0.25, 0.2, 0.1, 0.1, 0.09, 0.01])
COVERAGE_OF_WORKERS = float(COVERAGE @ LAMBDAS)

# Share of people aged 60 and over drawing an SSS or GSIS retirement or
# old-age pension, percent: PSA OpenSTAT, Decent Work Statistics, table
# 0853K3E1004 (SSS and GSIS administrative records over the Labor Force
# Survey population; survivor and disability pensions excluded)
PSA_60PLUS_PENSION_SHARE = {
    2000: 8,
    2001: 9,
    2002: 9,
    2003: 10,
    2004: 11,
    2005: 11,
    2006: 13,
    2007: 13,
    2008: 14,
    2009: 15,
    2010: 15,
    2012: 16,
    2013: 18,
    2014: 19,
    2015: 21,
    2016: 19,
    2017: 20,
    2018: 20,
}
# Birth year the cohort-coverage line is centred on
COHORT_BASE_YEAR = 1930
# The NTA population files give single ages to 79 and one 80+ group,
# placed at age 85
OPEN_GROUP_AGE = 85

# Model age index of the first pension year, age 60 (model age 0 is 20).
# OG-Core sets the retirement period to round(retirement_age - starting_age)
# - 1, so retirement_age 61 pays the first pension at 60.
FIRST_PENSION_AGE_INDEX = 40
RETIREMENT_AGE_PARAMETER = 61
FIRST_PENSION_AGE = 60
START_YEAR = 2025
OLDEST_AGE = 99

# SSS regular-program benefits are based on monthly salary credits of at
# most PHP 20,000 (RA 11199 sec. 8(g) and 4(a)(2); credits above it go to
# the provident fund, an individual account). GSIS pensions have no such
# ceiling in the model (RA 8291 lets the GSIS board set one; its current
# value is not published).
SSS_BENEFIT_CEILING_ANNUAL = 20_000 * 12

# SSS accrual: 2% of the average monthly salary credit per credited year
# (20% + 2% beyond ten years, RA 11199 sec. 12), paid 13 times a year
ALPHA_DB = 0.0217

# Share of each group's earnings below the SSS benefit ceiling, at the
# earnings of people aged 55-59 in 2025 (the five years a pension is based
# on), from the baseline run of 967f563 (TPI period 0: w e n times the peso
# factor). Held in replacement_rate_adjust, so the ceiling moves with wages,
# as the salary-credit schedule has (PHP 15,000 to 20,000 in 2019 to 35,000
# in 2025, the benefit cap at 20,000 "until adjusted", RA 11199 sec. 8(g)).
CEILING_RATIO_2025 = (1.0, 1.0, 0.9878, 0.8064, 0.656, 0.2982, 0.0856)

# Benefit scale: set so SSS and GSIS old-age outlays in 2025 match the data
# (TRANSITION_TARGETS "pensions/Y[2025]")
PENSION_SCALE = 0.45303

# SSS Pension Reform Program (SSC Resolution 340-s.2025; SSS Circular
# 2026-002): retirement and disability pensions rise 10% on 1 September
# 2025, 1 June 2026 and 1 September 2027, for those already pensioners at
# each cut-off date. Pensions are paid 13 times a year, the 13th in
# December. GDP deflator: 1.43% (2025, actual), 5.05% (2026), 3.65% (2027),
# DBCC Fiscal Statistics Handbook (ogphl/market_basis.py R_GOV_DEFLATOR),
# then the BSP's 3% target.
SSS_INCREASE = 0.10
DEFLATOR = {2026: 0.0505, 2027: 0.0365, 2028: 0.03}


def _sss_nominal_level(year):
    """Average monthly pension paid in a year to someone already a
    pensioner before September 2025, relative to the pension before the
    increases (13 payments, the 13th in December)."""
    one, two, three = 1.1, 1.1**2, 1.1**3
    if year == 2025:
        # January-August at the old level, September-December and the
        # 13th month at +10%
        return (8 * 1.0 + 5 * one) / 13
    if year == 2026:
        # January-May at +10%, June-December and the 13th month at +21%
        return (5 * one + 8 * two) / 13
    if year == 2027:
        # January-August at +21%, September-December and the 13th at +33.1%
        return (8 * two + 5 * three) / 13
    return three


def _price_level(year):
    """GDP deflator relative to 2025."""
    level = 1.0
    for y in range(START_YEAR + 1, year + 1):
        level *= 1 + DEFLATOR.get(y, DEFLATOR[2028])
    return level


def sss_increase_path():
    """Real level of a 2025 pensioner's SSS pension in 2025-2028 relative to
    2025 (from 2028 on it holds, fixed in real terms)."""
    years = range(START_YEAR, START_YEAR + 4)
    base = _sss_nominal_level(START_YEAR)
    return np.array(
        [_sss_nominal_level(y) / _price_level(y) / base for y in years]
    )


def sss_increase_for_cohort(first_pension_year):
    """Real level from 2028 on, relative to the same pension without the
    2025-27 increases, of a cohort whose first pension year is given: a
    cohort gets the tranches of the years from its first pension year on,
    each raising the pension it then has by 10% in nominal terms."""
    tranches = [y for y in (2025, 2026, 2027) if y >= first_pension_year]
    if not tranches:
        return 1.0
    start = max(first_pension_year, START_YEAR)
    nominal = (1 + SSS_INCREASE) ** len(tranches)
    return nominal / (_price_level(2028) / _price_level(start))


def old_age_pensions_share_2025():
    """SSS and GSIS old-age pensions paid in 2025, share of 2025 GDP."""
    return (SSS_RETIREMENT_2025 + GSIS_OLD_AGE_2025) / GDP_2025


def sss_share():
    """SSS's share of old-age pension spending in 2025."""
    return SSS_RETIREMENT_2025 / (SSS_RETIREMENT_2025 + GSIS_OLD_AGE_2025)


def _nta_population():
    """NTA single-age population by year: ages 60-79 and the 80+ group."""
    path = files("ogphl").joinpath("data", "nta_population_PHL.csv")
    out = {}
    with path.open() as fh:
        rows = list(csv.reader(fh))
    first = rows[0].index("Age0")
    for row in rows[1:]:
        year = int(row[2])
        if row[9] != "90+" or year == 1999:
            # 1999 carries a different top group and units
            continue
        values = np.array([float(x) for x in row[first : first + 81]])
        out[year] = (np.arange(60, 80), values[60:80], values[80])
    return out


def _coverage_line(params, birth_year):
    c0, c1 = params
    return np.clip(c0 + c1 * (np.asarray(birth_year) - COHORT_BASE_YEAR), 0, 1)


def _predicted_share(params, pop, year):
    ages, single, open_group = pop
    covered = (single * _coverage_line(params, year - ages)).sum()
    covered += open_group * _coverage_line(params, year - OPEN_GROUP_AGE)
    return covered / (single.sum() + open_group)


def fit_cohort_coverage():
    """
    Coverage by birth cohort: the share of a cohort that draws an old-age
    pension, a straight line in birth year fitted to PSA's share of people
    aged 60 and over drawing one, in the years the NTA population by single
    age is available (2000, 2004, 2005, 2007, 2010, 2015).

    Returns:
        (c0, c1): coverage of the cohort born in COHORT_BASE_YEAR and its
            rise per birth year
    """
    pop = _nta_population()
    years = sorted(y for y in pop if y in PSA_60PLUS_PENSION_SHARE)

    def resid(params):
        return [
            _predicted_share(params, pop[y], y)
            - PSA_60PLUS_PENSION_SHARE[y] / 100
            for y in years
        ]

    fit = least_squares(resid, x0=[0.05, 0.01], bounds=([0, 0], [1, 0.05]))
    return tuple(float(x) for x in fit.x)


def cohort_factor(birth_year, params=None):
    """A cohort's coverage relative to today's coverage of workers, at most
    one: cohorts reach today's coverage once the fitted line does."""
    if params is None:
        params = fit_cohort_coverage()
    return np.minimum(
        _coverage_line(params, birth_year) / COVERAGE_OF_WORKERS, 1.0
    )


def ceiling_ratio(earnings):
    """Share of each group's earnings below the SSS benefit ceiling.

    Args:
        earnings (array_like): annual labour earnings in pesos over the
            years the pension is based on, (years, J)

    Returns:
        Numpy array (J,)
    """
    x = np.asarray(earnings, dtype=float)
    capped = np.minimum(x, SSS_BENEFIT_CEILING_ANNUAL).sum(axis=0)
    return np.where(x.sum(axis=0) > 0, capped / x.sum(axis=0), 1.0)


def ceiling_adjustment(earnings):
    """Benefit adjustment by lifetime-income group for the SSS ceiling:
    SSS's share of spending times the capped share of those earnings, plus
    GSIS's share."""
    return sss_share() * ceiling_ratio(earnings) + (1 - sss_share())


def replacement_rate_adjust(scale, ratio):
    """
    OG-Core's replacement_rate_adjust, one row per year from 2025 to 2028
    (the last row holds): one benefit scale times coverage times the SSS
    ceiling, with the SSS part of the benefit carrying the 2025-27 increases
    of those already pensioners, in real terms.

    Args:
        scale (scalar): benefit scale, set so 2025 outlays match the data
        ratio (array_like): ceiling_ratio by group, (J,)
    """
    s = sss_share()
    ratio = np.asarray(ratio, dtype=float)
    rows = [
        scale * COVERAGE * (s * ratio * g + (1 - s))
        for g in sss_increase_path()
    ]
    return np.round(np.array(rows), 6).tolist()


def pension_regimes(alpha_db, ratio, params=None):
    """
    OG-Core pension_regimes giving each birth cohort its coverage (and,
    since the increases are paid by calendar year to everyone in
    replacement_rate_adjust, removing them from cohorts that were not yet
    pensioners): alpha_db by lifetime-income group for each cohort aged
    OLDEST_AGE down to the youngest cohort below full coverage in 2025,
    then one regime for every younger cohort.

    Args:
        alpha_db (scalar): the SSS accrual rate
        ratio (array_like): ceiling_ratio by group, (J,)
        params: fitted coverage line (fit_cohort_coverage)

    Returns:
        list of dicts, oldest cohort first (later regimes overwrite earlier)
    """
    if params is None:
        params = fit_cohort_coverage()
    s = sss_share()
    ratio = np.asarray(ratio, dtype=float)
    paid = sss_increase_path()[-1]
    regimes = []
    age = OLDEST_AGE
    while True:
        birth = START_YEAR - age
        first_year = birth + FIRST_PENSION_AGE
        own = sss_increase_for_cohort(first_year) / sss_increase_for_cohort(
            START_YEAR - OLDEST_AGE + FIRST_PENSION_AGE
        )
        # replacement_rate_adjust pays every pensioner the full increase
        # from 2028; scale the SSS part back to what this cohort gets
        increase = (s * ratio * paid * own + (1 - s)) / (
            s * ratio * paid + (1 - s)
        )
        f = float(cohort_factor(birth, params))
        value = np.round(alpha_db * f * increase, 6)
        regimes.append(
            {
                "year": START_YEAR,
                "max_age_at_start": age,
                "alpha_db": value.tolist(),
            }
        )
        if f >= 1.0 and first_year > 2027:
            break
        age -= 1
    return regimes


def payroll_tax_by_group(rate):
    """Contribution rate by lifetime-income group: only covered workers
    contribute."""
    return [np.round(rate * COVERAGE, 6).tolist()]
