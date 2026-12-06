from pathlib import Path 
import pandas as pd 
import psycopg2 
 
out_dir = Path("12_Dashboard_Design") 
out_dir.mkdir(parents=True, exist_ok=True) 
conn = psycopg2.connect(dbname="shipping_db", user="postgres", password="postgres", host="localhost", port="5432") 
df_cp = pd.read_sql("SELECT * FROM vw_chokepoint_overview;", conn) 
df_mc = pd.read_sql("SELECT * FROM vw_macro_comparison;", conn) 
conn.close() 
 
df_cp.to_csv(out_dir / "bi_chokepoint_overview.csv", index=False, encoding="utf-8-sig") 
df_mc.to_csv(out_dir / "bi_macro_comparison.csv", index=False, encoding="utf-8-sig") 
print("Exported BI CSVs! Chokepoint rows:", len(df_cp), "Macro rows:", len(df_mc)) 
