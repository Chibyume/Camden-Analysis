# Camden County income, poverty and SNAP outreach

I grew up in Camden, New Jersey, and wanted to know how much economic conditions varied across nearby communities. I used Census data for five ZIP Code Tabulation Areas (ZCTAs) to answer a practical question. **If a nonprofit had one extra benefits navigator shift, where should it investigate first?**

**I’d start the service review in 08104 and use 08102 as a comparison.** In the 2018–2022 American Community Survey, the estimated poverty rates were too uncertain to rank those two areas. A separate household measure gives the team a reason to look at 08104 first. An estimated **1,397 ± 375 households** below poverty there reported no SNAP receipt in the prior 12 months, compared with **537 ± 181** in 08102. These are historical survey estimates with 90% margins of error. Choosing a shift location still requires current local enrollment and service records.

**[Explore the evidence on GitHub](reports/evidence.md)** · **[Download the interactive dashboard](https://github.com/Chibyume/Camden-Analysis/raw/refs/heads/main/reports/Camden-Dashboard.zip)** · **[Download the editable Tableau workbook](https://github.com/Chibyume/Camden-Analysis/raw/refs/heads/main/reports/Camden-Outreach.twbx)**

The evidence page opens directly on GitHub. For the dashboard, unzip the download and open `dashboard.html` in a browser. The Tableau workbook includes its data. Neither needs Snowflake or a Census API key.

![Median household income and poverty rates for five Camden County ZCTAs in 2018–2022, with 90% confidence intervals. 08106 has the highest estimated median income and the lowest estimated poverty rate.](camden-snapshot.png)

## What the five areas show

| ZCTA | Median household income | People below poverty (%) | Households below poverty reporting no SNAP |
| --- | ---: | ---: | ---: |
| 08102 | $30,679 ± $3,695 | 40.4% ± 8.9 pp | 537 ± 181 |
| 08103 | $34,434 ± $9,472 | 30.7% ± 6.1 pp | 595 ± 205 |
| 08104 | $32,637 ± $6,201 | 35.2% ± 4.9 pp | 1,397 ± 375 |
| 08105 | $41,742 ± $5,086 | 26.4% ± 3.8 pp | 605 ± 232 |
| 08106 | $93,670 ± $10,999 | 3.5% ± 1.5 pp | 97 ± 41 |

All margins are at 90% confidence. Income is in 2022 dollars. Poverty margins are in percentage points (pp). SNAP figures count households. [Data dictionary and Census variables](data/README.md)

- **08106 stood apart on both income and poverty.** Its median household income was an estimated $62,991 higher than 08102 and its poverty rate 36.9 percentage points lower. All eight comparisons between 08106 and the other four areas held up after adjustment.
- **08105 versus 08102 illustrates why uncertainty matters.** The estimated income difference of $11,063 was supported (adjusted p = 0.046). The estimated poverty difference of 14.0 percentage points was inconclusive (adjusted p = 0.190).
- **Nine of the 20 income and poverty comparisons were supported.** The other eleven leave the ordering uncertain. The SNAP counts are descriptive evidence and are outside this family of tests. [All comparisons and adjusted p-values](reports/comparisons.csv)

## How a nonprofit could use this

08102 had the higher estimated poverty rate of the two areas under review. Yet the estimated number of people below poverty was about **7,600 in 08104** compared with **3,100 in 08102**. Looking at rates, people and household survey responses together helps avoid overlooking a larger community. Poverty alone cannot establish SNAP eligibility, and an ACS response cannot establish current enrollment.

| Before assigning staff | What I would check | How it changes the decision |
| --- | --- | --- |
| Are households being missed? | Compare estimated eligible households with **active SNAP households** for the same geography and period. Refresh the ACS figures. New Jersey publishes county program statistics. Request aggregate local counts and confirm how postal ZIPs map to ZCTAs. [NJ program statistics](https://www.nj.gov/humanservices/dfd/news/reports/cps.shtml) | If the available counts cover different areas, dates or populations, leave the local participation gap unknown. |
| Where are households already getting help? | Ask partners for distinct households screened by **home area**, plus staffing hours, sites and appointment waits. Someone living in 08104 may visit a site in 08102. | If few potentially eligible households reach screening, test a shift at a trusted neighborhood site. |
| What happens after screening? | Follow the same group through referrals, applications started, completed submissions, pending decisions and approvals. Ask about documentation and language barriers. | If applicants reach screening but stall at submission, use the shift for application assistance. |

**Pilot measure.** Compare completed applications per navigator hour against comparable shifts, then follow the same households long enough to count enrollments. Check service hours and case mix before attributing a difference to the pilot. No partner records were used and no program impact is claimed.

## Methods and evidence

I used a single five-year release so the income, poverty and SNAP figures cover the same period. The Census bulk files contain both point estimates and published margins. [Income (B19013)](https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData/acsdt5y2022-b19013.dat) · [Individual poverty (B17001)](https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData/acsdt5y2022-b17001.dat) · [Household SNAP and poverty (B22003)](https://api.census.gov/data/2022/acs/acs5/groups/B22003.html)

1. Divide the below-poverty population by the population for whom poverty status was determined. Approximate the 90% margin using the Census formula for a proportion whose numerator is part of its denominator. [Census handbook, chapter 8](https://www.census.gov/content/dam/Census/library/publications/2020/acs/acs_general_handbook_2020.pdf#page=70)
2. Compare each of the ten area pairs on two indicators using unrounded estimates. The two-sided z-tests combine the standard errors of the areas in quadrature and assume negligible covariance. Apply Holm’s adjustment across all 20 tests at a family-wise error rate of 10%. The same nine pass at 5%. Overlap between two individual confidence intervals is insufficient to decide a pairwise comparison. [Census statistical testing guide](https://www2.census.gov/programs-surveys/acs/tech_docs/statistical_testing/2025_Instructions_for_Stat_Testing_ACS.pdf)
3. Join the household counts at the same geographic level using [SQL](sql/outreach_review.sql). Retain their published margins and keep household counts separate from individual poverty rates. [Joined results](reports/outreach.csv)

ZCTAs approximate postal ZIP codes and can cross municipal boundaries. These five areas illustrate local variation and do not represent all of Camden County. Overlapping five-year releases should not be treated as independent annual observations. [Census guidance on comparisons](https://www.census.gov/programs-surveys/acs/guidance/comparing-acs-data.html)

## Reproduce the project

From the repository root, run these commands with Python 3.11 or newer. The build and tests use the Python standard library, including SQLite. No account, network or package installation is needed.

```sh
python3 build_portfolio.py
python3 -m unittest discover -s tests -v
python3 plot_snapshot.py --comparisons
```

The build writes the GitHub evidence page, interactive HTML dashboard, two result CSVs and packaged Tableau workbook to `reports/`. Run `python3 tools/verify_census.py` to check both frozen inputs against the three public Census bulk files. This optional verification uses the internet and needs no API key. To redraw the static PNG, install Matplotlib in a virtual environment and run `python3 plot_snapshot.py`.

The [original Snowflake pipeline and Tableau exploration](legacy/README.md) document the project’s development. A source audit found misleading field labels in the historical export, including a SNAP household count labeled as a rate. The verified analysis above uses separately sourced Detailed Tables.
