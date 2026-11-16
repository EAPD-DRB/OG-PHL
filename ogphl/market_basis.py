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

from ogphl import capital, pensions
from ogphl.targets import (
    EXTERNAL_DEBT_SHARE,
    MODEL_PER_MARKET_GDP,
    TARGETS,
)

# ILOSTAT labour income share of GDP at market prices, 2023
# (LAP_2GDP_NOC_RT): compensation of employees plus the labour income of the
# self-employed
ILO_LABOR_SHARE = 0.447
# Public capital's output share (gamma_g), carved out of the capital share
PUBLIC_CAPITAL_OUTPUT_SHARE = 0.05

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
MODEL_INCOME_TO_GDP = 0.7286

# End-2024 national government domestic debt over 2024 GDP (BTr)
DOMESTIC_DEBT_SHARE = capital.DOMESTIC_DEBT_SHARE_2024


def model_parameters():
    """Packaged values implied by the data shares, in OG-Core's units."""
    k = MODEL_PER_MARKET_GDP
    out = {
        "alpha_T": [round(TARGETS["TR/Y"][0] * k, 6)],
        "alpha_I": [round(x * k, 6) for x in PUBLIC_INVESTMENT],
        "alpha_RM_1": round(REMITTANCES * k, 6),
        "alpha_RM_T": round(REMITTANCES * k, 6),
        "alpha_D_ext": [round(EXTERNAL_DEBT_SHARE * k, 6)],
        "initial_debt_ratio": round(DOMESTIC_DEBT_SHARE * k, 6),
        "debt_ratio_ss": round((DEBT_ANCHOR - EXTERNAL_DEBT_SHARE) * k, 6),
        "r_gov_DY2": round(PREMIUM_CURVATURE / k**2, 6),
        "r_gov_DY": round(-2 * PREMIUM_CURVATURE * DEBT_ANCHOR / k, 6),
        "gamma": [
            round(1 - ILO_LABOR_SHARE * k - PUBLIC_CAPITAL_OUTPUT_SHARE, 5)
        ],
        "gamma_g": [PUBLIC_CAPITAL_OUTPUT_SHARE],
        "mean_income_data": round(GDP_PER_ADULT_2023 * MODEL_INCOME_TO_GDP),
        "retirement_age": [pensions.RETIREMENT_AGE_PARAMETER],
    }
    out.update(capital.model_parameters())
    return out


def main():
    path = files("ogphl").joinpath("ogphl_default_parameters.json")
    params = json.loads(path.read_text())
    new = model_parameters()
    for key, value in new.items():
        if params.get(key) != value:
            print(f"{key}: {params.get(key)} -> {value}")
        params[key] = value
    path.write_text(json.dumps(params, indent=4) + "\n")


if __name__ == "__main__":
    main()
