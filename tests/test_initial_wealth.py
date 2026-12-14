"""
Tests of the initial distribution of household wealth. No model solve.
"""

import json
import os

import numpy as np
import pytest

from ogphl import initial_wealth

CUR_PATH = os.path.abspath(os.path.dirname(__file__))
JSON_PATH = os.path.join(
    CUR_PATH, "..", "ogphl", "ogphl_default_parameters.json"
)


@pytest.fixture(scope="module")
def packaged():
    with open(JSON_PATH) as f:
        return json.load(f)


def test_asset_income_averages_the_nta_profiles():
    """NTA private asset income per person, the comparison line of the
    wealth-by-age figure, is the average of 2005, 2010 and 2015, rising
    through working life and held at its last reported age."""
    income, years = initial_wealth.asset_income_by_age([20, 40, 60, 95, 100])
    assert years == [2005, 2010, 2015]
    assert income[0] < income[1] < income[2]
    assert income[4] == income[3]
    assert np.all(income >= 0)


def test_start_matches_the_cfs_age_bands(packaged):
    """Wealth per person in the packaged start, relative to the adult mean,
    is the CFS 2021 level in each band (0.75 at 25-44, 1.4 at 45-64, 1.7 at
    65+), up to the small rescaling that keeps the adult mean at one."""
    dist = np.array(packaged["initial_hhwealth_dist"])
    omega0 = np.array(packaged["omega"])[0]
    pop = omega0.sum(axis=1)
    pp = dist.sum(axis=1) / pop
    pp = pp / np.average(pp, weights=pop)
    ages = np.arange(21, 21 + len(pop))
    for lo, hi, level in initial_wealth.CFS_BANDS[1:]:
        band = (ages >= lo) & (ages <= (hi or ages.max()))
        assert np.average(pp[band], weights=pop[band]) == pytest.approx(
            level, rel=0.06
        )
    # smooth: wealth per person rises with age to the old-age plateau, and
    # 75+ holds on average what 65-74 holds
    assert np.all(np.diff(pp[ages <= 70]) > 0)
    old = (ages >= 65) & (ages < initial_wealth.OLD_AGE_SPLIT)
    oldest = ages >= initial_wealth.OLD_AGE_SPLIT
    assert np.average(pp[old], weights=pop[old]) == pytest.approx(
        np.average(pp[oldest], weights=pop[oldest]), rel=1e-3
    )


def test_distribution_shape_and_sum():
    """An S x J matrix of shares of aggregate wealth, as OG-Core requires."""
    omega0 = np.full((80, 7), 1 / 560)
    b_ss = np.tile(np.linspace(0.1, 5, 80)[:, None], (1, 7))
    dist = initial_wealth.initial_hhwealth_dist(omega0, b_ss, 20)
    assert dist.shape == (80, 7)
    assert dist.sum() == pytest.approx(1.0)
    assert np.all(dist >= 0)
    # with no difference across groups in b_ss, each age is split by
    # population, equally here
    assert np.allclose(dist / dist.sum(axis=1, keepdims=True), 1 / 7)


def test_packaged_distribution_is_a_valid_start(packaged):
    """The packaged matrix is the starting wealth by age and group: the
    builder's shape (the smoothest curve through the CFS 2021 bands, split
    within ages by the seed's savings). It holds shares of initial wealth
    that sum to one, and wealth per person rises through the working ages."""
    shipped = np.array(packaged["initial_hhwealth_dist"])
    omega0 = np.array(packaged["omega"])[0]
    S = omega0.shape[0]
    assert shipped.shape == (S, 7)
    assert shipped.sum() == pytest.approx(1.0, abs=1e-9)
    assert np.all(shipped >= 0)
    per_person = shipped.sum(axis=1) / omega0.sum(axis=1)
    assert per_person[30] > per_person[10] > per_person[2]
