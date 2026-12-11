"""
Tests of the remittance calibration in the packaged single-industry JSON.

Remittances are calibrated as a constant share of the baseline's GDP at
market prices. Holding that share takes two things: ``alpha_RM_1 ==
alpha_RM_T`` for the level, and a ``g_RM`` path that grows remittances with
the baseline's GDP (``gdp_share_g_RM``: its population growth ``g_n`` and
its detrended GDP growth, stored in ``ogphl/data/baseline_gdp_growth.csv``)
so ``aggregates.get_RM`` neither inflates nor deflates the share along the
transition. These tests pin the level against its source and assert the
share actually stays flat when GDP moves.

No model solve is involved.
"""

import json

from importlib.resources import files

import numpy as np
import pytest

from ogcore import aggregates as aggr
from ogcore.parameters import Specifications

from ogphl.targets import MODEL_PER_MARKET_GDP as K_MKT
from ogphl.update_baseline_demographics import (
    flat_share_g_RM,
    gdp_share_g_RM,
    load_baseline_gdp_growth,
)

# BSP full-year 2025: cash remittances US$35.63bn, which BSP reports as 7.3%
# of GDP, and personal remittances US$39.62bn. The model's RM is a household
# income inflow, so it takes the personal (BPM6) measure, not the narrower
# cash one BSP publishes the GDP ratio for.
BSP_CASH_SHARE_OF_GDP = 0.073
BSP_CASH_USD_BN = 35.63
BSP_PERSONAL_USD_BN = 39.62
EXPECTED_ALPHA_RM = 0.0812


@pytest.fixture(scope="module")
def packaged():
    return json.loads(
        files("ogphl").joinpath("ogphl_default_parameters.json").read_text()
    )


@pytest.fixture(scope="module")
def params(packaged):
    p = Specifications()
    spec = dict(packaged)
    if not hasattr(p, "initial_wealth_ratio"):
        # Installed ogcore predates PSLmodels/OG-Core#1189; the parameter
        # does not affect anything these tests assert (g_RM / eta_RM).
        spec.pop("initial_wealth_ratio", None)
    p.update_specifications(spec)
    return p


def test_alpha_rm_matches_bsp_personal_remittances(packaged):
    """The level is personal remittances / GDP, derived off BSP's own ratio,
    as a share of the model's Y (GDP before consumption taxes)."""
    derived = BSP_CASH_SHARE_OF_GDP * (BSP_PERSONAL_USD_BN / BSP_CASH_USD_BN)
    assert derived == pytest.approx(EXPECTED_ALPHA_RM, abs=5e-5)
    model = EXPECTED_ALPHA_RM * K_MKT
    assert packaged["alpha_RM_1"] == pytest.approx(model, abs=1e-6)
    assert packaged["alpha_RM_T"] == pytest.approx(model, abs=1e-6)


def test_alpha_rm_is_in_bsp_personal_remittance_band(packaged):
    """BSP research puts personal remittances at 8-9% of GDP since 2017 and
    cash at 7-8%. Guards against silently reverting to the cash measure."""
    assert 0.080 <= packaged["alpha_RM_1"] / K_MKT <= 0.090


def test_no_remittance_transition_path(packaged):
    """A level shift between the first period and the steady state would be a
    modeling choice; the calibration deliberately makes none."""
    assert packaged["alpha_RM_1"] == packaged["alpha_RM_T"]


def test_g_rm_holds_remittances_at_a_constant_share_of_changing_gdp(params):
    """The property the whole calibration rests on, with GDP that moves.

    ``get_RM`` compounds ``(1 + g_RM[t]) / (exp(g_y) * (1 + g_n[t-1]))`` for
    the first tG1 periods, so remittances keep their share of GDP only if
    g_RM carries GDP's own growth. A constant-GDP test cannot see this: an
    earlier rule that tracked g_n alone passed it while the solved baseline's
    share drifted between 8.08% and 8.48% of GDP.
    """
    T = params.T
    t = np.arange(T + params.S)
    Y = 1.0 + 0.3 * np.sin(t / 15.0) + 0.002 * t
    g_RM = gdp_share_g_RM(Y[1:T] / Y[: T - 1], params.g_y, params.g_n)
    params_moving = Specifications()
    params_moving.__dict__.update(params.__dict__)
    params_moving.g_RM = g_RM
    ratio = (
        aggr.get_RM(Y, params_moving, "TPI")[: params.tG1] / Y[: params.tG1]
    )
    assert np.allclose(ratio, params.alpha_RM_1, rtol=1e-10)


def test_g_rm_without_gdp_growth_drifts_when_gdp_moves(params):
    """The old rule (population growth only) loses the share once GDP per
    effective worker changes."""
    T = params.T
    t = np.arange(T + params.S)
    Y = 1.0 + 0.3 * np.sin(t / 15.0)
    params_old = Specifications()
    params_old.__dict__.update(params.__dict__)
    params_old.g_RM = flat_share_g_RM(params.g_y, params.g_n)
    params_old.tG1 = 20  # a window long enough for the drift to show
    ratio = aggr.get_RM(Y, params_old, "TPI")[:20] / Y[:20]
    assert ratio.max() - ratio.min() > 0.01


def test_packaged_g_rm_is_consistent_with_the_baseline_path(params, packaged):
    """g_RM is derived from g_n and the stored baseline GDP growth, so a
    demographics regeneration or a re-solved baseline that forgets to
    rewrite it leaves them inconsistent."""
    expected = gdp_share_g_RM(
        load_baseline_gdp_growth(), params.g_y, params.g_n
    )
    assert np.allclose(np.array(packaged["g_RM"]), expected, atol=1e-12)


def test_flat_share_g_rm_is_not_representable_as_a_scalar(params):
    """Documents why g_RM is a path: g_n moves enough over the transition that
    no single constant holds the share flat."""
    g_RM = flat_share_g_RM(params.g_y, params.g_n)
    assert g_RM.max() - g_RM.min() > 0.02


def test_steady_state_remittances_equal_alpha_rm_times_output(params):
    """SS mode ignores g_RM entirely -- the share there is alpha_RM_T alone."""
    assert aggr.get_RM(np.ones(1), params, "SS") == pytest.approx(
        params.alpha_RM_T
    )


def test_eta_rm_is_a_distribution(packaged):
    """eta_RM allocates all of aggregate remittances in every year:
    (T + S, S, J), each year sums to 1."""
    eta = np.array(packaged["eta_RM"])
    assert eta.shape == (400, 80, 7)
    assert eta.min() >= 0
    assert np.allclose(eta.sum(axis=(1, 2)), 1.0)


def test_eta_rm_reproduces_fies_2023_group_shares(packaged):
    """The group split reproduces the FIES 2023 shares in every year: the
    top 20% of people (j5+j6+j7) receive 48% of remittance value, the bottom
    quarter 6.6%. Guards against reverting to ogcore's population-
    proportional default (20% and 25%) or to the FIES 2000-06 split (72%
    and 1%)."""
    from ogphl.update_baseline_demographics import RM_GROUP_SHARES

    by_group = np.array(packaged["eta_RM"]).sum(axis=1)
    assert np.allclose(by_group, np.array(RM_GROUP_SHARES), atol=1e-6)
    assert np.allclose(by_group[:, 4:].sum(axis=1), 0.481, atol=0.002)
    assert np.allclose(by_group[:, 0], 0.066, atol=0.001)


def test_eta_rm_is_per_capita_within_groups(packaged):
    """Within a lifetime-income group every household of every age receives
    the same amount in each year: eta proportional to that year's age
    distribution in the group."""
    eta = np.array(packaged["eta_RM"])
    omega = np.array(packaged["omega"])
    per_hh = eta / np.maximum(omega, 1e-30)
    for t in (0, 50, 399):
        for j in range(7):
            assert np.allclose(per_hh[t, :, j], per_hh[t, 0, j], rtol=1e-8)


def test_eta_rm_regenerates_from_packaged_demographics(packaged):
    """The packaged matrix must match the constructor applied to the packaged
    population path -- a demographics regeneration that forgets eta_RM
    leaves the two inconsistent."""
    from ogphl.update_baseline_demographics import remittance_eta

    expected = remittance_eta(
        np.array(packaged["omega"]), np.array(packaged["lambdas"])
    )
    assert np.allclose(np.array(packaged["eta_RM"]), expected, atol=1e-12)
