"""
Tests of the capital block: stocks, depreciation, foreign ownership and the
initial household wealth anchor, all at current pesos (ogphl/capital.py).
No model solve.
"""

import json
from importlib.resources import files

import pytest

from ogphl import capital, market_basis
from ogphl.targets import TRANSITION_TARGETS


@pytest.fixture(scope="module")
def packaged():
    return json.loads(
        files("ogphl").joinpath("ogphl_default_parameters.json").read_text()
    )


def test_capital_is_measured_in_current_pesos():
    """PWT's cn/cgdpo (3.96 in 2023) mixes the price levels of capital and
    output; current-peso capital over current-peso GDP is 2.418."""
    assert capital.total_capital_ratio() == pytest.approx(2.4177, abs=1e-4)
    assert capital.private_capital_ratio() == pytest.approx(1.957, abs=1e-3)
    assert capital.public_capital_ratio() == pytest.approx(0.460, abs=1e-3)


def test_packaged_values_follow_the_sources(packaged):
    """Every capital-block parameter is the derivation (initial public
    capital net of investment leakage, ogphl/market_basis.py)."""
    derived = market_basis.model_parameters()
    for key in capital.model_parameters():
        assert packaged[key] == pytest.approx(derived[key], abs=1e-6), key


def test_depreciation_is_on_the_same_basis_as_the_stock():
    """PWT depreciates all capital at 4.61%; with public capital at 2%,
    private capital depreciates at about 5.2%."""
    total = capital.PWT_DEPRECIATION_2023 / capital.PWT_CAPITAL_2023
    assert total == pytest.approx(0.0461, abs=1e-4)
    assert capital.private_depreciation_rate() == pytest.approx(
        0.0522, abs=1e-4
    )


def test_transition_targets_match_the_construction():
    assert TRANSITION_TARGETS["K_f/K[2025]"][0] == pytest.approx(
        capital.foreign_capital_share(), abs=5e-4
    )
    assert TRANSITION_TARGETS["B/Y[2025]"][0] == pytest.approx(
        capital.initial_wealth_ratio(), abs=5e-4
    )
    assert TRANSITION_TARGETS["K/Y[2025]"][0] == pytest.approx(
        capital.private_capital_ratio(), abs=5e-4
    )


def test_wealth_is_capital_plus_resident_held_market_debt():
    """B = K_d + D_d: the model's own identity, so the anchor uses the same
    debt split as the packaged debt parameters (external debt is held
    abroad and is not household wealth)."""
    kd = capital.private_capital_ratio() * (
        1 - capital.foreign_capital_share()
    )
    dd = capital.DOMESTIC_DEBT_SHARE_2024 * (
        1 - capital.NONRESIDENT_SHARE_OF_MARKET_DEBT
    )
    assert capital.initial_wealth_ratio() == pytest.approx(kd + dd)
