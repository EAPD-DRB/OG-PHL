"""
Factor shares by industry, built from the same pieces as the single-industry
capital share (``market_basis.reproducible_capital_share``), so the
multi-industry calibration aggregates back to the single-industry one.

Starting point: a social accounting matrix's factor payments by
activity: labour (employees, three skill accounts), agricultural land and
capital. The SAM's labour accounts hold employee pay only (IFPRI takes them
from PSA's compensation of employees; the 2023 table's labour is 98% of the
national accounts' 2023 total), and the self-employed's mixed income,
family farm work included, sits in its capital account.

For every activity a (shares of the activity's value added):

* labour: the SAM's employee share L, plus the labour part of self-employed
  income, L * rho * m, where m is the industry's ratio of self-employed
  (own-account workers and employers) to employees (ILOSTAT, LFS 2018,
  status in employment by ISIC section), capped at L + CAP * K so labour
  never takes more than the activity's capital income (CAP = 1: capital
  income cannot go negative). In crops, labour, hired and family, is
  CROP_LABOUR_SHARE of value added. rho is solved so
  the economy-wide labour share equals ``market_basis.LABOR_SHARE`` on the
  model's output basis.
* rents: farm land (the SAM's land account, crops); resource rent in
  mining; urban land in real estate and dwellings, each a
  share of GDP from ``market_basis`` sources, taken out of the activity's
  capital income.
* pure profits: ``market_basis.PROFIT_SHARE`` of GDP, spread over the
  corporate activities (not agriculture, real estate, public
  administration, education and health) in proportion to their remaining
  capital income.
* reproducible capital: the rest; the private share gamma_m is that less
  public capital's share gamma_g.

The value-added-weighted mean of gamma_m equals the single-industry gamma.
"""

import csv
from importlib.resources import files

import numpy as np
import pandas as pd

from ogphl import market_basis as mb
from ogphl.targets import MODEL_PER_MARKET_GDP

LABOR_ACCOUNTS = ["flab-n", "flab-p", "flab-s"]
CAP = 1.0
# Labour, hired and family, in crop value added: farm surveys that value
# family labour at the local farm wage give about 38-64% for rice (IRRI
# Central Luzon Loop Survey, Moya et al. 2015, Table 8.2; PhilRice-IRRI 2013,
# Nueva Ecija); the midpoint, close to IFPRI's 2018 table (49%, its last
# with family labour in crops) and GTAP 11's Philippine farm labour share
# (55%). The 2023 table's 35% is hired labour only.
CROP_LABOUR_SHARE = 0.50

# SAM activity -> ISIC section, for the status-in-employment ratio m
ACTIVITY_ISIC = {
    **{
        a: "A"
        for a in [
            "amaiz",
            "arice",
            "aocer",
            "apuls",
            "aoils",
            "aroot",
            "avege",
            "asugr",
            "atoba",
            "acott",
            "afrui",
            "acoff",
            "aocrp",
            "acatt",
            "apoul",
            "aoliv",
            "afore",
            "afish",
        ]
    },
    "amine": "B",
    **{
        a: "C"
        for a in [
            "afood",
            "abeve",
            "atext",
            "awood",
            "achem",
            "anmet",
            "ametl",
            "amach",
            "aoman",
        ]
    },
    "aelec": "D",
    "awatr": "E",
    "acons": "F",
    "atrad": "G",
    "atran": "H",
    "ahotl": "I",
    "acomm": "J",
    "afsrv": "K",
    "areal": "L",
    "absrv": ("M", "N"),  # professional and business services
    "apadm": "O",
    "aeduc": "P",
    "aheal": "Q",
    "aosrv": ("R", "S"),  # other services (no section T in ILOSTAT)
}
# crop activities of the 2018 and 2023 tables (2023 splits pulses and cotton
# out of other cereals)
CROPS = [
    "amaiz",
    "arice",
    "aocer",
    "apuls",
    "aoils",
    "aroot",
    "avege",
    "asugr",
    "atoba",
    "acott",
    "afrui",
    "acoff",
    "aocrp",
]
NO_PROFIT = CROPS + [
    "acatt",
    "apoul",
    "aoliv",
    "afore",
    "afish",
    "areal",
    "apadm",
    "aeduc",
    "aheal",
]


# Employment by status and ISIC section, Philippines, thousands
# (ILOSTAT EMP_TEMP_SEX_STE_ECO_NB, from the Labor Force Survey):
# ICSE-93 1 employees, 2 employers, 3 own-account, 5 contributing family.
# The single model uses 2018 (the 2018 table); the multi-industry build 2025
# (scripts/fetch_ilo_status_by_industry.py).
def load_status_ratios(year="2018"):
    """m by ISIC section from the packaged ILOSTAT extract for ``year``."""
    path = files("ogphl").joinpath(
        "data", f"ilo_status_by_industry_PHL_{year}.csv"
    )
    with path.open() as f:
        return status_ratios(csv.DictReader(f), year)


def status_ratios(ilostat_rows, year="2018"):
    """m by ISIC section: (employers + own-account) / employees.

    Args:
        ilostat_rows (iterable of dict): ILOSTAT EMP_TEMP_SEX_STE_ECO_NB
            rows (ref_area PHL, sex total)
        year (str): year

    Returns:
        dict: {section letter: m}
    """
    cell = {}
    for r in ilostat_rows:
        if r["time"] != year or r["sex"] != "SEX_T":
            continue
        if not r["classif2"].startswith("ECO_ISIC4_"):
            continue
        sec = r["classif2"].split("_")[-1]
        cell[(sec, r["classif1"])] = float(r["obs_value"] or 0)
    out = {}
    for sec in {k[0] for k in cell}:
        emp = cell.get((sec, "STE_ICSE93_1"), 0.0)
        self_emp = cell.get((sec, "STE_ICSE93_2"), 0.0) + cell.get(
            (sec, "STE_ICSE93_3"), 0.0
        )
        out[sec] = self_emp / emp if emp > 0 else 0.0
    # activities spanning several sections: the sections' counts together
    for group in {g for g in ACTIVITY_ISIC.values() if not isinstance(g, str)}:
        emp = sum(cell.get((x, "STE_ICSE93_1"), 0.0) for x in group)
        self_emp = sum(
            cell.get((x, k), 0.0)
            for x in group
            for k in ("STE_ICSE93_2", "STE_ICSE93_3")
        )
        out["".join(group)] = self_emp / emp if emp > 0 else 0.0
    return out


def _ratio(m_by_section, section):
    """m for an activity's ISIC section, or for its group of sections."""
    key = section if isinstance(section, str) else "".join(section)
    return m_by_section.get(key, 0.0)


def activity_factor_income(sam, activities):
    """Labour (employees), land and capital payments by activity."""
    rows = {
        "L": sam.loc[LABOR_ACCOUNTS, activities].astype(float).sum(),
        "N": sam.loc["flnd", activities].astype(float),
        "K": sam.loc["fcap", activities].astype(float),
    }
    df = pd.DataFrame(rows)
    df["VA"] = df.sum(axis=1)
    return df


def industry_shares(sam, m_by_section, prod_dict, rho=None):
    """Factor shares by industry (dict of DataFrames) and the economy total.

    Args:
        sam (pd.DataFrame): the SAM (rows and columns by account code)
        m_by_section (dict): self-employed per employee by ISIC section
        prod_dict (dict): industry -> list of SAM activities
        rho (float | None): self-employed earnings relative to employees;
            solved to hit the economy-wide labour share when None

    Returns:
        (pd.DataFrame by industry, dict of economy totals)
    """
    acts = [a for v in prod_dict.values() for a in v]
    df = activity_factor_income(sam, acts)
    total = df["VA"].sum()
    k = MODEL_PER_MARKET_GDP
    crops = [a for a in CROPS if a in acts]
    no_profit = [a for a in NO_PROFIT if a in acts]
    m = pd.Series({a: _ratio(m_by_section, ACTIVITY_ISIC[a]) for a in acts})
    m[crops] = 0.0

    def labour(r):
        lab = df["L"] * (1 + r * m)
        lab[crops] = np.maximum(
            df.loc[crops, "L"], CROP_LABOUR_SHARE * df.loc[crops, "VA"]
        )
        return np.minimum(lab, df["L"] + CAP * df["K"])

    target_labour = mb.LABOR_SHARE * k * total
    if rho is None:
        lo, hi = 0.0, 5.0
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            if labour(mid).sum() < target_labour:
                lo = mid
            else:
                hi = mid
        rho = 0.5 * (lo + hi)
    lab = labour(rho)
    cap_income = df["K"] + df["N"] - (lab - df["L"])

    # rents, in pesos of the SAM's total factor income (= model output)
    rents = pd.Series(0.0, index=acts)
    rents[crops] = df.loc[crops, "N"]
    rents["amine"] = mb.RESOURCE_RENT * k * total
    rents["areal"] = mb.URBAN_LAND_RENT * k * total
    rents = np.minimum(rents, cap_income)

    after_rent = cap_income - rents
    base = after_rent.copy()
    base[no_profit] = 0.0
    profits = mb.PROFIT_SHARE * k * total * base / base.sum()

    repro = cap_income - rents - profits
    out = pd.DataFrame(
        {
            "VA": df["VA"],
            "labour": lab,
            "rents": rents,
            "profits": profits,
            "capital": repro,
        }
    )
    ind = {}
    for name, a in prod_dict.items():
        s = out.loc[a].sum()
        ind[name] = s
    ind = pd.DataFrame(ind).T
    shares = ind[["labour", "rents", "profits", "capital"]].div(
        ind["VA"], axis=0
    )
    shares["gamma"] = shares["capital"] - mb.PUBLIC_CAPITAL_OUTPUT_SHARE
    shares["VA share"] = ind["VA"] / total
    totals = {
        "rho": rho,
        "labour": lab.sum() / total,
        "rents": rents.sum() / total,
        "profits": profits.sum() / total,
        "capital": repro.sum() / total,
        "gamma": repro.sum() / total - mb.PUBLIC_CAPITAL_OUTPUT_SHARE,
    }
    return shares, totals
