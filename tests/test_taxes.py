"""
Tests of the tax calibration in the packaged single-industry JSON.

Every instrument is calibrated to actual collections as a share of GDP (OECD
Revenue Statistics in Asia and the Pacific 2025, Philippines, 2023), not to
statutory rates. These tests pin the shipped parameters to their sources and
check the internal consistency that the calibration rests on. No model solve.
"""

import json

from importlib.resources import files


import numpy as np
import pytest

from ogphl import informality, pensions
from ogphl.targets import MODEL_PER_MARKET_GDP as K_MKT

# OECD Revenue Statistics in Asia and the Pacific 2025, Philippines, 2023,
# percent of GDP. Data shares are of GDP at market prices; OG-Core's Y
# excludes the consumption tax, so a share of Y is the data share times
# K_MKT (ogphl/targets.py).
OECD_PIT = 0.0312
OECD_SSC = 0.0278
OECD_CIT = 0.0290
OECD_INDIRECT = 0.0739  # VAT 4.14 + specific goods and services 3.16

# TRAIN Law (RA 10963) schedule, effective 2023 onward: (lower bound, marginal
# rate, tax at lower bound), annual taxable income in pesos.
TRAIN = [
    (0, 0.00, 0),
    (250_000, 0.15, 0),
    (400_000, 0.20, 22_500),
    (800_000, 0.25, 102_500),
    (2_000_000, 0.30, 402_500),
    (8_000_000, 0.35, 2_202_500),
]


def statutory_etr(y):
    lo, rate, base = [row for row in TRAIN if row[0] <= y][-1]
    return (base + rate * (y - lo)) / y


def gs_etr(y, phi0, phi1, phi2):
    return (phi0 * (y - (y**-phi1 + phi2) ** (-1 / phi1))) / y


@pytest.fixture(scope="module")
def packaged():
    return json.loads(
        files("ogphl").joinpath("ogphl_default_parameters.json").read_text()
    )


@pytest.fixture(scope="module")
def gs_params(packaged):
    assert packaged["tax_func_type"] == "GS"
    return packaged["etr_params"][0][0]


def test_gs_top_rate_is_statutory(gs_params):
    """phi0 is anchored to the TRAIN top marginal rate, not fitted."""
    assert gs_params[0] == 0.35


def test_labour_mtr_follows_the_schedule_capital_mtr_is_flat(packaged):
    """The marginal tax on labour income is the analytic derivative of the
    TRAIN schedule (same triple as the effective rate); the marginal tax on
    returns to saving is a flat 8% at every income (ogphl/informality.py)."""
    assert packaged["etr_params"] == packaged["mtrx_params"]
    assert packaged["mtry_params"] == informality.capital_mtry_params()
    phi0, phi1, phi2 = packaged["mtry_params"][0][0]
    # OG-Core's GS marginal rate (txfunc.get_tax_rates), model income units
    income = np.array([0.01, 0.1, 1.0, 10.0, 100.0])
    mtr = phi0 * (
        1
        - income ** (-phi1 - 1)
        * (income**-phi1 + phi2) ** ((-1 - phi1) / phi1)
    )
    assert np.allclose(mtr, 0.08, atol=2e-5)


def test_gs_is_the_statutory_train_fit(gs_params):
    """The income tax keeps the statutory schedule: phi2 is the GS fit to
    TRAIN (least squares, RMSE about 1.7 points over PHP 100,000 to 30
    million). What keeps collections below it is modelled as non-compliance
    by group (ogphl/informality.py), not as a schedule below statutory."""
    phi0, phi1, phi2 = gs_params
    assert phi2 == informality.STATUTORY_PHI2
    grid = np.logspace(5, np.log10(3e7), 200)
    etr = gs_etr(grid, phi0, phi1, phi2)
    assert np.all(np.diff(etr) > 0)
    statutory = np.array([statutory_etr(y) for y in grid])
    assert np.sqrt(np.mean((etr - statutory) ** 2)) < 0.02
    assert etr[-1] < phi0


def test_informal_groups_pay_no_income_tax(packaged):
    """Non-compliance by lifetime-income group: the informal groups (no
    pension coverage) pay no labour income tax, the covered groups pay a
    share 'compliance' of their statutory liability; there is none on
    capital income at the flat capital rate."""
    labor = packaged["labor_income_tax_noncompliance_rate"]
    capital = packaged["capital_income_tax_noncompliance_rate"]
    assert capital == informality.capital_noncompliance_rates()
    compliance = 1 - labor[0][-1]
    assert 0.4 < compliance <= 1.0
    assert labor == informality.noncompliance_rates(compliance)
    assert labor[0][0] == labor[0][1] == 1.0


def test_payroll_is_paid_by_covered_workers(packaged):
    """Contributions come from the groups the pension covers, at one rate
    tuned to SSC collections (2.78% of GDP): informal workers neither pay
    nor draw a pension."""
    rate = packaged["tau_payroll"][0][-1]
    assert packaged["tau_payroll"] == pensions.payroll_tax_by_group(rate)
    assert 0.05 < rate < 0.15


def test_frac_tax_payroll_is_the_reporting_split(packaged):
    """frac_tax_payroll is OG-Core's reporting split of combined household
    tax revenue into PIT and payroll; with tau_payroll set, as here, OG-Core
    computes payroll revenue directly and does not use it. Kept at
    SSC/(SSC+PIT) so it is right if payroll is ever folded back in."""
    expected = OECD_SSC / (OECD_SSC + OECD_PIT)
    assert packaged["frac_tax_payroll"][0] == pytest.approx(expected, abs=1e-3)


def test_cit_is_statutory_rate_with_collections_adjustment(packaged):
    """The statutory CREATE rate stays visible in cit_rate; the effective
    rate comes from the adjustment factor tuned so the business-tax line
    collects CIT proper (2.90% of GDP) plus income taxes not allocable
    between persons and corporations (0.30). Treasury income from
    government capital is non-tax revenue, netted against spending."""
    assert packaged["cit_rate"][0][0] == 0.25
    assert 0.3 < packaged["adjustment_factor_for_cit_receipts"][0] < 0.8


def test_wealth_tax_captures_taxes_on_property_held(packaged):
    """The wealth tax carries the taxes on property held (recurrent property
    tax, other LGU taxes, stock transaction tax: 0.485% of GDP); documentary
    stamp tax is a duty on documents, netted against spending, not an annual
    tax on wealth. Near-flat effective rate p_wealth on wealth (m_wealth
    tiny), zero at zero wealth: about 0.26% a year with household wealth
    about 1.9 times GDP in the steady state."""
    from ogphl.targets import TRANSITION_TARGETS

    assert TRANSITION_TARGETS["wealth tax/Y[2025]"][0] == pytest.approx(
        0.00485
    )
    assert packaged["h_wealth"][0] == 1.0
    assert packaged["m_wealth"][0] == pytest.approx(0.001)
    assert 0.001 < packaged["p_wealth"][0] < 0.004


def test_zeta_k_is_level_validated_against_iip(packaged):
    """zeta_K is a marginal fill share tuned so the foreign share of capital
    in the first transition year, 2025, matches the foreign claims on
    private capital in the IMF international investment position (21.3%,
    end-2024); the steady state's share (about 17%) is an outcome. It is
    the share of the gap between capital demanded at the world rate and
    domestically owned capital that foreigners fill; with the firm return
    near 8% against a 3.5% world rate a share of about 0.12 delivers the
    level, and foreign investment stays positive in every year. The
    Chinn-Ito index (~0.4) measures legal openness, not this share."""
    assert 0.08 <= packaged["zeta_K"][0] <= 0.18


def test_bequest_tax_is_effective_not_statutory(packaged):
    """Statutory estate tax is 6%; effective estate and donor's tax
    collections are ~0.04% of GDP.
    Guards against reverting to the statutory rate (which over-collected
    17x): the effective rate is about 1.4%."""
    assert packaged["tau_bq"][0] < 0.03


def test_tau_c_covers_all_indirect_taxes(packaged):
    """tau_c is tuned so collections match VAT + excises + customs (7.39% of
    GDP) on the model's consumption at producer prices: about 10.3%, below
    the 12% statutory VAT rate (exemptions, zero-rating, informal sales)."""
    assert 0.08 < packaged["tau_c"][0][0] < 0.12


def test_fiscal_program_then_a_phase_in_then_the_rule(packaged):
    """The fiscal path (ogphl/data/fiscal_program_PHL.csv) gives the primary
    balance for 2025 (actual) to 2030 (the government's programme, BESF
    FY2027 Table A.2 and the 193rd DBCC: the national government's, plus the
    rest of government's net purchases of its debt less the interest they
    earn, since the model has no government assets), then the baseline's
    phase-in for 2031-2035, in equal steps toward the balance OG-Core's rule
    sets when it takes over the year after the last row (tG1). alpha_G is
    tuned to this path year by year, so government consumption does not
    jump when the programme ends."""
    from ogphl import market_basis as mb

    path = mb.fiscal_path()
    assert list(path.index) == list(range(2025, 2036))
    assert path.loc[2025, "kind"] == "actual"
    assert set(path.loc[2026:2030, "kind"]) == {"program"}
    assert set(path.loc[2031:2035, "kind"]) == {"baseline"}
    gap = path["primary_balance"] - path["ng_primary_balance"]
    assert np.all(gap.loc[2025:2030].between(0.0, 0.3))
    steps = np.diff(path.loc[2030:2035, "primary_balance"].to_numpy())
    assert np.allclose(steps, steps[0], atol=0.011) and steps[0] < 0
    assert packaged["tG1"] == mb.TG1 == len(path) == len(packaged["alpha_G"])


def test_pensions_are_sss_db(packaged):
    """Public old-age pensions follow the SSS defined-benefit rules (RA 11199):
    benefit 20% of average monthly salary credit plus 2% per credited year
    beyond ten, about 2% a year over a 40-year career, paid 13 times a year,
    on the last five years' credits; pensions from age 60, entered as
    retirement_age 61 because OG-Core counts ages as years of life.
    replacement_rate_adjust carries, by lifetime-income group, coverage (the
    informal groups draw none, the third half) times the SSS ceiling on
    salary credits (benefits use at most PHP 20,000 a month, which binds for
    the top groups, weighted by SSS's share of old-age spending), times one
    scale set to 2025 outlays, and the 2025-27 SSS increases by calendar
    year; pension_regimes give each cohort its coverage (ogphl/pensions.py)."""
    assert packaged["pension_system"] == "Defined Benefits"
    assert packaged["retirement_age"] == [pensions.RETIREMENT_AGE_PARAMETER]
    assert packaged["yr_contrib"] == 40
    assert packaged["avg_earn_num_years"] == 5
    assert packaged["alpha_db"][0][0] == pytest.approx(
        0.02 * 13 / 12, abs=1e-4
    )
    rows = np.array(packaged["replacement_rate_adjust"])
    assert rows.shape == (4, 7)
    assert rows.tolist() == pensions.replacement_rate_adjust(
        pensions.PENSION_SCALE, pensions.CEILING_RATIO_2025
    )
    covered = pensions.COVERAGE > 0
    assert np.all(rows[:, ~covered] == 0)
    # the ceiling bites more the higher the group's earnings
    per_covered = rows[0, covered] / pensions.COVERAGE[covered]
    assert np.all(np.diff(per_covered) <= 1e-6)
    # the increases raise the pensions already paid, then hold
    assert np.all(np.diff(rows[:, 3]) > 0)
    assert packaged["pension_regimes"] == pensions.pension_regimes(
        pensions.ALPHA_DB, pensions.CEILING_RATIO_2025
    )


def test_cohort_coverage_fits_the_psa_series():
    """Coverage by birth cohort reproduces PSA's share of people aged 60 and
    over drawing an SSS or GSIS retirement pension (2000-2018, pensioners
    over a consistent population) within 1.5 points, and rises to today's
    coverage of workers."""
    params = pensions.fit_cohort_coverage()
    pop = pensions._populations_60plus()
    for year in pensions.PSA_60PLUS_PENSION_SHARE:
        if year in pop:
            model = pensions._predicted_share(params, pop[year], year)
            data = pensions.pensioners_share(year, pop[year])
            # PSA rounds shares to whole percents and the LFS population
            # swings from year to year (5.91 million in 2003, 5.50 in 2004)
            assert model == pytest.approx(data, abs=0.015)
    assert pensions.cohort_factor(1940, params) < 0.5
    assert pensions.cohort_factor(1990, params) == 1.0


def test_sss_increases_follow_the_circular():
    """SSS Circular 2026-002: +10% in September 2025, June 2026 and
    September 2027 for those already pensioners, in real terms with the
    GDP deflator; a cohort gets only the tranches from its first year."""
    path = pensions.sss_increase_path()
    assert path[0] == 1.0 and np.all(np.diff(path) > 0)
    assert pensions.sss_increase_for_cohort(2028) == 1.0
    assert (
        pensions.sss_increase_for_cohort(2020)
        > pensions.sss_increase_for_cohort(2026)
        > pensions.sss_increase_for_cohort(2027)
        > 1.0
    )


def test_alpha_i_is_the_mtff_infrastructure_program(packaged):
    """alpha_I is the BESF FY2027 infrastructure programme less subsidies and
    equity to government corporations: 4.45% of GDP (2025), 3.95, 3.8, 3.8,
    3.75 (2029, held), as shares of Y."""
    program = np.array([0.0445, 0.0395, 0.038, 0.038, 0.0375])
    assert packaged["alpha_I"] == pytest.approx(program * K_MKT, abs=1e-6)


def test_patience_and_bequest_weight_are_set_together(packaged):
    """beta_annual and chi_b are tuned (not sourced), together, because each
    moves both targets: patience so private investment averages the national
    accounts' 17.7% of GDP (PSA, 2022-25) over 2025-29, the bequest
    weight so the old keep about the wealth they held at 65-74, the
    within-cohort ratio of wealth at 75+ to 65-74 of about 0.98 in the NTA
    asset-income profiles (0.74-1.22 across years, realised cohort growth).
    The starting wealth by age is the
    CFS 2021 shape (ogphl/initial_wealth.py).
    The long-run firm return (about 7.9%) stays above the 3.5% world rate.
    The earlier pair (0.83, 80) had the bequest motive standing in for
    patience: the old kept accumulating to the end of life. Uniform across
    lifetime-income groups."""
    beta, chi_b = packaged["beta_annual"], packaged["chi_b"]
    assert len(set(beta)) == 1 and len(set(chi_b)) == 1
    assert 0.92 < beta[0] < 0.96
    assert 3 < chi_b[0] < 15


def test_start_year_is_last_observed_year(packaged):
    """The start year is a calibration decision: the most recent year the
    calibration observes (2025), not a projection year. Debt starts at
    end-2024 general-government debt (53.9% of GDP) and alpha_RM is the
    observed 2025 personal-remittance ratio."""
    assert packaged["start_year"] == 2025


def test_tpi_uses_anderson_acceleration(packaged):
    """Anderson cuts the transition solve ~10x on this model (11-12
    iterations / ~2 min vs ~30-70 / ~20 min damped), validated on both the
    baseline and the initial-wealth comparison runs."""
    assert packaged["TPI_outer_method"] == "anderson"


def test_g_y_is_growth_per_person_employed(packaged):
    """g_y is labor-augmenting productivity growth, so it is World Bank growth
    of GDP per person employed (SL.GDP.PCAP.EM.KD), 2000-2019, not per
    capita: the rise in the share of the population at work is produced by
    the model's own demographics. OG-Core grows at exp(g_y), so g_y is the
    mean log growth (3.11% a year compound), not the arithmetic mean of
    annual rates (0.031332, which grew at 3.18%)."""
    assert packaged["g_y_annual"] == pytest.approx(0.030632, abs=1e-5)
