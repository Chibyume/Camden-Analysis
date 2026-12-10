-- Original warehouse analysis. Source: 2022 ACS 5-year estimates, ZIP Code Tabulation Areas.

-- Build a one-row-per-ZCTA snapshot using the two documented Census variables.
SELECT
    zip_code AS zcta,
    median_income AS median_household_income,
    poverty_rate AS poverty_rate_pct
FROM fact_socioeconomic
WHERE year_id = 2022
ORDER BY zcta;

-- Investigate any ZCTA returned here before interpreting the snapshot.
SELECT
    zip_code AS zcta,
    COUNT(*) AS row_count,
    COUNT(median_income) AS income_count,
    COUNT(poverty_rate) AS poverty_count
FROM fact_socioeconomic
WHERE year_id = 2022
GROUP BY zip_code
HAVING COUNT(*) <> 1
    OR COUNT(median_income) <> 1
    OR COUNT(poverty_rate) <> 1
    OR MIN(median_income) <= 0
    OR MIN(poverty_rate) < 0
    OR MAX(poverty_rate) > 100;
