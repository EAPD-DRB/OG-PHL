"""
The multi-industry factor shares are built from the same pieces as the
single-industry capital share and must aggregate back to it
(ogphl/factor_shares.py, ogphl/market_basis.py). No model solve.
"""

import json
from importlib.resources import files

import pytest

from ogphl import factor_shares as fs
from ogphl import market_basis as mb
from ogphl import input_output as io
from ogphl.constants import PROD_DICT
from ogphl.targets import MODEL_PER_MARKET_GDP as K_MKT


@pytest.fixture(scope="module")
def shares():
    s, *_ = io.table()
    return fs.industry_shares(s, fs.load_status_ratios("2025"), PROD_DICT)


def test_industry_shares_aggregate_to_the_single_industry_gamma(shares):
    _, totals = shares
    assert totals["gamma"] == pytest.approx(
        mb.reproducible_capital_share(), abs=5e-4
    )


def test_each_piece_matches_its_economy_wide_source(shares):
    _, totals = shares
    assert totals["labour"] == pytest.approx(mb.LABOR_SHARE * K_MKT, 1e-4)
    assert totals["rents"] == pytest.approx(mb.RENT_SHARE * K_MKT, abs=5e-4)
    assert totals["profits"] == pytest.approx(
        mb.PROFIT_SHARE * K_MKT, abs=1e-6
    )


def test_industry_capital_shares_are_sensible(shares):
    table, _ = shares
    assert (table["gamma"] > 0).all() and (table["gamma"] < 1).all()
    assert table["VA share"].sum() == pytest.approx(1.0)
    # rents sit where they arise: resource rent with mining, land with
    # crops and real estate
    assert table.loc["Other manufacturing and mining", "rents"] > 0
    assert table.loc["Agriculture", "rents"] > 0.1
    assert table.loc["Electronics and machinery", "rents"] == 0


def test_every_sam_activity_is_in_one_industry():
    acts = [a for v in PROD_DICT.values() for a in v]
    assert len(acts) == len(set(acts))
    assert set(acts) <= set(fs.ACTIVITY_ISIC)


def test_packaged_gamma_is_the_derivation():
    packaged = json.loads(
        files("ogphl").joinpath("ogphl_default_parameters.json").read_text()
    )
    assert packaged["gamma"] == [round(mb.reproducible_capital_share(), 5)]
