"""
Tests of the calibration dashboard targets (2025 and steady state). No model
solve.
"""

import numpy as np

import pytest

from ogphl.targets import (
    CONS_TAX_SHARE,
    MODEL_PER_MARKET_GDP,
    TARGETS,
    TRANSITION_TARGETS,
    ss_moments,
    tpi_moments,
)

SS_KEYS = [
    "Y",
    "C",
    "I",
    "I_total",
    "I_g",
    "G",
    "iit_revenue",
    "payroll_tax_revenue",
    "business_tax_revenue",
    "cons_tax_revenue",
    "wealth_tax_revenue",
    "bequest_tax_revenue",
    "total_tax_revenue",
    "r_gov",
    "D",
    "D_f",
    "TR",
    "agg_pension_outlays",
    "K_f",
    "K",
    "RM",
    "B",
    "BQ",
    "r",
    "factor",
]


def test_every_target_has_a_value_and_a_source():
    for name, (value, source) in TARGETS.items():
        assert np.isfinite(value), name
        assert isinstance(source, str) and source.strip(), name


def test_steady_state_targets_have_model_moments():
    """Every steady-state target has a matching model moment; the
    initial-wealth anchor is a transition-path target, read elsewhere."""
    ss = {k: np.array(1.0) for k in SS_KEYS}
    moments = ss_moments(ss)
    for name in TARGETS:
        if name.endswith("anchor"):
            continue
        assert name in moments, name


def test_moments_are_shares_of_market_price_gdp():
    """Model ratios are divided by Y plus consumption tax, GDP at market
    prices, the basis every data target is published on."""
    ss = {k: np.array(1.0) for k in SS_KEYS}
    ss["cons_tax_revenue"] = np.array(0.1)
    m = ss_moments(ss)
    assert m["PIT/Y"] == pytest.approx(1 / 1.1)
    assert m["GDP mkt / Y"] == pytest.approx(1.1)


def test_investment_is_the_resource_constraints_not_with_immigrant_wealth():
    """Investment rows and net exports use the resource constraint's I, not
    I_total, which also counts the wealth immigrants bring in: C + I + I_g +
    G + NX is the model's output."""
    ss = {k: np.array(1.0) for k in SS_KEYS}
    ss.update(Y=np.array(10.0), I=np.array(2.0), I_total=np.array(2.5))
    m = ss_moments(ss)
    assert m["(I+I_g)/Y"] == pytest.approx(3.0 / 11.0)
    tpi = {k: np.ones(5) for k in SS_KEYS}
    tpi.update(Y=np.full(5, 10.0), I=np.full(5, 2.0), I_total=np.full(5, 2.5))
    tpi.update(D_ext=np.zeros(5), debt_service_ext=np.zeros(5))
    tpi.update(
        total_primary_government_outlays=np.ones(5), iit_revenue=np.ones(5)
    )
    mt = tpi_moments(tpi, 0)
    assert mt["I/Y[2025]"] == pytest.approx(2.0 / 11.0)
    assert mt["I/Y[2025-29]"] == pytest.approx(2.0 / 11.0)
    nx = mt["NX/Y[2025]"] * 11.0
    assert 1.0 + 2.0 + 1.0 + 1.0 + nx == pytest.approx(10.0)


def test_steady_state_values_goods_at_their_prices_with_several_industries():
    """With several industries, consumption, government spending and public
    investment are valued at their prices, so the expenditure side adds up
    to the model's output."""
    from types import SimpleNamespace

    ss = {k: np.array(1.0) for k in SS_KEYS}
    ss.update(
        Y=np.array(10.0),
        C_i=np.array([2.0, 3.0]),
        p_i=np.array([1.5, 0.5]),
        G=np.array(2.0),
        p_g=np.array(0.8),
        I_g=np.array(1.0),
        p_Ig=np.array(1.2),
        I=np.array(2.0),
        cons_tax_revenue=np.array(1.0),
    )
    p = SimpleNamespace(M=3, trade_by_industry=False)
    m = ss_moments(ss, p)
    C, G, I_g = 4.5, 1.6, 1.2
    assert m["G/Y"] == pytest.approx(G / 11.0)
    assert m["I_g/Y"] == pytest.approx(I_g / 11.0)
    assert m["C/Y purch."] == pytest.approx((C + 1.0) / 11.0)
    nx = m["NX/Y"] * 11.0
    assert C + 2.0 + I_g + G + nx == pytest.approx(10.0)
    # one industry: every price is one, as before
    assert ss_moments(ss)["G/Y"] == pytest.approx(2.0 / 11.0)


def test_market_to_model_factor_matches_the_cons_tax_target():
    """A data share x of market GDP is x * MODEL_PER_MARKET_GDP of the
    model's Y when consumption tax is CONS_TAX_SHARE of market GDP."""
    tax = CONS_TAX_SHARE * MODEL_PER_MARKET_GDP  # as a share of Y
    assert 1 + tax == pytest.approx(MODEL_PER_MARKET_GDP)
    assert TRANSITION_TARGETS["cons tax/Y[2025]"][0] == CONS_TAX_SHARE


def test_transition_targets_have_model_moments():
    """The taxes, transfers, the spending path, the pension benefit scale, the
    foreign-capital share and patience are tuned to the first transition
    period (patience to the 2025-29 average); each target has a moment
    there."""
    keys = SS_KEYS + [
        "total_primary_government_outlays",
        "r_p",
        "debt_service_ext",
        "D_ext",
    ]
    tpi = {k: np.ones(5) for k in keys}
    moments = tpi_moments(tpi)
    for name in TRANSITION_TARGETS:
        assert name in moments, name


def test_payments_abroad_use_the_return_paid_on_foreign_capital():
    """Payments abroad count foreign-owned capital at the world rate when
    the run set foreign_capital_paid_world_rate, and at the households'
    return otherwise; government debt held abroad earns the households'
    return either way."""
    from types import SimpleNamespace

    keys = SS_KEYS + [
        "total_primary_government_outlays",
        "r_p",
        "debt_service_ext",
        "D_ext",
    ]
    tpi = {k: np.ones(5) for k in keys}
    tpi.update(
        r_p=np.full(5, 0.12),
        K_f=np.full(5, 2.0),
        D_f=np.full(5, 0.5),
        debt_service_ext=np.zeros(5),
    )
    Y = tpi["Y"][0] + tpi["cons_tax_revenue"][0]
    on = SimpleNamespace(
        foreign_capital_paid_world_rate=True,
        world_int_rate=np.full(5, 0.045),
    )
    off = SimpleNamespace(
        foreign_capital_paid_world_rate=False,
        world_int_rate=np.full(5, 0.045),
    )
    paid_on = tpi_moments(tpi, 0, on)["paid abroad/Y[2025]"]
    assert np.isclose(paid_on, (0.045 * 2.0 + 0.12 * 0.5) / Y)
    for p in (off, None):
        paid = tpi_moments(tpi, 0, p)["paid abroad/Y[2025]"]
        assert np.isclose(paid, 0.12 * 2.5 / Y)


def test_wealth_rundown_is_one_when_wealth_is_flat_within_cohorts():
    """With no growth and the same wealth at every age, a cohort keeps its
    wealth: the within-cohort ratio is one; with growth, the ratio adds the
    cohort term exp(g_y x the age gap) to the cross-section ratio."""
    from types import SimpleNamespace

    from ogphl.targets import WEALTH_RUNDOWN, wealth_rundown

    S, J = 80, 2
    p = SimpleNamespace(
        omega_SS=np.full(S, 1 / S), lambdas=np.array([0.5, 0.5]), g_y=0.0, S=S
    )
    b = np.ones((S, J))
    assert wealth_rundown({"b_s": b}, p) == pytest.approx(1.0, abs=1e-12)
    p.g_y = 0.03
    assert wealth_rundown({"b_s": b}, p) > 1.0
    assert 0.7 < WEALTH_RUNDOWN[0] < 1.3
