import datetime, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

gold = pathlib.Path("12_Dashboard_Design")
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
rows = []

codes = [
"IS.SHP.GOOD.TU", "LP.LPI.OVRL.XQ", "LP.LPI.CUST.XQ", "LP.LPI.INFR.XQ",
"LP.LPI.ITRN.XQ", "LP.LPI.LOGS.XQ", "LP.LPI.TIME.XQ", "LP.LPI.TRAC.XQ",
"NE.EXP.GNFS.CD", "NE.IMP.GNFS.CD", "TX.VAL.MRCH.CD.WT", "TM.VAL.MRCH.CD.WT",
"TX.VAL.SERV.CD.WT", "TM.VAL.SERV.CD.WT", "BX.GSR.NFSV.CD", "BM.GSR.NFSV.CD",
"NY.GDP.MKTP.CD", "NY.GDP.PCAP.CD", "FI.RES.TOTL.CD", "EN.ATM.CO2E.KT"
]

for c in codes:
    try:
    r = requests.get(f"https://api.worldbank.org/v2/country/all/indicator/{c}", params={"format": "json", "per_page": 10000, "date": "2000:2026"}, timeout=35)
    data = r.json()
    if isinstance(data, list) and len(data) > 1:
        for it in data[1]:
            if it.get("value") is not None:
                rows.append({"source_group": "extra_maritime_trade_2000_2026", "indicator_code": c, "indicator_name": it.get("indicator", {}).get("value"), "country": it.get("country", {}).get("value"), "iso3": it.get("countryiso3code"), "year": pd.to_numeric(it.get("date"), errors="coerce"), "value": it.get("value"), "fetched_at": now_str})
except Exception:
    pass

df = pd.DataFrame(rows).drop_duplicates()
df["obs_date"] = df["year"].astype("Int64").astype(str) + "-12-31"
dt = pd.to_datetime(df["obs_date"], errors="coerce")
df["year"] = dt.dt.year.astype("Int64")
df["month"] = dt.dt.month.astype("Int64")
df["week"] = dt.dt.isocalendar().week.astype("Int64")
df["day"] = dt.dt.day.astype("Int64")

base = pd.read_csv(gold / "all_sources_daily.csv", low_memory=False)
m = pd.concat([base, df], ignore_index=True).drop_duplicates()
m.to_csv(gold / "all_sources_daily.csv", index=False)

wb_old = pd.read_csv(gold / "worldbank_macro_yearly.csv", low_memory=False)
wb = pd.concat([wb_old, df[["source_group", "indicator_code", "indicator_name", "country", "iso3", "year", "value", "fetched_at"]]], ignore_index=True).drop_duplicates()
wb.to_csv(gold / "worldbank_macro_yearly.csv", index=False)

eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
m.to_sql("all_sources_daily", eng, if_exists="replace", index=False, chunksize=5000)
wb.to_sql("worldbank_macro_yearly", eng, if_exists="replace", index=False, chunksize=5000)
print("DONE EXTRA -> NEW:", len(df), "TOTAL DAILY:", len(m), "TOTAL WB:", len(wb))
