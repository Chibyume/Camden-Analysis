"""Plot the 2022 ACS snapshot or print its pairwise comparison results."""

import argparse
import csv
from dataclasses import dataclass
from itertools import combinations
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ZCTAS = ["08102", "08103", "08104", "08105", "08106"]
ACS_CRITICAL_VALUE = 1.645
ALPHA = 0.10


@dataclass(frozen=True)
class Estimate:
    value: float
    margin: float


def read_snapshot():
    with (ROOT / "acs_2022_snapshot.csv").open(newline="") as dataset:
        rows = sorted(csv.DictReader(dataset), key=lambda row: row["zcta"])

    if [row["zcta"] for row in rows] != ZCTAS:
        raise ValueError("Expected one 2022 record for each of the five ZCTAs.")

    income = {}
    poverty = {}
    for row in rows:
        zcta = row["zcta"]
        median, income_moe, total, total_moe, below, below_moe = (
            int(row[field])
            for field in (
                "median_income", "median_income_moe", "poverty_population",
                "poverty_population_moe", "below_poverty", "below_poverty_moe",
            )
        )
        if min(median, total, income_moe, total_moe, below_moe) <= 0 or not 0 <= below <= total:
            raise ValueError(f"Invalid ACS estimate or margin for ZCTA {zcta}.")

        share = below / total
        variance_term = below_moe**2 - (share * total_moe)**2
        if variance_term < 0:
            variance_term = below_moe**2 + (share * total_moe)**2
        income[zcta] = Estimate(median, income_moe)
        poverty[zcta] = Estimate(share * 100, math.sqrt(variance_term) / total * 100)

    return {"Income": income, "Poverty": poverty}


def compare_areas(snapshot):
    """Return two-sided z-tests with Holm-adjusted p-values over both indicators."""
    tests = []
    for indicator, estimates in snapshot.items():
        for first, second in combinations(estimates, 2):
            left, right = estimates[first], estimates[second]
            difference = right.value - left.value
            standard_error = math.hypot(left.margin, right.margin) / ACS_CRITICAL_VALUE
            p_value = math.erfc(abs(difference / standard_error) / math.sqrt(2))
            tests.append((p_value, indicator, first, second, difference))

    adjusted = 0.0
    for index, (p_value, indicator, first, second, difference) in enumerate(sorted(tests)):
        adjusted = max(adjusted, min(1.0, (len(tests) - index) * p_value))
        yield indicator, first, second, difference, p_value, adjusted


def print_comparisons(snapshot):
    print("Indicator | First ZCTA | Second ZCTA | Second minus first | p | Holm p | Supported")
    for indicator, first, second, difference, p_value, adjusted in compare_areas(snapshot):
        delta = f"{difference:+,.0f} USD" if indicator == "Income" else f"{difference:+.2f} pp"
        supported = "Yes" if adjusted < ALPHA else "Inconclusive"
        print(f"{indicator} | {first} | {second} | {delta} | {p_value:.4g} | {adjusted:.4g} | {supported}")


def render_snapshot(snapshot):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    paper = "#fafaf8"
    ink = "#1b2530"
    slate = "#52636d"
    colors = ["#275d6b"] * 4 + ["#9a4f2d"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, facecolor=paper)
    fig.subplots_adjust(left=0.11, right=0.97, top=0.70, bottom=0.24, wspace=0.20)
    fig.text(0.05, 0.89, "Income and poverty in five Camden County areas",
             fontsize=21, fontweight="bold", color=ink)
    fig.text(0.05, 0.82, "2018–2022 American Community Survey  ·  90% confidence intervals",
             fontsize=11, color=slate)

    panels = [
        (axes[0], snapshot["Income"], "Median household income", 150_000,
         range(0, 125_001, 25_000),
         lambda value, margin: f"${value:,.0f} ± ${margin:,.0f}",
         lambda value, _: f"${value / 1000:.0f}k"),
        (axes[1], snapshot["Poverty"], "Population below the poverty level", 69,
         range(0, 61, 10),
         lambda value, margin: f"{value:.1f}% ± {margin:.1f} pp",
         lambda value, _: f"{value:.0f}%"),
    ]

    for ax, estimates, title, limit, ticks, label_estimate, label_tick in panels:
        ax.set_facecolor(paper)
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=ink, pad=12)
        ax.set_xlim(0, limit)
        ax.set_xticks(list(ticks))
        ax.xaxis.set_major_formatter(FuncFormatter(label_tick))
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dfe3e2", linewidth=0.8)
        ax.tick_params(length=0, labelsize=9, colors=slate, pad=5)
        for spine in ax.spines.values():
            spine.set_visible(False)

        for index, (zcta, color) in enumerate(zip(ZCTAS, colors)):
            value, margin = estimates[zcta].value, estimates[zcta].margin
            ax.errorbar(value, index, xerr=margin, fmt="o", color=color,
                        elinewidth=1.8, markersize=6, capsize=4)
            ax.annotate(label_estimate(value, margin), (value + margin, index),
                        xytext=(8, 0), textcoords="offset points", va="center",
                        color=ink, fontsize=9, parse_math=False)

    axes[0].set_yticks(range(len(ZCTAS)), labels=ZCTAS)
    axes[0].set_ylim(len(ZCTAS) - 0.5, -0.5)
    fig.text(0.05, 0.10,
             "Whiskers show each estimate’s 90% margin of error. Poverty margins are approximated from published counts.",
             fontsize=9, color=slate)
    fig.text(0.05, 0.06,
             "Geography: Census ZIP Code Tabulation Areas.  ·  pp = percentage points",
             fontsize=9, color=slate)
    fig.savefig(ROOT / "camden-snapshot.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparisons", action="store_true", help="print all 20 pairwise tests")
    args = parser.parse_args()
    snapshot = read_snapshot()
    if args.comparisons:
        print_comparisons(snapshot)
    else:
        render_snapshot(snapshot)
