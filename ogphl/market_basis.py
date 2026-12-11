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
from importlib.resources import files

from ogphl import capital, informality, pensions, transfers
from ogphl.targets import (
    EXTERNAL_DEBT_SHARE,
    MODEL_PER_MARKET_GDP,
    TARGETS,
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
# market debt toward debt_ratio_ss, closing RHO_G of the gap a year. TG1 = 20
# (2045) is a choice about how reforms are financed (debt for two decades,
# then spending), not data: starting the rule when the programme data end
# (2029) would raise spending as consolidation ends, since debt is then below
# the anchor. RHO_G 0.1 is OG-Core's default (judgment).
TG1 = 20
RHO_G = 0.1

# Public investment program, % of GDP 2025-2028 (DBM BESF FY2026 Table A.2,
# infrastructure program disbursements)
PUBLIC_INVESTMENT = [0.053, 0.051, 0.051, 0.052]

# Personal remittances, BSP 2025 (BPM6), share of GDP
REMITTANCES = 0.0812

# Debt-elastic premium on r_gov: 0.04 (d - 0.60)^2 with d all government
# debt as a share of market-price GDP (see the macro chapter)
PREMIUM_CURVATURE = 0.04
DEBT_ANCHOR = 0.60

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
        packaged["omega"], TARGETS["TR/Y"][0] * k, packaged["T"]
    )
    out = {
        "alpha_T": [round(float(x), 6) for x in alpha_T],
        "alpha_I": [round(x * k, 6) for x in PUBLIC_INVESTMENT],
        "alpha_RM_1": round(REMITTANCES * k, 6),
        "alpha_RM_T": round(REMITTANCES * k, 6),
        "alpha_D_ext": [round(EXTERNAL_DEBT_SHARE * k, 6)],
        "initial_debt_ratio": round(DOMESTIC_DEBT_SHARE * k, 6),
        "debt_ratio_ss": round((DEBT_ANCHOR - EXTERNAL_DEBT_SHARE) * k, 6),
        "r_gov_DY2": round(PREMIUM_CURVATURE / k**2, 6),
        "r_gov_DY": round(-2 * PREMIUM_CURVATURE * DEBT_ANCHOR / k, 6),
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
