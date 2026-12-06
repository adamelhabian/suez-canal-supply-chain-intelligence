# DAX Measures - Suez Canal Intelligence 
 
Suez Total Vessels = CALCULATE(SUM(bi_chokepoint_overview[vessel_count_total]), bi_chokepoint_overview[is_suez_canal] = TRUE()) 
Suez Container Share = DIVIDE(CALCULATE(SUM(bi_chokepoint_overview[vessel_count_container]), bi_chokepoint_overview[is_suez_canal] = TRUE()), [Suez Total Vessels]) 
Suez Tanker Share = DIVIDE(CALCULATE(SUM(bi_chokepoint_overview[vessel_count_tanker]), bi_chokepoint_overview[is_suez_canal] = TRUE()), [Suez Total Vessels]) 
Brent Annual Avg USD = CALCULATE(AVERAGE(bi_macro_comparison[value_num]), bi_macro_comparison[indicator_code] = "DCOILBRENTEU") 
Data Cutoff Status = IF(MAX(bi_macro_comparison[is_2026_partial]) = TRUE(), "2026 Partial (as of 2026-12-04)", "Complete Annual") 
