"""
Hold remittances at a constant share of the baseline's GDP.

    python examples/save_remittance_path.py \\
        examples/OG-PHL-Example/OUTPUT_BASELINE

OG-Core moves remittances along an exogenous growth path, g_RM, up to tG2,
fading toward the long-run share after tG1. This reads the solved baseline
transition, stores its detrended growth of GDP at market prices in
ogphl/data/baseline_gdp_growth.csv, and writes the g_RM that makes remittances
grow with it into the packaged JSON
(update_baseline_demographics.gdp_share_g_RM). Remittances barely move GDP, so
one pass from a solved baseline is enough; run it again after any change that
moves the baseline's GDP path, then re-solve.
"""

import json
import os
import sys

import numpy as np
from ogcore.utils import safe_read_pickle

from ogphl import update_baseline_demographics as ubd

JSON_PATH = os.path.join(
    os.path.dirname(ubd.__file__), "ogphl_default_parameters.json"
)
CSV_PATH = os.path.join(
    os.path.dirname(ubd.__file__), "data", "baseline_gdp_growth.csv"
)


def main(output_dir):
    tpi = safe_read_pickle(os.path.join(output_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(output_dir, "model_params.pkl"))
    gdp = np.squeeze(tpi["Y"]) + np.squeeze(tpi["cons_tax_revenue"])
    gdp = gdp[: p.T]
    growth = gdp[1:] / gdp[:-1]
    with open(CSV_PATH, "w") as f:
        f.write("period,detrended_gdp_growth\n")
        for t, x in enumerate(growth, start=1):
            f.write(f"{t},{x:.12f}\n")
    with open(JSON_PATH) as f:
        params = json.load(f)
    g_RM = ubd.gdp_share_g_RM(growth, p.g_y, np.array(params["g_n"]))
    params["g_RM"] = g_RM.tolist()
    with open(JSON_PATH, "w") as f:
        json.dump(params, f, indent=4)
        f.write("\n")
    print(f"wrote {CSV_PATH} and g_RM in {JSON_PATH}")


if __name__ == "__main__":
    main(sys.argv[1])
