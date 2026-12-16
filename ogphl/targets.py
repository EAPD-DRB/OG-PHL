"""
Data targets for the OG-PHL calibration dashboard, and the functions that
compute the matching model moments from a solved ``SS_vars.pkl`` and
``TPI_vars.pkl``.

Two tables. ``TRANSITION_TARGETS`` are scored in 2025, the first transition
year, because the data describe the Philippines today, whose population is
far younger than the steady state's: every tax, transfers, the primary
balance, pensions paid today (their long-run level is an outcome of
coverage by cohort and the SSS rules, ogphl/pensions.py), private
investment (the 2025-29 average, which sets patience), the foreign-owned
share of capital and the initial wealth.
``TARGETS`` are the long-run settings scored in the steady state: the debt
anchor, public investment, remittances and the
government's interest rate. Every target carries its source. Revenue shares
are the OECD Revenue Statistics in Asia and the Pacific 2025 (Philippines,
2023); non-tax revenue is netted against spending.

Every ratio is to GDP at market prices, the national-accounts GDP the data
are published against. OG-Core's output Y is GDP before consumption taxes:
households pay (1 + tau_c) times the producer price and the tax is collected
on top of Y, so GDP at market prices is Y plus consumption-tax revenue (the
mapping of Prescott 2004, following Mendoza, Razin and Tesar 1994). Model
moments are therefore divided by Y + consumption tax, and parameters that
OG-Core multiplies by its own Y (alpha_T, alpha_G, alpha_I, alpha_RM, the
debt ratios, initial wealth and public capital) are the data share times
``MODEL_PER_MARKET_GDP``.
"""

import numpy as np

# Taxes on products (VAT, excises and customs, OECD Revenue Statistics
# Asia-Pacific 2025, Philippines 2023) as a share of GDP at market prices,
# the "cons tax" target below, and the ratio of market-price GDP to the
# model's Y it implies: Y_mkt = Y + tax and tax = share x Y_mkt, so
# Y_mkt / Y = 1/(1-share). Fees and charges are not taxes on products and
# are not in it.
CONS_TAX_SHARE = 0.0739
MODEL_PER_MARKET_GDP = 1 / (1 - CONS_TAX_SHARE)

# National Government debt contracted abroad (foreign loans and bonds issued
# abroad), share of GDP at market prices, end-2024: P5,120.9bn on 2024 GDP of
# P26,446.4bn (BTr Debt Indicators, December 2025). OG-Core's alpha_D_ext
# (times MODEL_PER_MARKET_GDP) starts from this level and follows the
# budget's projections (market_basis.EXTERNAL_DEBT_PATH); the debt targets
# below are all government debt, market plus external, so the market-debt
# parameters are the totals less external debt.
EXTERNAL_DEBT_SHARE = 0.193633

# moment: (target, source)
TARGETS = {
    "r_gov": (
        0.027,
        "a check, not a dial: the long-run end of the r_gov path set from "
        "data (ogphl/market_basis.py: rollover of the effective rate on "
        "domestic debt at the DBCC's 364-day bill rate plus a 1.3-point "
        "premium, real at the 3% target)",
    ),
    "D/Y": (
        0.532,
        "the government's anchor, national government debt below 60% of "
        "GDP (MTFF), in consolidated general-government terms "
        "(ogphl/market_basis.py DEBT_ANCHOR): debt_ratio_ss (market) plus "
        "alpha_D_ext (external)",
    ),
    # Spending
    "I_g/Y": (
        0.0375,
        "alpha_I held at its last programme year, 2029 (BESF FY2027 "
        "infrastructure programme less subsidies and equity to government "
        "corporations; ogphl/market_basis.py PUBLIC_INVESTMENT)",
    ),
    # External
    "RM/Y": (
        0.0812,
        "BSP 2025 personal remittances US$39.62bn (BPM6), the household "
        "income measure; the published 7.3% ratio is the narrower cash "
        "measure",
    ),
    # Taxes, transfers, private capital and its foreign share are scored in
    # the first transition period (TRANSITION_TARGETS), where the data
    # describe today's population, and reported here as outcomes
}


# Moments of the first transition period (2025), scored from TPI_vars.pkl.
# The tax settings, the spending path, the pension benefit scale, the
# foreign-capital fill share and patience are tuned to these rather than to
# steady-state ratios: the data describe the Philippines today, and its
# population is far younger than the steady state's.
# Private investment, % of GDP at current prices, 2022-2025: gross fixed
# capital formation (PSA OpenStat 0042B5BEXA4: 23.3, 23.6, 23.6, 22.7) less
# general-government construction (0572B5BCNA4, its share of construction
# times construction's share of GDP: 5.73, 5.90, 6.14, 4.84)
PRIVATE_INVESTMENT_2022_25 = (0.1757, 0.1770, 0.1746, 0.1786)
PRIVATE_INVESTMENT = round(
    sum(PRIVATE_INVESTMENT_2022_25) / len(PRIVATE_INVESTMENT_2022_25), 4
)

TRANSITION_TARGETS = {
    # Revenue by instrument, rates fixed at these: in the long run the
    # collections move with the tax bases as the population ages
    "PIT/Y[2025]": (
        0.0312,
        "OECD Revenue Statistics Asia-Pacific 2025, PHL 2023",
    ),
    "payroll/Y[2025]": (0.0278, "SSC, OECD Revenue Statistics 2025, PHL 2023"),
    "CIT/Y[2025]": (
        0.0320,
        "CIT 2.93 + income taxes not allocable between persons and "
        "corporations 0.27 (OECD 2023); non-tax revenue (Treasury income "
        "from government capital, fees) is netted against spending",
    ),
    "cons tax/Y[2025]": (
        CONS_TAX_SHARE,
        "VAT + excises + customs 7.39 (OECD 2023)",
    ),
    "wealth tax/Y[2025]": (
        0.00485,
        "taxes on property held, OECD Revenue Statistics Asia-Pacific, PHL "
        "2023: recurrent property tax 0.392 (4100, LGUs), other LGU taxes "
        "0.061, stock transaction tax 0.032 (4400); household wealth is the "
        "model's nearest base. Not included: documentary stamp tax 0.738 "
        "(6200, a duty on documents: loans, share issues, deeds, insurance) "
        "and BIR miscellaneous taxes 0.121, 0.86% of GDP netted against "
        "government spending (alpha_G is tuned to the primary balance), "
        "since an annual tax on wealth would tax every peso saved",
    ),
    "TR/Y[2025]": (
        0.0198,
        "alpha_T: government cash transfers to households, 2024: social "
        "assistance 0.89 (DSWD obligations: 4Ps less its ~16% "
        "administration, social pension, AICS, AKAP, livelihood grants, "
        "food credits; DOLE TUPAD; DOTr fuel subsidies) + contributory "
        "benefits other than old-age pensions 0.63 (SSS survivor, "
        "disability, maternity, sickness, funeral and unemployment 0.41, "
        "audited; GSIS benefits other than old-age pensions ~0.22) + "
        "uniformed-service pensions 0.42 (BESF FY2026 Table B.1, 2024 "
        "actual) + "
        "veterans' pensions 0.04 (ogphl/transfers.py). SSS and GSIS old-age "
        "pensions are modelled separately; transfers to LGUs and "
        "enterprises are not household income",
    ),
    "primary balance/Y[2025]": (
        -0.0251,
        "national-government primary balance 2025 (actual), -2.54% of GDP "
        "(DBM BESF FY2027 Table A.2), plus the rest of government's net "
        "purchases of national-government debt less the interest they "
        "earn, +0.04 (ogphl/data/fiscal_program_PHL.csv); alpha_G, year by "
        "year to 2035 (with the phase-in)",
    ),
    "pensions/Y[2025]": (
        0.0113,
        "SSS and GSIS old-age pensions paid in 2025: SSS retirement "
        "benefits 0.68 (2025 annual report, audited); GSIS old-age "
        "pensions ~0.45 (the 2024 estimate's share of GDP) "
        "(ogphl/pensions.py); the benefit scale",
    ),
    "I/Y[2025-29]": (
        PRIVATE_INVESTMENT,
        "private investment: gross fixed capital formation less general-"
        "government construction, PSA national accounts, 2022-25 average "
        "(17.6, 17.7, 17.5, 17.9; it may hold up to 0.5 points of government "
        "equipment), as the model's 2025-29 average; public investment "
        "follows the fiscal programme; beta, set together with chi_b "
        "(WEALTH_RUNDOWN)",
    ),
    "bequest tax/Y[2025]": (
        0.00043,
        "estate (0.015) and donor's (0.027) taxes, OECD Revenue Statistics "
        "Asia-Pacific, PHL 2023 (codes 4310, 4320; 0.042 in 2024); OG-Core "
        "has no gifts, so its bequests stand for all transfers between "
        "generations. Scored in 2025: bequests rise from about 3% to 6% of "
        "GDP as the population ages, so a rate fitted to the steady "
        "state would miss today's collections; tau_bq",
    ),
    "K_f/K[2025]": (
        0.213,
        "foreign-owned private capital, end-2024: inward direct investment, "
        "portfolio equity and non-bank private external debt (BSP IIP via "
        "IMF) over private capital at current pesos (ogphl/capital.py); "
        "zeta_K",
    ),
    "B/Y[2025]": (
        1.869,
        "initial_wealth_ratio construction: domestically owned private "
        "capital plus resident-held general-government market debt "
        "(ogphl/capital.py; anchor)",
    ),
    "K/Y[2025]": (
        1.957,
        "PWT 11 capital at current pesos 2023 (2.418) less public capital "
        "(IMF ICSD share, 0.460); set by the initial wealth anchor and the "
        "foreign share",
    ),
}


def foreign_capital_return(r_p, p, t=None):
    """
    The return paid on foreign-owned capital: the world rate when the run
    set ``foreign_capital_paid_world_rate``, otherwise the households'
    return.

    Args:
        r_p (float): the households' return in the period scored
        p (Specifications or None): the run's parameters
            (``model_params.pkl``); None for the households' return
        t (int or None): model period, None for the steady state

    Returns:
        r_f (float): the return paid on foreign-owned capital
    """
    if p is None or not getattr(p, "foreign_capital_paid_world_rate", False):
        return r_p
    world = np.asarray(p.world_int_rate)
    return float(world[-1] if t is None else world[t])


def tpi_moments(tpi, t=0, p=None):
    """
    Transition moments in period t, as shares of GDP at market prices.

    Args:
        tpi (dict): a solved ``TPI_vars.pkl``
        t (int): model period, 0 for the start year
        p (Specifications or None): the run's parameters, for the return
            paid on foreign-owned capital (``foreign_capital_return``) and,
            with several industries, to value consumption, government
            consumption and infrastructure at their prices and take net
            exports from the trade flows

    Returns:
        m (dict): moments keyed like ``TRANSITION_TARGETS``, plus untargeted
            ratios (net exports, payments abroad on capital and debt, the
            current account)
    """

    def at(key):
        if key not in tpi:  # an ogcore without debt contracted abroad
            return 0.0
        return float(np.squeeze(tpi[key])[t])

    def priced(key, price):
        x = np.asarray(tpi[key], dtype=float)
        if price in tpi:
            x = x * np.asarray(tpi[price], dtype=float)
        x = x.reshape(x.shape[0], -1).sum(axis=1) if x.ndim > 1 else x
        return float(x[t])

    Y = at("Y") + at("cons_tax_revenue")
    year = "[2025]" if t == 0 else f"[t={t}]"
    multi = p is not None and getattr(p, "M", 1) > 1
    # with several industries the goods are valued at their prices (with
    # one, every price is one and C is the consumption of the one good)
    C = priced("C_i", "p_i") if multi else at("C")
    G = priced("G", "p_g") if multi else at("G")
    I_g = priced("I_g", "p_Ig") if multi else at("I_g")
    # investment is the resource constraint's I (domestic and foreign-
    # financed), not I_total, which also counts the wealth immigrants bring
    # in, capital that is not produced at home
    if multi and getattr(p, "trade_by_industry", False):
        nx = at("X") - at("imports")
    else:
        nx = at("Y") - C - at("I") - I_g - G
    abroad = (
        foreign_capital_return(at("r_p"), p, t) * at("K_f")
        + at("r_p") * at("D_f")
        + at("debt_service_ext")
    )
    m = {
        "PIT/Y" + year: at("iit_revenue") / Y,
        "payroll/Y" + year: at("payroll_tax_revenue") / Y,
        "CIT/Y" + year: at("business_tax_revenue") / Y,
        "cons tax/Y" + year: at("cons_tax_revenue") / Y,
        "wealth tax/Y" + year: at("wealth_tax_revenue") / Y,
        "TR/Y" + year: at("TR") / Y,
        "G/Y" + year: G / Y,
        "NX/Y" + year: nx / Y,
        "RM/Y" + year: at("RM") / Y,
        "paid abroad/Y" + year: abroad / Y,
        "current account/Y" + year: (nx + at("RM") - abroad) / Y,
        "(I+I_g)/Y" + year: (at("I") + I_g) / Y,
        "I/Y" + year: at("I") / Y,
        "K_f/K" + year: at("K_f") / at("K"),
        "K/Y" + year: at("K") / Y,
        "B/Y" + year: at("B") / Y,
        "C/Y purch." + year: (C + at("cons_tax_revenue")) / Y,
        "pensions/Y" + year: at("agg_pension_outlays") / Y,
        "r_gov" + year: at("r_gov"),
        "bequest tax/Y" + year: at("bequest_tax_revenue") / Y,
        "D/Y" + year: (at("D") + at("D_ext")) / Y,
        "D_ext/Y" + year: at("D_ext") / Y,
        "interest abroad/Y" + year: (
            at("debt_service_ext") + at("r_p") * at("D_f")
        )
        / Y,
        "primary balance/Y" + year: (
            at("total_tax_revenue") - at("total_primary_government_outlays")
        )
        / Y,
        "total tax/Y" + year: at("total_tax_revenue") / Y,
        "r" + year: at("r"),
    }
    if t == 0:
        # patience is set to the 2025-29 average: one year alone moves with
        # the timing of the programme's public investment
        n = min(5, np.size(np.squeeze(tpi["Y"])))

        def inv(k):
            def a(key):
                return float(np.squeeze(tpi[key])[k]) if key in tpi else 0.0

            return a("I") / (a("Y") + a("cons_tax_revenue"))

        m["I/Y[2025-29]"] = float(np.mean([inv(k) for k in range(n)]))
    return m


def ss_moments(ss, p=None):
    """
    Model side of every dashboard row from a solved steady state.

    Args:
        ss (dict): a solved ``SS_vars.pkl``
        p (Specifications or None): the run's parameters; with several
            industries the goods are valued at their prices, as in
            ``tpi_moments``

    Returns:
        m (dict): model moments, keyed like ``TARGETS``, plus untargeted
            ratios
    """

    def sc(key):
        if key not in ss:  # an ogcore without debt contracted abroad
            return 0.0
        return float(np.sum(ss[key]))

    Y_model = float(np.squeeze(ss["Y"]))
    # GDP at market prices: the model's Y plus the consumption tax
    Y = Y_model + sc("cons_tax_revenue")
    multi = p is not None and getattr(p, "M", 1) > 1
    # with several industries the goods are valued at their prices (with
    # one, every price is one and C is the consumption of the one good)
    C = float(np.sum(ss["C_i"] * ss["p_i"])) if multi else sc("C")
    G = sc("G") * sc("p_g") if multi else sc("G")
    I_g = sc("I_g") * sc("p_Ig") if multi else sc("I_g")
    if multi and getattr(p, "trade_by_industry", False):
        nx = sc("X") - sc("imports")
    else:
        nx = Y_model - C - sc("I") - I_g - G
    m = {
        "PIT/Y": sc("iit_revenue") / Y,
        "payroll/Y": sc("payroll_tax_revenue") / Y,
        "CIT/Y": sc("business_tax_revenue") / Y,
        "cons tax/Y": sc("cons_tax_revenue") / Y,
        "wealth tax/Y": sc("wealth_tax_revenue") / Y,
        "bequest tax/Y": sc("bequest_tax_revenue") / Y,
        "total tax/Y": sc("total_tax_revenue") / Y,
        "r_gov": sc("r_gov"),
        "D/Y": (sc("D") + sc("D_ext")) / Y,
        "D market/Y": sc("D") / Y,
        "D_ext/Y": sc("D_ext") / Y,
        "D_f/D": sc("D_f") / sc("D") if sc("D") else np.nan,
        "interest abroad/Y": (sc("debt_service_ext") + sc("r_p") * sc("D_f"))
        / Y,
        "G/Y": G / Y,
        "TR/Y": sc("TR") / Y,
        "I_g/Y": I_g / Y,
        "pensions/Y": sc("agg_pension_outlays") / Y,
        "K_f/K": sc("K_f") / sc("K"),
        "RM/Y": sc("RM") / Y,
        "NX/Y": nx / Y,
        "K/Y": sc("K") / Y,
        "(I+I_g)/Y": (sc("I") + I_g) / Y,
        "C/Y purch.": (C + sc("cons_tax_revenue")) / Y,
        "B/Y": sc("B") / Y,
        "BQ/Y": sc("BQ") / Y,
        "r": sc("r"),
        "factor": sc("factor"),
        "GDP mkt / Y": Y / Y_model,
    }
    return m


# The bequest weight is set so the old keep about the wealth they held at
# 65-74: within a cohort, mean wealth at 75 and over relative to 65-74 is
# about 0.98 in the National Transfer Accounts' private asset income per
# person by age (Philippines; 0.74-1.22 across survey years), with each
# cohort's realised income growth taken out. Model: steady-state wealth by
# age, the data's age mix within 75+ (75-79 0.51, 80+ 0.49), and the
# cohort term exp(g_y x the age gap).
WEALTH_RUNDOWN = (
    0.98,
    "NTA private asset income per person by age, 75+ over 65-74 within a "
    "cohort (realised cohort growth); band 0.74-1.22; chi_b, set together "
    "with beta",
)


def wealth_rundown(ss, p):
    """
    Within-cohort ratio of mean wealth at 75+ to 65-74 in the steady state.

    Args:
        ss (dict): a solved ``SS_vars.pkl``
        p (Specifications): its parameters (``omega_SS``, ``lambdas``,
            ``g_y``, ``S``)

    Returns:
        float: the ratio, comparable with ``WEALTH_RUNDOWN``
    """
    w = np.asarray(p.omega_SS, dtype=float)
    if w.ndim == 1:
        w = np.outer(w, np.asarray(p.lambdas, dtype=float).ravel())
    ages = 20 + np.arange(p.S)
    wt = np.ones(p.S)
    a75 = (ages >= 75) & (ages <= 79)
    a80 = ages >= 80
    wt[a75] = 0.51 / w[a75].sum()
    wt[a80] = 0.49 / w[a80].sum()

    def mean(v, lo, hi, x=None):
        m = (ages >= lo) & (ages <= hi)
        W = w[m] * (1 if x is None else x[m][:, None])
        return (v[m] * W).sum() / W.sum()

    def mean_age(lo, hi, x=None):
        m = (ages >= lo) & (ages <= hi)
        W = w[m].sum(axis=1) * (1 if x is None else x[m])
        return (ages[m] * W).sum() / W.sum()

    b = np.asarray(ss["b_s"], dtype=float)
    gap = mean_age(75, 99, wt) - mean_age(65, 74)
    return float(
        mean(b, 75, 99, wt) / mean(b, 65, 74) * np.exp(float(p.g_y) * gap)
    )
