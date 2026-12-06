import datetime
import pathlib
import pandas as pd
import requests
from sqlalchemy import create_engine, text

gold = pathlib.Path("D:/Suez_Canal_Intelligence/12_Dashboard_Design")
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

indicators = [
    "IS.SHP.GOOD.TU", "LP.LPI.OVRL.XQ", "LP.LPI.CUST.XQ", "LP.LPI.INFR.XQ",
    "LP.LPI.ITRN.XQ", "LP.LPI.LOGS.XQ", "LP.LPI.TIME.XQ", "LP.LPI.TRAC.XQ",
    "NE.EXP.GNFS.CD", "NE.IMP.GNFS.CD", "NE.EXP.GNFS.ZS", "NE.IMP.GNFS.ZS",
    "TX.VAL.MRCH.CD.WT", "TM.VAL.MRCH.CD.WT", "TX.VAL.SERV.CD.WT", "TM.VAL.SERV.CD.WT",
    "BX.GSR.NFSV.CD", "BM.GSR.NFSV.CD", "BX.GSR.TRYP.CD", "BM.GSR.TRYP.CD",
    "NY.GDP.MKTP.CD", "NY.GDP.PCAP.CD", "NY.GDP.MKTP.KD.ZG", "FP.CPI.TOTL.ZG",
    "FI.RES.TOTL.CD", "EG.USE.PCAP.KG.OE", "EN.ATM.CO2E.KT", "TX.VAL.TECH.MF.ZS",
    "CM.MKT.LCAP.CD", "DT.DOD.DECT.CD", "SP.POP.TOTL", "SL.TLF.CACT.ZS",
    "IT.NET.USER.ZS", "SE.ADT.LITR.ZS", "NE.TRD.GNFS.ZS", "TG.VAL.TOTL.GD.ZS"
]

rows = []
for code in indicators:
    try:
        resp = requests.get(
            f"https://api.worldbank.org/v2/country/all/indicator/{code}",
            params={"format": "json", "per_page": 20000, "date": "2000:2026"},
            timeout=40,
        )
        payload = resp.json()
        if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list):
            for item in payload[1]:
                if item.get("value") is not None:
                    yr = pd.to_numeric(item.get("date"), errors="coerce")
                    rows.append({
                        "source_group": "scaled_macro_trade_2000_2026",
                        "indicator_code": code,
                        "indicator_name": item.get("indicator", {}).get("value"),
                        "country": item.get("country", {}).get("value"),
                        "iso3": item.get("countryiso3code"),
                        "year": yr,
                        "value": item.get("value"),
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
    d_count = conn.execute(text("SELECT COUNT(*) FROM all_sources_daily;")).scalar()
    w_count = conn.execute(text("SELECT COUNT(*) FROM worldbank_macro_yearly;")).scalar()

print("SCALED DONE -> NEW:", len(df), "| DAILY_CSV:", len(merged_daily), "| WB_CSV:", len(merged_wb), "| DB_DAILY:", d_count, "| DB_WB:", w_count)
