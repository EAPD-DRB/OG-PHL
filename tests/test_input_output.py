"""
Tests of the multi-industry overlay (input_output.py). No model solve.
"""

import json
from importlib.resources import files

import numpy as np
import pytest
from ogcore import firm
from ogcore.parameters import Specifications

from ogphl import input_output as io


def _json(name):
    return json.loads(files("ogphl").joinpath(name).read_text())


@pytest.fixture(scope="module")
def built():
    return io.build(write=False)


@pytest.fixture(scope="module")
def table():
    return io.table()


@pytest.fixture(scope="module")
def specs():
    p = Specifications()
    for name in (
        "ogphl_default_parameters.json",
        "ogphl_multi_industry_parameters.json",
    ):
        p.update_specifications(_json(name))
    return p


def test_overlay_reproduces(built):
    """The packaged overlay is what the builder writes."""
    packaged = _json("ogphl_multi_industry_parameters.json")
    assert sorted(built) == sorted(packaged)
    for k in built:
        np.testing.assert_allclose(
            np.asarray(built[k], float),
            np.asarray(packaged[k], float),
            rtol=1e-12,
            atol=0,
            err_msg=k,
        )


def test_mappings(table):
    """Every mapping covers each SAM code once; electricity is one industry
    and one good on its own (ogclews-link); construction is last."""
    _, a, c, _, _ = table
    io.check_mappings(a, c)


def test_table_matches_the_accounts(table):
    """The rebalanced table balances and has PSA's 2025 value added by
    group, spending, trade and taxes on products (billions of pesos, to the
    rebalancing's tolerance)."""
    s, a, c, h, f = table
    na = io.national_accounts()
    assert np.abs(s.sum(axis=1) - s.sum(axis=0)).max() < 1e-2
    va = s.loc[f, a].sum()
    for g, (_, codes) in io.NA_GROUPS.items():
        assert va[codes].sum() == pytest.approx(na["gva"][g], abs=1e-4)
    hh = s.loc[c, h].values.sum() + s.loc[a, h].values.sum()
    assert hh == pytest.approx(na["PFCE"], abs=1e-4)
    assert s.loc[c, "gov"].sum() == pytest.approx(na["GFCE"], abs=1e-4)
    assert s.loc[c, "s-i"].sum() == pytest.approx(na["GFCF"], abs=1e-4)
    assert s.loc[c, "row"].sum() == pytest.approx(na["exports"], abs=1e-4)
    assert s.loc["row", c].sum() == pytest.approx(na["imports"], abs=1e-4)
    taxes = s.loc[["mtax", "stax"], c].values.sum()
    assert taxes == pytest.approx(na["product_taxes"], abs=1e-4)


def test_electricity_cells(table):
    """Electricity sales are the utility evidence: households at
    HOUSEHOLD_ELECTRICITY_SHARE of consumption, producers and government by
    class; none abroad."""
    s, a, c, h, _ = table
    na = io.national_accounts()
    assert s.loc["celec", h].sum() == pytest.approx(
        io.HOUSEHOLD_ELECTRICITY_SHARE * na["PFCE"], rel=1e-9
    )
    business = s.loc["celec", a].sum() + s.loc["celec", "gov"]
    expected = sum(io.BUSINESS_ELECTRICITY_2025.values())
    assert business == pytest.approx(expected, rel=1e-9)
    assert s.loc["celec", "row"] == 0
    # the VAT booked on households' electricity is the 12% rate on it
    vat = s.loc["stax", "celec"]
    assert vat == pytest.approx(
        s.loc["celec", h].sum() * io.ELECTRICITY_VAT / (1 + io.ELECTRICITY_VAT)
    )


def test_electricity_tax_rate(table):
    """Households pay the electricity VAT; the tax-by-good step gives
    electricity the 12% rate, not the VAT spread over every buyer."""
    s, a, c, h, _ = table
    _, tau_rel, _ = io.budget_and_taxes(s, a, c, h)
    assert tau_rel["Electricity"] == pytest.approx(io.ELECTRICITY_VAT)


def test_capital_shares_aggregate_to_the_single_model(built, table):
    """At the table's value-added mix, the private capital shares average
    the single model's gamma."""
    s = table[0]
    base = _json("ogphl_default_parameters.json")
    gamma, va, _, _ = io.capital_shares(s, base["gamma_g"][0])
    v = va / va.sum()
    assert float((gamma * v).sum()) == pytest.approx(
        base["gamma"][0], abs=5e-4
    )
    assert np.all(np.asarray(built["gamma"]) >= io.GAMMA_FLOOR)
    assert np.all(np.asarray(built["gamma"]) + base["gamma_g"][0] < 0.9)


def test_goods_units(built):
    """The consumption-good rows of io_matrix sum to 1/k, with k the
    composite price's units constant, so chi_n and chi_b need no
    conversion; the rows for government consumption, infrastructure and
    private capital sum to one."""
    al = np.asarray(built["alpha_c"])
    k = np.prod(al ** (-al))
    io_m = np.asarray(built["io_matrix"])
    n = built["I"]
    np.testing.assert_allclose(io_m[:n].sum(axis=1), 1 / k, atol=1e-12)
    np.testing.assert_allclose(io_m[n:].sum(axis=1), 1, atol=1e-12)
    np.testing.assert_allclose(sum(built["export_shares"]), 1, atol=1e-12)
    np.testing.assert_allclose(al.sum(), 1, atol=1e-12)


def test_consumption_tax_mean(built, table):
    """Consumption-tax rates by good average the single model's rate times
    the level tuned in the multi-industry model."""
    s, a, c, h, _ = table
    base = _json("ogphl_default_parameters.json")
    _, _, pretax = io.budget_and_taxes(s, a, c, h)
    w = pretax.values / pretax.sum()
    assert np.dot(w, built["tau_c"][0]) == pytest.approx(
        base["tau_c"][0][0] * io.MULTI_DIALS["tau_c_scale"], abs=1e-5
    )


def test_equal_prices_at_single_first_year(specs, table):
    """Z is in the single model's units with the public stock included: at
    the single model's first-year capital, labour and public stock, shared
    across industries as the builder shares them, OG-Core's own production
    function gives each industry its value added times its base-year scale,
    and prices times that scale, and returns, are then equal."""
    S = io.SINGLE_YEAR0
    g, gg = np.asarray(specs.gamma), np.asarray(specs.gamma_g)
    _, va, _, _ = io.capital_shares(table[0], gg[0])
    v = (va / va.sum()).values
    K = S["K"] * g * v / (g * v).sum()
    lab = (1 - g - gg) * v
    L = S["L"] * lab / lab.sum()
    Y = np.array(
        [
            firm.get_Y(K[m], S["K_g"], L[m], specs, "SS", m)
            for m in range(specs.M)
        ]
    )
    scale = io._relative(io.BASE_YEAR_Z_SCALE, v)
    np.testing.assert_allclose(Y / (S["Y"] * v * scale), 1, rtol=1e-3)
    p_m = firm.get_pm(1.0, Y, L, specs, "SS")
    np.testing.assert_allclose(p_m * scale / (p_m * scale)[-1], 1, rtol=1e-3)
    r = np.array(
        [firm.get_r(Y[m], K[m], p_m, specs, "SS", m) for m in range(specs.M)]
    )
    np.testing.assert_allclose(r, r[-1], atol=1e-4)


def test_parameters_load(specs):
    """The packaged parameters and the overlay load together (the setup of
    examples/run_og_phl_multi_industry.py)."""
    assert not specs.errors
    assert specs.io_matrix.shape == (specs.I, specs.M)


def test_packaged_table_reproduces(table):
    """data/SAM_PHL_2025.csv is the rebalanced table the builder writes."""
    s = table[0]
    packaged = io.read_sam(io.TABLE_PATH)
    assert list(packaged.index) == list(s.index)
    np.testing.assert_allclose(packaged.values, s.values, atol=1e-6)


def test_read_SAM_is_the_calibration_table():
    """read_SAM, the loader's name in earlier versions, returns the
    rebalanced table and is exported from the package."""
    import ogphl

    pd_testing = __import__("pandas").testing
    pd_testing.assert_frame_equal(ogphl.read_SAM(), io.read_sam(io.TABLE_PATH))


def test_link_reads_the_rebalanced_table(table):
    """ogclews-link reads the first data/*SAM*.csv with
    pd.read_csv(index_col=1, thousands=","): that is the rebalanced table,
    and its electricity cells are the calibration's."""
    import glob
    import os

    import pandas as pd

    hits = glob.glob(os.path.join(io.DATA, "*SAM*.csv"))
    assert min(hits) == io.TABLE_PATH
    link = pd.read_csv(min(hits), index_col=1, thousands=",").fillna(0)
    s, a, _, _, _ = table
    np.testing.assert_allclose(
        link.loc["celec", a].astype(float).values,
        s.loc["celec", a].values,
        atol=1e-6,
    )


def test_warm_start_guesses_fit_the_multi_industry_model(specs):
    """The shipped warm start gives the multi-industry steady state as many
    guesses as OG-Core's own start (the extra unknowns included)."""
    from ogcore import SS

    from ogphl import warm_start

    original = SS.SS_initial_guesses
    try:
        cold, _, _ = original(specs)
        assert warm_start.enable()
        warm, b, n = SS.SS_initial_guesses(specs)
    finally:
        SS.SS_initial_guesses = original
    assert len(warm) == len(cold)
    assert b.shape == (specs.S, specs.J) and n.shape == (specs.S, specs.J)


def test_infrastructure_is_construction(built):
    """Public infrastructure is the investment column's construction, so
    construction supplies more of it than of private capital."""
    rows = np.asarray(built["io_matrix"])[built["I"] :]
    construction = list(io.INDUSTRIES).index("Construction")
    assert rows[1, construction] > rows[2, construction] > 0.3
    assert built["import_shares"][-2] < built["import_shares"][-1]


def test_import_shares_by_good(built, table):
    """One import share for each good, then the other three categories,
    each good's from the table traced like the rest."""
    s, a, c, h, f = table
    _, imp, _ = io.final_demand_and_trade(s, a, c, h, f)
    shares = np.asarray(built["import_shares"])
    assert shares.shape == (built["I"] + 3,)
    goods = imp["goods"]
    assert goods["Fuels"] > 0.5 > goods["Food"]
    np.testing.assert_allclose(shares[: built["I"]], goods.values, atol=1e-6)
