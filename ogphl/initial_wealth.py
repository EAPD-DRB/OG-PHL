"""
The initial distribution of household wealth across ages and lifetime-income
groups, OG-Core's ``initial_hhwealth_dist``.

Without it OG-Core starts the transition from the steady-state profile of
wealth by age, scaled to the aggregate anchor ``initial_wealth_ratio``. The
Philippine population is young, so hitting the aggregate scales every age up:
each household started 1.6 times richer than its steady-state counterpart
and the older ones consumed the windfall.

The age shape here is the Philippines' National Transfer Accounts private
asset income per person by age, latest year (2015; fetched by
``scripts/fetch_nta_age_profiles.py``), which traces wealth by age when the
return on assets does not vary much with age. Within each age, wealth across
lifetime-income groups keeps the model's own steady-state pattern (from the
shipped warm-start seed), since no Philippine survey reports wealth by
lifetime income. The level stays with ``initial_wealth_ratio``.

    python -m ogphl.initial_wealth

writes the matrix into the packaged parameters.

That NTA shape is only the starting point; the packaged matrix is the shape
after the burn-in steps below (three in the current calibration, which moved it
little: people 65-74 still start at about 3.87 times the adult mean). NTA
credits household asset income to the household head, so it overstates the
wealth of older people (those 65+ start at 3.6 times the adult mean, 65-74 at
3.9, against at most about 1.7 for 65+ in the BSP Consumer Finance Survey 2021,
even with all wealth credited to heads). The calibrated distribution is reached
by a damped burn-in, as in OG-ETH: each tuning round with a transition
(``examples/tune_ss.py --tpi``) moves the shape ``BURN_IN_STEP`` of the way
toward the wealth households choose in the first period (``burn_in_dist``), for
ages below ``BURN_IN_MAX_AGE``; the oldest ages keep their shape, joined to
continue from the last life-cycle age (``join_oldest``).
"""

import csv
import json
import os
import pickle

import numpy as np

CUR_PATH = os.path.abspath(os.path.dirname(__file__))
JSON_PATH = os.path.join(CUR_PATH, "ogphl_default_parameters.json")
NTA_PATH = os.path.join(CUR_PATH, "data", "nta_private_asset_income_PHL.csv")
SEED_PATH = os.path.join(CUR_PATH, "data", "ss_warm_start.pkl")


def asset_income_by_age(ages, path=NTA_PATH):
    """
    NTA private asset income per person (smooth mean) at single ages, in the
    latest year. Ages beyond the last reported age take its value; negative
    values (net debtors among the young) are set to zero.

    Args:
        ages (array_like): ages in years
        path (str): CSV written by scripts/fetch_nta_age_profiles.py

    Returns:
        income (Numpy array): asset income per person at each age
        year (int): the NTA year used
    """
    with open(path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    row = max(rows, key=lambda r: int(r["Year"]))
    values = []
    for age in range(0, 111):
        v = row.get(f"Age{age}", "")
        values.append(float(v) if v not in ("", None) else np.nan)
    values = np.array(values)
    last = int(np.max(np.where(~np.isnan(values))[0]))
    ages = np.minimum(np.asarray(ages), last)
    return np.maximum(values[ages], 0.0), int(row["Year"])


def initial_hhwealth_dist(omega0, b_ss, E):
    """
    Shares of initial aggregate household wealth by age and lifetime-income
    group.

    Row s holds the savings that households of age s carry into the first
    model period, so it takes the asset income of age s + 1.

    Args:
        omega0 (Numpy array): population distribution in the first period,
            size (S, J)
        b_ss (Numpy array): steady-state savings by age and group,
            ``b_sp1``, size (S, J)
        E (int): age at which households become economically active

    Returns:
        dist (Numpy array): size (S, J), summing to one
    """
    S, _ = b_ss.shape
    ages = np.arange(E + 1, E + S + 1)
    age_shape, _ = asset_income_by_age(ages)
    w = omega0 / omega0.sum(axis=1, keepdims=True)
    mean_b = (b_ss * w).sum(axis=1, keepdims=True)
    within = np.where(mean_b > 0, b_ss / np.maximum(mean_b, 1e-300), 1.0)
    wealth = omega0 * age_shape[:, None] * within
    return wealth / wealth.sum()


# Damping of one burn-in step (a full step overshoots; OG-ETH)
BURN_IN_STEP = 0.3
# From this age the period-0 savings are mostly bequests, so the oldest
# ages keep the starting shape
BURN_IN_MAX_AGE = 80


def per_person(b, omega):
    """Wealth per person by age and group, relative to the population mean."""
    b = np.asarray(b, dtype=float)
    omega = np.asarray(omega, dtype=float)
    return b / ((b * omega).sum() / omega.sum())


def burn_in_dist(
    tpi, omega0, step=BURN_IN_STEP, E=20, max_age=BURN_IN_MAX_AGE
):
    """
    One damped burn-in step (ported from OG-ETH ``ogeth/initial_wealth.py``):
    the starting shape moved ``step`` of the way toward the savings chosen in
    period 0, as shares of wealth.

    Args:
        tpi (dict): a solved ``TPI_vars.pkl`` (needs ``b_sp1_preTP`` and
            ``b_sp1``)
        omega0 (array_like): first-period population, (S, J)
        step (float): share of the way toward the period-0 choice
        E (int): entry age (row s is age E + s + 1)
        max_age (int): ages from this one keep the starting shape

    Returns:
        Numpy array: (S, J) shares summing to one
    """
    omega0 = np.asarray(omega0, dtype=float)

    def shares(b):
        w = np.clip(np.asarray(b, dtype=float), 0.0, None) * omega0
        return w / w.sum()

    start = shares(tpi["b_sp1_preTP"])
    chosen = shares(np.asarray(tpi["b_sp1"])[0])
    ages = E + 1 + np.arange(omega0.shape[0])
    young = (ages < max_age).reshape(-1, 1)
    dist = np.where(young, (1 - step) * start + step * chosen, start)
    # keep the life-cycle cells' total share, so the oldest ages' shares
    # are unchanged
    life = young.ravel()
    dist[life] *= start[life].sum() / dist[life].sum()
    return join_oldest(dist / dist.sum(), omega0, life)


def join_oldest(dist, omega0, life):
    """
    Rescale each group's oldest ages (not moved by the burn-in) so that
    their wealth per person continues from the last life-cycle age, keeping
    their shape. Without this the wealth per person of a group can jump at
    the cutoff age, and the household solver's first guess for cohorts
    crossing it fails (OG-ETH).

    Args:
        dist (array_like): (S, J) shares of wealth
        omega0 (array_like): first-period population, (S, J)
        life (array_like): (S,) booleans, True for life-cycle ages

    Returns:
        Numpy array: (S, J) shares summing to one
    """
    dist = np.asarray(dist, dtype=float).copy()
    omega0 = np.asarray(omega0, dtype=float)
    life = np.asarray(life, dtype=bool)
    if life.all() or not life.any():
        return dist
    last, first_old = np.flatnonzero(life)[-1], np.flatnonzero(~life)[0]
    pp = dist / omega0
    scale = np.ones(dist.shape[1])
    held = pp[first_old] > 0
    scale[held] = pp[last, held] / pp[first_old, held]
    dist[~life] *= scale
    return dist / dist.sum()


def shape_gap(tpi, omega0, min_share=1e-3):
    """
    Largest relative gap in wealth per person between the starting and
    period-0 shapes, over cells holding at least ``min_share`` of wealth.
    """
    omega0 = np.asarray(omega0, dtype=float)
    start = per_person(tpi["b_sp1_preTP"], omega0)
    chosen = per_person(np.asarray(tpi["b_sp1"])[0], omega0)
    share = np.clip(start, 0, None) * omega0
    share = share / share.sum()
    cells = share >= min_share
    return float(np.max(np.abs(chosen[cells] / start[cells] - 1)))


def main():
    with open(JSON_PATH, encoding="utf-8") as f:
        params = json.load(f)
    with open(SEED_PATH, "rb") as f:
        seed = pickle.load(f)
    omega0 = np.array(params["omega"])[0]
    # one model period per year of age, so E is the starting age
    E = int(params.get("starting_age", 20))
    dist = initial_hhwealth_dist(omega0, seed["b"], E)
    params["initial_hhwealth_dist"] = [
        [round(float(x), 10) for x in row] for row in dist
    ]
    # rounding can leave the sum a hair off one; put the residual on the
    # largest cell so OG-Core's sum-to-one check passes
    arr = np.array(params["initial_hhwealth_dist"])
    i, j = np.unravel_index(arr.argmax(), arr.shape)
    params["initial_hhwealth_dist"][i][j] = round(
        float(arr[i, j] + 1.0 - arr.sum()), 10
    )
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(params, f, indent=4)
        f.write("\n")
    _, year = asset_income_by_age([40])
    print(f"wrote initial_hhwealth_dist (NTA {year} age shape) to {JSON_PATH}")


if __name__ == "__main__":
    main()
