# Camden County Income & Poverty Analysis

I grew up in Camden, New Jersey, and wanted to quantify how income and poverty varied across nearby communities. I built a Python-to-Snowflake pipeline, queried Census estimates in SQL, and explored them in Tableau. The case study below focuses on two clearly defined measures across five Census ZIP Code Tabulation Areas (ZCTAs).

![Two horizontal bar charts showing median household income and poverty rates in five Camden County ZCTAs in the 2022 ACS five-year release.](camden-snapshot.png)

## What the data shows

In the 2022 ACS five-year release, median household income was **$30,679 in ZCTA 08102** and **$93,670 in 08106**, a difference of **$62,991** in the published point estimates. Estimated poverty rates were **40.4%** and **3.5%**, respectively. This snapshot shows how much nearby areas can differ and helps identify where to investigate local needs in more detail.

| ZCTA | Median household income | Poverty rate |
| :--- | ---: | ---: |
| 08102 | $30,679 | 40.4% |
| 08103 | $34,434 | 30.7% |
| 08104 | $32,637 | 35.2% |
| 08105 | $41,742 | 26.4% |
| 08106 | $93,670 | 3.5% |

## How I built it

- **Extract and load.** The Python collector retrieves public Census tables, and the Snowflake loader organizes the records by ZCTA and release year.
- **Analyze and check.** The [SQL](analysis_queries%20%282%29.sql) selects the 2022 snapshot and checks for duplicate areas, missing values, and out-of-range estimates. The [chart script](plot_snapshot.py) verifies the five expected ZCTAs and plots the same two measures directly from the checked-in CSV.
- **Visualize.** The [original Tableau workbook](Camden%20Analysis.twb) captures the exploratory phase. The chart above is the reviewed preview and runs entirely locally.

## Data and limitations

The source is the **2018–2022 American Community Survey five-year release**. The two measures are [median household income](https://api.census.gov/data/2022/acs/acs5/subject/groups/S1901.html) (`S1901_C01_012E`) and the [share of people below the poverty level](https://api.census.gov/data/2022/acs/acs5/subject/groups/S1701.html) (`S1701_C03_001E`). ZCTAs approximate ZIP codes and can cross municipal boundaries.

The chart reports survey point estimates without margins of error. The 2019, 2021, and 2022 five-year releases overlap, so I use one release for the comparison. The historical CSV includes additional exploratory columns with incomplete data or labels that need validation. The original Tableau view includes exploratory calculations and visuals outside this reviewed snapshot. [Census guidance on comparing ACS estimates](https://www.census.gov/programs-surveys/acs/guidance/comparing-acs-data.html)

## Reproduce the snapshot

Use Python 3.11 or newer from the repository directory. The checked-in CSV makes this step independent of external accounts.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install matplotlib
.venv/bin/python plot_snapshot.py
```

To inspect the original pipeline, install `pandas`, `requests`, and `snowflake-connector-python` in the same environment. The collector reads `CENSUS_API_KEY` from the environment and writes a separate `camden_data_refresh.csv` for review. The loader reads the checked-in CSV and takes `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, and `SNOWFLAKE_ACCOUNT` from the environment. Run it only in a Snowflake workspace where you can create tables in `CAMDEN_ANALYSIS.PUBLIC` using `COMPUTE_WH`. The exploratory Tableau workbook requires configuring your own data connection.
