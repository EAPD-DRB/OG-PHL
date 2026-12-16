"""
Tests of how government transfers are shared across households and over
time. No model solve.
"""

import json
from importlib.resources import files

import numpy as np
import pytest

from ogphl import market_basis, transfers
from ogphl.targets import TRANSITION_TARGETS


@pytest.fixture(scope="module")
def packaged():
    path = files("ogphl").joinpath("ogphl_default_parameters.json")
    return json.loads(path.read_text())


def test_programs_add_up_to_the_transfer_target():
    """The programs sum to the 2024 transfer target: 2.05% of GDP
    (PHP 26,446.4 billion), uniformed-service pensions included."""
    total = sum(v[0] for v in transfers.TRANSFER_PROGRAMS.values())
    assert total / 26446.4 == pytest.approx(
        TRANSITION_TARGETS["TR/Y[2025]"][0], abs=5e-4
    )


def test_each_program_pays_the_same_per_eligible_person(packaged):
    """A program alone: every eligible person receives the same amount,
    nobody else anything, in every year."""
    omega = np.array(packaged["omega"])
    one = {"social pension": transfers.TRANSFER_PROGRAMS["social pension"]}
    eta = transfers.transfer_eta(omega, one)
    per = eta / omega
    for t in (0, 100):
        paid = per[t][per[t] > 0]
        assert np.allclose(paid, paid[0])
        assert np.all(per[t, :40] == 0)  # nobody under 60
        assert np.all(per[t, :, 2:] == 0)  # only the two poorest groups


def test_benefit_per_person_holds_relative_to_gdp_per_adult(packaged):
    """Each program's benefit per eligible person is a constant share of GDP
    per adult: alpha_T x eta / omega stays fixed over time for an eligible
    cell, so transfers' share of GDP rises as the eligible population
    grows."""
    omega = np.array(packaged["omega"])
    alpha_T = np.array(packaged["alpha_T"])
    eta = np.array(packaged["eta"])
    T = len(alpha_T)
    per = alpha_T.reshape(-1, 1, 1) * eta[:T] / omega[:T]
    s, j = 50, 0  # age 70, poorest group: social pension, AICS
    # alpha_T is stored to 6 decimals
    assert np.allclose(per[:, s, j], per[0, s, j], rtol=1e-4)
    assert alpha_T[-1] > alpha_T[0]


def test_packaged_transfers_match_the_builders(packaged):
    """eta and alpha_T in the JSON are the builders' output from the
    packaged population, so neither can drift from the demographics."""
    omega = np.array(packaged["omega"])
    assert np.allclose(
        np.array(packaged["eta"]), transfers.transfer_eta(omega), atol=1e-12
    )
    assert (
        packaged["alpha_T"]
        == market_basis.model_parameters(packaged)["alpha_T"]
    )


def test_gsis_benefits_add_up_to_the_audited_total():
    """GSIS old-age pensions (an estimate) plus its other benefits (a
    transfer) are its audited 2024 social-insurance benefits."""
    from ogphl import pensions

    other = transfers.TRANSFER_PROGRAMS["GSIS other benefits"][0]
    assert pensions.GSIS_OLD_AGE_2024 + other == pytest.approx(
        pensions.GSIS_SOCIAL_INSURANCE_2024, abs=0.01
    )


def test_uniformed_pensions_are_a_transfer_from_56():
    """Military and uniformed personnel pensions are paid as a transfer to
    the covered groups from the compulsory retirement age, 56."""
    amount, ages, groups = transfers.TRANSFER_PROGRAMS["uniformed pensions"]
    assert amount == pytest.approx(129.82)
    assert ages == (56, 99)
    assert groups == "coverage"
