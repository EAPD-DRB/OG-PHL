"""
Steady-state tuning script for OG-PHL calibration work.

Loads the packaged JSON plus an optional overrides file, solves the steady
state with the same worker pool as examples/run_og_phl.py, and prints the
calibration dashboard: each moment, model against the data target in
ogphl/targets.py.

It sets dials and nothing more. Fold settled values into the packaged JSON,
commit, re-install, and take every reported number from run_og_phl.py.

    python examples/tune_ss.py [overrides.json] [--label NAME]
                               [--warm SS_vars.pkl] [--tpi] [--multi]

Without --warm the solve starts from the shipped seed, as the example does
(ogphl/warm_start.py). --warm starts it from any solved steady state for
nearby parameters instead; use it while moving parameters far from the
seed's. --tpi also solves the baseline transition path and prints the
2025 moments the taxes, transfers, spending path, pension benefit scale,
foreign-capital share and patience are tuned to (ogphl/targets.py,
TRANSITION_TARGETS; patience to the 2025-29 average private investment),
and how far the households' first-year wealth is from the data start
(ogphl/initial_wealth.py). --multi loads the multi-industry overlay
(ogphl_multi_industry_parameters.json) after the packaged JSON, as
examples/run_og_phl_multi_industry.py does, and with --tpi also prints each
industry's first-year price and value-added share against the 2025 table
(ogphl/input_output.py), which productivity and zeta_K are tuned to.
"""

import argparse
import importlib.resources
import json
import multiprocessing
import os
import time

import pickle

import numpy as np
from distributed import Client
from ogcore.execute import runner
from ogcore.parameters import Specifications
from ogcore.utils import safe_read_pickle

from ogphl import initial_wealth
from ogphl.targets import (
    TARGETS,
    TRANSITION_TARGETS,
    WEALTH_RUNDOWN,
    ss_moments,
    tpi_moments,
    wealth_rundown,
)
from ogphl.warm_start import enable, solve_ss_from


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("overrides", nargs="?", default=None)
    ap.add_argument("--label", default="tune")
    ap.add_argument("--warm", default=None)
    ap.add_argument("--tpi", action="store_true")
    ap.add_argument("--multi", action="store_true")
    args = ap.parse_args()
    if args.warm and args.tpi:
        # --warm solves only the steady state; reading TPI_vars.pkl after it
        # would score an earlier run's transition
        ap.error("--warm solves the steady state only; drop it to use --tpi")

    num_workers = min(multiprocessing.cpu_count(), 7)
    client = Client(
        n_workers=num_workers, processes=True, threads_per_worker=1
    )

    cur_dir = os.path.dirname(os.path.realpath(__file__))
    out = os.path.join(cur_dir, "OG-PHL-Tune", args.label)
    p = Specifications(
        baseline=True,
        num_workers=num_workers,
        baseline_dir=out,
        output_base=out,
    )
    with importlib.resources.open_text(
        "ogphl", "ogphl_default_parameters.json"
    ) as file:
        p.update_specifications(json.load(file))
    if args.multi:
        with importlib.resources.open_text(
            "ogphl", "ogphl_multi_industry_parameters.json"
        ) as file:
            p.update_specifications(json.load(file))
    overrides = {}
    if args.overrides:
        with open(args.overrides) as f:
            overrides = json.load(f)
        p.update_specifications(overrides)
    print(f"label {args.label}; overrides {json.dumps(overrides)}")

    t0 = time.time()
    if args.warm:
        ss = solve_ss_from(p, safe_read_pickle(args.warm), client=client)
        os.makedirs(os.path.join(out, "SS"), exist_ok=True)
        with open(os.path.join(out, "SS", "SS_vars.pkl"), "wb") as f:
            pickle.dump(ss, f)
    else:
        enable()
        runner(p, time_path=args.tpi, client=client)
        ss = safe_read_pickle(os.path.join(out, "SS", "SS_vars.pkl"))
    secs = time.time() - t0
    client.close()
    if args.tpi:
        tpi = safe_read_pickle(os.path.join(out, "TPI", "TPI_vars.pkl"))
        tm = tpi_moments(tpi, 0, p)
        print(f"\n{'2025 moment':22s} {'model':>8s} {'data':>8s}")
        for k, (target, src) in TRANSITION_TARGETS.items():
            print(f"{k:22s} {tm[k]:8.4f} {target:8.4f}  {src}")
        for k in sorted(set(tm) - set(TRANSITION_TARGETS)):
            print(f"{k:22s} {tm[k]:8.4f}")
        # how far the first-year choices are from the data start
        # (ogphl/initial_wealth.py)
        omega0 = np.asarray(p.omega)[0]
        print(
            "initial wealth shape gap (period-0 choice vs start) "
            f"{initial_wealth.shape_gap(tpi, omega0):.3f}"
        )
        if args.multi:
            from ogphl import input_output as io

            s, a, _, _, f = io.table()
            va = io.by_industry(s.loc[f, a].sum())
            va = va / va.sum()
            p_m = np.asarray(tpi["p_m"])[0]
            y_m = p_m * np.asarray(tpi["Y_m"])[0]
            print(
                f"\n{'industry, 2025':32s} {'price':>7s} {'VA':>7s} "
                f"{'table':>7s}"
            )
            for name, pm, y, v in zip(io.INDUSTRIES, p_m, y_m / y_m.sum(), va):
                print(f"{name:32s} {pm:7.4f} {y:7.4f} {v:7.4f}")

    model = ss_moments(ss, p)
    model["wealth 75+/65-74"] = wealth_rundown(ss, p)
    rc = float(np.max(np.abs(ss["resource_constraint_error"])))
    print(
        f"\nSS solved in {secs:.0f} s; max |RC error| {rc:.2e}; "
        f"r {float(np.squeeze(ss['r'])):.4f}; "
        f"r_gov {float(np.squeeze(ss['r_gov'])):.4f}; "
        f"factor {float(np.squeeze(ss['factor'])):.5g}"
    )
    print(f"{'moment':18s} {'model':>8s} {'data':>8s} {'gap':>8s}  source")
    for k, (target, src) in TARGETS.items():
        v = model.get(k, np.nan)
        print(f"{k:18s} {v:8.4f} {target:8.4f} {v - target:+8.4f}  {src}")
    k, (target, src) = "wealth 75+/65-74", WEALTH_RUNDOWN
    v = model[k]
    print(f"{k:18s} {v:8.4f} {target:8.4f} {v - target:+8.4f}  {src}")
    for k in sorted(set(model) - set(TARGETS) - {"wealth 75+/65-74"}):
        print(f"{k:18s} {model[k]:8.4f}")
    with open(os.path.join(out, "dashboard.json"), "w") as f:
        json.dump(
            {
                "model": model,
                "transition": tpi_moments(tpi, 0, p) if args.tpi else None,
                "rc": rc,
                "seconds": secs,
                "overrides": overrides,
            },
            f,
            indent=2,
        )


if __name__ == "__main__":
    main()
