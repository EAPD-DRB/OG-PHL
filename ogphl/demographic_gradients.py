"""
Income gradients in fertility and mortality for OG-Core's demographics.

Since ogcore 0.18, fertility, mortality and infant mortality can differ by
lifetime-income group. The gradients follow the EAPD-DRB
Demographic-Gradients library's calibration guide (commit 6fe52a3):

  * fertility, infant mortality and child mortality at ages 1-4: the
    Philippines' own DHS 2022 wealth-quintile gradients
    (ogphl/data/demographic_gradients_PHL.csv);
  * adult mortality: the library has no Philippine measurement (the
    Philippine DHS has no module on deaths at all ages), so the 45q15
    gradient comes from its general gradient,
        gradient(45q15) = 2.975 - 0.432 ln(GDP per capita, PPP, 2021 $),
    -1.04 at the Philippines' $10,748 in 2025 (95% prediction interval
    -1.75 to -0.33), plus the library's offsets for each age band. Ages 5-14
    take the 15-29 value; from 60 the 45-59 value falls in a straight line
    to 0 at 75. The rule steepens with income, so the gradient follows GDP
    per head along the model's growth path, held at the rule's upper end
    of $18,000 (as OG-ETH does).

A gradient is the slope of the log rate on wealth rank (0 to 1). OG-Core
reads a log-odds slope per centered percentile point, so each gradient is
passed as gradient / (100 (1 - p)), with p OG-Core's own rate at that age
and year. Fertility goes in by age: the Philippine TFR gradient plus the
library's pooled age offsets, because the rich-poor fertility gap is mostly
one of timing.
"""

import os

import numpy as np
import pandas as pd

CUR_PATH = os.path.abspath(os.path.dirname(__file__))
UN_COUNTRY_CODE = "608"
# Last year of UN data read; rates are held from it on, so it sets long-run
# population growth. get_pop reads one year past it and the offline archive
# ends in 2099.
DEMOG_FINAL_DATA_YEAR = 2098
# Period from which OG-Core holds the population at its stable
# distribution: the last period of the time path (T - 1), by which it has
# converged, not OG-Core's default 1.5 S (PSLmodels/OG-Core#1290, #1293)
DEMOG_FIXPER_FROM_END = 1
GRADIENT_FILE = os.path.join(CUR_PATH, "data", "demographic_gradients_PHL.csv")
FERTILITY_OFFSET_FILE = os.path.join(
    CUR_PATH, "data", "fertility_age_offsets.csv"
)
GENERAL_GRADIENT_FILE = os.path.join(
    CUR_PATH, "data", "demographic_general_gradient.csv"
)
PERCENT = 100.0
# ages 1-4 take the child-mortality gradient; age 0 is infmort_gradient
CHILD_AGES = (1, 5)
# 45q15 gradient plus band offsets at ages 5-59 (5-14 take 15-29); linear
# fall from the 45-59 value at 60 to 0 at 75
ADULT_BANDS = ((5, 30, "15-29"), (30, 45, "30-44"), (45, 60, "45-59"))
TAPER_AGES = (60, 75)
# GDP per capita, PPP, constant 2021 international $ (World Bank
# NY.GDP.PCAP.PP.KD, retrieved 2026-11-16 by the library)
GDP_PPP_PER_CAPITA = 10747.55
GDP_PPP_YEAR = 2025
INCOME_RULE_MAX_GDP = 18000.0


def _library_tables(path, offset_path, general_path):
    df = pd.read_csv(path)
    offsets = pd.read_csv(offset_path)
    general = pd.read_csv(general_path)
    rule = general[general.component == "income_rule"].set_index("key").value
    band = general[general.component == "age_offset"].set_index("key").value
    return df, offsets, rule, band


def _gradient(df, indicator, path):
    rows = df[df.indicator == indicator]
    if rows.empty:
        raise ValueError(f"No {indicator} gradient in {path}")
    return float(rows.slope.iloc[0])


def fertility_gradient_by_age(E, S, df, offsets, path=GRADIENT_FILE):
    """
    Fertility gradient by single age: TFR gradient plus age offset (ages
    outside the reported bands take the nearest band).

    Returns:
        Numpy array: length E+S
    """
    ages = np.arange(E + S)
    tfr = _gradient(df, "TFR", path)
    off = offsets.sort_values("age_lo")
    lo, val = off.age_lo.to_numpy(), off.offset.to_numpy()
    idx = np.clip(np.searchsorted(lo, ages, side="right") - 1, 0, len(lo) - 1)
    return tfr + val[idx]


def adult_gradient(gdp, rule):
    """
    The library's general 45q15 gradient at GDP per capita (PPP, 2021 $),
    held at the rule's upper end.
    """
    gdp = np.minimum(np.asarray(gdp, dtype=float), INCOME_RULE_MAX_GDP)
    return float(rule["intercept"]) + float(rule["slope_ln_income"]) * np.log(
        gdp
    )


def mortality_gradient_by_age(E, S, df, band, g45, path=GRADIENT_FILE):
    """
    Mortality gradient by single age: 0 at age 0, CMR at 1-4, the 45q15
    gradient ``g45`` plus band offsets at 5-59, tapering to 0 at 75.

    Returns:
        Numpy array: length E+S
    """
    ages = np.arange(E + S)
    mort = np.zeros(E + S)
    mort[(ages >= CHILD_AGES[0]) & (ages < CHILD_AGES[1])] = _gradient(
        df, "CMR", path
    )
    for lo, hi, key in ADULT_BANDS:
        mort[(ages >= lo) & (ages < hi)] = g45 + float(band[key])
    top = g45 + float(band["45-59"])
    taper = (ages >= TAPER_AGES[0]) & (ages < TAPER_AGES[1])
    mort[taper] = (
        top * (TAPER_AGES[1] - ages[taper]) / (TAPER_AGES[1] - TAPER_AGES[0])
    )
    return mort


def to_ogcore_units(gradient, rate):
    """
    gradient / (100 (1 - p)); 0 where the rate is 1 (OG-Core's final age).
    """
    rate = np.asarray(rate, dtype=float)
    out = np.zeros(np.broadcast(gradient, rate).shape)
    ok = rate < 1.0
    g = np.broadcast_to(gradient, out.shape)
    p = np.broadcast_to(rate, out.shape)
    out[ok] = g[ok] / (PERCENT * (1 - p[ok]))
    return out


def demographic_gradients(
    E,
    S,
    g_y_annual=None,
    rates=None,
    path=GRADIENT_FILE,
    offset_path=FERTILITY_OFFSET_FILE,
    general_path=GENERAL_GRADIENT_FILE,
):
    """
    Income gradients in fertility and mortality, in OG-Core's units.

    Args:
        E (int): age at which agents become economically active
        S (int): number of model periods in a lifetime
        g_y_annual (float): annual growth of income per head; None holds the
            adult gradient at its start-year value
        rates (dict): output of ``demographic_rates``; None returns the
            gradients in library units (no conversion), at the start year
        path, offset_path, general_path (str): the library's tables

    Returns:
        gradients (dict): fert_gradient, mort_gradient, infmort_gradient
            for get_pop_objs
    """
    df, offsets, rule, band = _library_tables(path, offset_path, general_path)
    fert = fertility_gradient_by_age(E, S, df, offsets, path)
    infmort = _gradient(df, "IMR", path)
    if rates is None:
        return {
            "fert_gradient": fert,
            "infmort_gradient": infmort,
            "mort_gradient": mortality_gradient_by_age(
                E, S, df, band, adult_gradient(GDP_PPP_PER_CAPITA, rule), path
            ),
        }
    years = rates["first_year"] + np.arange(rates["fert"].shape[0])
    growth = 0.0 if g_y_annual is None else g_y_annual
    # OG-Core's g_y is a log growth rate
    gdp = GDP_PPP_PER_CAPITA * np.exp(
        growth * np.maximum(years - GDP_PPP_YEAR, 0)
    )
    mort = np.vstack(
        [
            mortality_gradient_by_age(E, S, df, band, g45, path)
            for g45 in adult_gradient(gdp, rule)
        ]
    )
    mort[:, -1] = 0.0  # final age: everyone dies
    return {
        "fert_gradient": to_ogcore_units(fert.reshape(1, -1), rates["fert"]),
        "infmort_gradient": to_ogcore_units(infmort, rates["infmort"]),
        "mort_gradient": to_ogcore_units(mort, rates["mort"]),
    }


def demographic_rates(E, S, T, start_year, download_path=None):
    """
    OG-Core's fertility and mortality rates on get_pop_objs' rows (from
    start_year - 2, held to T + S rows), to convert the gradients.
    """
    from ogcore import demographics

    first = start_year - 2
    fert = demographics.get_fert(
        E + S,
        0,
        99,
        UN_COUNTRY_CODE,
        first,
        DEMOG_FINAL_DATA_YEAR,
        download_path=download_path,
    )
    mort, infmort = demographics.get_mort(
        E + S,
        0,
        99,
        UN_COUNTRY_CODE,
        first,
        DEMOG_FINAL_DATA_YEAR,
        download_path=download_path,
    )

    def hold(x):
        x = np.asarray(x, dtype=float)
        n = T + S - x.shape[0]
        if n <= 0:
            return x[: T + S]
        return np.concatenate([x, np.repeat(x[-1:], n, axis=0)], axis=0)

    return {
        "fert": hold(fert),
        "mort": hold(mort),
        "infmort": hold(np.asarray(infmort).reshape(-1)),
        "first_year": first,
    }


def pop_objs(E, S, T, start_year, g_y_annual, lambdas, download_path=None):
    """
    OG-Core's demographic objects for the Philippines: UN data from the
    year before the start to DEMOG_FINAL_DATA_YEAR, the income gradients,
    and the population held from period T - DEMOG_FIXPER_FROM_END.
    """
    from ogcore import demographics

    return demographics.get_pop_objs(
        E,
        S,
        T,
        0,
        99,
        country_id=UN_COUNTRY_CODE,
        initial_data_year=start_year - 1,
        final_data_year=DEMOG_FINAL_DATA_YEAR,
        income_percentiles=np.asarray(lambdas).flatten(),
        GraphDiag=False,
        download_path=download_path,
        fixper=T - DEMOG_FIXPER_FROM_END,
        **demographic_gradients(
            E,
            S,
            g_y_annual,
            rates=demographic_rates(E, S, T, start_year, download_path),
        ),
    )
