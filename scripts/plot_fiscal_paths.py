"""
Plot the baseline transition's fiscal paths against actuals and the program.

The validation panel of the macro chapter: debt, primary balance, tax revenue
and public investment, each as a share of GDP at market prices (the model's Y
plus the consumption tax), against the data in
ogphl/data/fiscal_program_PHL.csv: consolidated general-government debt at
end-2024; the primary balance for 2025 (actual) to 2030 from the government's
programme (national government plus the rest of government's net purchases
of its debt less the interest they earn), the baseline's phase-in to the
budget rule for 2031-2035, with the IMF's general-government
balance for 2023-24 for reference; and the infrastructure programme less
subsidies and equity to government corporations. Tax revenue is compared with
the 2023 OECD total of the taxes the model carries (ogphl/targets.py).

    python scripts/plot_fiscal_paths.py examples/OG-PHL-Example/OUTPUT_BASELINE

Writes docs/book/content/calibration/images/fiscal_paths_vs_program.png and
prints the minimum and maximum of each model path with their years.
"""

import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from ogcore.utils import safe_read_pickle  # noqa: E402

from ogphl.market_basis import DEBT_ANCHOR  # noqa: E402
from ogphl.targets import TRANSITION_TARGETS  # noqa: E402

TAXES = [
    "PIT/Y[2025]",
    "payroll/Y[2025]",
    "CIT/Y[2025]",
    "cons tax/Y[2025]",
    "wealth tax/Y[2025]",
    "bequest tax/Y[2025]",
]

REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(REPO, "ogphl", "data", "fiscal_program_PHL.csv")
OUT = os.path.join(
    REPO,
    "docs",
    "book",
    "content",
    "calibration",
    "images",
    "fiscal_paths_vs_program.png",
)
YEARS = 30


def main(output_dir):
    tpi = safe_read_pickle(os.path.join(output_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(output_dir, "model_params.pkl"))
    years = p.start_year + np.arange(YEARS)

    def path(key):
        if key not in tpi:  # an ogcore without debt contracted abroad
            return np.zeros(YEARS)
        return np.squeeze(tpi[key])[:YEARS]

    gdp = path("Y") + path("cons_tax_revenue")
    model = {
        # all government debt: market debt plus debt contracted abroad
        "debt": 100 * (path("D") + path("D_ext")) / gdp,
        "primary_balance": 100
        * (
            path("total_tax_revenue")
            - path("total_primary_government_outlays")
        )
        / gdp,
        "revenue": 100 * path("total_tax_revenue") / gdp,
        "infrastructure": 100 * path("I_g") / gdp,
    }
    data = pd.read_csv(DATA)
    data["revenue"] = np.nan
    data.loc[data.year == 2023, "revenue"] = 100 * sum(
        TRANSITION_TARGETS[k][0] for k in TAXES
    )
    act, prog = data[data.kind == "actual"], data[data.kind == "program"]
    base = data[data.kind == "baseline"]

    panels = [
        (
            "debt",
            "Government debt, general government (% of GDP)",
            100 * DEBT_ANCHOR,
        ),
        ("primary_balance", "Primary balance (% of GDP)", 0.0),
        ("revenue", "Tax revenue (% of GDP)", None),
        ("infrastructure", "Public investment (% of GDP)", None),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.5))
    for ax, (key, title, ref) in zip(axes.ravel(), panels):
        ax.plot(years, model[key], color="#1f4e9c", lw=2, label="Model")
        if key in act and act[key].notna().any():
            a = act.dropna(subset=[key])
            ax.plot(a.year, a[key], "ko", label="Actual")
        if key in prog and prog[key].notna().any():
            ax.plot(
                prog.year, prog[key], "s--", color="#2e7d32", label="Program"
            )
        if key == "primary_balance" and base[key].notna().any():
            ax.plot(
                base.year,
                base[key],
                "^:",
                color="#f47230",
                label="Baseline phase-in",
            )
        if ref is not None:
            ax.axhline(ref, color="grey", lw=0.8, ls=":")
            if key == "debt":
                ax.annotate(
                    f"anchor {ref:.1f}%",
                    (years[-1], ref),
                    xytext=(-60, 4),
                    textcoords="offset points",
                    fontsize=8,
                    color="grey",
                )
        ax.set_title(title)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        lo, hi = int(np.argmin(model[key])), int(np.argmax(model[key]))
        print(
            f"{key:16s} min {model[key][lo]:6.2f} in {years[lo]}, "
            f"max {model[key][hi]:6.2f} in {years[hi]}"
        )
    fig.suptitle(
        "OG-PHL baseline fiscal paths against actuals and the program"
    )
    fig.tight_layout()
    fig.savefig(OUT, dpi=150)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
