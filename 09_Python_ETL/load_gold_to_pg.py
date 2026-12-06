from pathlib import Path
import pandas as pd
import psycopg2

DB = {"dbname": "shipping_db", "user": "postgres", "password": "postgres", "host": "localhost", "port": "5432"}
GOLD = Path("05_Gold_Analytics_Data")
SCHEMA = Path("07_Database_Schema/schema_suez_intelligence.sql")
p = chr(37)

conn = psycopg2.connect(**DB)
cur = conn.cursor()
cur.execute(SCHEMA.read_text(encoding="utf-8"))

df_pw = pd.read_csv(GOLD / "gold_portwatch_chokepoints.csv")
cur.execute("TRUNCATE TABLE fact_chokepoint_snapshot, dim_location RESTART IDENTITY CASCADE;")
loc_rows = [(r["portid"], r["fullname"], r["fullname"], None if pd.isna(r["lat"]) else float(r["lat"]), None if pd.isna(r["lon"]) else float(r["lon"]), bool(r["is_suez"])) for _, r in df_pw.iterrows()]
cur.executemany(f"INSERT INTO dim_location (portid, portname, fullname, lat, lon, is_suez_canal) VALUES ({p}s, {p}s, {p}s, {p}s, {p}s, {p}s)", loc_rows)
cur.execute("SELECT location_key, portid FROM dim_location")
loc_map = {pid: kid for kid, pid in cur.fetchall()}
fact_rows = [(loc_map.get(r["portid"]), None if pd.isna(r["vessel_count_total"]) else float(r["vessel_count_total"]), None if pd.isna(r["vessel_count_container"]) else float(r["vessel_count_container"]), None if pd.isna(r["vessel_count_tanker"]) else float(r["vessel_count_tanker"]), None if pd.isna(r["vessel_count_dry_bulk"]) else float(r["vessel_count_dry_bulk"]), None if pd.isna(r["industry_top1"]) else str(r["industry_top1"]), "IMF_PortWatch_Chokepoints") for _, r in df_pw.iterrows()]
cur.executemany(f"INSERT INTO fact_chokepoint_snapshot (location_key, vessel_count_total, vessel_count_container, vessel_count_tanker, vessel_count_dry_bulk, industry_top1, source_name) VALUES ({p}s, {p}s, {p}s, {p}s, {p}s, {p}s, {p}s)", fact_rows)

df_wb = pd.read_csv(GOLD / "gold_macro_egypt_world_non_null.csv")
cur.execute("TRUNCATE TABLE fact_macro_indicators;")
wb_rows = [(r["country_code"], r["indicator_code"], r["indicator_name"], int(r["year"]), float(r["value_num"]), bool(r["is_2026_partial"]), "World_Bank_WDI") for _, r in df_wb.iterrows()]
cur.executemany(f"INSERT INTO fact_macro_indicators (country_code, indicator_code, indicator_name, year, value_num, is_2026_partial, source_name) VALUES ({p}s, {p}s, {p}s, {p}s, {p}s, {p}s, {p}s)", wb_rows)

conn.commit()
cur.close()
conn.close()
print("Loaded Gold tables into PostgreSQL successfully! Macro rows:", len(wb_rows))
