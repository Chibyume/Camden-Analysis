-- One row per ZCTA. Both sources refer to the 2018–2022 ACS five-year release.
-- The poverty rate uses people. The SNAP measures use households.
-- Keep the two universes separate throughout the analysis.
SELECT a.zcta,
       a.median_income, a.median_income_moe,
       a.below_poverty AS people_below_poverty,
       100.0 * a.below_poverty / a.poverty_population AS poverty_rate_pct,
       h.all_households,
       h.below_poverty_with_snap, h.below_poverty_with_snap_moe,
       h.below_poverty_without_snap, h.below_poverty_without_snap_moe
FROM area_estimates AS a
JOIN snap_households AS h ON a.zcta = h.zcta
ORDER BY a.zcta;
