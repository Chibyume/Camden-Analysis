# Camden County Income & Poverty Analysis

I grew up in Camden, New Jersey, and wanted to know how much income and poverty varied across nearby communities. I built a Python-to-Snowflake pipeline, queried Census estimates in SQL, and explored them in Tableau. This case study compares five Census ZIP Code Tabulation Areas (ZCTAs) and shows which differences hold up after accounting for sampling error.

![Dot-and-whisker charts of median household income and poverty rates in five Camden County areas. Each point shows an ACS estimate and each whisker extends one 90% margin of error in either direction.](camden-snapshot.png)

## Which differences hold up?

- **08106 had higher median household income and lower poverty than each of the other four areas.** Compared with 08102, its estimated median income was **$62,991 higher** and its estimated poverty rate was **36.9 percentage points lower**. All eight comparisons involving 08106 were statistically significant after adjustment.
- **08105 also had higher median household income than 08102.** The estimated gap was **$11,063**, with a Holm-adjusted p-value of **0.046**.
- **The other 11 comparisons were inconclusive.** For example, 08105 had a poverty estimate about 14.0 percentage points below 08102, but the difference fell short of the threshold after adjustment (adjusted p = 0.190). The data leave the rest of the rankings uncertain.

## Estimates and 90% margins of error

| ZCTA | Median household income | Poverty rate |
| :--- | ---: | ---: |
| 08102 | $30,679 ± $3,695 | 40.4% ± 8.9 pp |
| 08103 | $34,434 ± $9,472 | 30.7% ± 6.1 pp |
| 08104 | $32,637 ± $6,201 | 35.2% ± 4.9 pp |
| 08105 | $41,742 ± $5,086 | 26.4% ± 3.8 pp |
| 08106 | $93,670 ± $10,999 | 3.5% ± 1.5 pp |

The dots are point estimates. The whiskers show the 90% confidence interval for each estimate. Poverty margins are expressed in percentage points (pp). The pairwise tests below use the uncertainty in the **difference** between two estimates because overlapping whiskers alone can be misleading. [Census guide to testing ACS differences](https://www2.census.gov/programs-surveys/acs/tech_docs/statistical_testing/2025_Instructions_for_Stat_Testing_ACS.pdf)

## How I’d use this to plan SNAP outreach

If a Camden nonprofit had one extra benefits navigator shift, I’d start by comparing **08102 and 08104**. In 2018–2022, the estimated poverty rate was 40.4% in 08102 and 35.2% in 08104. That difference was statistically inconclusive. The estimated number of residents below poverty was about **3,100 people in 08102** and **7,600 in 08104**. Looking at both areas makes it easier to spot a large population that a ranking by rate alone could overlook. [Census inputs](acs_2022_snapshot.csv)

Before assigning the shift, I’d refresh the Census figures and ask the following questions.

| Question | Evidence I’d check |
| --- | --- |
| How many households may be missing SNAP? | Compare estimated SNAP-eligible households with enrolled households for the same area and period. This requires a household eligibility estimate separate from the Census count of people below poverty. New Jersey publishes county totals, so I’d ask the county for aggregate local enrollment counts. [NJ program statistics](https://www.nj.gov/humanservices/dfd/news/reports/cps.shtml) |
| Who already receives help? | Ask local partners how many distinct households they screened or assisted, grouped by where residents live. A household from 08104 may visit a site in 08102. Checking partner coverage helps avoid duplicating an existing service. |
| Where do applicants get stuck? | For households screened in the same period, compare referrals, applications started, completed submissions, and decisions. Check appointment waits, pending cases, and the barriers residents report, such as difficulty submitting documents. |

**How I’d choose the pilot.** If the local counts suggest many potentially eligible households in 08104 and partners are reaching few of them, I’d test a screening shift at a trusted neighborhood site. If residents are already being screened and applications stall at document submission, I’d use the shift for application help. I’d compare completed applications per navigator hour with similar shifts before the pilot, then follow that group long enough to count enrollments. Those local records would determine which pilot to try.

## Data and methods

1. **Use a single Census release.** The inputs are from the **2018–2022 American Community Survey five-year Detailed Tables** for the five ZCTAs. Table B19013 supplies the published median income estimates and margins in 2022 dollars. Table B17001 supplies counts and margins for people below poverty (line 002) and everyone for whom poverty status was determined (line 001). [Source table B19013](https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData/acsdt5y2022-b19013.dat) · [Source table B17001](https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData/acsdt5y2022-b17001.dat)
2. **Calculate the poverty margin.** The poverty rate is the share of the population with determined poverty status that is below poverty. Its approximate margin comes from the Census formula for a proportion whose numerator is part of its denominator. The resulting rates round to the poverty rates in the original project CSV. [Census handbook, Chapter 8](https://www.census.gov/content/dam/Census/library/publications/2020/acs/acs_general_handbook_2020.pdf#page=70)
3. **Test the 20 differences.** I compared every pair of areas for each indicator using two-sided z-tests and the Census approximation for the standard error of a difference. It combines the two standard errors in quadrature and assumes their covariance is negligible. I applied a Holm correction across the 20 tests to control the chance of any false positive in the set at 10%. I call a difference supported when its adjusted p-value is below 0.10. The same nine differences also pass a 0.05 threshold. Tests use the unrounded calculated rates and margins. [Census guide to testing ACS differences](https://www2.census.gov/programs-surveys/acs/tech_docs/statistical_testing/2025_Instructions_for_Stat_Testing_ACS.pdf)

These are geographic comparisons within one five-year period. The 2019, 2021, and 2022 five-year releases overlap. ZCTAs approximate ZIP codes and can cross municipal boundaries. The five areas illustrate local differences and do not represent all of Camden County. [Census guidance on comparing ACS estimates](https://www.census.gov/programs-surveys/acs/guidance/comparing-acs-data.html)

## Reproduce the snapshot

Use Python 3.11 or newer from the repository directory. The [five input rows](acs_2022_snapshot.csv) include each published point estimate or count and its margin of error. The comparison report runs with the Python standard library. Rendering the chart also requires Matplotlib.

```sh
python3 plot_snapshot.py --comparisons
python3 -m venv .venv
.venv/bin/python -m pip install matplotlib
.venv/bin/python plot_snapshot.py
```

The original pipeline is available for exploration. The Python collector pulls public Census subject and profile tables. It reads `CENSUS_API_KEY` and writes a separate `camden_data_refresh.csv`. The loader reads the original CSV (`pandas`, `requests`, and `snowflake-connector-python` support the pipeline) and takes `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, and `SNOWFLAKE_ACCOUNT` from the environment. It uses `CAMDEN_ANALYSIS.PUBLIC` and `COMPUTE_WH`. The [SQL snapshot query](analysis_queries%20%282%29.sql) checks point estimates in that original pipeline. The [exploratory Tableau workbook](Camden%20Analysis.twb) requires its own connection. The published figure and comparison report use the five-row Detailed Tables extract above.
