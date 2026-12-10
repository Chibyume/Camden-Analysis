"""Verify both committed five-row inputs against the 2022 Census bulk files."""

import argparse
import csv
import io
from itertools import chain
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData"
AREAS = {f"860Z200US0810{i}": f"0810{i}" for i in range(2, 7)}
TABLES = {
    "B19013": ("acs_2022_snapshot.csv", {"001": "median_income"}),
    "B17001": ("acs_2022_snapshot.csv", {"001": "poverty_population", "002": "below_poverty"}),
    "B22003": ("data/snap_households_2022.csv", {
        "001": "all_households", "003": "below_poverty_with_snap", "006": "below_poverty_without_snap",
    }),
}


def verify_table(source, table):
    relative, fields = TABLES[table]
    with (ROOT / relative).open() as file:
        frozen = {row["zcta"]: row for row in csv.DictReader(file)}
    seen = set()
    header = next(source)
    target_lines = (line for line in source if line.startswith("860Z200US0810"))
    for row in csv.DictReader(chain([header], target_lines), delimiter="|"):
        code = AREAS.get(row["GEO_ID"])
        if code is None:
            continue
        if code in seen:
            raise ValueError(f"{table} has duplicate records for {code}")
        for number, column in fields.items():
            for prefix, suffix in [("E", ""), ("M", "_moe")]:
                key = f"{table}_{prefix}{number}"
                if int(row[key]) != int(frozen[code][column+suffix]):
                    raise ValueError(f"{table}: mismatch in {key} for {code}")
        seen.add(code)
    if seen != set(AREAS.values()):
        raise ValueError(f"{table}: missing expected geographies")
    return len(seen)*len(fields)*2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Read downloaded .dat files from this directory.")
    args = parser.parse_args()
    for table in TABLES:
        name = f"acsdt5y2022-{table.lower()}.dat"
        if args.source_dir:
            with (args.source_dir / name).open(encoding="utf-8-sig") as stream:
                n = verify_table(stream, table)
        else:
            with urlopen(f"{BASE}/{name}", timeout=90) as response, io.TextIOWrapper(response, encoding="utf-8-sig") as stream:
                n = verify_table(stream, table)
        print(f"{table} matched all {n} published estimates and margins.")
