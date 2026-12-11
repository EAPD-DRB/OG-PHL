"""
Public old-age pensions: what they cost today, how far the system is from
maturity, who is covered, and the SSS ceiling on the earnings a pension is
based on.

OG-Core's defined-benefit system pays old-age pensions only. Survivor,
disability, maternity, sickness and other contributory cash benefits are
household transfers in this calibration
(``targets.TRANSITION_TARGETS["TR/Y[2025]"]``), so nothing the paying
institutions spend is dropped or counted twice.
"""

import numpy as np

# Old-age and retirement pensions paid in 2024, PHP billion
# SSS: retirement benefits, 2024 audited financial statements, Note 28
# (includes the 13th month, the PHP 1,000 allowance and lump sums to members
# with fewer than 120 contributions)
SSS_RETIREMENT_2024 = 169.39
# GSIS: old-age pensions. GSIS publishes no split of its PHP 176.8 billion
# of 2024 social-insurance benefits (audited FS note 24; COA 2024 audit
# report). Monthly pensions of all types were about PHP 96 billion (~P8
# billion a month to 580,000 pensioners, GMA April 2024), of which old-age
# about 84% by value (72.6% of pensioners, survivors at half); retirement
# lump sums (the five-year guaranteed advance) add up to PHP 58 billion
# (72% of pending claims are retirement). Range PHP 96-139 billion (0.36-
# 0.53% of GDP); the midpoint, 0.45% of GDP.
GSIS_OLD_AGE_2024 = 119.0
# Military and uniformed personnel pensions, 2024 GAA Pension and Gratuity
# Fund, objects of expenditure (survivor pensions are not separable)
MUP_PENSIONS_2024 = 129.82
GDP_2024 = 26_446.4  # PHP billion

# Coverage by lifetime-income group: the informal groups draw no pension,
# the third group half (about 36% of the employed contribute to SSS or
# GSIS)
COVERAGE = np.array([0.0, 0.0, 0.5, 1.0, 1.0, 1.0, 1.0])

# Model age index of the first pension year, age 60 (model age 0 is 20).
# OG-Core sets the retirement period to round(retirement_age - starting_age)
# - 1, so retirement_age 61 pays the first pension at 60.
FIRST_PENSION_AGE_INDEX = 40
RETIREMENT_AGE_PARAMETER = 61

# SSS regular-program benefits are based on monthly salary credits of at
# most PHP 20,000 (RA 11199; credits above it go to the provident fund, an
# individual account). GSIS and uniformed-service pensions have no such
# ceiling.
SSS_BENEFIT_CEILING_ANNUAL = 20_000 * 12


def old_age_pensions_share():
    """Old-age pensions paid in 2024, share of GDP."""
    return (
        SSS_RETIREMENT_2024 + GSIS_OLD_AGE_2024 + MUP_PENSIONS_2024
    ) / GDP_2024


def sss_share():
    """SSS's share of old-age pension spending."""
    return SSS_RETIREMENT_2024 / (
        SSS_RETIREMENT_2024 + GSIS_OLD_AGE_2024 + MUP_PENSIONS_2024
    )


def covered_retirees_per_worker(omega):
    """Covered people of pension age per covered person of working age.

    Args:
        omega (array_like): population by model age and lifetime-income
            group, (S, J)

    Returns:
        scalar
    """
    om = np.asarray(omega, dtype=float)
    k = FIRST_PENSION_AGE_INDEX
    return float((om[k:] @ COVERAGE).sum() / (om[:k] @ COVERAGE).sum())


def maturation_multiplier(omega_start, omega_ss):
    """Rise in covered retirees per covered worker from the first year to
    the steady state: a mature system in the long-run population pays
    today's spending times this."""
    return covered_retirees_per_worker(omega_ss) / covered_retirees_per_worker(
        omega_start
    )


def life_expectancy_at_first_pension(rho, lambdas):
    """Remaining life expectancy at 60 of the covered groups, from the
    model's mortality rates in one period, (S, J)."""
    rho = np.asarray(rho, dtype=float)
    k = FIRST_PENSION_AGE_INDEX
    alive = np.vstack(
        [np.ones(rho.shape[1]), np.cumprod(1 - rho[k:-1], axis=0)]
    )
    le = alive.sum(axis=0) - 0.5
    w = COVERAGE * np.asarray(lambdas, dtype=float).flatten()
    return float(le @ w / w.sum())


def ceiling_adjustment(earnings):
    """Benefit adjustment by lifetime-income group for the SSS ceiling.

    Args:
        earnings (array_like): annual labour earnings in pesos over the
            years the pension is based on, (years, J)

    Returns:
        Numpy array (J,): SSS's share of spending times the capped share
            of those earnings, plus the uncapped schemes' share
    """
    x = np.asarray(earnings, dtype=float)
    capped = np.minimum(x, SSS_BENEFIT_CEILING_ANNUAL).sum(axis=0)
    ratio = np.where(x.sum(axis=0) > 0, capped / x.sum(axis=0), 1.0)
    return sss_share() * ratio + (1 - sss_share())


def replacement_rate_adjust(scale, start_fraction, years, ceiling):
    """OG-Core's replacement_rate_adjust, one row per year to maturity.

    The benefit scale rises linearly from ``start_fraction`` of its mature
    value in the first year to the mature value after ``years`` years and
    holds there; each group's row is its coverage times its SSS ceiling
    adjustment.
    """
    steps = np.minimum(np.arange(years + 1) / years, 1.0)
    path = start_fraction + (1 - start_fraction) * steps
    by_group = COVERAGE * np.asarray(ceiling, dtype=float)
    return np.round(np.outer(path * scale, by_group), 6).tolist()


def payroll_tax_by_group(rate):
    """Contribution rate by lifetime-income group: only covered workers
    contribute."""
    return [np.round(rate * COVERAGE, 6).tolist()]
