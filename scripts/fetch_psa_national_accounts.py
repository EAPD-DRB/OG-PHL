"""
Fetch the national accounts the multi-industry table is brought up to.

The 2023 social accounting matrix gives the economy's structure; its totals
are brought to the model's start year from the Philippine Statistics
Authority's national accounts (ogphl/input_output.py): gross value added by
industry at the finest detail PSA publishes (crops, divisions of
manufacturing, electricity apart from water and waste), and GDP by expenditure,
both at current prices.

Usage:
    python scripts/fetch_psa_national_accounts.py
Writes:
    ogphl/data/psa_gva_by_industry.csv  (year, table, industry, PHP million)
    ogphl/data/psa_gdp_by_expenditure.csv  (year, item, PHP million)

Source: PSA OpenStat, national accounts, annual, at current prices
        (https://openstat.psa.gov.ph), tables 0382B5BAFA1 to 0902B5BOSA1 and
        0052B5BPRA1 (gross value added by industry) and 0012B5BEXA1 (GDP by
        expenditure).
"""

import csv
import io
import json
import os
import urllib.request

API = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2B/NA/AN/"
YEARS = ["2023", "2024", "2025"]
# folder/table of gross value added by detailed industry, current prices
GVA_TABLES = [
    "8AFF/0382B5BAFA1",
    "9MAQ/0422B5BMQA1",
    "10MFG/0462B5BMFA1",
    "11ESWW/0502B5BEWA1",
    "12CNS/0542B5BCNA1",
    "13TRD/0582B5BTRA1",
    "14TAS/0622B5BTSA1",
    "15AFSA/0662B5BFSA1",
    "16IAC/0702B5BICA1",
    "17FIA/0742B5BFIA1",
    "18REOD/0782B5BREA1",
    "19EDUC/0822B5BEDA1",
    "20HHSW/0862B5BHHA1",
    "21OSER/0902B5BOSA1",
    # professional and business services, and public administration, have
    # no finer table: their totals come from the summary by industry
    "1SUM/0052B5BPRA1",
]
EXPENDITURE = "1SUM/0012B5BEXA1"
OUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "ogphl", "data"
)


def _get(url, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        url,
        data=data,
        # OpenStat refuses Python's default user agent
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8-sig")


def table(path):
    """Rows (item, year, PHP million) of one table at current prices."""
    meta = json.loads(_get(API + path + ".px"))
    query = []
    for v in meta["variables"]:
        texts = dict(zip(v["valueTexts"], v["values"]))
        if v["code"] == "Year":
            keep = [texts[y] for y in YEARS if y in texts]
        elif v["code"] == "Type of Valuation":
            keep = [texts["At Current Prices"]]
        else:
            keep = v["values"]
        query.append(
            {
                "code": v["code"],
                "selection": {"filter": "item", "values": keep},
            }
        )
    text = _get(
        API + path + ".px", {"query": query, "response": {"format": "csv"}}
    )
    rows = list(csv.reader(io.StringIO(text)))
    head = rows[0]
    out = []
    for r in rows[1:]:
        item = r[0].strip(' ."')
        for h, v in zip(head[1:], r[1:]):
            year = h.split()[-1]
            if v not in ("", "..", "-"):
                out.append((item, year, float(v)))
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    with open(
        os.path.join(OUT, "psa_gva_by_industry.csv"), "w", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "table", "industry", "php_million"])
        for path in GVA_TABLES:
            for item, year, v in table(path):
                w.writerow([year, path.split("/")[1], item, v])
    with open(
        os.path.join(OUT, "psa_gdp_by_expenditure.csv"), "w", newline=""
    ) as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["year", "item", "php_million"])
        for item, year, v in table(EXPENDITURE):
            w.writerow([year, item, v])
    print("wrote psa_gva_by_industry.csv and psa_gdp_by_expenditure.csv")


if __name__ == "__main__":
    main()
