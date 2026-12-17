"""Regenerate ONLY the demographic parameters in the packaged base
``ogphl_default_parameters.json`` under the installed ogcore.

Regeneration is a rare event: run this after bumping ogcore across a
demographics-convention change (e.g. ogcore 0.16.3 / PSLmodels/OG-Core#1073,
which shifts the transition-path arrays by one period and adds the period-0
seeds ``g_n_preTP``/``rho_preTP``/``imm_rates_preTP``). It calls the same
``get_pop_objs`` that ``ogphl.calibrate`` uses (UN data, with the cached
GitHub-mirror fallback, so no API token is required) and writes back
ONLY the demographic keys plus the demographics-derived earnings profile ``e``.

Everything else in the JSON -- the documented macro constants, the industry
capital shares, tax parameters -- is left byte-for-byte unchanged: a clobber
guard aborts the write if any non-demographic key would differ. Macro
parameters are documented constants (see ``ogphl.macro_params`` and the
calibration docs), NOT pulled from live APIs, so they are deliberately not
touched here.

    python -m ogphl.update_baseline_demographics
"""

import json

from importlib.resources import files

import numpy as np


from ogcore.parameters import Specifications

from ogphl import income
from ogphl.demographic_gradients import pop_objs
from ogphl.transfers import remittance_eta_by_year, transfer_eta


# Demographic keys returned by get_pop_objs, plus the derived earnings profile
# and the remittance growth path (derived from g_n and the baseline GDP path
# -- see gdp_share_g_RM).
# Only these are rewritten; anything else is a clobber and blocks the write.
_DERIVED = "e"
_DERIVED_RM = "g_RM"
_DERIVED_ETA_RM = "eta_RM"
_DERIVED_ETA = "eta"

# Share of total remittance value received by each lifetime-income group
# (lambdas 0.25/0.25/0.20/0.10/0.10/0.09/0.01), from the PSA Family Income
# and Expenditure Survey 2023 public use file: cash receipts from abroad,
# people ranked by per-capita family income counting half of the
# remittances received, shares computed at the exact group boundaries
# (person weights). Counting all of the remittances ranks recipients too high
# (the transfer itself lifts them up); counting none ranks them too low (the
# migrant, often the main earner, is not a household member). The two
# bounds give 0.03/0.09/0.15/0.12/0.19/0.34/0.09 and 0.28/0.18/0.17/0.10/
# 0.12/0.13/0.02. The earlier FIES 2000-06 split (Ang, Sugiyarto & Jha, ADB
# WP 188: top quintile 72%) no longer holds: on that paper's own method FIES
# 2023 gives the top quintile 52%.
RM_GROUP_LAMBDAS = [0.25, 0.25, 0.20, 0.10, 0.10, 0.09, 0.01]
RM_GROUP_SHARES = [0.066, 0.141, 0.185, 0.127, 0.184, 0.248, 0.049]


def remittance_eta(omega_SS, lambdas):
    # omega_SS may also be the population path omega, (T + S, S, J)
    """Allocation matrix eta_RM distributing aggregate remittances across
    households (each group's total share is exact in every period).

    The split across lifetime-income groups is ``RM_GROUP_SHARES`` (FIES
    2023). Within a group, remittances are the same per person at every
    age: surveys record who receives remittances by age (the 2018 National
    Migration Survey: 14% of people aged 20-29 and 21% of those 60+), but not
    who consumes them, and households pool them (60% of people 60+ live with
    a child, LSAHP 2018).
    """
    lambdas = np.asarray(lambdas, dtype=float).flatten()
    if not np.allclose(lambdas, RM_GROUP_LAMBDAS):
        raise ValueError(
            "RM_GROUP_SHARES are measured at lambdas "
            f"{RM_GROUP_LAMBDAS}; recompute them for {lambdas.tolist()}"
        )
    group_share = np.asarray(RM_GROUP_SHARES, dtype=float)
    group_share = group_share / group_share.sum()
    return remittance_eta_by_year(
        np.asarray(omega_SS, dtype=float), group_share
    )


def flat_share_g_RM(g_y, g_n):
    """Remittance growth path holding aggregate remittances at a fixed share
    of GDP.

    ``aggregates.get_RM`` advances detrended remittances by the factor
    ``(1 + g_RM[t]) / (exp(g_y) * (1 + g_n[t-1]))``, so ``RM/Y`` holds at
    ``alpha_RM`` only when that factor is 1. Setting ``alpha_RM_1 ==
    alpha_RM_T`` is NOT sufficient on its own: with any other ``g_RM`` the
    ratio drifts away from the calibrated share over the first ``tG2``
    periods and only returns afterwards. ``g_n`` varies over the transition,
    so no single scalar can hold the share flat -- the path has to track it.
    """
    g_n = np.asarray(g_n, dtype=float)
    g_RM = np.exp(g_y) * (1.0 + np.roll(g_n, 1)) - 1.0
    g_RM[0] = np.exp(g_y) * (1.0 + g_n[0]) - 1.0  # unused by get_RM; kept sane
    return g_RM


# Growth of the baseline's market-price GDP per effective worker, period by
# period (Y + consumption tax, detrended, t over t-1), from the solved
# baseline transition; written by examples/save_remittance_path.py.
BASELINE_GDP_GROWTH = files("ogphl").joinpath(
    "data", "baseline_gdp_growth.csv"
)


def load_baseline_gdp_growth():
    """Detrended market-GDP growth factors of the solved baseline, one per
    transition period from the second (t over t-1)."""
    rows = BASELINE_GDP_GROWTH.read_text().strip().splitlines()[1:]
    return np.array([float(r.split(",")[1]) for r in rows])


def gdp_share_g_RM(gdp_growth, g_y, g_n):
    """Remittance growth path holding remittances at a constant share of the
    baseline's GDP at market prices.

    ``aggregates.get_RM`` sets RM at ``alpha_RM_1`` times output in the first
    period and then advances detrended remittances by ``(1 + g_RM[t]) /
    (exp(g_y) * (1 + g_n[t-1]))``. Remittances keep their share of GDP when
    that factor equals GDP's own detrended growth, so ``g_RM[t] =
    gdp_growth[t] * exp(g_y) * (1 + g_n[t-1]) - 1``. Beyond the stored path
    GDP per effective worker is constant (factor 1), which is
    ``flat_share_g_RM``. In a reform remittances follow the baseline's growth
    rates until tG1 (OG-Core's get_RM), then move toward alpha_RM_T times the
    reform's output: they are income from abroad, not a response to
    Philippine policy.

    Args:
        gdp_growth (array_like): detrended GDP growth factors, t = 1, 2, ...
        g_y (scalar): productivity growth per model period
        g_n (array_like): population growth path

    Returns:
        g_RM (Numpy array): same length as g_n
    """
    g_RM = flat_share_g_RM(g_y, g_n)
    factor = np.asarray(gdp_growth, dtype=float)
    n = min(len(factor), len(g_RM) - 1)
    g_RM[1 : n + 1] = (1.0 + g_RM[1 : n + 1]) * factor[:n] - 1.0
    return g_RM


def regenerate():
    """Return the demographic overlay {key: jsonable} regenerated under the
    installed ogcore, matching ogphl.calibrate's get_pop_objs calls."""
    json_path = files("ogphl").joinpath("ogphl_default_parameters.json")
    before = json.loads(json_path.read_text())

    # Bootstrap: across an ogcore demographics-convention change the packaged
    # arrays still have the PREVIOUS ogcore's shapes, which the installed
    # schema rejects -- and they are exactly the keys being regenerated.
    # Load the base without them; the tool only needs the non-demographic
    # scalars (E, S, T, J, lambdas, start_year) to drive the regeneration.
    demog_keys = {
        "omega",
        "omega_SS",
        "omega_S_preTP",
        "rho",
        "rho_preTP",
        "imm_rates",
        "imm_rates_preTP",
        "g_n",
        "g_n_ss",
        "g_n_preTP",
        _DERIVED,
        _DERIVED_RM,
        _DERIVED_ETA_RM,
        _DERIVED_ETA,
    }
    p = Specifications()
    spec = {k: v for k, v in before.items() if k not in demog_keys}
    if not hasattr(p, "initial_wealth_ratio"):
        # Installed ogcore predates PSLmodels/OG-Core#1189; the parameter
        # plays no role in the demographic regeneration.
        spec.pop("initial_wealth_ratio", None)
    p.update_specifications(spec)  # single-sector base (M=1, I=1)

    pop = pop_objs(p.E, p.S, p.T, p.start_year, p.g_y_annual, p.lambdas)
    demog80 = (
        pop
        if (p.E, p.S) == (20, 80)
        else pop_objs(20, 80, p.T, p.start_year, p.g_y_annual, p.lambdas)
    )
    e = income.get_e_interp(p.E, p.S, p.J, p.lambdas, demog80["omega_SS"])

    def _jsonable(v):
        return v.tolist() if hasattr(v, "tolist") else v

    overlay = {k: _jsonable(v) for k, v in pop.items()}
    overlay[_DERIVED] = _jsonable(e)
    # Remittances are calibrated as a constant share of the baseline's GDP,
    # and that share is only held if g_RM tracks the regenerated g_n -- so it
    # is rewritten here rather than left to go stale against new
    # demographics. New demographics move the baseline's GDP path too:
    # re-solve the baseline and run examples/save_remittance_path.py.
    overlay[_DERIVED_RM] = _jsonable(
        gdp_share_g_RM(load_baseline_gdp_growth(), p.g_y, pop["g_n"])
    )
    # The remittance allocation matrix is omega-derived (per-capita within
    # lifetime-income groups), so it too is rebuilt with the demographics.
    overlay[_DERIVED_ETA_RM] = _jsonable(
        remittance_eta(pop["omega"], p.lambdas)
    )
    # Government transfers by program rules, from each year's population
    # (ogphl.transfers)
    overlay[_DERIVED_ETA] = _jsonable(transfer_eta(pop["omega"]))
    return json_path, before, overlay


def main():
    json_path, before, overlay = regenerate()
    after = dict(before)
    after.update(overlay)

    overlay_keys = set(overlay)
    clobbered = [
        k
        for k in before
        if k not in overlay_keys and after.get(k) != before.get(k)
    ]
    added = sorted(set(after) - set(before))
    print(f"demographic keys written: {sorted(overlay_keys)}")
    print(f"new keys added: {added}")
    print(f"non-demographic keys clobbered (must be []): {clobbered}")
    assert not clobbered, "clobber guard tripped -- refusing to write"

    json_path.write_text(json.dumps(after, indent=4) + "\n")
    print(f"wrote {json_path}")


if __name__ == "__main__":
    main()
