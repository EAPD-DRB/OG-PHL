"""
Tests of the labor supply target and the chi_n calibration step. No model
solve.
"""

import json
import os

import numpy as np
import pytest
from ogcore.parameters import Specifications

from ogphl import income, labor

CUR_PATH = os.path.abspath(os.path.dirname(__file__))
JSON_PATH = os.path.join(
    CUR_PATH, "..", "ogphl", "ogphl_default_parameters.json"
)


def test_hours_per_person_are_ilostat_lfs_values():
    """Hours per person are the employment-to-population ratio times the mean
    hours of the employed: 76.5% x 42.94 hours at ages 35-39 in 2024."""
    h = income.hours_per_person("PHL", 2024, [37])
    assert h[0] == pytest.approx(0.75435 * 42.94, rel=1e-6)
    with pytest.raises(ValueError):
        income.hours_per_person("PHL", 1990, [37])


def test_labor_supply_target_shape():
    """The target is hours per person over a 112-hour week. In every age
    band its population-weighted mean is ILOSTAT 2024's value times the
    survey's ratio of true band hours to its ILOSTAT-style value (within
    3.5%); at old ages it follows the survey's own single ages (about 17
    hours a week at 67 and 5 at 80) and falls steadily; it never falls below
    2% of the time endowment."""
    t = labor.labor_supply_target(20, 80)
    assert t.shape == (80,)
    assert t.min() >= labor.MIN_LABOR_SUPPLY
    age, hours, pop, bands = labor._lfs_shape()
    target = labor.hours_target_by_age(age)
    for name, ilo_style in bands.items():
        lo, hi = (int(x) for x in name.split("-"))
        sel = (age >= lo) & (age <= hi)
        expected = income.hours_per_person_band(
            "PHL", 2024, "65+" if lo == 65 else name
        ) * (np.average(hours[sel], weights=pop[sel]) / ilo_style)
        model = np.average(target[sel], weights=pop[sel])
        assert model == pytest.approx(expected, rel=0.035), name
    assert t[47] * 112 == pytest.approx(17.2, abs=0.5)
    assert t[60] * 112 == pytest.approx(5.3, abs=0.5)
    assert np.all(np.diff(t[42:66]) <= 1e-12)


def test_youth_shape_moves_two_years_older():
    """The 2016 survey shape is moved two years older below 25 (K-12), with
    no move from 28."""
    assert labor.youth_shift(20) == 2
    assert labor.youth_shift(28) == 0
    assert 0 < labor.youth_shift(26) < 2


def test_chi_n_step_is_exact_at_the_target():
    """At the target the step leaves chi_n unchanged; where the model works
    more than the target the weight rises, and it never exceeds the cap."""
    p = Specifications()
    chi = np.full(p.S, 20.0)
    n = np.full(p.S, 0.3)
    assert np.allclose(labor.chi_n_step(chi, n, n, p), chi)
    up = labor.chi_n_step(chi, n * 1.5, n, p)
    assert np.all(up > chi)
    capped = labor.chi_n_step(np.full(p.S, 9999.0), n * 3, n * 0.1, p)
    assert np.all(capped <= labor.MAX_CHI_N)


def test_packaged_chi_n_is_calibrated():
    """The packaged chi_n is the Philippine calibration, not OG-USA's
    profile: weights rise steeply after 60, where Filipinos work little
    per hour of productivity."""
    with open(JSON_PATH) as f:
        chi_n = np.array(json.load(f)["chi_n"])
    assert chi_n.shape == (80,)
    assert chi_n[45] > 2 * chi_n[20]
