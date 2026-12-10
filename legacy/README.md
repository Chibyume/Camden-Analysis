# Original warehouse exploration

This folder preserves the initial multi-year Census → Python → Snowflake → Tableau project so readers can inspect its development. Use the [verified portfolio analysis](../README.md) for findings. The original workbook and screenshot inherit the historical column labels.

A review against the 2022 Census metadata identified these problems in the original export and its dependent charts.

| Original column | What the 2022 source actually measures |
| --- | --- |
| `snap_rate` | S2201_C03_001E counts households reporting SNAP receipt in the past 12 months. The values have units of households. [S2201 definitions](https://api.census.gov/data/2022/acs/acs5/subject/groups/S2201.html) |
| `hs_grad_rate` | S1501_C02_015E gives the percentage of people age 25 and older with a bachelor’s degree or higher. [S1501 definitions](https://api.census.gov/data/2022/acs/acs5/subject/groups/S1501.html) |
| `pct_hispanic` | DP05_0071PE measures “Some Other Race” alone or in combination with one or more other races. [DP05 definitions](https://api.census.gov/data/2022/acs/acs5/profile/groups/DP05.html) |
| `pct_white` | DP05_0077PE measures the share of the total population categorized as “Other Hispanic or Latino.” [DP05 definitions](https://api.census.gov/data/2022/acs/acs5/profile/groups/DP05.html) |
| `pct_black` | DP05_0078PE measures the share of the total population categorized as “Not Hispanic or Latino.” [DP05 definitions](https://api.census.gov/data/2022/acs/acs5/profile/groups/DP05.html) |

The portfolio uses Detailed Tables B19013, B17001 and B22003 with explicit units and source verification. It excludes the legacy demographic fields, composite hardship scores and cross-year trend charts. The 2019, 2021 and 2022 five-year releases overlap, and other historical variable mappings have not been audited across vintages.

The collector and loader remain here as examples of the original pipeline. Running them requires the original service access. The portfolio build does not call them.
