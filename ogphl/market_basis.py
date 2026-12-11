"""
Every packaged parameter that is a data share of GDP, converted to OG-Core's
output basis in one place.

The data are shares of GDP at market prices. OG-Core's output Y excludes
taxes on products (households pay the consumption tax on top of the
producer price), so a market-GDP share x is x * MODEL_PER_MARKET_GDP of Y
(``ogphl/targets.py``). Keeping the conversions here means a change to the
consumption-tax share, which sets the factor, moves every converted
parameter together. ``tests/test_market_basis.py`` checks the packaged JSON
against ``model_parameters()``; ``python -m ogphl.market_basis`` writes them.

Tuned dials (alpha_G, r_gov_shift, tax rates, beta, zeta_K, the pension
scale) are not here: they are set by the tuning loop against the targets.
"""

import json

import numpy as np
from importlib.resources import files

from ogphl import capital, informality, pensions, transfers
from ogphl.targets import (
    TRANSITION_TARGETS,
    EXTERNAL_DEBT_SHARE,
    MODEL_PER_MARKET_GDP,
)

# The capital share. OG-Core's gamma is the output elasticity of
# REPRODUCIBLE private capital: the capital stock it multiplies is a
# perpetual-inventory stock of structures and equipment (ogphl/capital.py),
# with no land and no market power. Its data counterpart is GDP less labour
# income, taxes on products, rents to land and natural resources and pure
# profits (Caselli and Feyrer 2007; Monge-Naranjo, Sanchez and
# Santaeulalia-Llopis 2019; Barkai 2020), less public capital's share. All
# shares are of GDP at market prices.
#
# Labour, 2023: compensation of employees 35.5% plus the labour part of
# self-employed mixed income (households' operating surplus less owner-
# occupied dwellings, 21.1%, split by the employees' share of factor income,
# Cororaton 2002, PIDS DP 2002-01), PSA consolidated and institutional-sector
# accounts: 44.6%. The ILO's survey-based series gives 44.7% (SDG 10.4.1).
LABOR_SHARE = 0.45
# Rents to land and natural resources, each a share of GDP. Farm land is the
# IFPRI 2018 SAM's land factor (1.51% of factor income, 1.4% of GDP), the
# source the multi-industry calibration uses by industry
# (ogphl/factor_shares.py); PSA's palay and corn costs and returns give 0.3%
# as a floor (observed and imputed rents only). Urban land: land is half to
# two-thirds of home values in the BSP Consumer Finance Survey 2021 and
# 21-43% of prime Makati values, about 2.0% of GDP across dwellings (2.77%
# of GDP) and real estate (2.86%). Minerals and energy: PSA mineral and
# energy accounts, 2023. Total 3.8% of GDP, range 2.5-4.1. WDI's forest
# rents (0.2% of GDP) are left out: they value wood removals, mostly fuelwood,
# that measured forestry value added (PHP 0.9 billion, PSA) does not contain,
# so they are not part of measured capital income.
FARM_LAND_RENT = 0.014
URBAN_LAND_RENT = 0.020
RESOURCE_RENT = 0.0043
RENT_SHARE = FARM_LAND_RENT + URBAN_LAND_RENT + RESOURCE_RENT
# Pure profits from market power: Philippine listed-firm markups of 1.50
# (De Loecker and Eeckhout 2021) to 1.58-1.70 (Lizares and Bautista 2025),
# scaled from Barkai's (2020) US profit share of corporate value added and
# applied to the corporate part of the economy: about 5% of GDP, range 2-10.
PROFIT_SHARE = 0.05
# Public capital's output share (gamma_g), carved out of the reproducible
# capital share: OG-Core passes public capital's product to the owners of
# private capital, as measured operating surplus does, so the split moves
# the private marginal product, not the total paid to capital. No
# Philippine econometric estimate exists. The statistical evidence is Bom
# and Ligthart's meta-analysis of 578 estimates from 68 studies (2014,
# Journal of Economic Surveys 28(5)): average 0.106; for central-government
# capital 0.083 in the short run and 0.122 in the long run (about double for
# regional core infrastructure). Earlier versions of the same work give
# 0.08 (publication-bias corrected, CESifo WP 2206, 2008) to 0.146. We take
# the long-run central-government value, the concept closest to OG-Core's
# long-run paths; the studies are mostly of OECD economies.
PUBLIC_CAPITAL_OUTPUT_SHARE = 0.12
# Share of public investment that does not become capital, measured for the
# Philippines by the IMF's Public Investment Management Assessment (mission
# August 2018, published 2019): 66% efficient against the best emerging
# markets by the IMF's efficiency method (34% lost), and a 23% gap by
# perceived infrastructure quality. Midpoint 0.28.
INFRA_LEAKAGE = 0.28

# World interest rate: the expected real return, after Philippine business
# tax, on the foreign investor's whole claim (equity and debt), at which
# foreign capital is supplied. Evidence: realised direct-investment income
# on the inward stock (BSP via the IMF), with inflation taken off the debt
# part only, 3.9-4.1% real in 2023-25; unlevered cost of capital (Damodaran
# country premium 2.46%, equity 8.6-9.1% real; dollar debt about 3%) 5.8-6.6%;
# range 3.5-6%. In OG-Core it only sets capital demand at the world rate,
# computed from a capital-labour production function without public capital
# (OG-Core issue #801), so the domestic return at which foreign capital would
# be zero is lower, 2.6-3.7%; it never sets what foreigners are paid.
WORLD_RATE = 0.045

# Real rate on government debt contracted abroad, OG-Core's r_D_ext: the
# Treasury's effective rate on external debt, 4.60% (2024) and 4.28% (2025)
# nominal (interest over average stock; BusinessWorld and Manila Bulletin
# citing BTr, secondary), less 2% foreign inflation, for foreign-currency debt
# at a stable real exchange rate. It includes concessional official loans; new
# dollar bonds cost about 3-3.5% real. Range 2-3.5%.
EXTERNAL_DEBT_RATE = 0.0244

# Frisch elasticity of labour supply: 0.25, the meta-analysis value for total
# hours (Elminejad, Havranek, Horvath and Irsova 2023, corrected for
# publication bias; as OG-ETH). There is no Philippine estimate; the
# McNelis et al. (2009) BSP model calibrated, not estimated, its value.
# Range 0.15-0.4.
FRISCH = 0.25

# Fiscal closure: government consumption adjusts from model year TG1 to move
# market debt toward debt_ratio_ss, closing RHO_G of the gap a year. Before
# that, alpha_G is tuned to a primary-balance path: the government's
# programme for 2025-2030 (ogphl/data/fiscal_program_PHL.csv), then a
# phase-in over FISCAL_TAPER_YEARS (2031-2035), linear from the programme's
# 2030 balance to RULE_PRIMARY_BALANCE, the balance the rule sets when it
# takes over in 2036 (TG1 = 11). The programme ends with a surplus while the
# interest rate on debt is below growth, so holding debt at the anchor needs
# a primary deficit; switching in one year moved government consumption by
# 1.5 points of GDP in 2031. The phase-in is an assumption (the government
# eases off consolidation gradually once its programme ends); its end point
# is computed from the solved baseline's interest rates and growth so the
# rule picks up where the phase-in ends (debt dips to about 50% of GDP in
# 2036 and returns toward the anchor). RHO_G 0.1 is OG-Core's default
# (judgment).
FISCAL_TAPER_YEARS = 5
RULE_PRIMARY_BALANCE = -0.0129
TG1 = 6 + FISCAL_TAPER_YEARS
RHO_G = 0.1


def primary_balance_targets():
    """
    Primary-balance path alpha_G is tuned to, share of GDP at market prices,
    one value per model year before TG1: the programme for 2025-2030, then
    the linear phase-in to RULE_PRIMARY_BALANCE.
    """
    import pandas as pd

    prog = pd.read_csv(
        files("ogphl").joinpath("data", "fiscal_program_PHL.csv")
    ).set_index("year")
    path = [
        float(prog.loc[y, "primary_balance"]) / 100 for y in range(2025, 2031)
    ]
    last = path[-1]
    n = FISCAL_TAPER_YEARS
    path += [
        last + (RULE_PRIMARY_BALANCE - last) * (k + 1) / (n + 1)
        for k in range(n)
    ]
    return path


# Public investment, % of GDP 2025-2029: the infrastructure programme of
# DBM BESF FY2027 Table A.2 (memo), less subsidies and equity to government
# corporations (outside general government and outside the public capital
# stock), keeping the infrastructure transfers to local governments:
# national infrastructure 3.62 + transfers to LGUs 0.86 = 4.45 in 2025
# (an approximation: not all LGU 'development' transfers are fixed
# investment). PSA general-government fixed investment would be the cleaner
# source.
PUBLIC_INVESTMENT = [0.0445, 0.0395, 0.038, 0.038, 0.0375]

# General-government debt contracted abroad, share of GDP at market prices,
# by year from end-2024: P5,120.9bn on 2024 GDP (BTr), then the national
# government's external debt in BESF FY2027 Table D.3 (P5,591.6bn,
# P6,536.5bn, P7,197.5bn at end-2025 to end-2027) over nominal GDP (DBCC,
# NBM 158: P28,009.9bn, P30,454.7bn, P33,233.9bn); held after 2027.
EXTERNAL_DEBT_PATH = [
    EXTERNAL_DEBT_SHARE,
    5_591_561 / 28_009_900,
    6_536_471 / 30_454_700,
    7_197_466 / 33_233_900,
]

# Personal remittances, BSP 2025 (BPM6), share of GDP
REMITTANCES = 0.0812

# Debt premium on r_gov: a d + b d^2 with d all government debt as a share
# of market-price GDP. Its slope at the 60% anchor is 3 basis points per point
# of debt (Jaramillo and Weber 2012, IMF WP/12/198: about 4 bp on local
# 10-year yields, 6 bp when global risk aversion is high; set lower because
# OG-Core reprices the whole debt stock at once, while the evidence is on
# new issues); its curvature is 0.04. The r_gov path below nets out the
# premium at the starting debt, so it moves r_gov only as debt moves.
PREMIUM_CURVATURE = 0.04
PREMIUM_SLOPE_AT_ANCHOR = 0.03
# The debt anchor, general government. The government's anchor is national
# government debt below 60% of GDP (MTFF midterm update, 2025; its footnote
# calls 60% a general-government threshold). In the model's consolidated
# terms that is 60% less the national government's debt held inside
# government (sinking fund 2.8, social security institutions 4.9) plus local
# governments' debt (0.9): 53.2%. As the social security funds draw down
# their reserves with ageing, the gap may narrow toward about 3 points (an
# anchor of 56-57%): a sensitivity. The premium's slope is set at the same
# point.
DEBT_ANCHOR_NG = 0.60
DEBT_ANCHOR = DEBT_ANCHOR_NG - (
    capital.SINKING_FUND_HOLDINGS_2024
    + capital.SOCIAL_SECURITY_HOLDINGS_2024
    - capital.LGU_DEBT_2024
)

# Real interest rate on the government's domestic market debt, a path (data,
# not a tuned dial). r_gov is the average effective rate on the whole stock.
# Its nominal value follows a rollover: each year a share s of the stock is
# repriced at the 364-day Treasury bill rate plus a term premium,
#     i_t = (1 - s) i_{t-1} + s (bill_t + premium),
# and the real rate deflates it by the GDP deflator (debt relative to GDP
# moves with nominal GDP), the government's projections through 2027 and the
# BSP's 3% inflation target after.
#   start: 5.51% in 2025, domestic interest P634.8bn over average domestic
#     debt (BESF 2027 Tables B.17 and D.3, actual);
#   s = 0.22: new bonds plus the T-bill stock over the average stock, 21.9%
#     (2026) and 24.6% (2027) in BESF 2027 Table D.4; matches 1/7.4 years
#     (average time to maturity, MTDS) plus net new borrowing;
#   bill: the DBCC's 364-day T-bill assumption (193rd meeting, National Budget
#     Memorandum 158), midpoints 5.5% in 2026-27 and 4.5% from 2028;
#   premium: 1.3 points, the 2015-25 gap of the effective domestic rate over
#     the 364-day bill (DBCC Fiscal Statistics Handbook tables G-I; range
#     1.1-1.3 backed out of the rollover);
#   deflator: 1.43% (2025, actual), 5.05% (2026), 3.65% (2027), Handbook.
# It reproduces BESF 2027's implied effective rates (5.85% in 2026, 5.91%
# in 2027) within about 0.1 point. Real: 4.0% (2025), 0.7% (2026), 2.3%
# (2027), 2.9% (2028), about 2.7% in the long run, the same as the 2010-25
# historical mean against the deflator (2.8%) and new-issue rates (2.8%).
# Sensitivities: premium +-0.5 point (2.4-3.3% long run), the bill range's
# upper end (+0.3-0.45), 2026 deflator at mid-range growth (1.2% real).
R_GOV_NOMINAL_2025 = 0.0551
R_GOV_ROLLOVER = 0.22
R_GOV_BILL = {2026: 0.055, 2027: 0.055}
R_GOV_BILL_LONG_RUN = 0.045
R_GOV_TERM_PREMIUM = 0.013
R_GOV_DEFLATOR = {2025: 0.0143, 2026: 0.0505, 2027: 0.0365}
INFLATION_TARGET = 0.03
R_GOV_PATH_YEARS = 60
# OG-Core's r_gov = scale x r - shift + premium. scale is 0: the government
# rate does not track the model's return on capital. This is an assumption
# (government paper has captive domestic buyers, and r is partly tied to the
# world rate; OG-USA also uses 0). The 0.245 the template carried was a
# straight line fitted through Li, Magud, Werner and Witte's (IMF WP/21/155)
# cross-country curve of corporate on sovereign dollar yields, which depends
# on the range of the fit and estimates the reverse relationship. Run scale 1
# (full arbitrage, shift refitted) as the sensitivity.
R_GOV_SCALE = 0.0

# Peso scale. OG-Core sets its factor so that the model's average income
# per person (labour plus capital income, everyone aged 20 and over) equals
# mean_income_data. The data counterpart is GDP per adult times the model's
# own ratio of that income to GDP at market prices: GDP 2023 PHP 24,313,563
# million (PSA) over 70.87 million people aged 20 and over (World Bank
# population by age), and the ratio from the latest solved steady state.
GDP_PER_ADULT_2023 = 24_313_563e6 / 70.87e6
MODEL_INCOME_TO_GDP = 0.756397

# End-2024 national government domestic debt over 2024 GDP (BTr)
DOMESTIC_DEBT_SHARE = capital.DOMESTIC_DEBT_SHARE_2024


def reproducible_capital_share():
    """Private reproducible capital's share of the model's output: one less
    labour, rents and profits (each a share of market-price GDP, converted
    to the model's output) less public capital's share."""
    k = MODEL_PER_MARKET_GDP
    return (
        1
        - (LABOR_SHARE + RENT_SHARE + PROFIT_SHARE) * k
        - PUBLIC_CAPITAL_OUTPUT_SHARE
    )


def premium_slope_coefficient():
    """Linear premium coefficient (market units) giving the slope
    PREMIUM_SLOPE_AT_ANCHOR at DEBT_ANCHOR with curvature
    PREMIUM_CURVATURE."""
    return PREMIUM_SLOPE_AT_ANCHOR - 2 * PREMIUM_CURVATURE * DEBT_ANCHOR


def debt_premium(d):
    """The debt premium at total government debt d (share of market-price
    GDP), in the model's r_gov."""
    return premium_slope_coefficient() * d + PREMIUM_CURVATURE * d**2


def r_gov_target_path():
    """Real r_gov by year from 2025: the nominal rollover of the effective
    rate on domestic debt, deflated by the GDP deflator (see above)."""
    years = 2025 + np.arange(R_GOV_PATH_YEARS)
    nominal = [R_GOV_NOMINAL_2025]
    for y in years[1:]:
        bill = R_GOV_BILL.get(int(y), R_GOV_BILL_LONG_RUN)
        nominal.append(
            (1 - R_GOV_ROLLOVER) * nominal[-1]
            + R_GOV_ROLLOVER * (bill + R_GOV_TERM_PREMIUM)
        )
    deflator = np.array(
        [R_GOV_DEFLATOR.get(int(y), INFLATION_TARGET) for y in years]
    )
    return (1 + np.array(nominal)) / (1 + deflator) - 1


def r_gov_shift_path():
    """OG-Core's r_gov is scale x r - shift + premium(debt). With scale 0 the
    shift nets the premium at the starting debt (all government debt at the
    start of 2025), so r_gov equals the data path at today's debt and moves
    with the premium as debt moves. Returned as target - premium; the
    caller flips the sign."""
    d0 = DOMESTIC_DEBT_SHARE + EXTERNAL_DEBT_SHARE
    return r_gov_target_path() - debt_premium(d0)


def model_parameters(packaged=None):
    """Packaged values implied by the data shares, in OG-Core's units.

    ``packaged`` is the packaged parameter dict (read from the JSON when
    None): its population path sets the transfer path (ogphl.transfers), so
    regenerate the demographics first."""
    k = MODEL_PER_MARKET_GDP
    if packaged is None:
        path = files("ogphl").joinpath("ogphl_default_parameters.json")
        packaged = json.loads(path.read_text())
    alpha_T = transfers.alpha_T_path(
        packaged["omega"],
        TRANSITION_TARGETS["TR/Y[2025]"][0] * k,
        packaged["T"],
    )
    out = {
        "alpha_T": [round(float(x), 6) for x in alpha_T],
        "alpha_I": [round(x * k, 6) for x in PUBLIC_INVESTMENT],
        "alpha_RM_1": round(REMITTANCES * k, 6),
        "alpha_RM_T": round(REMITTANCES * k, 6),
        "alpha_D_ext": [round(x * k, 6) for x in EXTERNAL_DEBT_PATH],
        "initial_debt_ratio": round(DOMESTIC_DEBT_SHARE * k, 6),
        "debt_ratio_ss": round((DEBT_ANCHOR - EXTERNAL_DEBT_PATH[-1]) * k, 6),
        "r_gov_DY2": round(PREMIUM_CURVATURE / k**2, 6),
        "r_gov_DY": round(premium_slope_coefficient() / k, 6),
        "r_gov_scale": [R_GOV_SCALE],
        "r_gov_shift": [round(-float(x), 6) for x in r_gov_shift_path()],
        "gamma": [round(reproducible_capital_share(), 5)],
        "world_int_rate_annual": [WORLD_RATE],
        "r_D_ext_annual": [EXTERNAL_DEBT_RATE],
        "frisch": FRISCH,
        "tG1": TG1,
        "rho_G": RHO_G,
        "gamma_g": [PUBLIC_CAPITAL_OUTPUT_SHARE],
        "infra_investment_leakage_rate": INFRA_LEAKAGE,
        "mean_income_data": round(GDP_PER_ADULT_2023 * MODEL_INCOME_TO_GDP),
        "retirement_age": [pensions.RETIREMENT_AGE_PARAMETER],
        "mtry_params": informality.capital_mtry_params(),
        "capital_income_tax_noncompliance_rate": (
            informality.capital_noncompliance_rates()
        ),
    }
    out.update(capital.model_parameters())
    # public capital is counted net of what never became capital, matching
    # how OG-Core accumulates it ((1 - leakage) x public investment)
    out["initial_Kg_ratio"] = round(
        out["initial_Kg_ratio"] * (1 - INFRA_LEAKAGE), 6
    )
    return out


def main():
    path = files("ogphl").joinpath("ogphl_default_parameters.json")
    params = json.loads(path.read_text())
    new = model_parameters(params)
    for key, value in new.items():
        if params.get(key) != value:
            print(f"{key}: {params.get(key)} -> {value}")
        params[key] = value
    path.write_text(json.dumps(params, indent=4) + "\n")


if __name__ == "__main__":
    main()
