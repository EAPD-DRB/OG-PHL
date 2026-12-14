"""
Fetch employment by status in employment and industry from ILOSTAT.

The ratio of self-employed (employers and own-account workers) to employees
in each industry splits the self-employed's mixed income between labour and
capital in the capital shares by industry (ogphl/factor_shares.py).

Usage:
    python scripts/fetch_ilo_status_by_industry.py [year]
Writes:
    ogphl/data/ilo_status_by_industry_PHL_<year>.csv (default 2025)

Source: ILOSTAT SDMX API, https://sdmx.ilo.org, series EMP_TEMP_SEX_STE_ECO_NB
        (employment by sex, status in employment and economic activity,
        thousands, from the Labour Force Survey), both sexes, ICSE-93 status
        by ISIC Rev. 4 section.
"""

import csv
import io
import os
import sys
import urllib.request

SDMX = (
    "https://sdmx.ilo.org/rest/data/ILO,DF_EMP_TEMP_SEX_STE_ECO_NB,1.0/"
    "PHL.A..SEX_T..?startPeriod={y}&endPeriod={y}&format=csvfile"
)
OUT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "ogphl", "data"
)


def main(year="2025"):
    req = urllib.request.Request(
        SDMX.format(y=year), headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        rows = list(csv.DictReader(io.StringIO(r.read().decode("utf-8"))))
    out = [
        (r["TIME_PERIOD"], r["SEX"], r["STE"], r["ECO"], r["OBS_VALUE"])
        for r in rows
        if r["STE"].startswith("STE_ICSE93_")
        and r["ECO"].startswith("ECO_ISIC4_")
    ]
    path = os.path.join(OUT, f"ilo_status_by_industry_PHL_{year}.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["time", "sex", "classif1", "classif2", "obs_value"])
        w.writerows(sorted(out, key=lambda x: (x[3], x[2])))
    print(f"wrote {path} ({len(out)} rows)")


if __name__ == "__main__":
    main(*sys.argv[1:])
