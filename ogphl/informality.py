"""
Informality in the personal income tax.

The income tax keeps the statutory TRAIN schedule (the GS function fitted to
it, ``STATUTORY_PHI2``) and models what keeps collections below it as
non-compliance by lifetime-income group, OG-Core's
``labor_income_tax_noncompliance_rate`` and
``capital_income_tax_noncompliance_rate``. The informal groups, which draw
no pension (``pensions.COVERAGE``), pay no income tax; the covered groups
pay a share ``compliance`` of their statutory liability, one dial tuned to
collections (exemptions, under-reporting, withholding gaps).

The marginal tax on returns to saving is separate (OG-Core's
``mtry_params``, which enter only the savings decision): a flat
``CAPITAL_INCOME_MTR`` for every group, with no non-compliance on top.
Philippine interest pays a 20% final tax withheld by banks whatever the
saver's formality, dividends 10%, owner-occupied housing nothing, and
unincorporated business income the PIT schedule or the 8% option with low
compliance. Weighted by an assumed mix of household capital income (housing
and land 35% untaxed, unincorporated business 25% at 5-10%, the personal
layer on equity 20% at about 5%, interest-bearing assets 20% at 20% of the
nominal return), the effective marginal rate is about 8% (range 6-12%): an
approximation. The tax actually paid on capital income still comes from the
TRAIN effective-rate function on total income.
"""

import numpy as np

from ogphl.pensions import COVERAGE

# GS scale parameter fitted to the TRAIN schedule (RA 10963, from 2023) by
# least squares over incomes of PHP 100,000 to 30 million (taxes chapter)
STATUTORY_PHI2 = 5.0e-8

# Effective marginal tax on household capital income (see above), and the
# GS form that makes it flat at any income (as OG-ETH does)
CAPITAL_INCOME_MTR = 0.08
FLAT_GS_PHI1, FLAT_GS_PHI2 = 1.0, 20000.0


def capital_mtry_params():
    """OG-Core ``mtry_params``: the GS function flat at CAPITAL_INCOME_MTR."""
    return [[[CAPITAL_INCOME_MTR, FLAT_GS_PHI1, FLAT_GS_PHI2]]]


def capital_noncompliance_rates(J=7):
    """Capital-income non-compliance: none (the flat rate is already net of
    untaxed and informal capital income)."""
    return [[0.0] * J]


def noncompliance_rates(compliance):
    """Non-compliance rate by lifetime-income group, one row (T x J).

    Args:
        compliance (scalar): share of statutory liability the covered
            groups pay

    Returns:
        list: [[rate_j for j]], 1 - coverage_j x compliance
    """
    return [np.round(1 - COVERAGE * compliance, 4).tolist()]
