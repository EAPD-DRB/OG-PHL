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
"""

import numpy as np

from ogphl.pensions import COVERAGE

# GS scale parameter fitted to the TRAIN schedule (RA 10963, from 2023) by
# least squares over incomes of PHP 100,000 to 30 million (taxes chapter)
STATUTORY_PHI2 = 5.0e-8


def noncompliance_rates(compliance):
    """Non-compliance rate by lifetime-income group, one row (T x J).

    Args:
        compliance (scalar): share of statutory liability the covered
            groups pay

    Returns:
        list: [[rate_j for j]], 1 - coverage_j x compliance
    """
    return [np.round(1 - COVERAGE * compliance, 4).tolist()]
