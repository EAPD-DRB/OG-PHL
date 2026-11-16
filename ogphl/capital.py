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

# Depreciation of public capital, OG-Core's delta_g_annual
PUBLIC_DEPRECIATION = 0.02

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

# Market (domestic) debt at end-2024 and non-residents' share of it (BTr
# Debt Indicators, December 2025; BTr investor profile in ADB Asia Bond
# Monitor, March 2026)
DOMESTIC_DEBT_SHARE_2024 = 10_930_415 / 26_446_369
NONRESIDENT_SHARE_OF_MARKET_DEBT = 0.042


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
        "initial_Kg_ratio": round(
            public_capital_ratio() * MODEL_PER_MARKET_GDP, 6
        ),
        "initial_wealth_ratio": round(
            initial_wealth_ratio() * MODEL_PER_MARKET_GDP, 6
        ),
    }
