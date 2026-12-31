"""
Store a solved steady state as the warm-start seed. A multi-industry
solution goes to the multi-industry seed, a single-industry one to its own.

    python examples/save_warm_start.py examples/OG-PHL-Example/OUTPUT_BASELINE
    python examples/save_warm_start.py \\
        examples/OG-PHL-MultiIndustry/OUTPUT_BASELINE

See ogphl/warm_start.py for why the seed matters.
"""

import os
import sys

import numpy as np
from ogcore.utils import safe_read_pickle

from ogphl import warm_start


def main(output_dir):
    ss = safe_read_pickle(os.path.join(output_dir, "SS", "SS_vars.pkl"))
    multi = np.size(ss["p_m"]) > 1
    path = warm_start.save_seed(
        ss,
        warm_start.MULTI_INDUSTRY_SEED_PATH if multi else warm_start.SEED_PATH,
    )
    print(f"wrote {path}")


if __name__ == "__main__":
    main(sys.argv[1])
