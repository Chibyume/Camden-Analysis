import csv
import io
import json
import math
import re
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from build_portfolio import ROOT, build, outreach_rows
from plot_snapshot import ALPHA, ZCTAS, compare_areas, read_snapshot
from tools.verify_census import verify_table


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = read_snapshot()
        self.comparisons = list(compare_areas(self.snapshot))

    def test_census_proportion_margin_and_scale(self):
        e = self.snapshot["Poverty"]["08102"]
        self.assertAlmostEqual(40.4183006536, e.value)
        self.assertAlmostEqual(math.sqrt(759**2-(3092/7650*841)**2)/7650*100, e.margin)

    def test_holm_family_and_direction(self):
        self.assertEqual(len(self.comparisons), 20)
        self.assertEqual(len({row[:3] for row in self.comparisons}), 20)
        supported = {r[:3] for r in self.comparisons if r[5] < ALPHA}
        expected = {(ind, a, "08106") for ind in self.snapshot for a in ZCTAS[:-1]}
        self.assertEqual(supported, expected | {("Income", "08102", "08105")})
        for i, (ind, a, b, delta, raw, adjusted) in enumerate(self.comparisons):
            self.assertAlmostEqual(self.snapshot[ind][b].value - self.snapshot[ind][a].value, delta)
            self.assertGreaterEqual(adjusted, raw)
            self.assertAlmostEqual(adjusted, min(1, max((20-j)*r[4] for j,r in enumerate(self.comparisons[:i+1]))))

    def test_household_and_person_units(self):
        rows = outreach_rows()
        self.assertEqual([r["zcta"] for r in rows], ZCTAS)
        for r in rows:
            self.assertLessEqual(r["below_poverty_with_snap"] + r["below_poverty_without_snap"], r["all_households"])
            self.assertAlmostEqual(r["poverty_rate_pct"], self.snapshot["Poverty"][r["zcta"]].value)
        r = rows[2]
        self.assertEqual((r["people_below_poverty"], r["below_poverty_without_snap"], r["below_poverty_without_snap_moe"]), (7589, 1397, 375))

    def test_source_check_rejects_bad_values_and_missing_areas(self):
        header = "GEO_ID|B19013_E001|B19013_M001\n"
        lines = [f"860Z200US{a}|{e.value}|{e.margin}\n" for a,e in self.snapshot["Income"].items()]
        self.assertEqual(verify_table(iter([header, *lines]), "B19013"), 10)
        with self.assertRaises(ValueError): verify_table(iter([header, *lines[1:]]), "B19013")
        with self.assertRaises(ValueError): verify_table(iter([header, *lines, lines[0]]), "B19013")
        with self.assertRaises(ValueError): verify_table(iter([header, lines[0].replace("30679","1"), *lines[1:]]), "B19013")

    def test_published_outputs_rebuild_and_all_pairs_are_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory)
            build(dest)
            for file in dest.iterdir():
                self.assertEqual(file.read_bytes(), (ROOT/"reports"/file.name).read_bytes(), file.name)
            html = (dest/"dashboard.html").read_text()
            with zipfile.ZipFile(dest/"Camden-Dashboard.zip") as download:
                self.assertEqual(download.read("dashboard.html").decode(), html)
            data = json.loads(re.search(r'<script id="comparisons" type="application/json">(.*?)</script>', html).group(1))
            self.assertEqual(len(data), 10)
            self.assertEqual(sum(len(items) for items in data.values()), 20)
            self.assertTrue(all(r["status"] == "Inconclusive" for r in data["08102 → 08104"]))
            self.assertIn("1,397 ± 375", html)
            self.assertNotIn("@@", html)
            self.assertEqual((dest/"evidence.md").read_text().count("<details>"), 10)

    def test_packaged_workbook_fields_and_local_connections(self):
        with zipfile.ZipFile(ROOT/"reports/Camden-Outreach.twbx") as book:
            self.assertIsNone(book.testzip())
            xml = book.read("Camden Outreach.twb")
            self.assertNotIn(b"@@", xml)
            self.assertNotIn(b"snowflake", xml.lower())
            root = ElementTree.fromstring(xml)
            self.assertEqual(len(root.findall("worksheets/worksheet")), 4)
            for ds in root.findall("datasources/datasource"):
                con = ds.find(".//named-connection/connection")
                self.assertEqual(con.get("class"), "textscan")
                source = con.get("directory")+"/"+con.get("filename")
                rows = list(csv.reader(io.StringIO(book.read(source).decode())))
                fields = [c.get("name") for c in ds.findall("connection/relation/columns/column")]
                self.assertEqual(rows[0], fields)
                self.assertEqual(len(rows)-1, 5 if source.endswith("estimates.csv") else 20)
            for row in root.findall("worksheets/worksheet/table"):
                deps = row.find("view/datasource-dependencies")
                instances = {c.get("name") for c in deps.findall("column-instance")}
                source = root.find(f"datasources/datasource[@name='{deps.get('datasource')}']")
                columns = {c.get("name") for c in source.findall("column")}
                self.assertTrue({c.get("column") for c in deps.findall("column-instance")} <= columns)
                refs = [row.findtext("rows"), row.findtext("cols")] + [c.get("column") for c in row.find(".//encodings")]
                self.assertTrue(all(v.split("].",1)[1] in instances for v in refs))


if __name__ == "__main__":
    unittest.main()
