"""
Warm-started steady-state solves.

OG-Core seeds the baseline steady state from flat guesses: the same savings
and labor supply at every age and lifetime-income group, with bequests and
output derived from them and from the scalar guesses for r and TR. The
Philippine calibration sits close to the edge of where that start works (the
packaged parameters solve only on the second rung of OG-Core's ladder of
rescaled guesses), so a moderate parameter change can leave no rung that
solves. Starting instead from a solved state, with the household matrices
and every outer unknown taken together so they are consistent, is the fix
OG-Core itself uses for reform runs (``reform_use_baseline_solution``).

Two ways in:

* ``enable()`` seeds every steady-state solve, the shipped example's
  included, from the solved state stored in ``data/ss_warm_start.pkl``
  (ported from OG-ZAF's ogzaf/warm_start.py, itself from OG-KOR and
  OG-JPN), or in ``data/ss_warm_start_multi_industry.pkl`` when the model
  has that seed's number of industries. Regenerate the seeds with
  ``python examples/save_warm_start.py`` after any large recalibration.
* ``solve_ss_from()`` solves from any solved state in memory, for
  calibration loops that move parameters between solves (ogphl/labor.py,
  examples/tune_ss.py --warm).

``b`` and ``n`` are in model units, so a seed stays valid across modest
parameter moves.
"""

import os
import pickle

import numpy as np
import scipy.optimize as opt
from ogcore import SS, firm

CUR_PATH = os.path.abspath(os.path.dirname(__file__))
SEED_PATH = os.path.join(CUR_PATH, "data", "ss_warm_start.pkl")
MULTI_INDUSTRY_SEED_PATH = os.path.join(
    CUR_PATH, "data", "ss_warm_start_multi_industry.pkl"
)


def save_seed(ss_vars, path=SEED_PATH):
    """
    Store the parts of a solved steady state needed to warm-start another.

    Args:
        ss_vars (dict): a solved ``SS_vars.pkl``
        path (str): where to write the seed

    Returns:
        str: the path written
    """

    def scalar(x):
        return float(np.asarray(x).sum()) if np.ndim(x) else float(x)

    seed = {
        "b": np.asarray(ss_vars["b_sp1"], dtype=float),
        "n": np.asarray(ss_vars["n"], dtype=float),
        "r": scalar(ss_vars["r"]),
        "r_p": scalar(ss_vars["r_p"]),
        "TR": scalar(ss_vars["TR"]),
        "Y": scalar(ss_vars["Y"]),
        "factor": scalar(ss_vars["factor"]),
        "BQ": np.asarray(ss_vars["BQ"], dtype=float).ravel(),
    }
    p_m = np.asarray(ss_vars.get("p_m", 1.0), dtype=float).ravel()
    if p_m.size > 1:
        # what one industry does not need: prices by industry, the wage
        # (which no longer follows from r alone) and the extra unknowns
        seed["p_m"] = p_m
        seed["w"] = scalar(ss_vars["w"])
        for name in ("G", "K_f", "X"):
            if name in ss_vars:
                seed[name] = scalar(ss_vars[name])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(seed, fh)
    return path


def enable(path=None):
    """
    Patch ``SS.SS_initial_guesses`` to start from the stored seed.

    Call once before solving. Does nothing if no seed is stored, so a fresh
    checkout still runs (it cold-starts) rather than failing. The seed with
    the model's number of industries is used; a model with another number
    starts from the single-industry one, with every price at one.

    Args:
        path (str): seed written by :func:`save_seed`; the packaged seeds
            if None

    Returns:
        bool: True if a warm start is now active
    """
    paths = [SEED_PATH, MULTI_INDUSTRY_SEED_PATH] if path is None else [path]
    seeds = []
    for seed_path in paths:
        if os.path.exists(seed_path):
            with open(seed_path, "rb") as fh:
                seeds.append(pickle.load(fh))
    if not seeds:
        return False

    original = SS.SS_initial_guesses

    def warm(p, b_val=None, n_val=None, r_tr_scalars=[1.0, 1.0]):
        seed = next(
            (s for s in seeds if np.size(s.get("p_m", 1.0)) == p.M), seeds[0]
        )
        if seed["b"].shape != (p.S, p.J) or seed["BQ"].size != p.J:
            # Seed built for different model dimensions; fall back rather
            # than hand the solver a wrongly-shaped guess.
            return original(p, b_val, n_val, r_tr_scalars)

        # Scale by the retry-ladder factors so ogcore's DEV_FACTOR_LIST can
        # still explore around the warm point if the first attempt fails.
        r_g = r_tr_scalars[0] * seed["r"]
        r_p_g = r_tr_scalars[0] * seed["r_p"]
        # output from the seed, transfers from it at today's alpha_T, so the
        # two guesses agree whatever the transfer share was when the seed
        # was solved
        if "Y" in seed:
            Y_g = r_tr_scalars[1] * seed["Y"]
            TR_g = p.alpha_T[-1] * Y_g
        else:  # an older seed without output
            TR_g = r_tr_scalars[1] * seed["TR"]
            Y_g = TR_g / p.alpha_T[-1]
        BQ_g = seed["BQ"] * r_tr_scalars[1]
        BQ_items = [BQ_g.sum()] if p.use_zeta else list(BQ_g)
        w_g = firm.get_w_from_r(r_g, p, "SS")
        p_m_g = np.ones(p.M)
        same_industries = np.size(seed.get("p_m", 1.0)) == p.M
        if same_industries and "p_m" in seed:
            p_m_g = seed["p_m"]
            # the seed's wage, moved with r as the wage formula moves
            w_g *= seed["w"] / firm.get_w_from_r(seed["r"], p, "SS")

        guesses = [r_p_g, r_g, w_g] + list(p_m_g) + [Y_g] + BQ_items + [TR_g]
        if p.baseline:
            # Passed directly: as a parameter it can exceed the 500,000 cap.
            guesses = guesses + [seed["factor"]]
        # several industries solve for G, foreign-owned capital and exports
        # too (none with one industry); start those the seed does not have
        # as ogcore does
        for name in getattr(SS, "extra_unknowns", lambda p: [])(p):
            if same_industries and name in seed:
                guesses.append(r_tr_scalars[1] * seed[name])
            else:
                guesses.append(p.alpha_G[-1] * Y_g if name == "G" else 0.0)
        return guesses, seed["b"].copy(), seed["n"].copy()

    SS.SS_initial_guesses = warm
    return True


def solve_ss_from(p, prev, client=None):
    """
    Solve the baseline steady state starting from a previous solution.

    Args:
        p (OG-Core Specifications object): model parameters, baseline
        prev (dict): a solved steady state (``SS_vars.pkl`` contents or the
            output of ``SS.run_SS``) for nearby parameters
        client (Dask client object): client for parallel computation

    Returns:
        output (dict): the steady-state solution, as ``SS.run_SS``; if the
            warm start does not converge, the result of ``SS.run_SS``'s own
            cold start

    """
    assert p.baseline, "warm start is for baseline solves"
    BQ = np.atleast_1d(np.squeeze(prev["BQ"]))
    guesses = (
        [float(np.squeeze(prev["r_p"])), float(np.squeeze(prev["r"]))]
        + [float(np.squeeze(prev["w"]))]
        + list(np.atleast_1d(np.squeeze(prev["p_m"])))
        + [float(np.squeeze(prev["Y"]))]
        + list(BQ)
        + [float(np.squeeze(prev["TR"])), float(np.squeeze(prev["factor"]))]
    )
    # the extra unknowns of builds with several industries supplying
    # government goods or capital goods, or trade by industry, in OG-Core's
    # order, from the previous solution
    extra = list(getattr(SS, "extra_unknowns", lambda p: [])(p))
    guesses += [float(np.sum(prev[name])) for name in extra]
    b_guess, n_guess = prev["b_sp1"], prev["n"]
    scattered_p = SS.scatter_params(p, client)
    args = (b_guess, n_guess, None, None, None, None, p, client, scattered_p)
    sol = opt.root(
        SS.SS_fsolve,
        guesses,
        args=args,
        method=p.SS_root_method,
        tol=p.mindist_SS,
    )
    if not sol.success:
        print("warm start did not converge; falling back to a cold start")
        return SS.run_SS(p, client=client)
    M = p.M
    x = sol.x[: len(sol.x) - len(extra)]
    extra_ss = dict(zip(extra, sol.x[len(sol.x) - len(extra) :]))
    r_p, r, w = x[0], x[1], x[2]
    p_m = x[3 : 3 + M]
    BQ = x[3 + M + 1 : -2]
    TR, factor = x[-2], x[-1]
    Y = TR / p.alpha_T[-1]  # SS_solver recomputes it, as in SS.run_SS
    return SS.SS_solver(
        b_guess,
        n_guess,
        r_p,
        r,
        w,
        p_m,
        Y,
        BQ,
        TR,
        None,
        None,
        factor,
        p,
        client,
        True,
        scattered_p,
        **extra_ss,
    )
