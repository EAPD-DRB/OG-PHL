"""
How government transfers and remittances are shared across households.

OG-Core gives each age and lifetime-income cell eta[t, s, j] of the year's
aggregate and divides by the cell's population omega[t, s, j]. Both
allocations are therefore built from each year's population, so the amount
a person receives keeps its intended size as the population ages (OG-Core
PSLmodels/OG-Core#1297); a share fixed at one year's population would hand
the growing older cohorts ever less per person, or the shrinking ones more.

Government transfers (1.98% of GDP in 2024, uniformed-service pensions
included) go to the households each
program's rules target, with every eligible person in a program receiving
the same amount. Under current policy the programs pay a set benefit per
eligible person, so spending follows the number eligible: each program's
benefit per eligible person is held at its 2024 size relative to GDP per
adult, and transfers' share of GDP (alpha_T) moves with the eligible
populations as the population ages.

Model row s is age 20 + s; group j = 0 is the bottom 25% of lifetime
income, j = 1 the next 25%, then 20%, 10%, 10%, 9% and the top 1%.

Transfers within families between living adults (OG-Core's phi_FT) are
left at zero. Children do support their parents: 58% of people 60+ get
money from children in the country and 26% get monthly support (LSAHP
2018). But no source measures the net amount cleanly. NTA's net private
transfers to people 65+ change sign across 2000-2015, because the part
within households follows who heads the household; the part between
households is small and stable, about 3-14% of the consumption of people
65+ (0.2-0.4% of GDP); LSAHP's cash flows net of money given back and of
money from children abroad (already in remittances) are 2-7% of
consumption. phi_FT is
also a fixed lump sum, so it could not shrink when public pensions grow,
as Philippine private support does (Cox, Hansen and Jimenez 2004).
"""

import numpy as np

from ogphl.pensions import (
    COVERAGE,
    GSIS_OLD_AGE_2024,
    GSIS_SOCIAL_INSURANCE_2024,
)

# Military and uniformed personnel pensions paid in 2024, PHP billion: DBM
# BESF FY2026 Table B.1, "Pension, Military/Uniformed Personnel", 2024
# actual (cash basis; the GAA 2024 appropriation was 129.82). Retirement
# gratuities and terminal leave, lump sums at separation, are not pensions.
MUP_PENSIONS_2024 = 111.48

STARTING_AGE = 20

# Program spending in 2024, PHP billion (2024 GDP PHP 26,446.4 billion),
# with the ages (inclusive) and lifetime-income groups each program reaches.
# Weight 1 for every eligible person; contributory benefits follow pension
# coverage by group (COVERAGE).
# Sources: DSWD 2024 Annual Report fund utilisation (obligations); GAA
# 2024 (TUPAD, fuel subsidies); SSS 2024 audited financial statements,
# note 28; GSIS 2024 audited financial statements (benefits other than
# old-age pensions, estimated); BESF FY2026 Table B.1, 2024 actual
# (uniformed pensions); PVAO (veterans).
TRANSFER_PROGRAMS = {
    # conditional cash grants to poor households with children under 18,
    # paid to the parent; 4.4 million households, inside the poorest
    # quarter. 102.0 obligated less about 16% administration
    "4Ps": (85.7, (20, 49), {0: 1.0}),
    # PHP 1,000 a month to indigent seniors: 4.1 million of about 10
    # million aged 60 and over, the poorer half
    "social pension": (47.6, (60, 99), {0: 1.0, 1: 1.0}),
    # crisis assistance (medical, burial, food) to poor and vulnerable
    # individuals
    "AICS": (34.2, (20, 99), {0: 1.0, 1: 1.0}),
    # one-off assistance to low-income (near-poor) workers
    "AKAP": (26.7, (20, 64), {1: 1.0, 2: 1.0}),
    # livelihood grants to poor households
    "SLP": (7.3, (20, 64), {0: 1.0}),
    # food credits to food-poor households
    "food credits": (1.9, (20, 99), {0: 1.0}),
    # emergency employment for displaced and informal workers
    "TUPAD": (28.9, (20, 64), {0: 1.0, 1: 1.0}),
    # fuel subsidies to public-transport drivers, farmers and fisherfolk
    "fuel subsidies": (2.5, (20, 64), {0: 1.0, 1: 1.0, 2: 1.0}),
    # SSS survivor, disability, maternity, sickness, funeral and
    # unemployment benefits; no split by age is published, so they are
    # spread over adults in the covered groups
    "SSS other benefits": (108.4, (20, 99), "coverage"),
    # GSIS benefits other than old-age pensions, the same way: the audited
    # social-insurance total less the old-age estimate (ogphl/pensions.py)
    "GSIS other benefits": (
        round(GSIS_SOCIAL_INSURANCE_2024 - GSIS_OLD_AGE_2024, 2),
        (20, 99),
        "coverage",
    ),
    # military and uniformed personnel pensions, 2024 actual (BESF FY2026
    # Table B.1; survivor pensions are not separable). Not contributory and
    # indexed by law to the pay of active personnel (PD 1638 sec. 17, RA
    # 8551 sec. 34), so paid as a transfer that grows with GDP per adult;
    # from 56, the compulsory retirement age of AFP officers below general
    # and enlisted personnel (RA 11709 sec. 6) and of the PNP (RA 8551),
    # spread over the covered groups (formal employment)
    "uniformed pensions": (MUP_PENSIONS_2024, (56, 99), "coverage"),
    # veterans' pensions (veterans and their surviving spouses)
    "veterans": (10.6, (70, 99), {j: 1.0 for j in range(7)}),
}


def _cells(age_range, groups, S, J):
    """Eligibility weights (S, J) for one program."""
    ages = STARTING_AGE + np.arange(S)
    in_age = (ages >= age_range[0]) & (ages <= age_range[1])
    if isinstance(groups, str) and groups == "coverage":
        wj = np.asarray(COVERAGE, dtype=float)
    else:
        wj = np.zeros(J)
        for j, w in groups.items():
            wj[j] = w
    return in_age.reshape(-1, 1) * wj.reshape(1, -1)


def _program_terms(omega, programs):
    """For each program: its 2024 share of transfers, and the eligible
    population by year relative to the first year."""
    omega = np.asarray(omega, dtype=float)
    S, J = omega.shape[-2:]
    total = sum(v[0] for v in programs.values())
    out = []
    for amount, age_range, groups in programs.values():
        pop = omega * _cells(age_range, groups, S, J)
        eligible = pop.sum(axis=(-2, -1))
        first = eligible.reshape(-1)[0]
        out.append((amount / total, pop, eligible / first, first))
    return out


def transfer_scale(omega, programs=TRANSFER_PROGRAMS):
    """
    Transfers' share of GDP relative to the first year, by year: each
    program's 2024 share times its eligible population relative to 2024.

    Args:
        omega (array_like): population shares, (T + S, S, J)

    Returns:
        Numpy array: length T + S, 1 in the first year
    """
    return sum(
        share * rel for share, _, rel, _ in _program_terms(omega, programs)
    )


def transfer_eta(omega, programs=TRANSFER_PROGRAMS):
    """
    Shares of aggregate transfers by year, age and lifetime-income group:
    every eligible person in a program receives the same amount, a constant
    share of GDP per adult over time.

    Args:
        omega (array_like): population shares, (T + S, S, J) or (S, J)
        programs (dict): name -> (amount, (age_lo, age_hi), groups)

    Returns:
        eta (Numpy array): same shape as omega; each year sums to one
    """
    omega = np.asarray(omega, dtype=float)
    eta = np.zeros_like(omega)
    for share, pop, _, first in _program_terms(omega, programs):
        eta += share * pop / first
    return eta / eta.sum(axis=(-2, -1), keepdims=True)


def alpha_T_path(omega, alpha_T_first, T, programs=TRANSFER_PROGRAMS):
    """
    alpha_T by year for the first T periods: the first-year share of
    model GDP times transfer_scale.
    """
    return alpha_T_first * transfer_scale(omega, programs)[:T]


def remittance_eta_by_year(omega, group_share):
    """
    Shares of aggregate remittances by year: each lifetime-income group
    receives its survey share, spread per person across its ages.

    Args:
        omega (array_like): population shares, (T + S, S, J) or (S, J)
        group_share (array_like): share of remittance value by group (J,)

    Returns:
        eta_RM (Numpy array): same shape as omega; each year sums to one
    """
    omega = np.asarray(omega, dtype=float)
    within = omega / omega.sum(axis=-2, keepdims=True)
    return within * np.asarray(group_share, dtype=float)
