"""
The initial distribution of household wealth across ages and lifetime-income
groups, OG-Core's ``initial_hhwealth_dist``.

Without it OG-Core starts the transition from the steady-state profile of
wealth by age, scaled to the aggregate anchor ``initial_wealth_ratio``. The
Philippine population is young, so hitting the aggregate scales every age up:
each household started 1.6 times richer than its steady-state counterpart
and the older ones consumed the windfall.

The age shape is the BSP Consumer Finance Survey 2021, the one Philippine
survey of household wealth: net worth per person, relative to the mean for
adults 21 and over, is about 0.13 at ages 21-24, 0.75 at 25-44, 1.4 at 45-64
and 1.7 at 65 and over (``CFS_BANDS``). Wealth by single age is the smoothest
curve with those band averages (``age_shape``), with wealth at 75 and over
equal on average to wealth at 65-74, as in the National Transfer Accounts and
home ownership by age (LSAHP 2018). Within each age, wealth across
lifetime-income groups keeps the model's own steady-state pattern (from the
shipped warm-start seed): the CFS split by current income (0.75, 0.88 and
1.41 times the mean for the bottom 30, middle 40 and top 30 percent) is close
to it. The level stays with ``initial_wealth_ratio``.

    python -m ogphl.initial_wealth

writes the matrix into the packaged parameters.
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


# NTA years averaged for the comparison line of the wealth-by-age figure:
# the three latest
NTA_YEARS = (2005, 2010, 2015)


def asset_income_by_age(ages, path=NTA_PATH, years=NTA_YEARS):
    """
    NTA private asset income per person (smooth mean) at single ages (the
    comparison line of the wealth-by-age figure), the
    average of ``years``, each relative to its own mean. Ages
    beyond the last reported age take its value; negative values (net
    debtors among the young) are set to zero.

    Args:
        ages (array_like): ages in years
        path (str): CSV written by scripts/fetch_nta_age_profiles.py
        years (tuple): the NTA years to average

    Returns:
        income (Numpy array): relative asset income per person at each age
        years (list): the NTA years averaged
    """
    with open(path, encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if int(r["Year"]) in years]
    ages = np.asarray(ages)
    profiles = []
    for row in rows:
        values = []
        for age in range(0, 111):
            v = row.get(f"Age{age}", "")
            values.append(float(v) if v not in ("", None) else np.nan)
        values = np.array(values)
        last = int(np.max(np.where(~np.isnan(values))[0]))
        profile = np.maximum(values[np.minimum(ages, last)], 0.0)
        # each year relative to its own mean over these ages (nominal pesos
        # differ across years)
        profiles.append(profile / profile.mean())
    years = sorted(int(r["Year"]) for r in rows)
    return np.mean(profiles, axis=0), years


# Net worth per person relative to the mean for adults 21 and over, BSP
# Consumer Finance Survey 2021: Appendix Tables VII.D-2 (households by the
# decision maker's age across groups of net worth per member, printed p.253)
# and VII.D-3 (mean household net worth of those groups, p.255) give mean net
# worth by the decision maker's age; spread over everyone of that age (Table
# I.B-5, p.151: decision makers 65+ are 12.3% of households, people 65+ 6.9%
# of members). Ranges from who counts as owner and the coarse groups:
# 25-44 0.70-0.80, 45-64 1.3-1.5, 65+ 1.4-2.2. Ages 21-24: about 0.13, rough
# (the CFS's youngest band is 15-24).
CFS_BANDS = (
    (21, 24, 0.13),
    (25, 44, 0.75),
    (45, 64, 1.40),
    (65, None, 1.70),
)


# Wealth at 75 and over equals wealth at 65-74 on average: the NTA asset
# income profiles and home ownership by age (LSAHP 2018) are about flat
# after 65
OLD_AGE_SPLIT = 75


def age_shape(omega_age, E):
    """
    Wealth per person by model age, relative to the adult mean: the
    smoothest curve (least squared second differences) whose
    population-weighted band averages are the CFS 2021 levels, rescaled so
    the adult mean is one, with wealth at ``OLD_AGE_SPLIT`` and over equal on
    average to wealth from 65 to just below it.

    Args:
        omega_age (Numpy array): population by model age in the first
            period, size S
        E (int): age at which households become economically active

    Returns:
        shape (Numpy array): wealth per person by model age, size S, with
            population-weighted mean one
    """
    S = len(omega_age)
    ages = np.arange(E + 1, E + S + 1)
    pop = np.asarray(omega_age, dtype=float)

    def mean_row(mask):
        return np.where(mask, pop, 0.0) / pop[mask].sum()

    rows, levels, shares = [], [], []
    for lo, hi, level in CFS_BANDS:
        band = (ages >= lo) & (ages <= (hi if hi is not None else ages.max()))
        rows.append(mean_row(band))
        levels.append(level)
        shares.append(pop[band].sum() / pop.sum())
    levels = np.array(levels) / np.dot(shares, levels)  # adult mean one
    old_lo = CFS_BANDS[-1][0]
    rows.append(
        mean_row((ages >= old_lo) & (ages < OLD_AGE_SPLIT))
        - mean_row(ages >= OLD_AGE_SPLIT)
    )
    A = np.array(rows)
    b = np.concatenate([levels, [0.0]])
    D = np.diff(np.eye(S), 2, axis=0)
    m = A.shape[0]
    kkt = np.block([[2 * D.T @ D, A.T], [A, np.zeros((m, m))]])
    shape = np.linalg.solve(kkt, np.concatenate([np.zeros(S), b]))[:S]
    if shape.min() <= 0:
        raise ValueError("starting wealth by age is not positive")
    return shape / np.average(shape, weights=pop)


def initial_hhwealth_dist(omega0, b_ss, E):
    """
    Shares of initial aggregate household wealth by age and lifetime-income
    group.

    Wealth per person by age follows ``age_shape``; within each age, the
    groups keep the steady-state pattern.

    Args:
        omega0 (Numpy array): population distribution in the first period,
            size (S, J)
        b_ss (Numpy array): steady-state savings by age and group,
            ``b_sp1``, size (S, J)
        E (int): age at which households become economically active

    Returns:
        dist (Numpy array): size (S, J), summing to one
    """
    shape = age_shape(omega0.sum(axis=1), E)
    w = omega0 / omega0.sum(axis=1, keepdims=True)
    mean_b = (b_ss * w).sum(axis=1, keepdims=True)
    within = np.where(mean_b > 0, b_ss / np.maximum(mean_b, 1e-300), 1.0)
    wealth = omega0 * shape[:, None] * within
    return wealth / wealth.sum()


def per_person(b, omega):
    """Wealth per person by age and group, relative to the population mean."""
    b = np.asarray(b, dtype=float)
    omega = np.asarray(omega, dtype=float)
    return b / ((b * omega).sum() / omega.sum())


def shape_gap(tpi, omega0, min_share=1e-3):
    """
    Largest relative gap in wealth per person between the starting and
    period-0 shapes, over cells holding at least ``min_share`` of wealth: how
    far the households' first-year choices are from the data start (a
    check, reported by examples/tune_ss.py --tpi).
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
    print(f"wrote initial_hhwealth_dist (CFS 2021 age shape) to {JSON_PATH}")


if __name__ == "__main__":
    main()
