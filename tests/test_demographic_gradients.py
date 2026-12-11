"""
Tests of the income gradients in fertility and mortality. No model solve.
"""

import inspect

import numpy as np
import pytest

from ogphl import income
from ogphl.demographic_gradients import (
    DEMOG_FINAL_DATA_YEAR,
    DEMOG_FIXPER_FROM_END,
    adult_gradient,
    demographic_gradients,
    _library_tables,
    GRADIENT_FILE,
    FERTILITY_OFFSET_FILE,
    GENERAL_GRADIENT_FILE,
)

# fixed rates so the tests need no data download: 4% births per person at
# every age, 1% mortality, 2% infant mortality, held over 400 rows
RATES = {
    "fert": np.full((400, 100), 0.04),
    "mort": np.full((400, 100), 0.01),
    "infmort": np.full(400, 0.02),
    "first_year": 2023,
}


def test_dhs_gradients_are_the_2022_philippine_values():
    """Fertility, infant and child (ages 1-4) mortality gradients are the
    Philippines' DHS 2022 wealth-quintile slopes (EAPD-DRB/Demographic-
    Gradients), passed as gradient / (100 (1 - p)); fertility adds the
    library's pooled age offsets (-0.78 at 15-19, +0.32 at 30-34)."""
    g = demographic_gradients(20, 80, 0.0, rates=RATES)
    assert g["infmort_gradient"] == pytest.approx(
        -1.603953 / (100 * 0.98), rel=1e-5
    )
    fert = g["fert_gradient"][0] * 100 * 0.96
    assert fert[17] == pytest.approx(-0.986426 - 0.77754, abs=1e-4)
    assert fert[32] == pytest.approx(-0.986426 + 0.32450, abs=1e-4)
    mort = g["mort_gradient"][0] * 100 * 0.99
    assert mort[0] == 0 and mort[2] == pytest.approx(-2.947201, abs=1e-5)


def test_adult_mortality_is_the_library_general_gradient():
    """No Philippine adult measurement: the 45q15 gradient is the library's
    income rule at GDP per capita (PPP, 2021 $) of $10,748 in 2025, -1.04,
    plus the age-band offsets; 5-14 take the 15-29 value, and the gradient
    falls from its 45-59 value at 60 to 0 at 75. It steepens with income up
    to the rule's $18,000 limit and is held there."""
    g = demographic_gradients(20, 80)["mort_gradient"]
    assert g[20] == pytest.approx(-1.445, abs=1e-3)
    assert g[10] == g[20]
    assert g[35] == pytest.approx(-1.219, abs=1e-3)
    assert g[50] == pytest.approx(-0.832, abs=1e-3)
    assert g[60] == pytest.approx(g[50]) and g[67] == pytest.approx(
        g[50] * 8 / 15
    )
    assert np.all(g[75:] == 0)
    _, _, rule, _ = _library_tables(
        GRADIENT_FILE, FERTILITY_OFFSET_FILE, GENERAL_GRADIENT_FILE
    )
    assert adult_gradient(1e6, rule) == pytest.approx(
        adult_gradient(18000.0, rule)
    )
    assert adult_gradient(18000.0, rule) < adult_gradient(10747.55, rule)


def test_mortality_gradient_follows_income_over_time():
    """By period and single age; zero at age 0 and the final age; steeper
    as GDP per head grows, then constant once it passes $18,000."""
    m = demographic_gradients(20, 80, 0.03, rates=RATES)["mort_gradient"]
    assert m.shape == (400, 100)
    assert np.all(m[:, 0] == 0) and np.all(m[:, -1] == 0)
    assert m[30, 40] < m[2, 40] < 0
    assert m[-1, 40] == pytest.approx(m[-2, 40])


def test_demographic_window_and_freeze():
    """UN data are read to 2098 (the last usable year of the projection), so
    the long-run population follows the UN's rates, and the population is
    held from the last period of the time path (OG-Core#1293)."""
    assert DEMOG_FINAL_DATA_YEAR == 2098
    assert DEMOG_FIXPER_FROM_END == 1


def test_earnings_gini_target_is_the_2023_income_gini():
    """The e-matrix tilt targets the World Bank PIP 2023 income Gini, the same
    income concept as the US reference (41.5), not the consumption Gini."""
    default = inspect.signature(income.get_e_interp).parameters[
        "gini_to_match"
    ]
    assert default.default == 39.3


def test_earnings_age_shape_is_the_domestic_nta_ratio_per_hour():
    """The US earnings curves are reshaped by the ratio of Philippine
    domestic labour income per hour (NTA 2015 less overseas workers' pay)
    to US NTA labour income per hour (nearest year, 2011), each divided by
    hours per person at fine ages (Philippine Labour Force Survey single
    ages, US Current Population Survey five-year bands), normalised over
    ages 20-64 and held flat from 67. It falls steadily from 55 to 67."""
    f = income.get_age_shape_factor(20, 80)
    assert f.shape == (80,)
    assert np.all(f[47:] == f[47])
    assert np.all(np.diff(f[35:48]) <= 0)
    # ages 20, 25, 30, 40, 55, 60, 64, 67+
    for age, val in [
        (20, 2.34),
        (25, 1.59),
        (30, 1.20),
        (40, 0.95),
        (55, 0.91),
        (60, 0.80),
        (64, 0.61),
        (67, 0.44),
    ]:
        assert f[age - 20] == pytest.approx(val, abs=0.01)
    phl = income._load_nta_profile("PHL")
    assert max(phl) == 2015


def test_overseas_workers_pay_matches_the_published_totals():
    """OFW pay by age sums to PIDS DP 2018-43 Table 1B (2015) in each broad
    age group, is zero below 15, and leaves domestic labour income positive
    at every working age; it is a third of NTA labour income at 25-44."""
    ofw = income.ofw_earnings_per_person(2015)
    pop = income._load_nta_population(2015)
    for (lo, hi), total in income.OFW_TOTALS_2015.items():
        assert np.sum(ofw[lo:hi] * pop[lo:hi]) == pytest.approx(
            total, rel=1e-9
        )
    assert np.all(ofw[:15] == 0)
    dom = income.domestic_labor_income(2015)
    assert np.nanmin(dom[15:91]) > 0
    yl = income._load_nta_profile("PHL")[2015]
    share = np.sum((ofw * pop)[25:45]) / np.nansum((yl * pop)[25:45])
    assert 0.33 < share < 0.42
    # NTA population counts OFWs (census basis): about 101.9 million in 2015
    assert pop.sum() == pytest.approx(101.9e6, rel=0.01)
