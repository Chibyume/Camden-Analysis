"""Render the five-area 2022 Census snapshot using the checked-in CSV."""

import csv
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parent
ZCTAS = ["08102", "08103", "08104", "08105", "08106"]


def read_snapshot():
    with (ROOT / "camden_data.csv").open(newline="") as dataset:
        rows = sorted(
            (row for row in csv.DictReader(dataset) if row["year"] == "2022"),
            key=lambda row: row["zip_code"],
        )

    if [row["zip_code"] for row in rows] != ZCTAS:
        raise ValueError("Expected one 2022 record for each of the five ZCTAs.")

    income = [int(row["median_income"]) for row in rows]
    poverty = [float(row["poverty_rate"]) for row in rows]
    if any(value <= 0 for value in income) or any(
        not math.isfinite(value) or not 0 <= value <= 100 for value in poverty
    ):
        raise ValueError("The income or poverty estimates fall outside expected ranges.")

    return income, poverty


def render_snapshot():
    income, poverty = read_snapshot()
    paper = "#fafaf8"
    ink = "#1b2530"
    slate = "#52636d"
    colors = ["#275d6b"] * 4 + ["#9a4f2d"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True, facecolor=paper)
    fig.subplots_adjust(left=0.13, right=0.96, top=0.71, bottom=0.23, wspace=0.30)
    fig.text(0.05, 0.89, "Income and poverty in five Camden County areas",
             fontsize=21, fontweight="bold", color=ink)
    fig.text(0.05, 0.82, "2022 American Community Survey 5-year estimates",
             fontsize=11, color=slate)

    panels = [
        (axes[0], income, "Median household income", 113_000, range(0, 100_001, 25_000),
         lambda value: f"${value:,.0f}", lambda value: f"${value / 1000:.0f}k"),
        (axes[1], poverty, "Population below the poverty level", 50, range(0, 51, 10),
         lambda value: f"{value:.1f}%", lambda value: f"{value:.0f}%"),
    ]

    for ax, values, title, limit, ticks, label_value, label_tick in panels:
        ax.set_facecolor(paper)
        bars = ax.barh(ZCTAS, values, color=colors, height=0.54)
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=ink, pad=11)
        ax.set_xlim(0, limit)
        ax.set_xticks(list(ticks))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _, formatter=label_tick: formatter(value)))
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#dfe3e2", linewidth=0.8)
        ax.tick_params(length=0, labelsize=9, colors=slate, pad=5)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.bar_label(bars, labels=[label_value(value) for value in values],
                     padding=5, color=ink, fontsize=9)

    axes[0].invert_yaxis()
    fig.text(0.05, 0.09,
             "Geography: Census ZIP Code Tabulation Areas. Estimates are shown without margins of error.",
             fontsize=9, color=slate)
    fig.savefig(ROOT / "camden-snapshot.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    render_snapshot()
