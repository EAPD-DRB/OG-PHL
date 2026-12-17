"""
The multi-industry overlay (ogphl_multi_industry_parameters.json): 8
industries and 6 consumption goods from the IFPRI 2023 social accounting
matrix for the Philippines, brought to PSA's 2025 national accounts, with the
single-industry model's values for everything economy-wide.

    python -m ogphl.input_output          # rewrites the packaged overlay

Steps (docs: calibration/multi_industry.md):

1. read the SAM (IFPRI 2023);
2. rebalance it to the 2025 accounts (cross-entropy): value added by
   industry, household and government consumption, investment, exports and
   imports, taxes on products; household electricity from utility sales;
3. trace household demand for each good to value added by industry through
   the domestic Leontief inverse (io_matrix), with budget shares and taxes by
   good;
4. capital shares by industry (factor_shares, on the single model's
   boundary), productivity Z that makes every industry's price one in the
   first year, and goods units that keep the single model's preferences;
5. government consumption, infrastructure and capital goods by industry,
   import shares of final demand and the export mix.

The rebalanced table ships as data/SAM_PHL_2025.csv, the table ogclews-link
reads for electricity's cost share in each industry.
"""

import json
import os

import numpy as np
import pandas as pd

from ogphl import factor_shares as fs
from ogphl.constants import CONS_DICT, PROD_DICT
from ogphl.market_basis import PUBLIC_INVESTMENT
from ogphl.targets import CONS_TAX_SHARE

__all__ = [
    "build",
    "read_sam",
    "read_SAM",
    "accounts",
    "national_accounts",
    "rebalance",
    "write_table",
    "io_rows",
    "budget_and_taxes",
    "capital_shares",
    "final_demand_and_trade",
    "INDUSTRIES",
    "GOODS",
]

CUR_DIR = os.path.dirname(os.path.realpath(__file__))
DATA = os.path.join(CUR_DIR, "data")
# IFPRI's 2023 SAM as published (CC BY 4.0, doi:10.7910/DVN/WQXUQW); its
# file name leaves out "SAM" so that ogclews-link, which reads the first
# data/*SAM*.csv, reads the rebalanced table the calibration uses
# (TABLE_PATH, written by build), whose electricity cells are the checked
# ones.
SAM_PATH = os.path.join(DATA, "IFPRI_PHL_2023_social_accounting_matrix.csv")
TABLE_PATH = os.path.join(DATA, "SAM_PHL_2025.csv")
BASE_JSON = os.path.join(CUR_DIR, "ogphl_default_parameters.json")
OVERLAY_JSON = os.path.join(CUR_DIR, "ogphl_multi_industry_parameters.json")
YEAR = 2025

# ---------------------------------------------------------------- mappings
# Model industries and goods (OG-Core order, construction last). The literal
# maps live in constants.py, where ogclews-link reads them.
INDUSTRIES = PROD_DICT
LAST_INDUSTRY = "Construction"
GOODS = CONS_DICT
# PSA's value added items (psa_gva_by_industry.csv) -> the SAM's activities
NA_GROUPS = {
    "Crops": (
        [
            "Palay",
            "Corn",
            "Coconut including copra",
            "Sugarcane including muscovado sugar-making in the farm",
            "Banana",
            "Mango",
            "Pineapple",
            "Coffee",
            "Cassava",
            "Rubber",
            "Cacao",
            "Abaca",
            "Tobacco",
            "Other agricultural crops, n.e.c",
            "Support activities to agriculture, forestry and fishing",
        ],
        [x for x in fs.CROPS if x not in ("aocer",)],
    ),
    "Animals": (
        ["Livestock", "Poultry and egg production", "Other animal production"],
        ["acatt", "apoul", "aoliv"],
    ),
    "Forestry": (["Forestry and logging"], ["afore"]),
    "Fishing": (["Fishing and aquaculture"], ["afish"]),
    "Mining": (["Mining and quarrying"], ["amine"]),
    "Food products": (["Manufacture of food products"], ["afood"]),
    "Beverages and tobacco": (
        ["Manufacture of beverages", "Manufacture of tobacco products"],
        ["abeve"],
    ),
    "Textiles, apparel and leather": (
        [
            "Manufacture of textiles",
            "Manufacture of wearing apparel",
            "Manufacture of leather and related products, including footwear",
        ],
        ["atext"],
    ),
    "Wood, paper and printing": (
        [
            "Manufacture of wood, bamboo, cane, rattan articles and related "
            "products",
            "Manufacture of paper and paper products",
            "Printing and reproduction of recorded media",
        ],
        ["awood"],
    ),
    "Petroleum, chemicals, rubber and plastics": (
        [
            "Manufacture of coke and refined petroleum products",
            "Manufacture of chemical and chemical products",
            "Manufacture of basic pharmaceutical products and pharmaceutical "
            "preparations",
            "Manufacture of rubber and plastic products",
        ],
        ["achem"],
    ),
    "Non-metallic minerals": (
        ["Manufacture of other non-metallic mineral products"],
        ["anmet"],
    ),
    "Metals": (
        [
            "Manufacture of basic metals",
            "Manufacture of fabricated metal products, except machinery and "
            "equipment",
        ],
        ["ametl"],
    ),
    "Electronics and machinery": (
        [
            "Manufacture of computer, electronic and optical products",
            "Manufacture of electrical equipment",
            "Manufacture of machinery and equipment except electrical",
            "Manufacture of transport equipment",
        ],
        ["amach"],
    ),
    "Other manufacturing": (
        ["Manufacture of furniture", "Other manufacturing"],
        ["aoman"],
    ),
    "Electricity and steam": (["Electricity", "Steam"], ["aelec"]),
    "Water and waste": (["Water supply", "Waste management"], ["awatr"]),
    "Construction": (["Construction"], ["acons"]),
    "Trade": (
        [
            "Wholesale and retail trade; repair of motor vehicles and "
            "motorcycles"
        ],
        ["atrad"],
    ),
    "Transport": (["Transportation and storage"], ["atran"]),
    "Accommodation and food": (
        ["Accommodation and food service activities"],
        ["ahotl"],
    ),
    "Information and communication": (
        ["Information and communication"],
        ["acomm"],
    ),
    "Finance": (["Financial and insurance activities"], ["afsrv"]),
    "Real estate": (["Real estate and ownership of dwellings"], ["areal"]),
    "Business services": (["Professional and business services"], ["absrv"]),
    "Public administration": (
        ["Public administration and defense; compulsory social activities"],
        ["apadm"],
    ),
    "Education": (["Education"], ["aeduc"]),
    "Health": (["Human health and social work activities"], ["aheal"]),
    "Other services": (["Other services"], ["aosrv"]),
}

# ---------------------------------------------------------------- evidence
# Refined fuels in household purchases of chemicals and petroleum products
# (cchem): PSA's 2018-based CPI weights (from FIES 2018), household budget
# shares of LPG 1.273, kerosene 0.043, gasoline 1.766, diesel 0.598, other
# vehicle fuels 0.004 and lubricants 0.022 (sum 3.706%), over cchem's share
# of household spending in the table (14.3%).
FUEL_SHARE_OF_CCHEM = 0.26
# Household electricity, share of household consumption, 2025: DOE
# residential sales (41,205 GWh in 2024, the latest) at Meralco's 2025 average
# residential rate (PHP 13.42/kWh, Integrated Report 2025, p. 75) give 2.58%
# of 2025 HFCE; electric cooperatives charge less (2.2-2.4% if PHP 1-2 less),
# and 2.89% if the rates exclude VAT. The table has 3.4%.
HOUSEHOLD_ELECTRICITY_SHARE = 0.026
# Imports of business services, 2025 over 2023 in pesos: BSP's BPM6 services
# imports (Table 1.2, annual, US$ million) of other business services (8,881
# and 8,272), telecommunications, computer and information services (1,935 and
# 2,186) and charges for the use of intellectual property (452 and 382),
# 11,268 and 10,840, at BSP's average peso-dollar rates (55.630 and 57.505).
# The rebalancing would otherwise spread the growth of total imports freely
# across products (business services +38% against +14% for all imports).
BUSINESS_SERVICES_IMPORT_GROWTH = (10_840 * 57.505) / (11_268 * 55.630)
# Service products (ISIC sections F to S): made where they are delivered, so
# none is imported and re-exported
SERVICES = [
    "ccons",
    "ctrad",
    "ctran",
    "chotl",
    "ccomm",
    "cfsrv",
    "creal",
    "cbsrv",
    "cpadm",
    "ceduc",
    "cheal",
    "cosrv",
]
# VAT on electricity (12%, statutory), on household purchases; the table
# books no product tax on electricity.
ELECTRICITY_VAT = 0.12
# Electricity bought by producers and government, 2025, billions of pesos:
# DOE sales by class, 2024 (industrial 31,074 GWh; commercial 28,033 GWh and
# others 3,596 GWh, DOE Key Energy Statistics 2024, p. 49, as cited in the
# PR #113 review; DOE's site blocks automated access) at Meralco's 2025
# average rates (industrial PHP 10.04, commercial 11.48/kWh; Integrated
# Report 2025, p. 75): 312 and 363, or 279 and 324 if the rates include VAT
# (creditable for producers); the midpoints. Industrial
# is mining, manufacturing, construction and the utilities; commercial and
# others the rest of the activities and government.
BUSINESS_ELECTRICITY_2025 = {"industrial": 295.3, "commercial": 343.6}
INDUSTRIAL_ELECTRICITY_USERS = [
    "amine",
    "afood",
    "abeve",
    "atext",
    "awood",
    "achem",
    "anmet",
    "ametl",
    "amach",
    "aoman",
    "aelec",
    "awatr",
    "acons",
]

# ---------------------------------------------------------------- settings
# The single model's solved first year (official baseline run, commit
# b6173ab, TPI_vars at t = 0): output, capital, labour and public capital,
# in model units. The table describes the first year, so productivity is set
# at these factor quantities.
SINGLE_YEAR0 = {"Y": 0.315749, "K": 0.667703, "L": 0.265636, "K_g": 0.113026}
# Rescales of each industry's Z that bring every industry's price to one in
# the multi-industry baseline's first year (TPI_vars p_m at t = 0), found by
# solving it (examples/run_og_phl_multi_industry.py) and multiplying by the
# first-year p_m to the power 0.625, round by round (prices respond about
# 1.6 times the rescale, as the wage moves with them; OG-ETH); divided by
# their value-added-weighted geometric mean, so the economy's productivity
# level is unchanged. Stale after any change here or in the single model.
# Round 1 (run of 775e12c, first-year p_m 0.977 to 1.041); round 2 (run of
# 7e22008, 0.969 to 1.015); round 3 (run of 44d64f8, 0.981 to 1.008);
# round 4, with import shares by good (run of 70a5f50, 0.989 to 1.021);
# round 5, with the reviewed table and capital shares and OG-Core's
# order-free world-rate wage (run of 11889a1, 0.994 to 1.011).
BASE_YEAR_Z_SCALE = [
    1.006038,
    1.002529,
    1.002807,
    0.994042,
    1.006065,
    1.017079,
    0.991482,
    0.993291,
]
# Dials tuned in the multi-industry model to the single model's 2025 targets
# (ogphl/targets.py): the business tax adjustment and the consumption tax
# level as scales on the single model's values, and zeta_K. zeta_K is the
# share of the excess of capital demand at the world rate over domestic
# capital that foreigners hold; with several industries that demand is valued
# at the wage at which the capital good costs one at the world rate
# (OG-Core int/phl-pin-v4), a different wage from the single model's, so
# zeta_K differs from the single model's 0.117. Fitted to the measured
# foreign-owned share of private capital in 2025, 21.3%: 0.219 gave 21.26%
# (run of 11889a1).
MULTI_DIALS = {"cit_scale": 1.0, "tau_c_scale": 1.0, "zeta_K": 0.219}
# The lowest private capital share an industry may take (capital share less
# gamma_g).
GAMMA_FLOOR = 0.03
STATUS_YEAR = "2025"


# ---------------------------------------------------------------- data
def national_accounts(year=YEAR):
    """PSA's accounts for ``year``, billions of pesos: value added by
    NA_GROUPS group at basic prices (PSA's industry values, which add up to
    GDP, scaled to GDP less taxes on products), GDP by expenditure and taxes
    on products (the single model's CONS_TAX_SHARE of GDP)."""
    g = pd.read_csv(os.path.join(DATA, "psa_gva_by_industry.csv"))
    g = g[g["year"] == year]
    gva_items = dict(zip(g["industry"], g["php_million"] / 1e3))
    e = pd.read_csv(os.path.join(DATA, "psa_gdp_by_expenditure.csv"))
    e = e[e["year"] == year].set_index("item")["php_million"] / 1e3
    na = {
        "GDP": float(e["Gross Domestic Product"]),
        "PFCE": float(e["Household Final Consumption Expenditure"]),
        "GFCE": float(e["Government Final Consumption Expenditure"]),
        "GFCF": float(e["Gross fixed capital formation"] + e["Valuables"]),
        "stocks": float(e["Changes in Inventories"]),
        "exports": float(e["Exports of Goods and services"]),
        "imports": float(e["Imports of goods and services"]),
    }
    na["NX"] = na["exports"] - na["imports"]
    e0 = pd.read_csv(os.path.join(DATA, "psa_gdp_by_expenditure.csv"))
    na["GDP_2024"] = float(
        e0[
            (e0["year"] == year - 1) & (e0["item"] == "Gross Domestic Product")
        ]["php_million"].iloc[0]
        / 1e3
    )
    na["product_taxes"] = CONS_TAX_SHARE * na["GDP"]
    na["GVA"] = na["GDP"] - na["product_taxes"]
    raw = {k: sum(gva_items[i] for i in v[0]) for k, v in NA_GROUPS.items()}
    assert abs(sum(raw.values()) - na["GDP"]) < 1e-3 * na["GDP"]
    k = na["GVA"] / sum(raw.values())
    na["gva"] = {kk: v * k for kk, v in raw.items()}
    spend = (
        na["PFCE"]
        + na["GFCE"]
        + na["GFCF"]
        + na["stocks"]
        + na["exports"]
        - na["imports"]
    )
    assert abs(spend - na["GDP"]) < 1.0
    return na


def read_sam(path=SAM_PATH):
    """The SAM with total rows and columns dropped; rows equal columns."""
    raw = pd.read_csv(path, index_col=1, thousands=",").dropna(how="all")
    s = raw.drop(columns=raw.columns[0])
    s = s.apply(pd.to_numeric, errors="coerce").fillna(0.0)
    s = s.drop(index="total", errors="ignore").drop(
        columns="total", errors="ignore"
    )
    s = s.loc[[i for i in s.index if isinstance(i, str) and i.strip()]]
    assert list(s.index) == list(s.columns), "SAM rows and columns differ"
    return s


def read_SAM():
    """The table the calibration uses, the rebalanced 2025 SAM, under the
    name earlier versions of OG-PHL exported."""
    return read_sam(TABLE_PATH)


def accounts(s):
    """Activities, commodities, households and factors of the SAM."""
    a = [x for x in s.columns if x.startswith("a")]
    c = [x for x in s.columns if x.startswith("c")]
    h = [x for x in s.columns if x.startswith("hhd")]
    f = ["flab-n", "flab-p", "flab-s", "flnd", "fcap"]
    assert len(a) == 41 and len(c) == 42 and len(h) == 10
    return a, c, h, f


def good_weights():
    """Share of each commodity's household purchases in each good."""
    w = {g: {x: 1.0 for x in cs} for g, cs in GOODS.items()}
    w["Fuels"]["cchem"] = FUEL_SHARE_OF_CCHEM
    w["Other non-durables"]["cchem"] = 1.0 - FUEL_SHARE_OF_CCHEM
    return w


def check_mappings(a, c):
    """Every mapping is a partition of the SAM's codes; electricity is one
    industry and one good on its own (what ogclews-link needs);
    construction is last."""
    for name, groups in (
        ("groups", {k: v[1] for k, v in NA_GROUPS.items()}),
        ("industries", INDUSTRIES),
    ):
        flat = [x for v in groups.values() for x in v]
        assert len(flat) == len(set(flat)) and set(flat) == set(a), name
    w = good_weights()
    for x in c:
        assert abs(sum(w[g].get(x, 0.0) for g in w) - 1) < 1e-12, x
    assert INDUSTRIES["Electricity"] == ["aelec"]
    assert GOODS["Electricity"] == ["celec"]
    assert list(INDUSTRIES)[-1] == LAST_INDUSTRY


# ---------------------------------------------------------------- rebalance
def _cross_entropy(s0, fixed, cons, max_iter=200, tol=1e-9):
    """min sum x ln(x / x0) over the prior's positive cells subject to every
    account balancing and the linear constraints ``cons`` (list of
    ({(row, col): coef}, rhs)); fixed cells (at their given values) and the
    prior's other negative cells are constants. Newton's method on the dual
    (Robinson, Cattaneo and El-Said 2001)."""
    idx = list(s0.index)
    allfixed = dict(fixed)
    vals = s0.values
    for i, ri in enumerate(idx):
        for j, cj in enumerate(idx):
            if vals[i, j] < 0 and (ri, cj) not in allfixed:
                allfixed[(ri, cj)] = vals[i, j]
    cells = [
        (ri, cj)
        for i, ri in enumerate(idx)
        for j, cj in enumerate(idx)
        if vals[i, j] > 0 and (ri, cj) not in allfixed
    ]
    pos = {cell: n for n, cell in enumerate(cells)}
    x0 = np.array([s0.loc[i, j] for i, j in cells])
    rows, rhs = [], []
    for k in idx[:-1]:  # account balance; the last is redundant
        coef = {}
        for j in idx:
            coef[(k, j)] = coef.get((k, j), 0) + 1
            coef[(j, k)] = coef.get((j, k), 0) - 1
        rows.append(coef)
        rhs.append(0.0)
    for coef, b in cons:
        rows.append(coef)
        rhs.append(b)
    A = np.zeros((len(rows), len(cells)))
    b = np.array(rhs, float)
    for r, coef in enumerate(rows):
        for cell, v in coef.items():
            if cell in pos:
                A[r, pos[cell]] += v
            elif cell in allfixed:
                b[r] -= v * allfixed[cell]
    lam = np.zeros(len(rows))

    def dual(lm):
        return x0 @ np.exp(np.clip(A.T @ lm, -50, 50)) - b @ lm

    for _ in range(max_iter):
        x = x0 * np.exp(np.clip(A.T @ lam, -50, 50))
        g = A @ x - b
        if np.abs(g).max() < tol:
            break
        H = (A * x) @ A.T + 1e-12 * np.eye(len(rows))
        step = np.linalg.lstsq(H, -g, rcond=None)[0]
        t, f0 = 1.0, dual(lam)
        while dual(lam + t * step) > f0 + 1e-4 * t * (g @ step) and t > 1e-10:
            t *= 0.5
        lam = lam + t * step
    x = x0 * np.exp(np.clip(A.T @ lam, -50, 50))
    out = s0.copy() * 0
    for (i, j), v in zip(cells, x):
        out.loc[i, j] = v
    for (i, j), v in allfixed.items():
        out.loc[i, j] = v
    return out, float(np.abs(A @ x - b).max())


def rebalance(s, na):
    """The SAM brought to the 2025 accounts. A proportional update (each
    activity keeps its input pattern, each final-demand column its mix) is
    the prior of a cross-entropy rebalancing to value added by group,
    household and government consumption, fixed investment, exports, net
    exports and taxes on products. Changes in inventories keep the table's
    pattern at PSA's total; electricity sold to households (with VAT), to
    producers and to government is set from utility sales."""
    a, c, h, f = accounts(s)
    gdp_sam = (
        s.loc[f, a].values.sum() + s.loc[["mtax", "stax"], c].values.sum()
    )
    s0 = s * (na["GDP"] / gdp_sam)
    groups = {k: v[1] for k, v in NA_GROUPS.items()}
    va0 = s0.loc[f, a].sum()
    for g, codes in groups.items():
        kk = na["gva"][g] / va0[codes].sum()
        for x in codes:
            s0[x] *= kk
            s0.loc[x] *= kk
    for col, tot in (("gov", na["GFCE"]), ("s-i", na["GFCF"])):
        s0.loc[c, col] *= tot / s0.loc[c, col].sum()
    hh = s0.loc[c, h].values.sum() + s0.loc[a, h].values.sum()
    s0.loc[c, h] *= na["PFCE"] / hh
    s0.loc[a, h] *= na["PFCE"] / hh
    # changes in inventories: fixed at PSA's total in the table's pattern
    fixed = {}
    st = s0.loc[c, "dstk"]
    for x, v in (st / st.sum() * na["stocks"]).items():
        if v != 0:
            fixed[(x, "dstk")] = v
    fixed[("dstk", "s-i")] = na["stocks"]
    # household electricity, spread over households as in the table, and
    # VAT on it
    el_hh = HOUSEHOLD_ELECTRICITY_SHARE * na["PFCE"]
    row = s0.loc["celec", h]
    for x, v in (row / row.sum() * el_hh).items():
        fixed[("celec", x)] = v
    fixed[("stax", "celec")] = el_hh * ELECTRICITY_VAT / (1 + ELECTRICITY_VAT)
    s0.loc["stax", "celec"] = fixed[("stax", "celec")]
    # electricity bought by producers and government, by user class, spread
    # within each class as in the table
    commercial = [x for x in a if x not in INDUSTRIAL_ELECTRICITY_USERS]
    for codes, key in (
        (INDUSTRIAL_ELECTRICITY_USERS, "industrial"),
        (commercial + ["gov"], "commercial"),
    ):
        row = s0.loc["celec", codes]
        tot = BUSINESS_ELECTRICITY_2025[key]
        for x, v in (row / row.sum() * tot).items():
            fixed[("celec", x)] = v
    # business-services imports follow BSP's services imports
    fixed[("row", "cbsrv")] = (
        s.loc["row", "cbsrv"] * BUSINESS_SERVICES_IMPORT_GROWTH
    )
    cons = [
        ({(fa, x): 1 for fa in f for x in codes}, na["gva"][g])
        for g, codes in groups.items()
    ]
    cons.append(
        ({(t, x): 1 for t in ("mtax", "stax") for x in c}, na["product_taxes"])
    )
    cons.append(({(x, "row"): 1 for x in c}, na["exports"]))
    cons.append(
        (
            {
                **{(x, y): 1 for x in c for y in h},
                **{(x, y): 1 for x in a for y in h},
            },
            na["PFCE"],
        )
    )
    cons.append(({(x, "gov"): 1 for x in c}, na["GFCE"]))
    cons.append(({(x, "s-i"): 1 for x in c}, na["GFCF"]))
    cons.append(
        (
            {**{(x, "row"): 1 for x in c}, **{("row", x): -1 for x in c}},
            na["NX"],
        )
    )
    out, resid = _cross_entropy(s0, fixed, cons)
    assert resid < 1e-4, resid  # billions of pesos

    return out


# ---------------------------------------------------------------- inputs
def _trace(s, a, c, h=None):
    """Domestic Leontief inverse at basic prices: margins go to trade and
    transport, product taxes leave, imports leave in proportion to supply.
    P maps commodities to the activities that make them (a commodity with no
    activity, such as other cereals, is all imported). The VAT on
    electricity is paid by households alone (ELECTRICITY_VAT; producers
    credit it), so it comes off households' electricity only: other buyers
    pay its basic price."""
    X = s[a].sum().values
    make = s.loc[a, c].values  # activity x commodity
    D = make.sum(axis=0)
    P = np.divide(make, D[None, :], out=np.zeros_like(make), where=D > 0)
    Mi = s.loc["row", c].values
    T = s[c].sum().values
    sig = np.where(D + Mi > 0, D / np.where(D + Mi > 0, D + Mi, 1), 0)
    b = np.where(T > 0, (D + Mi) / np.where(T > 0, T, 1), 0)
    # services cannot be imported and re-exported (UN Handbook on Supply and
    # Use Tables, 2018, 8.33 and 8.77): their exports are made at home, and
    # their imports go to home uses
    E = s.loc[c, "row"].values * b
    svc = np.array([x in SERVICES for x in c]) & (E > 0)
    sig_x = np.where(svc, 1.0, sig)
    home_supply = D + Mi - E
    sig = np.where(
        svc & (home_supply > 0),
        np.maximum(D - E, 0) / np.where(home_supply > 0, home_supply, 1),
        sig,
    )
    g = np.where(T > 0, s.loc["trc", c].values / np.where(T > 0, T, 1), 0)
    msh = s.loc[c, "trc"].values / s.loc[c, "trc"].sum()
    b_hh = b.copy()
    if h is not None and "celec" in c:
        k = list(c).index("celec")
        tax = s.loc["stax", "celec"]
        hh = s.loc["celec", h].sum()
        if tax > 0 and g[k] == 0 and Mi[k] == 0:
            b[k] = 1.0
            b_hh[k] = (hh - tax) / hh

    def to_basic(d, households=False):
        return d * (b_hh if households else b) + msh * (d * g).sum()

    U = s.loc[c, a].values
    Ub = np.column_stack([to_basic(U[:, j]) for j in range(len(a))])
    A = P @ (sig[:, None] * Ub) / X[None, :]
    L = np.linalg.inv(np.eye(len(a)) - A)
    return X, sig, P, Ub, to_basic, L, sig_x


def by_industry(series):
    return pd.Series(
        {m: series[codes].sum() for m, codes in INDUSTRIES.items()}
    )


def _home_by_commodity(s, a, c, h):
    """Home consumption, booked by activity, on the commodity it makes."""
    home = s.loc[a, h].sum(axis=1)
    return pd.Series({x: home.get("a" + x[1:], 0.0) for x in c}, dtype=float)


def io_rows(s, a, c, h, f):
    """Value added by industry per unit of each good (rows sum to 1)."""
    X, sig, P, _, to_basic, L, _ = _trace(s, a, c, h)
    v = s.loc[f, a].sum().values / X
    mk = s.loc[c, h].sum(axis=1).values
    home = s.loc[a, h].sum(axis=1).values  # home consumption by activity
    w = good_weights()
    rows = {}
    for g in GOODS:
        wc = np.array([w[g].get(x, 0.0) for x in c])
        wa = np.array([w[g].get("c" + x[1:], 0.0) for x in a])
        va = pd.Series(
            v * (L @ (P @ (to_basic(mk * wc, True) * sig) + home * wa)),
            index=a,
        )
        rows[g] = by_industry(va)
    io = pd.DataFrame(rows).T
    return io.div(io.sum(axis=1), axis=0)


def budget_and_taxes(s, a, c, h):
    """Budget shares at purchasers' prices (home consumption included) and
    the product-tax rate on each good's household purchases: the table's
    rate on each commodity's sales (taxes over sales before tax), except
    electricity, whose VAT the rebalancing books on households' purchases
    only (ELECTRICITY_VAT; producers credit it)."""
    mk = s.loc[c, h].sum(axis=1)
    home = _home_by_commodity(s, a, c, h)
    T = s[c].sum()
    tax = s.loc[["mtax", "stax"], c].sum()
    rate = tax / (T - tax)
    rate["celec"] = ELECTRICITY_VAT
    hh_tax = mk * rate / (1 + rate)
    w = good_weights()
    spend, taxes = {}, {}
    for g in GOODS:
        wc = pd.Series({x: w[g].get(x, 0.0) for x in c})
        spend[g] = ((mk + home) * wc).sum()
        taxes[g] = (hh_tax * wc).sum()
    spend, taxes = pd.Series(spend), pd.Series(taxes)
    pretax = spend - taxes
    return spend / spend.sum(), taxes / pretax, pretax


def capital_shares(s, gamma_g):
    """Private capital share by industry (capital share less gamma_g) and
    value added by industry, from factor_shares on the rebalanced table
    with 2025 status in employment; no industry below GAMMA_FLOOR."""
    shares, totals = fs.industry_shares(
        s, fs.load_status_ratios(STATUS_YEAR), INDUSTRIES
    )
    gamma = shares["capital"] - gamma_g
    va = by_industry(
        s.loc[["flab-n", "flab-p", "flab-s", "flnd", "fcap"]].sum()
    )
    return gamma.clip(lower=GAMMA_FLOOR), va, shares, totals


def final_demand_and_trade(s, a, c, h, f):
    """Rows for government consumption, public infrastructure and private
    capital, the import content of final demand, and the composition of
    exports, from the SAM traced like io_rows: each final-demand column is
    traced to domestic value added by industry and to imports (direct, and
    in domestic intermediate inputs), both at basic prices. The SAM has one
    fixed-investment column (s-i); public investment is construction (PSA:
    general-government construction, 4.8% of GDP in 2025, exceeds public
    investment, 4.45%), so infrastructure is the column's construction and
    private capital the column less public investment taken out of
    construction.

    Returns:
        tuple: ``(rows, imports, export_shares)``: value added by industry
        per unit of government consumption ("gov"), infrastructure ("infra")
        and private capital ("private"); imports over value added plus
        imports for each good ("goods"), households' purchases together
        ("hh"), government, infrastructure and private capital; exports'
        value added by industry, summing to one
    """
    X, sig, P, Ub, to_basic, L, sig_x = _trace(s, a, c, h)
    v = s.loc[f, a].sum().values / X
    zero = np.zeros(len(a))

    def trace(d, home=zero, households=False, share=sig):
        x = L @ (P @ (to_basic(d, households) * share) + home)
        va = by_industry(pd.Series(v * x, index=a))
        m = ((1 - share) * to_basic(d, households)).sum() + (
            ((1 - sig)[:, None] * Ub / X[None, :]) @ x
        ).sum()
        return va, m

    mk = s.loc[c, h].sum(axis=1).values.astype(float)
    home = s.loc[a, h].sum(axis=1).values.astype(float)
    hh, m_hh = trace(mk, home, True)
    # each good's import content (OG-Core takes one share per good)
    w = good_weights()
    goods = {}
    for g in GOODS:
        wc = np.array([w[g].get(x, 0.0) for x in c])
        wa = np.array([w[g].get("c" + x[1:], 0.0) for x in a])
        va_g, m_g = trace(mk * wc, home * wa, True)
        goods[g] = m_g / (va_g.sum() + m_g)
    gov, m_gov = trace(s.loc[c, "gov"].values.astype(float))
    inv = s.loc[c, "s-i"].values.astype(float)
    cons = np.array([x == "ccons" for x in c], dtype=float)
    gdp = s.loc[f, a].values.sum() + s.loc[["mtax", "stax"], c].values.sum()
    public = PUBLIC_INVESTMENT[0] * gdp
    infra, m_infra = trace(inv * cons)
    private, m_private = trace(inv - public * cons)
    x, _ = trace(s.loc[c, "row"].values.astype(float), share=sig_x)
    rows = {
        "gov": gov / gov.sum(),
        "infra": infra / infra.sum(),
        "private": private / private.sum(),
    }
    imports = {
        "goods": pd.Series(goods),
        "hh": m_hh / (hh.sum() + m_hh),
        "gov": m_gov / (gov.sum() + m_gov),
        "infra": m_infra / (infra.sum() + m_infra),
        "private": m_private / (private.sum() + m_private),
    }
    return rows, imports, x / x.sum()


def _round_to_one(values, digits=6):
    """Round, putting the rounding error on the last entry so the sum is
    one."""
    out = np.round(np.asarray(values, dtype=float), digits)
    out[-1] += 1 - out.sum()
    return [float(x) for x in out]


def _relative(scale, weights):
    """Scales divided by their geometric mean with the given weights."""
    x = np.asarray(scale, dtype=float)
    w = np.asarray(weights, dtype=float)
    return x / np.exp((w * np.log(x)).sum() / w.sum())


def write_table(s, path=TABLE_PATH):
    """Write the rebalanced table in IFPRI's layout (a label column, then
    the account codes), billions of pesos."""
    raw = pd.read_csv(SAM_PATH, index_col=1, thousands=",")
    labels = raw.iloc[:, 0].reindex(s.index).fillna("")
    out = s.round(6)
    out.insert(0, "Code", out.index)
    out.insert(
        0,
        "2025 Social Accounting Matrix for the Philippines (IFPRI 2023, "
        "rebalanced to PSA's 2025 accounts by ogphl/input_output.py)",
        labels.values,
    )
    out.to_csv(path, index=False, lineterminator="\n")


def table():
    """The rebalanced 2025 table and its accounts."""
    s = rebalance(read_sam(), national_accounts())
    a, c, h, f = accounts(s)
    check_mappings(a, c)
    return s, a, c, h, f


def build(write=True):
    """Build the overlay; write it to the package if ``write``."""
    base = json.load(open(BASE_JSON))
    s, a, c, h, f = table()
    gamma_g = base["gamma_g"][0]
    tau_single = base["tau_c"][0][0] * MULTI_DIALS["tau_c_scale"]
    # io_matrix and budget shares
    io = io_rows(s, a, c, h, f)
    wshare, tau_rel, pretax = budget_and_taxes(s, a, c, h)
    # taxes by good: the table's differences in points around the single
    # model's rate, spending-weighted mean equal to it
    tau_mean = (tau_rel * pretax).sum() / pretax.sum()
    tau_c = [[float(tau_single + r - tau_mean) for r in tau_rel]]
    # capital shares and productivity at the single model's first year
    gamma, va, _, _ = capital_shares(s, gamma_g)
    v = va / va.sum()
    S = SINGLE_YEAR0
    Y = S["Y"] * v
    K = S["K"] * gamma * v / (gamma * v).sum()
    lab = (1 - gamma - gamma_g) * v
    L = S["L"] * lab / lab.sum()
    Z = (
        Y
        / (K**gamma * L ** (1 - gamma - gamma_g) * S["K_g"] ** gamma_g)
        * _relative(BASE_YEAR_Z_SCALE, v)
    )
    # rounding, then goods units: each good's unit is 1/k of its bundle, so
    # the composite price carries no units constant and chi_n, chi_b stay
    # the single model's (io_matrix rows sum to 1/k)
    io_r = io.round(6).values.copy()
    io_r[:, -1] += 1 - io_r.sum(axis=1)
    al = wshare.round(6).values.copy()
    al[-1] += 1 - al.sum()
    k_units = float(np.prod(al ** (-al)))
    # government consumption, infrastructure and private capital bought
    # from the industries that supply them, import content of final demand,
    # and the export mix
    rows, imp, x_shares = final_demand_and_trade(s, a, c, h, f)
    extra_rows = [
        _round_to_one(rows["gov"].values),
        _round_to_one(rows["infra"].values),
        _round_to_one(rows["private"].values),
    ]
    M, n_goods = len(INDUSTRIES), len(GOODS)
    overlay = {
        "M": M,
        "I": n_goods,
        "alpha_c": [float(x) for x in al],
        "io_matrix": [[float(x) / k_units for x in row] for row in io_r]
        + extra_rows,
        # one import share for each good, then government consumption,
        # infrastructure and private capital
        "import_shares": [round(float(x), 6) for x in imp["goods"].values]
        + [round(float(imp[k]), 6) for k in ("gov", "infra", "private")],
        "export_shares": _round_to_one(x_shares.values),
        "fixed_exports": [[0.0] * M],
        "gamma": [round(float(x), 5) for x in gamma.values],
        "gamma_g": [gamma_g] * M,
        "epsilon": [1.0] * M,
        "Z": [[round(float(x), 5) for x in Z.values]],
        "c_min": [0.0] * n_goods,
        "tau_c": [[round(x, 6) for x in row] for row in tau_c],
        "zeta_K": [MULTI_DIALS["zeta_K"]],
        "adjustment_factor_for_cit_receipts": [
            float(x) * MULTI_DIALS["cit_scale"]
            for x in base["adjustment_factor_for_cit_receipts"]
        ],
    }
    if write:
        with open(OVERLAY_JSON, "w") as fh:
            json.dump(overlay, fh, indent=1)
        write_table(s)
    return overlay


if __name__ == "__main__":
    build()
