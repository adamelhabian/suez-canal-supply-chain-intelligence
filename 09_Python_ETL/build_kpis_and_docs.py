import json 
from pathlib import Path 
import pandas as pd 
 
KPI_DIR = Path("11_KPI_Catalog") 
REP_DIR = Path("15_Final_Reports") 
KPI_DIR.mkdir(parents=True, exist_ok=True) 
REP_DIR.mkdir(parents=True, exist_ok=True) 
 
kpis = [{"kpi_id": "KPI-01", "domain": "Chokepoint_Traffic", "name": "Container Vessel Share (%)", "formula": "(vessel_count_container / vessel_count_total) * 100", "unit": "Percent", "status": "Calculated_In_Gold"}, {"kpi_id": "KPI-02", "domain": "Chokepoint_Traffic", "name": "Tanker Vessel Share (%)", "formula": "(vessel_count_tanker / vessel_count_total) * 100", "unit": "Percent", "status": "Calculated_In_Gold"}, {"kpi_id": "KPI-03", "domain": "Macro_Egypt_World", "name": "Annual GDP Growth (%)", "formula": "WDI NY.GDP.MKTP.KD.ZG YoY %", "unit": "Percent", "status": "Partial_2016_2025_Only"}, {"kpi_id": "KPI-04", "domain": "Canal_Revenue_FX", "name": "Canal Revenue Share of Service Exports (%)", "formula": "(Canal_Revenue_USD / Service_Exports_Receipts_USD) * 100", "unit": "Percent", "status": "Pending_SCA_Revenue_Series"}] 
pd.DataFrame(kpis).to_csv(KPI_DIR / "kpi_catalog.csv", index=False, encoding="utf-8-sig") 
 
report = "# Executive Summary & Data Gaps (Cutoff: 2026-12-04)\n\n- Medallion layers (Bronze, Silver, Gold) and Star SQL schema generated.\n- IMF PortWatch chokepoints (28 rows) and World Bank WDI (160 raw rows, 140 non-null) processed.\n- Year 2026 is partial/incomplete as of 2026-12-04 and never treated as full-year.\n- Remaining gaps: SCA monthly/annual transit & toll revenue series, CBE FX/reserves/BoP, energy/freight indices, and live AIS.\n" 
(REP_DIR / "executive_summary_and_gaps.md").write_text(report, encoding="utf-8") 
print("KPI catalog & final report written!") 
