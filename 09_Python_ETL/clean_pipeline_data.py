import pathlib, pandas as pd
from sqlalchemy import create_engine, text
gold = pathlib.Path("D:/Suez_Canal_Intelligence/12_Dashboard_Design")
daily_path = gold / "all_sources_daily.csv"
wb_path = gold / "worldbank_macro_yearly.csv"
df = pd.read_csv(daily_path, low_memory=False)
before_d = len(df)
for col in ["source_group", "indicator_code", "indicator_name", "country", "iso3"]:
    if col in df.columns:
        df[col] = df[col].astype(str).str.strip().replace({"nan": None, "None": None, "": None})
df["year"] = pd.to_numeric(df["year"], errors="coerce").astype("Int64")
df["value"] = pd.to_numeric(df["value"], errors="coerce")
df = df.dropna(subset=["year", "value"]).copy()
df["obs_date"] = df["year"].astype(str) + "-12-31"
dt = pd.to_datetime(df["obs_date"], errors="coerce")
df = df[dt.notna()].copy()
dt = pd.to_datetime(df["obs_date"], errors="coerce")
df["year"] = dt.dt.year.astype("Int64")
df["month"] = dt.dt.month.astype("Int64")
df["week"] = dt.dt.isocalendar().week.astype("Int64")
df["day"] = dt.dt.day.astype("Int64")
df = df.drop_duplicates().reset_index(drop=True)
df.to_csv(daily_path, index=False)
wb = pd.read_csv(wb_path, low_memory=False)
before_w = len(wb)
for col in ["source_group", "indicator_code", "indicator_name", "country", "iso3"]:
    if col in wb.columns:
        wb[col] = wb[col].astype(str).str.strip().replace({"nan": None, "None": None, "": None})
wb["year"] = pd.to_numeric(wb["year"], errors="coerce").astype("Int64")
wb["value"] = pd.to_numeric(wb["value"], errors="coerce")
wb = wb.dropna(subset=["year", "value"]).drop_duplicates().reset_index(drop=True)
wb.to_csv(wb_path, index=False)
eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
with eng.begin() as conn:
    conn.execute(text("DROP VIEW IF EXISTS vw_all_sources_daily CASCADE;"))
    conn.execute(text("DROP VIEW IF EXISTS vw_worldbank_macro_yearly CASCADE;"))
df.to_sql("all_sources_daily", eng, if_exists="replace", index=False, chunksize=5000)
wb.to_sql("worldbank_macro_yearly", eng, if_exists="replace", index=False, chunksize=5000)
with eng.begin() as conn:
    conn.execute(text("CREATE OR REPLACE VIEW vw_all_sources_daily AS SELECT * FROM all_sources_daily;"))
    conn.execute(text("CREATE OR REPLACE VIEW vw_worldbank_macro_yearly AS SELECT * FROM worldbank_macro_yearly;"))
    d_cnt = conn.execute(text("SELECT COUNT(*) FROM all_sources_daily;")).scalar()
    w_cnt = conn.execute(text("SELECT COUNT(*) FROM worldbank_macro_yearly;")).scalar()
print(f"CLEAN DONE -> DAILY: {before_d} -> {len(df)} (DB: {d_cnt}) | WB: {before_w} -> {len(wb)} (DB: {w_cnt})")
