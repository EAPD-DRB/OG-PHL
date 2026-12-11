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


def test_asset_income_is_the_latest_nta_profile():
    """The age shape is NTA private asset income per person, 2015, rising
    through working life and held at its last reported age (80)."""
    income, year = initial_wealth.asset_income_by_age([20, 40, 60, 80, 95])
    assert year == 2015
    assert income[0] < income[1] < income[2]
    assert income[4] == income[3]
    assert np.all(income >= 0)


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
    builder's shape (NTA asset income by age, split within ages by the
    seed's savings), then damped burn-in steps toward what households
    choose in the first period (examples/tune_ss.py --tpi, burn_in.json).
    It holds shares of initial wealth that sum to one, and wealth per
    person rises through the working ages."""
    shipped = np.array(packaged["initial_hhwealth_dist"])
    omega0 = np.array(packaged["omega"])[0]
    S = omega0.shape[0]
    assert shipped.shape == (S, 7)
    assert shipped.sum() == pytest.approx(1.0, abs=1e-9)
    assert np.all(shipped >= 0)
    per_person = shipped.sum(axis=1) / omega0.sum(axis=1)
    assert per_person[30] > per_person[10] > per_person[2]


def test_burn_in_moves_toward_the_period0_choice_and_joins_the_oldest():
    """One burn-in step moves life-cycle ages BURN_IN_STEP of the way to the
    period-0 choice; the oldest ages keep their shape but continue from the
    last life-cycle age, so wealth per person has no step at the cutoff
    (ported from OG-ETH)."""
    S, J, E = 80, 3, 20
    rng = np.random.default_rng(0)
    omega0 = rng.uniform(0.5, 1.5, (S, J))
    omega0 /= omega0.sum()
    start = rng.uniform(0.5, 1.5, (S, J))
    start[59:] *= 3.0  # a step at age 80
    chosen = rng.uniform(0.5, 1.5, (S, J))
    tpi = {"b_sp1_preTP": start, "b_sp1": chosen[np.newaxis]}
    dist = initial_wealth.burn_in_dist(tpi, omega0, E=E)
    assert np.isclose(dist.sum(), 1.0)
    pp = dist / omega0
    last = initial_wealth.BURN_IN_MAX_AGE - E - 2  # age 79
    assert np.allclose(pp[last + 1], pp[last])
    old = start[last + 1 :] / start[last + 1]
    assert np.allclose(pp[last + 1 :] / pp[last + 1], old)
    # a start that already equals the choice is a fixed point
    tpi_fixed = {"b_sp1_preTP": chosen, "b_sp1": chosen[np.newaxis]}
    assert initial_wealth.shape_gap(tpi_fixed, omega0) == pytest.approx(0.0)
