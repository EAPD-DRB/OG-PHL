"""
Make the figures of the OG-PHL documentation.

    python docs/create_doc_figures.py [examples/OG-PHL-Example/OUTPUT_BASELINE]

The demographic and earnings figures are drawn from the packaged parameters,
the arrays the model actually uses (population, mortality and immigration by
year, age and lifetime-income group; earnings ability by age and group).
Fertility is not stored in the packaged parameters, so its figure reads the
UN rates OG-Core starts from (online, or from the EAPD-DRB Population-Data
archive). With a solved baseline, the script also draws the payments-abroad
figure of the macro chapter. Tables are written by docs/create_doc_tables.py
and the fiscal-path figure by scripts/plot_fiscal_paths.py.
"""

import json
import os
import sys
from importlib.resources import files

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from ogcore.parameters import Specifications  # noqa: E402

CUR_DIR = os.path.dirname(os.path.realpath(__file__))
PLOT_PATH = os.path.join(CUR_DIR, "book", "content", "calibration", "images")
BLUE, LBLUE, ORANGE, GRAY, DARK = (
    "#257de0",
    "#7fb5ef",
    "#f47230",
    "#9c9c9c",
    "#3d3d3d",
)


def tidy(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(PLOT_PATH, name), dpi=200)
    plt.close(fig)


def packaged_specs():
    p = Specifications()
    p.update_specifications(
        json.loads(
            files("ogphl")
            .joinpath("ogphl_default_parameters.json")
            .read_text()
        )
    )
    return p


def demographics(p):
    ages = p.E + np.arange(p.S)
    y0 = p.start_year
    lam = np.asarray(p.lambdas).ravel()

    # mortality by age and lifetime-income group, 2025 and the long run
    rho = np.asarray(p.rho)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for t, ls in ((0, "-"), (-1, "--")):
        yr = y0 if t == 0 else "long run"
        ax.plot(
            ages,
            rho[t, :, 0],
            color=ORANGE,
            ls=ls,
            label=f"lowest group, {yr}",
        )
        ax.plot(ages, rho[t] @ lam, color=DARK, ls=ls, label=f"average, {yr}")
        ax.plot(ages, rho[t, :, -1], color=BLUE, ls=ls, label=f"top 1%, {yr}")
    ax.set_yscale("log")
    ax.set_xlabel("Age")
    ax.set_ylabel("Mortality rate (log scale)")
    ax.legend(frameon=False, fontsize=8)
    tidy(ax)
    save(fig, "mort_rates.png")

    # immigration rates by age (population-weighted across groups)
    imm = np.asarray(p.imm_rates)
    om = np.asarray(p.omega)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for t, col in ((0, BLUE), (25, LBLUE), (50, GRAY)):
        w = om[t] / om[t].sum(axis=1, keepdims=True)
        ax.plot(ages, (imm[t] * w).sum(axis=1), color=col, label=str(y0 + t))
    ax.axhline(0, color=GRAY, lw=0.8)
    ax.set_xlabel("Age")
    ax.set_ylabel("Net immigration rate")
    ax.legend(frameon=False, fontsize=8)
    tidy(ax)
    save(fig, "imm_rates.png")

    # population by age at several dates (shares of the adult population)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    for t, col in ((0, BLUE), (25, LBLUE), (50, GRAY), (100, ORANGE)):
        s = om[t].sum(axis=1)
        ax.plot(ages, s / s.sum(), color=col, label=str(y0 + t))
    s = np.asarray(p.omega_SS).sum(axis=1)
    ax.plot(ages, s / s.sum(), color=DARK, ls="--", label="steady state")
    ax.set_xlabel("Age")
    ax.set_ylabel("Share of the population aged 20-99")
    ax.legend(frameon=False, fontsize=8)
    tidy(ax)
    save(fig, "pop_distribution.png")

    # population growth
    n = 150
    g = np.asarray(p.g_n)[:n]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.plot(np.arange(y0, y0 + n), 100 * g, color=BLUE, label="model path")
    ax.axhline(
        100 * float(p.g_n_ss),
        color=GRAY,
        ls="--",
        label=f"steady state {100 * float(p.g_n_ss):.2f}%",
    )
    ax.set_xlabel("Year")
    ax.set_ylabel("Growth of the population aged 20-99, %")
    ax.legend(frameon=False, fontsize=8)
    tidy(ax)
    save(fig, "population_growth_rates.png")

    # fertility: UN rates by age, which OG-Core starts from
    try:
        from ogphl.demographic_gradients import demographic_rates

        rates = demographic_rates(p.E, p.S, p.T, y0)
        fert = rates["fert"]
        first = rates["first_year"]
        fig, ax = plt.subplots(figsize=(7, 4.2))
        for yr, col in ((y0, BLUE), (y0 + 25, LBLUE), (y0 + 50, GRAY)):
            ax.plot(
                np.arange(fert.shape[1]),
                fert[yr - first],
                color=col,
                label=str(yr),
            )
        ax.set_xlim(10, 55)
        ax.set_xlabel("Age")
        ax.set_ylabel("Births per person per year (both sexes)")
        ax.legend(frameon=False, fontsize=8)
        tidy(ax)
        save(fig, "fert_rates.png")
    except Exception as err:  # offline without the archive
        print(f"fertility figure skipped: {err}")


def earnings(p):
    ages = p.E + np.arange(p.S)
    e = np.asarray(p.e)
    e = e[0] if e.ndim == 3 else e
    lam = np.asarray(p.lambdas).ravel()
    edges = np.concatenate([[0], np.cumsum(lam)])
    labels = [
        f"{100 * lo:.0f}-{100 * hi:.0f}%"
        for lo, hi in zip(edges[:-1], edges[1:])
    ]
    colors = plt.cm.viridis(np.linspace(0, 0.9, e.shape[1]))
    fig, ax = plt.subplots(figsize=(7, 4.4))
    for j in range(e.shape[1]):
        ax.plot(ages, e[:, j], color=colors[j], label=labels[j])
    ax.set_yscale("log")
    ax.set_xlabel("Age")
    ax.set_ylabel("Earnings ability $e_{j,s}$ (log scale)")
    ax.legend(
        frameon=False,
        fontsize=7,
        title="lifetime-income group",
        title_fontsize=7,
    )
    tidy(ax)
    save(fig, "ability_profiles.png")


def payments_abroad(out_dir):
    from ogcore.utils import safe_read_pickle

    tpi = safe_read_pickle(os.path.join(out_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(out_dir, "model_params.pkl"))

    def at(key):
        return float(np.squeeze(tpi[key])[0]) if key in tpi else 0.0

    Y = at("Y") + at("cons_tax_revenue")
    debt = (at("r_p") * at("D_f") + at("debt_service_ext")) / Y
    world = float(np.ravel(np.asarray(p.world_int_rate, dtype=float))[0])
    tau_b = float(np.ravel(np.asarray(p.tau_b, dtype=float))[0])
    gamma_g = float(np.ravel(np.asarray(p.gamma_g, dtype=float))[0])
    rent = (1 - tau_b) * gamma_g * at("Y") / at("K") * at("K_f") / Y
    # without the option, foreign capital and peso debt held abroad earn the
    # pooled return on all capital and market debt
    assets = at("D") + at("K")
    pooled = (at("r_p") * (assets - at("K_f")) + world * at("K_f")) / assets
    debt_pooled = (pooled * at("D_f") + at("debt_service_ext")) / Y
    data = 0.0277  # WDI 2025: primary income payments over GDP
    rows = [
        ("Data, 2025\n(primary income paid abroad)", 0, 0, 0, data),
        (
            "Model: foreign capital paid\n"
            f"the world rate ({100 * world:.1f}%)",
            debt,
            world * at("K_f") / Y,
            0,
            0,
        ),
        (
            "Without that option: paid the\n"
            f"pooled return ({100 * pooled:.1f}%)",
            debt_pooled,
            pooled * at("K_f") / Y - rent,
            rent,
            0,
        ),
    ]
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    d = np.array([r[1:] for r in rows]) * 100
    ax.barh(y, d[:, 3], color=GRAY, height=0.55, label="data")
    ax.barh(
        y,
        d[:, 0],
        color=LBLUE,
        height=0.55,
        label="government debt held abroad",
    )
    ax.barh(
        y,
        d[:, 1],
        left=d[:, 0],
        color=BLUE,
        height=0.55,
        label="foreign-owned capital",
    )
    ax.barh(
        y,
        d[:, 2],
        left=d[:, 0] + d[:, 1],
        color=ORANGE,
        height=0.55,
        label="  of which public-capital rent",
    )
    for yi, tot in zip(y, d.sum(axis=1)):
        ax.text(
            tot + 0.08, yi, f"{tot:.1f}", va="center", fontsize=9, color=DARK
        )
    ax.axvline(100 * data, color=GRAY, lw=0.8, ls="--")
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8)
    ax.set_xlabel("% of GDP, 2025")
    ax.legend(
        frameon=False,
        fontsize=7.5,
        loc="upper center",
        bbox_to_anchor=(0.45, -0.22),
        ncol=4,
    )
    tidy(ax)
    save(fig, "payments_abroad.png")


if __name__ == "__main__":
    p = packaged_specs()
    demographics(p)
    earnings(p)
    if len(sys.argv) > 1:
        payments_abroad(sys.argv[1])
    print(f"figures written to {PLOT_PATH}")
