"""
Make the figures of the OG-PHL documentation.

    python docs/create_doc_figures.py [examples/OG-PHL-Example/OUTPUT_BASELINE]
    python docs/create_doc_figures.py --multi \
        examples/OG-PHL-MultiIndustry/OUTPUT_BASELINE

The demographic and earnings figures are drawn from the packaged parameters,
the arrays the model actually uses (population, mortality and immigration by
year, age and lifetime-income group; earnings ability by age and group).
Fertility is not stored in the packaged parameters, so its figure reads the
UN rates OG-Core starts from (online, or from the EAPD-DRB Population-Data
archive). With a solved baseline, the script also draws the macro
chapter's payments-abroad figure, the 2025 fit and the baseline's macro
paths. With --multi and a solved multi-industry baseline
(examples/run_og_phl_multi_industry.py), it draws only the multi-industry
chapter's figures: the 2025 fit, industry sizes and GDP by expenditure, and
the macro paths. Tables are written by docs/create_doc_tables.py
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
AQUA = "#00b894"  # third categorical series (blue, orange, aqua)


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


def fit_2025(out_dir, fname="fit_2025.png"):
    """The 2025 targets: model as a percentage of the data."""
    from ogcore.utils import safe_read_pickle

    from ogphl.targets import TRANSITION_TARGETS, tpi_moments

    tpi = safe_read_pickle(os.path.join(out_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(out_dir, "model_params.pkl"))
    m = tpi_moments(tpi, 0, p)
    rows = [
        ("PIT/Y[2025]", "Personal income tax"),
        ("payroll/Y[2025]", "Social security contributions"),
        ("CIT/Y[2025]", "Corporate income tax"),
        ("cons tax/Y[2025]", "Consumption taxes"),
        ("wealth tax/Y[2025]", "Taxes on property held"),
        ("bequest tax/Y[2025]", "Estate and donor's taxes"),
        ("TR/Y[2025]", "Cash transfers"),
        ("pensions/Y[2025]", "Old-age pensions"),
        ("primary balance/Y[2025]", "Primary balance"),
        ("I/Y[2025-29]", "Private investment, 2025-29"),
        ("K_f/K[2025]", "Foreign-owned share of capital"),
        ("B/Y[2025]", "Household wealth / GDP"),
    ]
    rows = [(k, n) for k, n in rows if k in TRANSITION_TARGETS]
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    ax.axvspan(98, 102, color="#eeeeee", zorder=0)
    ax.axvline(100, color=GRAY, lw=0.8, zorder=1)
    for yi, (k, name) in zip(y, rows):
        model, data = m[k], TRANSITION_TARGETS[k][0]
        ax.scatter(100 * model / data, yi, s=34, color=BLUE, zorder=3, lw=0)
        scale = 1 if k == "B/Y[2025]" else 100
        unit = "" if k == "B/Y[2025]" else "%"
        ax.text(
            106.2,
            yi,
            f"{scale * model:.2f}{unit} / {scale * data:.2f}{unit}",
            va="center",
            fontsize=7.5,
            color=DARK,
        )
    ax.set_yticks(y)
    ax.set_yticklabels([n for _, n in rows], fontsize=8)
    ax.set_xlim(94, 106)
    ax.set_xlabel(
        "Model as % of the data, 2025 (shaded: within 2%); "
        "model / data at right"
    )
    tidy(ax)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    save(fig, fname)


def macro_paths(
    out_dir,
    last_year=2075,
    name="macro_paths.png",
    script="examples/run_og_phl.py",
):
    """The baseline's main macro paths, 2025 to ``last_year``, with the
    2025 data where they exist."""
    from ogcore.utils import safe_read_pickle

    from ogphl.targets import tpi_moments

    tpi = safe_read_pickle(os.path.join(out_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(out_dir, "model_params.pkl"))
    n = last_year - 2025 + 1
    years = 2025 + np.arange(n)
    ms = [tpi_moments(tpi, t, p) for t in range(n)]

    def series(key):
        tag = lambda t: "[2025]" if t == 0 else f"[t={t}]"  # noqa: E731
        return np.array([ms[t][key + tag(t)] for t in range(n)])

    def at(key):
        return np.squeeze(tpi[key])[: n + 1]

    # GDP at 2025 prices: value added at 2025 industry prices plus
    # consumption taxes at 2025 prices and rates; growth into each year,
    # plotted at that year
    n_goods, M = np.shape(p.io_matrix)
    Y_m = np.reshape(tpi["Y_m"], (-1, M))[: n + 1]
    C_i = np.reshape(tpi["C_i"], (-1, n_goods))[: n + 1]
    p_m0 = np.reshape(tpi["p_m"], (-1, M))[0]
    p_i0 = np.reshape(tpi["p_i"], (-1, n_goods))[0]
    tau_c0 = np.reshape(p.tau_c, (-1, n_goods))[0]
    gdp = Y_m @ p_m0 + C_i @ (tau_c0 * p_i0)
    g_n = np.asarray(p.g_n)[1:n]
    growth = np.append(
        np.nan, gdp[1:n] / gdp[: n - 1] * np.exp(p.g_y) * (1 + g_n) - 1
    )
    world = np.ravel(np.asarray(p.world_int_rate, dtype=float))[:n]
    panels = [
        (
            "Real GDP growth, % a year",
            [(100 * growth[:n], "GDP growth", BLUE)],
            [],
        ),
        (
            "Consumption and investment, % of GDP",
            [
                (100 * series("C/Y purch."), "household consumption", BLUE),
                (100 * series("I/Y"), "private investment", ORANGE),
            ],
            [(76.4, BLUE), (17.9, ORANGE)],
        ),
        (
            "External accounts, % of GDP",
            [
                (100 * series("NX/Y"), "net exports", BLUE),
                (100 * series("current account/Y"), "current account", ORANGE),
                (100 * series("paid abroad/Y"), "paid abroad", AQUA),
            ],
            [(-13.7, BLUE), (-3.5, ORANGE), (2.77, AQUA)],
        ),
        (
            "Foreign-owned share of private capital, %",
            [(100 * series("K_f/K"), "foreign-owned share", BLUE)],
            [(21.3, BLUE)],
        ),
        (
            "Wealth and capital, times GDP",
            [
                (series("B/Y"), "household wealth", BLUE),
                (series("K/Y"), "private capital", ORANGE),
            ],
            [(1.869, BLUE), (1.957, ORANGE)],
        ),
        (
            "Returns, % a year",
            [
                (100 * series("r"), "firm return", BLUE),
                (100 * np.squeeze(tpi["r_p"])[:n], "domestic owners", ORANGE),
                (100 * series("r_gov"), "government debt", AQUA),
                (100 * world, "world rate", GRAY),
            ],
            [],
        ),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.2))
    for ax, (title, lines, data) in zip(axes.ravel(), panels):
        for vals, label, color in lines:
            ls = "--" if color == GRAY and label == "world rate" else "-"
            ax.plot(years, vals, color=color, lw=2, ls=ls, label=label)
        for val, color in data:
            ax.scatter(
                2025,
                val,
                s=30,
                color="white",
                edgecolor=color,
                lw=1.5,
                zorder=4,
            )
        ax.set_title(title, fontsize=9, loc="left")
        ax.tick_params(labelsize=8)
        if title.startswith("Returns"):
            ax.set_ylim(0, 20)
            ax.legend(frameon=False, fontsize=7, loc="upper right", ncol=2)
        elif len(lines) > 1:
            ax.legend(frameon=False, fontsize=7)
        tidy(ax)
    fig.text(
        0.01,
        0.005,
        f"Baseline, solved by {script}; open circles: 2025 data "
        "(WDI, PSA, BSP IIP, capital and debt data). Paid abroad in the data "
        "is in current prices.",
        fontsize=7,
        color=DARK,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(PLOT_PATH, name), dpi=200)
    plt.close(fig)


def multi_structure(out_dir):
    """Multi-industry baseline, 2025: value added by industry against the
    2025 table, and GDP by expenditure against PSA's accounts."""
    from ogcore.utils import safe_read_pickle

    from ogphl import input_output as io
    from ogphl.targets import tpi_moments

    tpi = safe_read_pickle(os.path.join(out_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(out_dir, "model_params.pkl"))
    m = tpi_moments(tpi, 0, p)
    s, a, _, _, f = io.table()
    na = io.national_accounts()
    va = io.by_industry(s.loc[f, a].sum())
    p_m = np.asarray(tpi["p_m"])[0]
    y_m = p_m * np.asarray(tpi["Y_m"])[0]
    gdp = na["GDP"]
    spend = [
        (
            "Household\nconsumption",
            na["PFCE"] / gdp,
            m["C/Y purch.[2025]"],
        ),
        ("Government\nconsumption", na["GFCE"] / gdp, m["G/Y[2025]"]),
        (
            "Investment\n(private + public)",
            (na["GFCF"] + na["stocks"]) / gdp,
            m["(I+I_g)/Y[2025]"],
        ),
        ("Net exports", na["NX"] / gdp, m["NX/Y[2025]"]),
    ]
    fig, axes = plt.subplots(
        1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.3, 1]}
    )
    panels = [
        (
            axes[0],
            list(io.INDUSTRIES),
            100 * va.values / va.sum(),
            100 * y_m / y_m.sum(),
            "Value added by industry, % of total",
            "2025 table",
        ),
        (
            axes[1],
            [r[0] for r in spend],
            [100 * r[1] for r in spend],
            [100 * r[2] for r in spend],
            "GDP by expenditure, % of GDP",
            "PSA 2025",
        ),
    ]
    for ax, names, data, model, title, label in panels:
        y = np.arange(len(names))[::-1]
        h = 0.36
        for off, vals, color, lab in (
            (h / 2, data, BLUE, label),
            (-h / 2, model, ORANGE, "model, 2025"),
        ):
            bars = ax.barh(y + off, vals, height=h, color=color, label=lab)
            for b, v in zip(bars, vals):
                ax.text(
                    v + (0.5 if v >= 0 else -0.5),
                    b.get_y() + b.get_height() / 2,
                    f"{v:.1f}",
                    va="center",
                    ha="left" if v >= 0 else "right",
                    fontsize=7,
                    color=DARK,
                )
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=8)
        ax.axvline(0, color=GRAY, lw=0.8)
        ax.set_title(title, fontsize=9, loc="left")
        ax.tick_params(axis="x", labelsize=8)
        ax.tick_params(axis="y", length=0)
        ax.legend(frameon=False, fontsize=7, loc="lower right")
        tidy(ax)
        ax.spines["left"].set_visible(False)
    axes[0].set_xlim(0, 39)
    axes[1].set_xlim(-30, 92)
    fig.text(
        0.01,
        0.005,
        "Multi-industry baseline, solved by "
        "examples/run_og_phl_multi_industry.py, goods valued at their "
        "prices; table: IFPRI 2023 rebalanced to PSA's 2025 accounts. "
        "Investment in the data includes changes in inventories.",
        fontsize=7,
        color=DARK,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(PLOT_PATH, "multi_structure.png"), dpi=200)
    plt.close(fig)


def hours_by_age(out_dir):
    """Hours worked per person by age: the steady state and 2025 against
    the Labor Force Survey target the disutility of work is fitted to."""
    from ogcore.utils import safe_read_pickle

    from ogphl import labor

    ss = safe_read_pickle(os.path.join(out_dir, "SS", "SS_vars.pkl"))
    tpi = safe_read_pickle(os.path.join(out_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(out_dir, "model_params.pkl"))
    ages = labor.model_ages(p.E, p.S)
    hours = labor.WEEKLY_TIME_ENDOWMENT / p.ltilde
    target = labor.labor_supply_target(p.E, p.S, p.ltilde) * hours
    om = np.asarray(p.omega_SS)
    model_ss = labor.average_labor_supply(np.asarray(ss["n"]), om) * hours
    om0 = np.asarray(p.omega)[0]
    if om0.ndim == 1:
        om0 = om0[:, None] * np.ravel(p.lambdas)[None, :]
    model_25 = labor.average_labor_supply(np.asarray(tpi["n"])[0], om0) * hours
    chi = np.ravel(np.asarray(p.chi_n)[0] if np.ndim(p.chi_n) > 1 else p.chi_n)
    at_bound = chi >= 0.999 * chi.max()
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.plot(
        ages, target, color=DARK, lw=2, label="target (Labor Force Survey)"
    )
    ax.plot(ages, model_ss, color=BLUE, lw=2, label="model, steady state")
    ax.plot(ages, model_25, color=ORANGE, lw=1.5, label="model, 2025")
    ax.scatter(
        ages[at_bound],
        model_ss[at_bound],
        s=14,
        color="white",
        edgecolor=BLUE,
        zorder=3,
        label="disutility of work at OG-Core's bound",
    )
    ax.set_xlabel("Age")
    ax.set_ylabel("Hours a week per person")
    ax.legend(frameon=False, fontsize=7.5)
    tidy(ax)
    save(fig, "hours_by_age.png")


def wealth_by_age():
    """Starting wealth per person by age, relative to the adult mean: the
    packaged start against the CFS 2021 band levels (scaled, as the builder
    does, so the adult mean is one) and, for comparison, the NTA's asset
    income by age."""
    from ogphl import initial_wealth

    p = packaged_specs()
    om0 = np.asarray(p.omega)[0]
    pop = om0 if om0.ndim == 1 else om0.sum(axis=1)
    dist = np.asarray(p.initial_hhwealth_dist)
    start = dist.sum(axis=1) / pop
    start = start / np.average(start, weights=pop)
    E = int(p.E)
    ages = np.arange(E + 1, E + 1 + len(pop))
    nta, years = initial_wealth.asset_income_by_age(ages + 1)
    nta = nta / np.average(nta, weights=pop)
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.plot(ages, start, color=BLUE, lw=2, label="model start")
    ax.plot(
        ages,
        nta,
        color=GRAY,
        lw=1.5,
        ls="--",
        label=f"NTA asset income, {years[0]}-{years[-1]} average",
    )
    # the band levels on the builder's basis: an adult mean of one
    shares = []
    for lo, hi, _ in initial_wealth.CFS_BANDS:
        band = (ages >= lo) & (ages <= (ages.max() if hi is None else hi))
        shares.append(pop[band].sum() / pop.sum())
    scale = 1 / np.dot(shares, [b[2] for b in initial_wealth.CFS_BANDS])
    for k, (lo, hi, level) in enumerate(initial_wealth.CFS_BANDS):
        hi = ages.max() if hi is None else hi
        level = level * scale
        ax.plot(
            [lo, hi],
            [level, level],
            color=ORANGE,
            lw=3,
            label="Consumer Finance Survey 2021" if k == 0 else None,
        )
    ax.axhline(1, color=GRAY, lw=0.6)
    ax.set_xlabel("Age")
    ax.set_ylabel("Wealth per person / adult mean")
    ax.legend(frameon=False, fontsize=7.5, loc="upper left")
    tidy(ax)
    save(fig, "wealth_by_age.png")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--multi":
        multi = sys.argv[2]
        fit_2025(multi, fname="multi_fit_2025.png")
        multi_structure(multi)
        macro_paths(
            multi,
            name="multi_macro_paths.png",
            script="examples/run_og_phl_multi_industry.py",
        )
        print(f"multi-industry figures written to {PLOT_PATH}")
        sys.exit()
    p = packaged_specs()
    demographics(p)
    earnings(p)
    wealth_by_age()
    if len(sys.argv) > 1:
        payments_abroad(sys.argv[1])
        fit_2025(sys.argv[1])
        macro_paths(sys.argv[1])
        hours_by_age(sys.argv[1])
    print(f"figures written to {PLOT_PATH}")
