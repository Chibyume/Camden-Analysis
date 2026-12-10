"""Build the GitHub brief, browser dashboard and portable Tableau workbook offline."""

import argparse
import csv
import io
import json
import sqlite3
import zipfile
from collections import defaultdict
from html import escape
from pathlib import Path

from plot_snapshot import ALPHA, ROOT, ZCTAS, compare_areas, read_snapshot

DEFAULT_PAIR = "08102 → 08104"
SOURCE = "https://api.census.gov/data/2022/acs/acs5/groups/B22003.html"


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def outreach_rows():
    """Join on a five-character ZCTA and keep person and household fields distinct."""
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    try:
        for table, path in [
            ("area_estimates", ROOT / "acs_2022_snapshot.csv"),
            ("snap_households", ROOT / "data/snap_households_2022.csv"),
        ]:
            rows = read_csv(path)
            if sorted(row["zcta"] for row in rows) != ZCTAS:
                raise ValueError(f"Expected exactly one row for each study area in {path.name}")
            numeric = [key for key in rows[0] if key != "zcta"]
            columns = ", ".join(f"{key} INTEGER NOT NULL CHECK ({key} >= 0)" for key in numeric)
            db.execute(f"CREATE TABLE {table} (zcta TEXT PRIMARY KEY, {columns})")
            placeholders = ", ".join("?" for _ in rows[0])
            db.executemany(f"INSERT INTO {table} VALUES ({placeholders})", [
                [r["zcta"], *(int(r[c]) for c in numeric)] for r in rows
            ])
        return [dict(row) for row in db.execute((ROOT / "sql/outreach_review.sql").read_text())]
    finally:
        db.close()


def fmt(value, margin, kind):
    if kind == "Income":
        return f"${value:,.0f} ± ${margin:,.0f}"
    if kind == "Poverty":
        return f"{value:.1f}% ± {margin:.1f} pp"
    return f"{value:,} ± {margin:,}"


def gap(value, indicator):
    sign = "+" if value >= 0 else "−"
    return sign + (f"${abs(value):,.0f}" if indicator == "Income" else f"{abs(value):.1f} pp")


def comparison_rows(snapshot):
    records = []
    for indicator, a, b, difference, p, adjusted in sorted(compare_areas(snapshot), key=lambda t: (t[1], t[2], t[0])):
        status = "Supported" if adjusted < ALPHA else "Inconclusive"
        records.append({
            "Area pair": f"{a} → {b}",
            "Indicator": "Median income" if indicator == "Income" else "Poverty rate",
            "Difference": difference, "Raw p": p, "Holm p": adjusted, "Conclusion": status,
            "Finding": f"{gap(difference, indicator)}  ·  {status}",
        })
    return records


def csv_text(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    # Platform math libraries can differ in the last binary digit. Report 12
    # significant digits in exported CSVs. All statistical tests run before this.
    for row in rows:
        writer.writerow({k: format(v, ".12g") if isinstance(v, float) else v for k,v in row.items()})
    return out.getvalue()


def estimates(snapshot, outreach):
    for row in outreach:
        area = row["zcta"]
        record = {"Area": f"ZCTA {area}"}
        for kind, prefix, field, value, margin in [
            ("Income", "Income", "Median income", snapshot["Income"][area].value, snapshot["Income"][area].margin),
            ("Poverty", "Poverty", "Poverty rate", snapshot["Poverty"][area].value, snapshot["Poverty"][area].margin),
            ("Count", "Nonreceipt", "Households reporting no SNAP below poverty",
             row["below_poverty_without_snap"], row["below_poverty_without_snap_moe"]),
        ]:
            record.update({field: value, prefix+" margin": margin, prefix+" lower bound": value-margin,
                           prefix+" interval width": 2*margin, prefix+" label": fmt(value, margin, kind)})
        yield record


def chart(snapshot, kind, number):
    income = kind == "Income"
    title = "Median household income" if income else "Population below poverty"
    unit = "2022 dollars" if income else "Percent of people with determined poverty status"
    scale = 120_000 if income else 60
    def x(value):
        return round(54 + 246 * value / scale, 4)
    marks = []
    for i in range(5):
        value = scale * i / 4
        tick = (f"${value/1000:.0f}k" if value else "$0") if income else f"{value:.0f}%"
        marks.append(f'<path d="M{x(value)} 15v162" stroke="#dbe2db"/><text x="{x(value)}" y="198" text-anchor="middle" class="axis">{tick}</text>')
    for i, (area, est) in enumerate(snapshot[kind].items()):
        y = 30 + 33*i
        left, mid, right = (x(v) for v in [est.value-est.margin, est.value, est.value+est.margin])
        color = "#8d512f" if area == "08106" else "#236b6e"
        label = fmt(est.value, est.margin, kind)
        marks.append(f'<g><title>{area}, {label}</title><text class="z" x="0" y="{y+4}">{area}</text>'
                     f'<path d="M{left} {y}H{right} M{left} {y-4}v8 M{right} {y-4}v8" stroke="{color}" fill="none" stroke-width="2"/>'
                     f'<circle cx="{mid}" cy="{y}" r="4.7" fill="{color}"/><text class="val" x="466" y="{y+4}" text-anchor="end">{label}</text></g>')
    alt = ". ".join(area+", "+fmt(e.value,e.margin,kind) for area,e in snapshot[kind].items())
    return (f'<article class="card"><p class="over">0{number} / Area estimates</p><h2>{title}</h2><p class="units">{unit}</p>'
            f'<svg class="chart" viewBox="0 0 470 214" role="img" aria-label="{title}. {alt}">{"".join(marks)}</svg>'
            '<p class="caption">Dots show estimates. Whiskers span the 90% confidence interval.</p></article>')


def build(destination):
    destination.mkdir(parents=True, exist_ok=True)
    snap, outreach = read_snapshot(), outreach_rows()
    pairs = comparison_rows(snap)
    grouped = defaultdict(list)
    for row in pairs:
        q = row["Holm p"]
        grouped[row["Area pair"]].append({
            "indicator": row["Indicator"], "gap": row["Finding"].split("  ·  ")[0],
            "status": row["Conclusion"], "p": "Adjusted p < 0.001" if q < 0.001 else f"Adjusted p = {q:.3f}",
        })
    cells = {r["zcta"]: [fmt(r[key],r[key+"_moe"],"Count") for key in
                          ("below_poverty_with_snap","below_poverty_without_snap")] for r in outreach}
    tokens = {"@@SIGNAL04@@": cells["08104"][1], "@@SIGNAL02@@": cells["08102"][1]}
    html = (ROOT / "templates/dashboard.html").read_text()
    table = ("<table><thead><tr><th scope='col'>ZCTA</th><th scope='col'>Received SNAP</th>"
             "<th scope='col'>Reported no SNAP</th></tr></thead><tbody>"+ "".join(
                 f"<tr><th scope='row'>{area}</th><td>{yes}</td><td>{no}</td></tr>"
                 for area,(yes,no) in cells.items())+"</tbody></table>")
    default = "".join('<div class="result"><span>{indicator}</span><strong>{gap}</strong><b>{status}</b><small>{p}</small></div>'.format(
        **{k:escape(v) for k,v in item.items()}) for item in grouped[DEFAULT_PAIR])
    for key, value in {**tokens, "@@CHARTS@@": chart(snap,"Income",1)+chart(snap,"Poverty",2),
                       "@@HOUSEHOLDS@@": table, "@@DEFAULT@@": default, "@@DATA@@": json.dumps(grouped, ensure_ascii=False),
                       "@@OPTIONS@@": "".join(f'<option{" selected" if k==DEFAULT_PAIR else ""}>{k}</option>' for k in grouped)}.items():
        html = html.replace(key, value)
    (destination/"dashboard.html").write_text(html, encoding="utf-8")
    with zipfile.ZipFile(destination/"Camden-Dashboard.zip", "w") as archive:
        archive.writestr(zipfile.ZipInfo("dashboard.html"), html.encode("utf-8"), compress_type=zipfile.ZIP_STORED)
    brief = ["# Camden outreach evidence", "",
             "The 2018–2022 ACS estimated how many households below poverty reported receiving SNAP in the previous 12 months. Each entry is a household count with its published 90% margin of error.", "",
             "| ZCTA | Received SNAP | Reported no SNAP |", "| --- | ---: | ---: |"]
    brief += [f"| {k} | {a} | {b} |" for k,(a,b) in cells.items()]
    brief += ["", f"[Census table B22003 and variable labels]({SOURCE}) · [Download the input](../data/snap_households_2022.csv)", "",
              "08104 is a sensible first place to request local service records. The nonreceipt count is descriptive. A current eligibility estimate, administrative enrollment and partner coverage are needed before assigning staff.", "",
              "## Compare two areas", "", "Expand a pair to see the second area minus the first. The two-sided tests use unrounded data. Holm-adjusted p-values below 0.10 are considered supported across the 20 income and poverty comparisons. The descriptive SNAP counts are separate.", ""]
    for key,items in grouped.items():
        brief.extend(["<details>",f"<summary>{key}</summary>","","| Indicator | Estimated gap | Conclusion | Adjusted p |","| --- | ---: | --- | ---: |"])
        brief.extend(f'| {r["indicator"]} | {r["gap"]} | {r["status"]} | {r["p"].replace("Adjusted p ", "").removeprefix("= ")} |' for r in items)
        brief.extend(["","</details>",""])
    (destination/"evidence.md").write_text("\n".join(brief), encoding="utf-8")
    per_pair = csv_text(pairs)
    (destination/"comparisons.csv").write_text(per_pair, encoding="utf-8")
    (destination/"outreach.csv").write_text(csv_text(outreach), encoding="utf-8")
    workbook = (ROOT/"templates/Camden Outreach.twb").read_text()
    for key, value in tokens.items():
        workbook = workbook.replace(key,value)
    with zipfile.ZipFile(destination/"Camden-Outreach.twbx", "w") as archive:
        for name, content in [("Camden Outreach.twb", workbook), ("Data/estimates.csv", csv_text(list(estimates(snap,outreach)))),
                              ("Data/comparisons.csv", per_pair)]:
            # Use a fixed timestamp so a second build is byte-for-byte comparable.
            archive.writestr(zipfile.ZipInfo(name), content.encode("utf-8"), compress_type=zipfile.ZIP_STORED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT/"reports")
    build(parser.parse_args().output_dir)
