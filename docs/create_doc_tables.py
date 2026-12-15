"""
Write the calibration chapters' tables from the packaged parameters and a
solved baseline, so every model number in the docs comes from code.

    python docs/create_doc_tables.py examples/OG-PHL-Example/OUTPUT_BASELINE
    python docs/create_doc_tables.py --multi \
        examples/OG-PHL-MultiIndustry/OUTPUT_BASELINE

Run it on the official baseline (the shipped example, run from an installed
copy) after any change to the packaged parameters. It writes Markdown files
into docs/book/content/calibration/tables/, which the chapters include.
With --multi and the multi-industry baseline it writes only the
multi-industry chapter's tables (multi_*.md), from that run, the overlay
and the rebalanced table (ogphl/input_output.py).
"""

import json
import os
import sys
from importlib.resources import files

import numpy as np
from ogcore.utils import safe_read_pickle

from ogphl import labor
from ogphl.targets import (
    foreign_capital_return,
    TARGETS,
    TRANSITION_TARGETS,
    WEALTH_RUNDOWN,
    ss_moments,
    tpi_moments,
    wealth_rundown,
)

OUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "book",
    "content",
    "calibration",
    "tables",
)

# display name, short source, parameter set to it (None: an outcome)
ROWS_2025 = {
    "PIT/Y[2025]": (
        "Personal income tax",
        "OECD 2023",
        "income-tax compliance",
    ),
    "payroll/Y[2025]": (
        "Social security contributions",
        "OECD 2023",
        "tau_payroll",
    ),
    "CIT/Y[2025]": (
        "Corporate income tax",
        "OECD 2023",
        "CIT collections factor",
    ),
    "cons tax/Y[2025]": ("Consumption taxes", "OECD 2023", "tau_c"),
    "wealth tax/Y[2025]": ("Taxes on property held", "OECD 2023", "p_wealth"),
    "bequest tax/Y[2025]": ("Estate and donor's taxes", "OECD 2023", "tau_bq"),
    "TR/Y[2025]": ("Cash transfers", "programmes, 2024", "alpha_T (path)"),
    "pensions/Y[2025]": (
        "Old-age pensions",
        "SSS, GSIS, uniformed 2024",
        "pension phase-in",
    ),
    "primary balance/Y[2025]": (
        "Primary balance",
        "BESF FY2027 (actual)",
        "alpha_G (path)",
    ),
    "I/Y[2025-29]": (
        "Private investment, 2025-29 average",
        "PSA, 2022-25",
        "beta",
    ),
    "K_f/K[2025]": (
        "Foreign-owned share of private capital",
        "BSP IIP, end-2024",
        "zeta_K",
    ),
    "B/Y[2025]": (
        "Household wealth / GDP",
        "capital and debt data",
        "initial_wealth_ratio",
    ),
    "K/Y[2025]": ("Private capital / GDP", "PWT 11 less public capital", None),
}
# untargeted 2025 rows: display name, data value (share of GDP), source
CHECKS_2025 = {
    "C/Y purch.[2025]": ("Household consumption", 0.764, "WDI 2025"),
    "(I+I_g)/Y[2025]": (
        "Investment, private + public, 2025",
        0.227,
        "WDI 2025",
    ),
    "G/Y[2025]": (
        "Government consumption (budget residual)",
        0.151,
        "WDI 2025 (national accounts concept)",
    ),
    "D/Y[2025]": (
        "Government debt, general government",
        0.539,
        "Fiscal Risks Statement, end-2024",
    ),
    "r_gov[2025]": (
        "Real interest rate on government debt",
        0.0402,
        "BESF FY2027, GDP deflator",
    ),
    "RM/Y[2025]": ("Personal remittances", 0.0812, "BSP 2025"),
    "paid abroad/Y[2025]": (
        "Income paid abroad on capital and debt",
        0.0277,
        "WDI 2025, primary income payments",
    ),
    "NX/Y[2025]": ("Net exports", -0.137, "WDI 2025"),
    "current account/Y[2025]": ("Current account", -0.035, "WDI 2025"),
}
ROWS_SS = {
    "pensions/Y": (
        "Old-age pensions, mature system",
        "1.58% x 4.79 maturation",
        "pension scale",
    ),
    "D/Y": (
        "Government debt (anchor)",
        "MTFF 60% (national government), consolidated",
        "debt_ratio_ss",
    ),
    "I_g/Y": ("Public investment", "BESF FY2027, 2029 held", "alpha_I"),
    "RM/Y": ("Personal remittances", "BSP 2025", "alpha_RM"),
    "r_gov": (
        "Real interest rate on government debt",
        "rollover path, long run",
        "r_gov_shift (check)",
    ),
}
OUTCOMES_SS = [
    ("PIT/Y", "Personal income tax"),
    ("payroll/Y", "Social security contributions"),
    ("CIT/Y", "Corporate income tax"),
    ("cons tax/Y", "Consumption taxes"),
    ("wealth tax/Y", "Taxes on property held"),
    ("bequest tax/Y", "Estate and donor's taxes"),
    ("total tax/Y", "Total tax revenue"),
    ("TR/Y", "Cash transfers"),
    ("G/Y", "Government consumption (budget residual)"),
    ("K/Y", "Private capital / GDP"),
    ("K_f/K", "Foreign-owned share of private capital"),
    ("B/Y", "Household wealth / GDP"),
    ("BQ/Y", "Bequests / GDP"),
    ("(I+I_g)/Y", "Investment, private + public"),
    ("C/Y purch.", "Household consumption"),
    ("NX/Y", "Net exports"),
]


def pct(x, d=2):
    if x is None or not np.isfinite(x):
        return ""
    out = f"{100 * x:.{d}f}"
    return out[1:] if out.startswith("-") and float(out) == 0 else out


def write(name, text):
    with open(os.path.join(OUT, name), "w") as f:
        f.write(text.rstrip() + "\n")


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("|" + "---|" * len(header))
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def main(out_dir):
    tpi = safe_read_pickle(os.path.join(out_dir, "TPI", "TPI_vars.pkl"))
    ss = safe_read_pickle(os.path.join(out_dir, "SS", "SS_vars.pkl"))
    p = safe_read_pickle(os.path.join(out_dir, "model_params.pkl"))
    packaged = json.loads(
        files("ogphl").joinpath("ogphl_default_parameters.json").read_text()
    )
    os.makedirs(OUT, exist_ok=True)
    m25 = tpi_moments(tpi, 0, p)
    mss = ss_moments(ss)

    # 1. the 2025 dashboard: what each tuned setting is set to
    rows = []
    for k, (name, src, dial) in ROWS_2025.items():
        target = TRANSITION_TARGETS[k][0]
        scale = 1 if k[:2] in ("K/", "B/") else 100
        fmt = (
            (lambda x: f"{x:.3f}")
            if scale == 1
            else (
                lambda x: (
                    f"{100 * x:.3f}" if abs(x) < 0.01 else f"{100 * x:.2f}"
                )
            )
        )
        rows.append((name, fmt(m25[k]), fmt(target), src, dial or "outcome"))
    write(
        "dashboard_2025.md",
        table(
            ["Moment (% of GDP)", "Model", "Data", "Source", "Set by"], rows
        ),
    )

    # 2. untargeted 2025 checks
    rows = [
        (name, pct(m25[k]), pct(v) if v is not None else "", src)
        for k, (name, v, src) in CHECKS_2025.items()
    ]
    write(
        "checks_2025.md",
        table(["Moment, 2025 (% of GDP)", "Model", "Data", "Source"], rows),
    )

    # 3. the steady state: long-run targets, then outcomes
    rows = [
        (
            name,
            pct(mss[k]) if k != "r_gov" else pct(mss[k]),
            pct(TARGETS[k][0]),
            src,
            dial,
        )
        for k, (name, src, dial) in ROWS_SS.items()
    ]
    rows.append(
        (
            "Wealth at 75+ / 65-74, within a cohort",
            f"{wealth_rundown(ss, p):.3f}",
            f"{WEALTH_RUNDOWN[0]:.2f}",
            "NTA asset income by age",
            "chi_b",
        )
    )
    write(
        "dashboard_ss.md",
        table(
            [
                "Moment, long run (% of GDP)",
                "Model",
                "Target",
                "Source",
                "Set by",
            ],
            rows,
        ),
    )
    rows = []
    for k, name in OUTCOMES_SS:
        v = mss[k]
        if k == "K_f/K":
            rows.append((name, pct(v, 1), pct(m25["K_f/K[2025]"], 1)))
        elif k in ("K/Y", "B/Y"):
            rows.append((name, f"{v:.2f}", f"{m25[k + '[2025]']:.2f}"))
        else:
            key = k + "[2025]"
            rows.append((name, pct(v), pct(m25[key]) if key in m25 else ""))
    rows.append(
        ("Firm return on capital, r", pct(mss["r"]), pct(m25["r[2025]"]))
    )
    rows.append(
        (
            "Owners' return, r_p",
            pct(float(np.squeeze(ss["r_p"]))),
            pct(float(np.squeeze(tpi["r_p"])[0])),
        )
    )
    write(
        "outcomes_ss.md",
        table(["Outcome (% of GDP unless stated)", "Long run", "2025"], rows),
    )

    # 4. the transition path at a few dates
    def ser(key):
        return np.squeeze(tpi[key]).astype(float)

    Ym = ser("Y") + ser("cons_tax_revenue")
    years = {2025: 0, 2030: 5, 2035: 10, 2040: 15, 2050: 25, 2075: 50}
    paths = [
        (
            "Household consumption",
            (ser("C") + ser("cons_tax_revenue")) / Ym,
            1,
        ),
        (
            "Investment, private + public",
            (ser("I_total") + ser("I_g")) / Ym,
            1,
        ),
        ("Government consumption", ser("G") / Ym, 1),
        ("Old-age pensions", ser("agg_pension_outlays") / Ym, 1),
        (
            "Primary balance",
            (
                ser("total_tax_revenue")
                - ser("total_primary_government_outlays")
            )
            / Ym,
            1,
        ),
        ("Government debt", (ser("D") + ser("D_ext")) / Ym, 1),
        ("Foreign-owned share of capital", ser("K_f") / ser("K"), 1),
        ("Household wealth / GDP", ser("B") / Ym, 0),
        ("Firm return on capital, r", ser("r"), 1),
        ("Owners' return, r_p", ser("r_p"), 1),
    ]
    rows = []
    for name, s, is_pct in paths:
        vals = [s[t] for t in years.values()]
        rows.append(
            [name] + [pct(v, 1) if is_pct else f"{v:.2f}" for v in vals]
        )
    write(
        "transition.md",
        table(["% of GDP unless stated"] + [str(y) for y in years], rows),
    )

    # 5. the primary-balance path: the programme, the phase-in, the rule
    from ogphl.market_basis import TG1, fiscal_path, primary_balance_targets

    prog = fiscal_path()
    targets = primary_balance_targets()
    pb = (
        ser("total_tax_revenue") - ser("total_primary_government_outlays")
    ) / Ym
    rows = []
    for t, y in enumerate(range(2025, 2025 + TG1 + 2)):
        if y in prog.index and prog.loc[y, "kind"] in ("actual", "program"):
            stage = (
                "actual" if prog.loc[y, "kind"] == "actual" else "programme"
            )
            ng = f"{prog.loc[y, 'ng_primary_balance']:.2f}"
        elif t < TG1:
            stage, ng = "phase-in", ""
        else:
            stage, ng = "rule", ""
        target = f"{100 * targets[t]:.2f}" if t < TG1 else ""
        rows.append(
            (
                y,
                stage,
                ng,
                target,
                pct(pb[t]),
                pct(ser("G")[t] / Ym[t]),
                pct((ser("D")[t] + ser("D_ext")[t]) / Ym[t], 1),
            )
        )
    write(
        "fiscal_programme.md",
        table(
            [
                "Year",
                "Stage",
                "National primary balance",
                "Target",
                "Model primary balance",
                "Model government consumption",
                "Model debt",
            ],
            rows,
        ),
    )

    # 6. hours by age, steady state
    n_model = labor.average_labor_supply(np.asarray(ss["n"]), p.omega_SS)
    target = labor.labor_supply_target(p.E, p.S)
    rows = [
        (band, f"{th:.1f}", f"{mh:.1f}")
        for band, _, _, th, mh in labor.fit_table(target, n_model, p.E, p.S)
    ]
    write(
        "hours_fit.md",
        table(
            ["Ages", "Target, hours a week per person", "Model, long run"],
            rows,
        ),
    )

    # 7. payments abroad, 2025
    def at(key):
        return float(np.squeeze(tpi[key])[0]) if key in tpi else 0.0

    Y0 = at("Y") + at("cons_tax_revenue")
    r_f = foreign_capital_return(at("r_p"), p, 0)
    rows = [
        ("On foreign-owned private capital", pct(r_f * at("K_f") / Y0)),
        (
            "On peso government debt held abroad",
            pct(at("r_p") * at("D_f") / Y0),
        ),
        (
            "On external government debt (own rate)",
            pct(at("debt_service_ext") / Y0),
        ),
        ("**Total**", pct(m25["paid abroad/Y[2025]"])),
    ]
    if r_f != at("r_p"):
        # without the option, foreign capital and peso debt held abroad
        # earn the pooled return on all capital and market debt
        assets = at("D") + at("K")
        pooled = (at("r_p") * (assets - at("K_f")) + r_f * at("K_f")) / assets
        rows.append(
            (
                "Total if foreign capital earned the pooled return "
                f"({100 * pooled:.1f}%)",
                pct(
                    (pooled * (at("K_f") + at("D_f")) + at("debt_service_ext"))
                    / Y0
                ),
            )
        )
    rows.append(("Data: primary income paid abroad (WDI 2025)", "2.77"))
    write(
        "payments_abroad.md",
        table(["Payments abroad, 2025", "% of GDP"], rows),
    )
    # 8. revenue by instrument: data, 2025 and the long run
    revenue = [
        ("Personal income tax", "PIT/Y", "TRAIN schedule x compliance"),
        ("Social security contributions", "payroll/Y", "tau_payroll"),
        (
            "Corporate income tax (2.90) + income taxes not allocable (0.30)",
            "CIT/Y",
            "cit_rate x collections factor",
        ),
        (
            "Taxes on goods and services (VAT, excises, customs)",
            "cons tax/Y",
            "tau_c",
        ),
        ("Taxes on property held", "wealth tax/Y", "wealth tax p_wealth"),
        ("Estate and donor's taxes", "bequest tax/Y", "tau_bq"),
    ]
    rows, tot = [], [0.0, 0.0, 0.0]
    for name, k, inst in revenue:
        data = TRANSITION_TARGETS[k + "[2025]"][0]
        vals = (data, m25[k + "[2025]"], mss[k])
        tot = [a + b for a, b in zip(tot, vals)]
        d = 3 if data < 0.01 else 2
        rows.append(
            (name, pct(data, d), inst, pct(vals[1], d), pct(vals[2], d))
        )
    rows.append(
        (
            "**Total**",
            f"**{pct(tot[0])}**",
            "",
            f"**{pct(tot[1])}**",
            f"**{pct(tot[2])}**",
        )
    )
    write(
        "revenue.md",
        table(
            [
                "Revenue line, % of GDP",
                "Data, 2023",
                "Model instrument",
                "Model, 2025",
                "Model, long run",
            ],
            rows,
        ),
    )

    # 9. the parameter table of the exogenous-parameters chapter
    import ogcore.parameter_tables as pt
    from ogcore.parameters import Specifications

    spec = Specifications()
    spec.update_specifications(packaged)
    tab = pt.param_table(spec, table_format="md", path=None)
    if not isinstance(tab, str):
        # solver seeds are not calibrated parameters
        rows = [
            [str(v) for v in row]
            for row in tab.itertuples(index=False)
            if "initial\\_guess" not in str(row[0])
            and "initial_guess" not in str(row[0])
        ]
        tab = table([str(c) for c in tab.columns], rows)
    write("param_table.md", tab)
    print(f"wrote {len(os.listdir(OUT))} tables to {OUT}")


def multi_tables(out_dir):
    """The multi-industry chapter's tables (multi_*.md)."""
    from ogphl import input_output as io

    tpi = safe_read_pickle(os.path.join(out_dir, "TPI", "TPI_vars.pkl"))
    p = safe_read_pickle(os.path.join(out_dir, "model_params.pkl"))
    ov = json.loads(
        files("ogphl")
        .joinpath("ogphl_multi_industry_parameters.json")
        .read_text()
    )
    os.makedirs(OUT, exist_ok=True)
    m25 = tpi_moments(tpi, 0, p)
    s, a, c, h, f = io.table()
    na = io.national_accounts()
    goods, inds = list(io.GOODS), list(io.INDUSTRIES)

    # 2025 targets and checks, as in the single-industry chapter
    rows = []
    for k, (name, src, dial) in ROWS_2025.items():
        target = TRANSITION_TARGETS[k][0]
        if k[:2] in ("K/", "B/"):
            rows.append((name, f"{m25[k]:.3f}", f"{target:.3f}", src))
        else:
            d = 3 if abs(target) < 0.01 else 2
            rows.append((name, pct(m25[k], d), pct(target, d), src))
    write(
        "multi_dashboard_2025.md",
        table(["Moment (% of GDP)", "Model", "Data", "Source"], rows),
    )
    rows = [
        (name, pct(m25[k]), pct(v) if v is not None else "", src)
        for k, (name, v, src) in CHECKS_2025.items()
    ]
    write(
        "multi_checks_2025.md",
        table(["Not targeted (% of GDP)", "Model", "Data", "Source"], rows),
    )

    # value added by industry and first-year prices
    va = io.by_industry(s.loc[f, a].sum())
    va = va / va.sum()
    p_m = np.asarray(tpi["p_m"])[0]
    y_m = p_m * np.asarray(tpi["Y_m"])[0]
    rows = [
        (n, pct(v, 1), pct(y, 1), f"{pm:.3f}")
        for n, v, y, pm in zip(inds, va.values, y_m / y_m.sum(), p_m)
    ]
    write(
        "multi_industries.md",
        table(
            [
                "Industry",
                "Value added, table (%)",
                "Model, 2025 (%)",
                "Price, 2025",
            ],
            rows,
        ),
    )

    # settings by industry
    rows = [
        (n, f"{g:.3f}", f"{z:.3f}", pct(x, 1))
        for n, g, z, x in zip(
            inds, ov["gamma"], ov["Z"][0], ov["export_shares"]
        )
    ]
    write(
        "multi_by_industry.md",
        table(
            [
                "Industry",
                "Private capital share",
                "Productivity Z",
                "Share of exports (%)",
            ],
            rows,
        ),
    )

    # settings by good
    imp = ov["import_shares"]
    rows = [
        (g, pct(al, 1), pct(t, 1), pct(sh, 0))
        for g, al, t, sh in zip(goods, ov["alpha_c"], ov["tau_c"][0], imp)
    ]
    write(
        "multi_by_good.md",
        table(
            [
                "Good",
                "Budget share (%)",
                "Consumption tax (%)",
                "Imported share (%)",
            ],
            rows,
        ),
    )

    # what each good, government consumption, infrastructure and private
    # capital buy from each industry (value added, rows sum to one)
    al = np.asarray(ov["alpha_c"])
    k_units = float(np.prod(al ** (-al)))
    io_m = np.asarray(ov["io_matrix"])
    names = goods + [
        "Government consumption",
        "Public infrastructure",
        "Private capital",
    ]
    rows = []
    for i, (n, row) in enumerate(zip(names, io_m)):
        row = row * k_units if i < len(goods) else row
        share = "" if i < len(goods) else pct(imp[i], 0)
        rows.append([n] + [pct(x, 1) for x in row] + [share])
    write(
        "multi_io.md",
        table(["Value added from (%)"] + inds + ["Imported (%)"], rows),
    )

    # electricity sales in the 2025 table
    hh = float(s.loc["celec", h].sum())
    ind_users = io.INDUSTRIAL_ELECTRICITY_USERS
    other = [x for x in a if x not in ind_users]
    services = float(s.loc["celec", other].sum() + s.loc["celec", "gov"])
    rows = [
        ("Households (VAT included)", f"{hh:,.0f}", pct(hh / na["PFCE"], 2)),
        (
            "Mining, manufacturing, construction, utilities",
            f"{float(s.loc['celec', ind_users].sum()):,.0f}",
            "",
        ),
        (
            "Agriculture, services and government",
            f"{services:,.0f}",
            "",
        ),
        ("Exports", f"{float(s.loc['celec', 'row']):,.0f}", ""),
    ]
    write(
        "multi_electricity.md",
        table(
            [
                "Electricity bought by",
                "₱ billion, 2025",
                "Share of household consumption (%)",
            ],
            rows,
        ),
    )
    print(f"wrote the multi-industry tables to {OUT}")


if __name__ == "__main__":
    if sys.argv[1] == "--multi":
        multi_tables(sys.argv[2])
    else:
        main(sys.argv[1])
