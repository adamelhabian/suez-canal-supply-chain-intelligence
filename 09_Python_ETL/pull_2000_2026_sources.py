import datetime, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

gold = pathlib.Path("D:/Suez_Canal_Intelligence/12_Dashboard_Design")
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
new_rows = []

try:
r = requests.get("https://comtradeapi.un.org/public/v1/preview/C/A/HS", params={"reporterCode": "818", "period": "2000,2005,2010,2015,2018,2019,2020,2021,2022,2023,2024,2025,2026", "flowCode": "M,X", "cmdCode": "TOTAL"}, timeout=30)
if r.ok:
    for item in r.json().get("data", []):
        flow = item.get("flowCode")
        new_rows.append({"source_group": "un_comtrade_egypt", "indicator_code": f"FLOW_{flow}", "indicator_name": f"Egypt Trade Flow {flow}", "country": "Egypt", "iso3": "EGY", "year": pd.to_numeric(item.get("period"), errors="coerce"), "value": item.get("primaryValue"), "fetched_at": now_str})
except Exception:
pass

wb_inds = ["IS.SHP.GOOD.TU", "LP.LPI.OVRL.XQ", "LP.LPI.CUST.XQ", "LP.LPI.INFR.XQ", "LP.LPI.ITRN.XQ", "LP.LPI.LOGS.XQ", "LP.LPI.TIME.XQ", "LP.LPI.TRAC.XQ", "NE.EXP.GNFS.CD", "NE.IMP.GNFS.CD", "NE.EXP.GNFS.ZS", "NE.IMP.GNFS.ZS", "TX.VAL.MRCH.CD.WT", "TM.VAL.MRCH.CD.WT", "BX.GSR.NFSV.CD", "BM.GSR.NFSV.CD", "BX.GSR.TRYP.CD", "BM.GSR.TRYP.CD", "NY.GDP.MKTP.CD", "NY.GDP.PCAP.CD", "FP.CPI.TOTL.ZG", "FI.RES.TOTL.CD", "EG.USE.PCAP.KG.OE", "EN.ATM.CO2E.KT"]
for ind in wb_inds:
try:
    r = requests.get(f"https://api.worldbank.org/v2/country/all/indicator/{ind}", params={"format": "json", "per_page": 10000, "date": "2000:2026"}, timeout=35)
    if r.ok and isinstance(r.json(), list) and len(r.json()) > 1:
        for item in r.json()[1]:
            if item.get("value") is not None:
                new_rows.append({"source_group": "worldbank_2000_2026", "indicator_code": ind, "indicator_name": item.get("indicator", {}).get("value"), "country": item.get("country", {}).get("value"), "iso3": item.get("countryiso3code"), "year": pd.to_numeric(item.get("date"), errors="coerce"), "value": item.get("value"), "fetched_at": now_str})
except Exception:
    pass

add_df = pd.DataFrame(new_rows).drop_duplicates()
daily_path = gold / "all_sources_daily.csv"
base_df = pd.read_csv(daily_path, low_memory=False) if daily_path.exists() else pd.DataFrame()

if not add_df.empty:
merged = pd.concat([base_df, add_df], ignore_index=True).drop_duplicates()
merged.to_csv(daily_path, index=False)
wb_path = gold / "worldbank_macro_yearly.csv"
wb_old = pd.read_csv(wb_path, low_memory=False) if wb_path.exists() else pd.DataFrame()
wb_new = add_df[add_df["source_group"].astype(str).str.startswith("worldbank")][["source_group", "indicator_code", "indicator_name", "country", "iso3", "year", "value", "fetched_at"]]
wb_merged = pd.concat([wb_old, wb_new], ignore_index=True).drop_duplicates()
wb_merged.to_csv(wb_path, index=False)
eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
with eng.begin() as conn:
    merged.to_sql("all_sources_daily", conn, if_exists="replace", index=False, chunksize=4000)
    wb_merged.to_sql("worldbank_macro_yearly", conn, if_exists="replace", index=False, chunksize=4000)
print("ADDED NEW ROWS:", len(add_df), "TOTAL DAILY:", len(merged), "TOTAL WB YEARLY:", len(wb_merged))
else:
print("NO NEW ROWS FETCHED")