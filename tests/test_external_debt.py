"""
Tests of the government debt block in the packaged JSON: debt contracted
abroad (OG-Core's alpha_D_ext and r_D_ext_annual) and market (domestic)
debt. No model solve.

Sources: BTr Debt Indicators, December 2025 (stocks at end-2024, interest
in 2024 and 2025) and the BTr investor profile of peso government
securities in ADB, Asia Bond Monitor, March 2026.
"""

import json
from importlib.resources import files

import numpy as np
import pytest

from ogphl.targets import EXTERNAL_DEBT_SHARE, TARGETS
from ogphl.targets import MODEL_PER_MARKET_GDP as K_MKT

# End-2024 National Government debt, P million, and 2024 GDP
DOMESTIC_2024 = 10_930_415
EXTERNAL_2024 = 5_120_887
GDP_2024 = 26_446_369
# Effective nominal rate on external debt, 2024 and 2025: interest over the
# average stock (P223.5bn and P229.3bn)
EXTERNAL_RATE_NOMINAL = (0.04599 + 0.04281) / 2
FOREIGN_INFLATION = 0.02


@pytest.fixture(scope="module")
def packaged():
    return json.loads(
        files("ogphl").joinpath("ogphl_default_parameters.json").read_text()
    )


def test_external_debt_is_the_btr_external_stock(packaged):
    """Debt contracted abroad is the BTr's external debt: 19.36% of GDP at
    market prices at end-2024, then BESF FY2027 Table D.3's projections to
    end-2027 (21.7%), held after, converted to the model's Y."""
    from ogphl import market_basis as mb

    assert EXTERNAL_DEBT_SHARE == pytest.approx(
        EXTERNAL_2024 / GDP_2024, abs=5e-5
    )
    assert mb.EXTERNAL_DEBT_PATH[0] == EXTERNAL_DEBT_SHARE
    assert mb.EXTERNAL_DEBT_PATH[-1] == pytest.approx(0.2166, abs=1e-4)
    assert np.allclose(
        packaged["alpha_D_ext"],
        np.array(mb.EXTERNAL_DEBT_PATH) * K_MKT,
        atol=1e-6,
    )


def test_external_rate_is_real_in_output_units(packaged):
    """The foreign-currency effective rate less foreign inflation (the real
    exchange rate held constant)."""
    assert packaged["r_D_ext_annual"] == pytest.approx(
        [EXTERNAL_RATE_NOMINAL - FOREIGN_INFLATION], abs=1e-4
    )


def test_initial_market_debt_is_domestic_debt(packaged):
    """initial_debt_ratio is the domestic part of end-2024 general-government
    debt, consolidated: national-government peso debt (the BTr's 41.3% of
    GDP) less what government holds on itself (sinking fund 2.8, social
    security institutions 4.9) plus local governments' debt (0.9); with the
    external part, all debt starts at the 53.9% of GDP the FY2026 Fiscal
    Risks Statement reports (national government gross: 60.7%)."""
    domestic = DOMESTIC_2024 / GDP_2024 - 0.028 - 0.049 + 0.009
    assert packaged["initial_debt_ratio"] == pytest.approx(
        domestic * K_MKT, abs=1e-5
    )
    total = (
        packaged["initial_debt_ratio"] + packaged["alpha_D_ext"][0]
    ) / K_MKT
    assert total == pytest.approx(0.539, abs=1e-3)


def test_long_run_anchor_is_all_debt(packaged):
    """debt_ratio_ss is market debt: the anchor on all debt (the
    government's 60% for national-government debt, 53.2% consolidated) less
    the external debt held after 2027; the premium's slope is set at the
    same anchor."""
    anchor = TARGETS["D/Y"][0]
    total = packaged["debt_ratio_ss"] + packaged["alpha_D_ext"][-1]
    assert anchor == pytest.approx(0.532)
    assert total == pytest.approx(anchor * K_MKT, abs=1e-5)
    # the premium's slope at the anchor is 3 basis points per point of debt
    # (market-price GDP), and its curvature 0.04
    x0 = anchor * K_MKT
    slope_model = packaged["r_gov_DY"] + 2 * packaged["r_gov_DY2"] * x0
    assert slope_model * K_MKT == pytest.approx(0.03, abs=1e-4)
    assert packaged["r_gov_DY2"] * K_MKT**2 == pytest.approx(0.04, abs=1e-5)


def test_foreign_share_of_market_debt_is_non_residents_peso_holdings(
    packaged,
):
    """Non-residents' share of peso government securities, 4.2% at
    end-2024 and 4.8% at end-2025; not the external debt's 20% of GDP,
    which an earlier version used."""
    # 4.2% of national-government peso debt, as a share of the consolidated
    # general-government market debt
    assert packaged["initial_foreign_debt_ratio"] == pytest.approx(
        0.042
        * (DOMESTIC_2024 / GDP_2024)
        / (packaged["initial_debt_ratio"] / K_MKT),
        abs=1e-3,
    )
    # new issues: 4.8% at end-2025, on the same consolidated basis
    assert packaged["zeta_D"][0] == pytest.approx(
        0.048
        * (DOMESTIC_2024 / GDP_2024)
        / (packaged["initial_debt_ratio"] / K_MKT),
        abs=1e-3,
    )


def test_r_gov_is_a_data_path_net_of_the_premium(packaged):
    """r_gov is set from data, not tuned: scale 0 and a shift path from a
    rollover of the effective rate on domestic debt (BESF, DBCC), real by the
    GDP deflator, net of the debt premium at the starting debt, so that at
    today's debt r_gov equals the path: 4.0% in 2025, 0.7% in 2026, about
    2.7% in the long run."""
    from ogphl import market_basis as mb

    assert packaged["r_gov_scale"] == [0.0]
    x0 = packaged["initial_debt_ratio"] + packaged["alpha_D_ext"][0]
    premium = packaged["r_gov_DY"] * x0 + packaged["r_gov_DY2"] * x0**2
    r_gov = -np.array(packaged["r_gov_shift"]) + premium
    assert r_gov[0] == pytest.approx(0.040, abs=1e-3)
    assert r_gov[1] == pytest.approx(0.007, abs=1e-3)
    assert r_gov[-1] == pytest.approx(0.027, abs=1e-3)
    assert np.allclose(r_gov, mb.r_gov_target_path(), atol=2e-5)


def test_foreign_capital_is_paid_the_world_rate(packaged):
    """Foreign-owned capital earns the world rate (OG-Core's
    foreign_capital_paid_world_rate), the return at which it is supplied
    and close to what foreign direct investors earn (about 3-4% real), not
    the households' pooled return; the difference stays with domestic
    owners."""
    assert packaged["foreign_capital_paid_world_rate"] is True
    assert packaged["world_int_rate_annual"] == [0.045]
