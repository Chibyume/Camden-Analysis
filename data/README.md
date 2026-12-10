# Data dictionary

The three source tables come from the 2018–2022 ACS five-year release. Each input has one row per five-digit Census ZIP Code Tabulation Area. Read `zcta` as text to retain leading zeros. In the Census bulk files the matching geography codes start with `860Z200US`.

| Input / field | Source line | Unit and universe |
| --- | --- | --- |
| [Income and poverty input](../acs_2022_snapshot.csv) · `median_income` | B19013 line 001 | Median household income in the prior 12 months, in 2022 inflation-adjusted dollars |
| `poverty_population` | B17001 line 001 | People for whom poverty status was determined |
| `below_poverty` | B17001 line 002 | People with income below the poverty level in the prior 12 months |
| [Household SNAP input](snap_households_2022.csv) · `all_households` | B22003 line 001 | All households |
| `below_poverty_with_snap` | B22003 line 003 | Households below poverty reporting receipt of Food Stamps/SNAP in the prior 12 months |
| `below_poverty_without_snap` | B22003 line 006 | Households below poverty reporting no receipt in the prior 12 months |

Each `_moe` field is the Census-published 90% margin in the same unit as its estimate. The two below-poverty household counts are subsets of all households. The survey SNAP counts describe past receipt. They cannot directly identify who qualified, applied, was denied or could be enrolled today.

The [local SQL query](../sql/outreach_review.sql) joins the two inputs on ZCTA. Poverty percentages use the number of people for whom poverty status was determined. No resident count serves as a household eligibility denominator. The [source verifier](../tools/verify_census.py) checks the 60 frozen estimates and margins against the Census bulk tables without an API key.
