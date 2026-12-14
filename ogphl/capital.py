"""
Capital stocks, depreciation, foreign ownership and initial household wealth,
on one price basis: current prices in pesos, as shares of GDP at market
prices.

Penn World Table 11.0 (https://doi.org/10.34894/FABVLR) reports the
Philippine capital stock ``cn`` and output ``cgdpo`` at current PPPs, but
with different price levels (``pl_n`` for capital, ``pl_gdpo`` for output),
so ``cn / cgdpo`` (3.96 in 2023) is not a ratio of two peso values. On a
common basis the ratio is ``cn * pl_n / (cgdpo * pl_gdpo)``, 2.418 in 2023,
which PWT's capital-detail file confirms directly: current-price capital of
PHP 58,795,982.5 million over GDP of PHP 24,318,611 million. Depreciation
from the same file is PHP 2,710,765.5 million, 4.61% of the stock.

Every function returns a share of GDP at market prices (or a rate); the
parameters OG-Core multiplies by its own output are those shares times
``targets.MODEL_PER_MARKET_GDP``.
"""

from ogphl.targets import MODEL_PER_MARKET_GDP

# PWT 11.0 capital detail, Philippines 2023, PHP million at current prices:
# capital stock (structures, machinery, transport equipment, other) and its
# depreciation; GDP (v_gdp)
PWT_CAPITAL_2023 = 58_795_982.5
PWT_DEPRECIATION_2023 = 2_710_765.5
PWT_GDP_2023 = 24_318_611.0

# IMF Investment and Capital Stock Dataset (IMF.FAD/ICSD, current prices in
# pesos, latest year 2019): general government 7,388.9bn, private 29,747.9bn
# and public-private partnership capital 1,663.0bn. Government's share of
# the total; the level is carried at that share of PWT's 2023 total.
ICSD_GOVERNMENT_2019 = 7_388.9
ICSD_PRIVATE_2019 = 29_747.9
ICSD_PPP_2019 = 1_663.0

# Depreciation of public capital, OG-Core's delta_g_annual. Public capital
# is nearly all structures, which PWT 11 depreciates at 2.10% a year for the
# Philippines (2023 asset detail; structures are 81% of the stock). The IMF
# ICSD's generic middle-income rate (3.52% by 2016) would force private
# structures to depreciate at an implausible 1.7% for PWT's structures total
# to add up. Range 0.02-0.025.
PUBLIC_DEPRECIATION = 0.021

# Tax depreciation, OG-Core's delta_tau_annual: allowances per unit of
# private capital. Straight-line allowances on historical cost under assumed
# tax lives (structures 25 years, machinery 10, transport and other 5),
# weighted by the PWT 2023 private asset mix, with 4% real investment growth
# and 3.5% inflation eroding historical cost: about 0.055, range 0.047-0.062
# (an approximation; no general useful-life schedule exists in Philippine
# rules, NIRC Sec. 34(F); OG-USA's 0.027 and OG-ZAF's 0.04 are unsourced).
TAX_DEPRECIATION = 0.055

# Corporations' share of capital, OG-Core's c_corp_share_of_assets, proxied
# by their share of non-government value added: 13.87 of 21.86 PHP trillion
# in 2023 (PSA income and outlay accounts). It only scales the business tax
# rate with the tuned CIT adjustment factor, so it has no effect on its own.
CORPORATE_SHARE = 0.634

# Investment tax credit, OG-Core's inv_tax_credit: zero. Philippine law has
# no general credit on investment; the CREATE incentives that relieve
# profits (income tax holiday, 5% special rate on gross income: PHP 85.7bn,
# 0.35% of GDP in 2023, BESF 2026 Table J.1.a) sit, as an average, in the
# CIT adjustment factor tuned to collections. Reliefs tied to investment
# (enhanced-deduction depreciation, duty exemptions on imported capital
# goods) are small, at most about 0.5% of investment: an approximation for
# the marginal investment decision.
INVESTMENT_TAX_CREDIT = 0.0

# Foreign-owned share of private capital at the start of 2025: every foreign
# claim that finances private firms' capital, end-2024, BSP International
# Investment Position as reported to the IMF (IMF.STA/IIP), USD billion:
# inward direct investment (equity 59.80 and intercompany debt 69.48),
# portfolio equity, and the external loans and debt securities of
# non-bank private sectors. Banks' foreign borrowing (19.2) is left out: it
# funds government bonds and household credit as well as firms' capital.
# Gross, not net of residents' foreign assets: OG-Core's household wealth
# holds only domestic capital and debt, so the foreign share must be gross to
# match the initial wealth anchor. Converted at the end-2024 rate
# (IMF.STA/ER) and taken over private capital at its 2023 share of 2024 GDP
# (PSA, PHP 26,449,443 million).
IIP_DIRECT_INVESTMENT_2024 = 129.28
IIP_PORTFOLIO_EQUITY_2024 = 37.64
IIP_PRIVATE_LOANS_2024 = 18.21
IIP_PRIVATE_DEBT_SECURITIES_2024 = 4.79
PHP_PER_USD_END_2024 = 58.014
GDP_2024 = 26_449_443.0  # PHP million, PSA OpenStat

# Government debt is general government, consolidated, like the revenue
# targets (OECD general government): OG-Core has one government and no
# government assets, so debt one part of government holds on another is
# netted out. General-government debt was 53.9% of GDP at end-2024 (FY2026
# Fiscal Risks Statement, para 53): national-government gross debt 60.7%,
# less 2.8 points the national government holds on itself (the Bureau of
# the Treasury's sinking fund) and 4.9 points held by GSIS, SSS and
# PhilHealth, plus local governments' debt (0.9, the residual). All of the
# netting is peso market debt; external debt is unchanged.
NG_DOMESTIC_DEBT_2024 = 10_930_415 / 26_446_369  # BTr, end-2024
SINKING_FUND_HOLDINGS_2024 = 0.028
SOCIAL_SECURITY_HOLDINGS_2024 = 0.049
LGU_DEBT_2024 = 0.009
DOMESTIC_DEBT_SHARE_2024 = (
    NG_DOMESTIC_DEBT_2024
    - SINKING_FUND_HOLDINGS_2024
    - SOCIAL_SECURITY_HOLDINGS_2024
    + LGU_DEBT_2024
)
# Non-residents held 4.2% of peso government securities at end-2024 (BTr
# investor profile in ADB Asia Bond Monitor, March 2026), all outside the
# netting above; as a share of general-government market debt:
NONRESIDENT_HOLDINGS_2024 = 0.042 * NG_DOMESTIC_DEBT_2024
NONRESIDENT_SHARE_OF_MARKET_DEBT = (
    NONRESIDENT_HOLDINGS_2024 / DOMESTIC_DEBT_SHARE_2024
)
# The foreign share of new issues, OG-Core's zeta_D: non-residents' share of
# national-government peso securities at the end of 2025 (4.8%, same
# source, Asia Bond Monitor), on the same consolidated basis.
NONRESIDENT_SHARE_2025 = 0.048
NONRESIDENT_SHARE_OF_NEW_DEBT = (
    NONRESIDENT_SHARE_2025 * NG_DOMESTIC_DEBT_2024 / DOMESTIC_DEBT_SHARE_2024
)


def total_capital_ratio():
    """All fixed capital over GDP, current pesos, 2023 (PWT 11.0)."""
    return PWT_CAPITAL_2023 / PWT_GDP_2023


def public_capital_share():
    """General government's share of all fixed capital (ICSD, 2019)."""
    return ICSD_GOVERNMENT_2019 / (
        ICSD_GOVERNMENT_2019 + ICSD_PRIVATE_2019 + ICSD_PPP_2019
    )


def public_capital_ratio():
    """Public capital over GDP: government's ICSD share of PWT's total."""
    return public_capital_share() * total_capital_ratio()


def private_capital_ratio():
    """Private capital (including public-private partnerships) over GDP."""
    return total_capital_ratio() - public_capital_ratio()


def private_depreciation_rate():
    """Depreciation rate of private capital: PWT's depreciation of all
    capital less public capital's at ``PUBLIC_DEPRECIATION``, over private
    capital."""
    total = PWT_DEPRECIATION_2023 / PWT_GDP_2023
    public = PUBLIC_DEPRECIATION * public_capital_ratio()
    return (total - public) / private_capital_ratio()


def foreign_capital_share():
    """Foreign-owned share of private capital at the start of 2025."""
    foreign = (
        (
            IIP_DIRECT_INVESTMENT_2024
            + IIP_PORTFOLIO_EQUITY_2024
            + IIP_PRIVATE_LOANS_2024
            + IIP_PRIVATE_DEBT_SECURITIES_2024
        )
        * 1_000
        * PHP_PER_USD_END_2024
    )
    return foreign / (private_capital_ratio() * GDP_2024)


def initial_wealth_ratio():
    """Household wealth at the start of 2025 over GDP: domestically owned
    private capital plus market debt held by residents, the model's own
    B = K_d + D_d."""
    capital = private_capital_ratio() * (1 - foreign_capital_share())
    debt = DOMESTIC_DEBT_SHARE_2024 * (1 - NONRESIDENT_SHARE_OF_MARKET_DEBT)
    return capital + debt


def model_parameters():
    """The packaged values these sources imply, in OG-Core's units."""
    return {
        "delta_annual": round(private_depreciation_rate(), 4),
        "delta_g_annual": PUBLIC_DEPRECIATION,
        "delta_tau_annual": [[TAX_DEPRECIATION]],
        "c_corp_share_of_assets": CORPORATE_SHARE,
        "inv_tax_credit": [[INVESTMENT_TAX_CREDIT]],
        "initial_Kg_ratio": round(
            public_capital_ratio() * MODEL_PER_MARKET_GDP, 6
        ),
        "initial_foreign_debt_ratio": round(
            NONRESIDENT_SHARE_OF_MARKET_DEBT, 4
        ),
        "zeta_D": [round(NONRESIDENT_SHARE_OF_NEW_DEBT, 4)],
        "initial_wealth_ratio": round(
            initial_wealth_ratio() * MODEL_PER_MARKET_GDP, 6
        ),
    }
