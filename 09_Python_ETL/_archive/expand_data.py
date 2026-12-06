import datetime
import pathlib
import pandas as pd
import requests
from sqlalchemy import create_engine, text

gold = pathlib.Path("D:/Suez_Canal_Intelligence/12_Dashboard_Design")
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

codes = [
"PA.NUS.FCRF", "FR.INR.RINR", "CM.MKT.TRAD.GD.ZS", "BX.KLT.DINV.CD.WD",
"BM.KLT.DINV.CD.WD", "BX.TRF.PWKR.CD.DT", "BN.CAB.XOKA.CD", "GC.DOD.TOTL.GD.ZS",
"SL.UEM.TOTL.ZS", "SH.XPD.CHEX.GD.ZS", "SE.XPD.TOTL.GD.ZS", "ER.H2O.FWTL.K3",
"AG.LND.AGRI.ZS", "NV.AGR.TOTL.ZS", "NV.IND.TOTL.ZS", "NV.SRV.TOTL.ZS",
"FS.AST.DOMS.GD.ZS", "FM.LBL.BMNY.GD.ZS", "SI.POV.GINI", "IC.BUS.EASE.XQ",
"IQ.CPA.TRAD.XQ", "TM.QTY.MRCH.XD.WD", "TX.QTY.MRCH.XD.WD", "TM.UVI.MRCH.XD.WD",
"TX.UVI.MRCH.XD.WD", "MS.MIL.XPND.GD.ZS", "IT.CEL.SETS.P2", "EG.ELC.ACCS.ZS"
]

rows = []
for c in codes:
    try:
        resp = requests.get(
        f"https://api.worldbank.org/v2/country/all/indicator/{c}",
        params={"format": "json", "per_page": 20000, "date": "2000:2026"},
        timeout=45,
    )
    payload = resp.json()
    if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list):
        for it in payload[1]:
    if it.get("value") is not None:
                yr = pd.to_numeric(it.get("date"), errors="coerce")
                rows.append({
                    "source_group": "mega_expansion_2000_2026",
                    "indicator_code": c,
                    "indicator_name": it.get("indicator", {}).get("value"),
                    "country": it.get("country", {}).get("value"),
                    "iso3": it.get("countryiso3code"),
                    "year": yr,
                    "value": it.get("value"),
                    "fetched_at": now_str,
                })
except Exception:
    pass

df = pd.DataFrame(rows).drop_duplicates()
df["obs_date"] = df["year"].astype("Int64").astype(str) + "-12-31"
dt = pd.to_datetime(df["obs_date"], errors="coerce")
df["year"] = dt.dt.year.astype("Int64")
df["month"] = dt.dt.month.astype("Int64")
df["week"] = dt.dt.isocalendar().week.astype("Int64")
df["day"] = dt.dt.day.astype("Int64")

daily_csv = gold / "all_sources_daily.csv"
wb_csv = gold / "worldbank_macro_yearly.csv"

base_daily = pd.read_csv(daily_csv, low_memory=False) if daily_csv.exists() else pd.DataFrame()
merged_daily = pd.concat([base_daily, df], ignore_index=True).drop_duplicates()
merged_daily.to_csv(daily_csv, index=False)

base_wb = pd.read_csv(wb_csv, low_memory=False) if wb_csv.exists() else pd.DataFrame()
wb_add = df[["source_group", "indicator_code", "indicator_name", "country", "iso3", "year", "value", "fetched_at"]]
merged_wb = pd.concat([base_wb, wb_add], ignore_index=True).drop_duplicates()
merged_wb.to_csv(wb_csv, index=False)

eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
with eng.begin() as conn:
conn.execute(text("DROP VIEW IF EXISTS vw_all_sources_daily CASCADE;"))
conn.execute(text("DROP VIEW IF EXISTS vw_worldbank_macro_yearly CASCADE;"))

merged_daily.to_sql("all_sources_daily", eng, if_exists="replace", index=False, chunksize=5000)
merged_wb.to_sql("worldbank_macro_yearly", eng, if_exists="replace", index=False, chunksize=5000)

with eng.begin() as conn:
conn.execute(text("CREATE OR REPLACE VIEW vw_all_sources_daily AS SELECT * FROM all_sources_daily;"))
conn.execute(text("CREATE OR REPLACE VIEW vw_worldbank_macro_yearly AS SELECT * FROM worldbank_macro_yearly;"))
d_cnt = conn.execute(text("SELECT COUNT(*) FROM all_sources_daily;")).scalar()
w_cnt = conn.execute(text("SELECT COUNT(*) FROM worldbank_macro_yearly;")).scalar()

print("EXPAND DONE -> NEW:", len(df), "| DB_DAILY:", d_cnt, "| DB_WB:", w_cnt)
