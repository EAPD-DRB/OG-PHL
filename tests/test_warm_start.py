"""Tests for the steady-state warm start in ogphl/warm_start.py (ported from
OG-ZAF)."""

import copy
import json
import pickle
from importlib.resources import files

import numpy as np
import ogcore.SS as SS
import pytest
from ogcore.parameters import Specifications

from ogphl import warm_start


@pytest.fixture(scope="module")
def p():
    params = json.loads(
        files("ogphl")
        .joinpath("ogphl_default_parameters.json")
        .read_text(encoding="utf-8")
    )
    spec = Specifications(baseline=True)
    spec.update_specifications(params)
    return spec


def fake_ss_vars(S=80, J=7):
    return {
        "b_sp1": np.full((S, J), 0.5),
        "n": np.full((S, J), 0.3),
        "r": 0.11,
        "r_p": 0.1,
        "TR": np.array([0.03]),
        "Y": np.array([0.9]),
        "factor": 150000.0,
        "BQ": np.full(J, 0.01),
    }


def test_save_seed_round_trip(tmp_path):
    path = warm_start.save_seed(fake_ss_vars(), tmp_path / "seed.pkl")
    with open(path, "rb") as fh:
        seed = pickle.load(fh)
    assert seed["b"].shape == (80, 7)
    assert seed["TR"] == pytest.approx(0.03)
    assert seed["Y"] == pytest.approx(0.9)
    assert seed["factor"] == pytest.approx(150000.0)


def test_enable_without_seed_does_nothing(tmp_path, monkeypatch):
    original = SS.SS_initial_guesses
    monkeypatch.setattr(SS, "SS_initial_guesses", original)
    assert not warm_start.enable(tmp_path / "missing.pkl")
    assert SS.SS_initial_guesses is original


def test_packaged_seed_gives_guesses(p, monkeypatch):
    monkeypatch.setattr(SS, "SS_initial_guesses", SS.SS_initial_guesses)
    assert warm_start.enable()
    guesses, b, n = SS.SS_initial_guesses(p)
    assert b.shape == (p.S, p.J)
    assert n.shape == (p.S, p.J)
    # r_p, r, w, one price per industry, Y, BQ, TR and factor
    n_bq = 1 if p.use_zeta else p.J
    assert len(guesses) == 3 + p.M + 1 + n_bq + 1 + 1
    assert np.all(np.isfinite(guesses))


def test_seed_of_other_dimensions_falls_back(p, tmp_path, monkeypatch):
    calls = []

    def original(p, b_val=None, n_val=None, r_tr_scalars=[1.0, 1.0]):
        calls.append(r_tr_scalars)
        return "cold start"

    monkeypatch.setattr(SS, "SS_initial_guesses", original)
    path = warm_start.save_seed(fake_ss_vars(S=10, J=2), tmp_path / "s.pkl")
    assert warm_start.enable(path)
    assert SS.SS_initial_guesses(p) == "cold start"
    assert calls == [[1.0, 1.0]]


def test_seed_with_the_models_industries_is_used(p, monkeypatch):
    """One industry starts from the single-industry seed, eight from the
    multi-industry one: its prices, wage and extra unknowns, not ones."""
    monkeypatch.setattr(SS, "SS_initial_guesses", SS.SS_initial_guesses)
    multi = copy.deepcopy(p)
    multi.update_specifications(
        json.loads(
            files("ogphl")
            .joinpath("ogphl_multi_industry_parameters.json")
            .read_text(encoding="utf-8")
        )
    )
    with open(warm_start.SEED_PATH, "rb") as fh:
        one_seed = pickle.load(fh)
    with open(warm_start.MULTI_INDUSTRY_SEED_PATH, "rb") as fh:
        multi_seed = pickle.load(fh)
    assert warm_start.enable()

    guesses, b, _ = SS.SS_initial_guesses(p)
    np.testing.assert_allclose(b, one_seed["b"])
    np.testing.assert_allclose(guesses[3], 1.0)

    guesses, b, _ = SS.SS_initial_guesses(multi)
    np.testing.assert_allclose(b, multi_seed["b"])
    np.testing.assert_allclose(guesses[2], multi_seed["w"])
    np.testing.assert_allclose(guesses[3 : 3 + multi.M], multi_seed["p_m"])
    extra = SS.extra_unknowns(multi)
    assert extra
    np.testing.assert_allclose(
        guesses[-len(extra) :], [multi_seed[name] for name in extra]
    )
