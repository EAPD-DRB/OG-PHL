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
  OG-JPN). Regenerate the seed with ``python examples/save_warm_start.py``
  after any large recalibration.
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
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        pickle.dump(seed, fh)
    return path


def enable(path=SEED_PATH, transition=True):
    """
    Patch ``SS.SS_initial_guesses`` to start from the stored seed.

    Call once before solving. Does nothing if no seed is stored, so a fresh
    checkout still runs (it cold-starts) rather than failing.

    Args:
        path (str): seed written by :func:`save_seed`
        transition (bool): also start the transition's household problems
            from the steady-state profiles (:func:`enable_transition_guess`)

    Returns:
        bool: True if a warm start is now active
    """
    if transition:
        enable_transition_guess()
    if not os.path.exists(path):
        return False
    with open(path, "rb") as fh:
        seed = pickle.load(fh)

    original = SS.SS_initial_guesses

    def warm(p, b_val=None, n_val=None, r_tr_scalars=[1.0, 1.0]):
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

        guesses = (
            [r_p_g, r_g, w_g] + list(np.ones(p.M)) + [Y_g] + BQ_items + [TR_g]
        )
        if p.baseline:
            # Passed directly: as a parameter it can exceed the 500,000 cap.
            guesses = guesses + [seed["factor"]]
        return guesses, seed["b"].copy(), seed["n"].copy()

    SS.SS_initial_guesses = warm
    return True


def enable_transition_guess():
    """
    Start the transition's household problems from the steady-state savings
    and labor supply profiles.

    OG-Core's first guess for households' savings over the transition is a
    curve from the starting wealth to the steady state
    (``utils.get_initial_path``, "quadratic"). Read by cohort, it hands a
    household alive in 2025 the wealth today's older people hold at the ages
    it has yet to reach, while its own life-cycle path follows the
    steady-state age profile far more closely. Where today's wealth by age
    (the NTA shape, an aging population's start) differs much from the
    steady state's, most of those first tries miss a root, and OG-Core's
    retries recover them at about ten times the cost (2026-12-10: 70 of 79
    start cohorts missed with the curve, 0-2 with the steady-state profile;
    the solutions are the same). Only the age-by-group guesses are changed;
    aggregate paths keep OG-Core's curve.

    Returns:
        bool: True once the guess is in place
    """
    from ogcore import utils

    if getattr(utils.get_initial_path, "_ogphl", False):
        return True
    original = utils.get_initial_path

    def guess(x1, xT, p, shape, S=None, J=None):
        xT_arr = np.asarray(xT, dtype=float)
        if shape == "quadratic" and xT_arr.shape == (p.S, p.J):
            return np.tile(xT_arr, (p.T + p.S, 1, 1))
        return original(x1, xT, p, shape, S, J)

    guess._ogphl = True
    utils.get_initial_path = guess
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
    r_p, r, w = sol.x[0], sol.x[1], sol.x[2]
    p_m = sol.x[3 : 3 + M]
    BQ = sol.x[3 + M + 1 : -2]
    TR, factor = sol.x[-2], sol.x[-1]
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
    )
