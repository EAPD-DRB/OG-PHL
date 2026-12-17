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
OG-Core taxes the whole return on the household's single portfolio (r_p
times wealth: domestically owned private capital and resident-held
government debt), and the return on capital is already after the business
tax, so the rate is the personal-layer tax per peso of portfolio income,
each statutory rate weighted by its income share:
- government debt, 5.3% of portfolio income in 2025 (the model's own
  shares): a 20% final tax on nominal interest (RA 12214), 27% of the real
  return at the 5.51% effective rate;
- corporate capital, about 63%: dividends 10% times the share paid out
  (30-60%, an assumption; no source found), plus 15% on realised gains on
  unlisted shares; listed shares pay a 0.1% transaction tax;
- household businesses, about 27%: the income-tax schedule times the
  covered groups' compliance (0.49), and many earn below the PHP 250,000
  zero bracket (an assumption);
- owner-occupied dwellings, about 5%: imputed rent is untaxed.
The capital-income shares are PSA's 2023 income and outlay accounts
(corporate and household operating surplus, through the ECB's IDCS) less
land rents and profits as in ogphl/market_basis.py; they add to 39.1% of
GDP, against the model's 38.8%. Range 3.3-9.1%, central 5.8%: 6%. The tax
actually paid on capital income still comes from the TRAIN effective-rate
function on total income.
"""

import numpy as np

from ogphl.pensions import COVERAGE

# GS scale parameter fitted to the TRAIN schedule (RA 10963, from 2023) by
# least squares over incomes of PHP 100,000 to 30 million (taxes chapter)
STATUTORY_PHI2 = 5.0e-8

# Effective marginal tax on household capital income (see above), and the
# GS form that makes it flat at any income (as OG-ETH does)
CAPITAL_INCOME_MTR = 0.06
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
