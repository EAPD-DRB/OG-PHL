"""
Tests of the capital block: stocks, depreciation, foreign ownership and the
initial household wealth anchor, all at current pesos (ogphl/capital.py).
No model solve.
"""

import json
from importlib.resources import files

import numpy as np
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
        assert np.allclose(packaged[key], derived[key], atol=1e-6), key


def test_depreciation_is_on_the_same_basis_as_the_stock():
    """PWT depreciates all capital at 4.61%; with public capital (nearly all
    structures) at PWT's structures rate, 2.1%, private capital depreciates
    at about 5.2%."""
    total = capital.PWT_DEPRECIATION_2023 / capital.PWT_CAPITAL_2023
    assert total == pytest.approx(0.0461, abs=1e-4)
    assert capital.private_depreciation_rate() == pytest.approx(
        0.0520, abs=1e-4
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


def test_foreign_claims_match_the_imf_series():
    """The end-2024 foreign claims on private capital in capital.py are the
    IMF's international investment position for the Philippines (BSP data),
    saved in ogphl/data/imf_external_PHL.csv; direct-investment income paid
    abroad, the world-rate evidence, comes from the same file."""
    import os

    import pandas as pd

    from ogphl import capital

    path = os.path.join(
        os.path.dirname(capital.__file__), "data", "imf_external_PHL.csv"
    )
    df = pd.read_csv(path).set_index(["indicator", "year"]).usd_bn
    assert df["D", 2024] == pytest.approx(
        capital.IIP_DIRECT_INVESTMENT_2024, abs=0.01
    )
    assert df["P_F5_MV", 2024] == pytest.approx(
        capital.IIP_PORTFOLIO_EQUITY_2024, abs=0.01
    )
    assert df["O_F4_S1Z_NV", 2024] == pytest.approx(
        capital.IIP_PRIVATE_LOANS_2024, abs=0.01
    )
    assert df["P_F3_S1Z_MV", 2024] == pytest.approx(
        capital.IIP_PRIVATE_DEBT_SECURITIES_2024, abs=0.01
    )
    # 2025 direct-investment income paid over the average inward stock:
    # 5.4% nominal (dividends, reinvested earnings and interest)
    ret = df["D_F_D4P", 2025] / ((df["D", 2024] + df["D", 2025]) / 2)
    assert ret == pytest.approx(0.054, abs=0.002)
