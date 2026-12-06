from pathlib import Path 
import psycopg2 
 
conn = psycopg2.connect(dbname="shipping_db", user="postgres", password="postgres", host="localhost", port="5432") 
cur = conn.cursor() 
cur.execute("SELECT year, indicator_code, ROUND(value_num::numeric, 2), is_2026_partial FROM fact_macro_indicators WHERE indicator_code IN ('DCOILBRENTEU', 'PA.NUS.FCTR', 'FI.RES.TOTL.CD') ORDER BY indicator_code, year;") 
macro_rows = cur.fetchall() 
cur.execute("SELECT portid, fullname, vessel_count_total, vessel_count_container, vessel_count_tanker FROM vw_chokepoint_overview WHERE is_suez_canal = true;") 
suez_rows = cur.fetchall() 
cur.close() 
conn.close() 
 
lines = ["=== SUEZ AND MACRO COMPARISON SUMMARY ===", "Suez Canal Snapshot: " + str(suez_rows), "Tracked Series (Brent, FX, Reserves):"] + [str(r) for r in macro_rows] 
out_text = "\n".join(lines) + "\n" 
Path("13_Advanced_Analytics/latest_comparison_summary.txt").write_text(out_text, encoding="utf-8") 
print(out_text) 
