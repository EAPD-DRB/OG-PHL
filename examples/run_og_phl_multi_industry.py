import multiprocessing
from distributed import Client
import os
import json
import time
import copy
import importlib.resources
import matplotlib.pyplot as plt
from ogcore.parameters import Specifications
from ogcore import output_tables as ot
from ogcore import output_plots as op
from ogcore.execute import runner
from ogcore.utils import safe_read_pickle
from ogphl import warm_start
from ogphl.market_basis import EXTERNAL_DEBT_PATH
from ogphl.targets import MODEL_PER_MARKET_GDP

# Use a custom matplotlib style file for plots
plt.style.use("ogcore.OGcorePlots")


def main():
    # Define parameters to use for multiprocessing
    num_workers = min(multiprocessing.cpu_count(), 7)
    client = Client(
        n_workers=num_workers, processes=True, threads_per_worker=1
    )
    print("Number of workers = ", num_workers)

    # Directories to save data
    CUR_DIR = os.path.dirname(os.path.realpath(__file__))
    save_dir = os.path.join(CUR_DIR, "OG-PHL-MultiIndustry")
    base_dir = os.path.join(save_dir, "OUTPUT_BASELINE")
    reform_dir = os.path.join(save_dir, "OUTPUT_REFORM")

    """
    ---------------------------------------------------------------------------
    Run baseline policy
    ---------------------------------------------------------------------------
    """
    # Set up baseline parameterization
    p = Specifications(
        baseline=True,
        num_workers=num_workers,
        baseline_dir=base_dir,
        output_base=base_dir,
    )
    # Update parameters for baseline from default json file
    with importlib.resources.open_text(
        "ogphl", "ogphl_default_parameters.json"
    ) as file:
        defaults = json.load(file)
    p.update_specifications(defaults)
    # then the multi-industry overlay (ogphl/input_output.py): only what
    # differs from the single-industry model (industries, goods, io_matrix,
    # alpha_c, gamma, Z, tau_c by good, trade by industry); goods are
    # measured so that the composite price carries no units constant, so
    # preferences need no conversion
    with importlib.resources.open_text(
        "ogphl", "ogphl_multi_industry_parameters.json"
    ) as file:
        multi = json.load(file)
    p.update_specifications(multi)
    # The packaged JSON is the calibration: the run makes no live data calls,
    # so online and offline runs of the same commit give the same results.
    # To refresh the data behind it, follow "Updating the calibration" in
    # the README: the API-sourced values, then everything built on them.

    # Seed the steady state from the shipped solved state
    # (ogphl/warm_start.py); without a seed it cold-starts.
    if warm_start.enable():
        print("Warm start enabled (ss_warm_start_multi_industry.pkl).")
    else:
        print("No warm-start seed found; cold-starting the steady state.")

    # Run model
    start_time = time.time()
    runner(p, time_path=True, client=client)
    print("run time = ", time.time() - start_time)

    """
    ---------------------------------------------------------------------------
    Run reform policy
    ---------------------------------------------------------------------------
    """

    # create new Specifications object for reform simulation
    p2 = copy.deepcopy(p)
    p2.baseline = False
    p2.output_base = reform_dir

    # Parameter change for the reform run: corporate income tax rate cut
    updated_params_ref = {
        "cit_rate": [[0.20]],
        # raise the long-run debt ratio to 65% of GDP at market prices
        # (the baseline anchor is 53.2%); debt_ratio_ss is market debt, so
        # the long-run external debt is taken off, and the model's GDP
        # excludes the consumption tax, so convert as the packaged debt
        # ratios are (see ogphl/market_basis.py)
        "debt_ratio_ss": (0.65 - EXTERNAL_DEBT_PATH[-1])
        * MODEL_PER_MARKET_GDP,
    }
    p2.update_specifications(updated_params_ref)

    # Run model
    start_time = time.time()
    runner(p2, time_path=True, client=client)
    print("run time = ", time.time() - start_time)
    client.close()

    """
    ---------------------------------------------------------------------------
    Save some results of simulations
    ---------------------------------------------------------------------------
    """
    base_tpi = safe_read_pickle(os.path.join(base_dir, "TPI", "TPI_vars.pkl"))
    base_params = safe_read_pickle(os.path.join(base_dir, "model_params.pkl"))
    reform_tpi = safe_read_pickle(
        os.path.join(reform_dir, "TPI", "TPI_vars.pkl")
    )
    reform_params = safe_read_pickle(
        os.path.join(reform_dir, "model_params.pkl")
    )
    ans = ot.macro_table(
        base_tpi,
        base_params,
        reform_tpi=reform_tpi,
        reform_params=reform_params,
        var_list=["Y", "C", "K", "L", "r", "w"],
        output_type="pct_diff",
        num_years=10,
        start_year=base_params.start_year,
    )

    # create plots of output
    op.plot_all(
        base_dir,
        reform_dir,
        os.path.join(save_dir, "OG-PHL_multi_industry_plots"),
    )

    print("Percentage changes in aggregates:", ans)
    # save percentage change output to csv file
    ans.to_csv(os.path.join(save_dir, "OG-PHL_multi_industry_output.csv"))


if __name__ == "__main__":
    # execute only if run as a script
    main()
