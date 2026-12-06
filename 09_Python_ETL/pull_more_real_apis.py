import datetime, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

gold = pathlib.Path("D:/Suez_Canal_Intelligence/12_Dashboard_Design")
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
new_rows = []

years = "2018,2019,2020,2021,2022,2023,2024"
flows = "M,X"
try:
    r = requests.get("https://comtradeapi.un.org/public/v1/preview/C/A/HS", params={"reporterCode": "818", "period": years, "flowCode": flows, "cmdCode": "TOTAL"}, timeout=30)
    if r.ok:
        for item in r.json().get("data", []):
            new_rows.append({"source_group": "un_comtrade_egypt", "indicator_code": f"FLOW_{item.get(\"flowCode\")}", "indicator_name": f"Egypt Trade Flow {item.get(\"flowCode\")}", "country": "Egypt", "iso3": "EGY", "year": pd.to_numeric(item.get("period"), errors="coerce"), "value": item.get("primaryValue"), "fetched_at": now_str})
except Exception:
    pass

more_wb = ["IS.SHP.GOOD.TU", "LP.LPI.OVRL.XQ", "BX.GSR.NFSV.CD", "BM.GSR.NFSV.CD", "NE.EXP.GNFS.ZS", "NE.IMP.GNFS.ZS", "NV.AGR.TOTL.ZS", "NV.IND.TOTL.ZS"]
for ind in more_wb:
    try:
        r = requests.get(f"https://api.worldbank.org/v2/country/all/indicator/{ind}", params={"format": "json", "per_page": 5000, "date": "1995:2026"}, timeout=30)
        if r.ok and isinstance(r.json(), list) and len(r.json()) > 1:
            for item in r.json()[1]:
                if item.get("value") is not None:
                    new_rows.append({"source_group": "worldbank_deep_history", "indicator_code": ind, "indicator_name": item.get("indicator", {}).get("value"), "country": item.get("country", {}).get("value"), "iso3": item.get("countryiso3code"), "year": pd.to_numeric(item.get("date"), errors="coerce"), "value": item.get("value"), "fetched_at": now_str})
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
    wb_new = add_df[add_df["source_group"].str.startswith("worldbank")][["source_group", "indicator_code", "indicator_name", "country", "iso3", "year", "value", "fetched_at"]] if not add_df.empty else pd.DataFrame()
    wb_merged = pd.concat([wb_old, wb_new], ignore_index=True).drop_duplicates()
    wb_merged.to_csv(wb_path, index=False)
    eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
    with eng.begin() as conn:
        merged.to_sql("all_sources_daily", conn, if_exists="replace", index=False, chunksize=3000)
        wb_merged.to_sql("worldbank_macro_yearly", conn, if_exists="replace", index=False, chunksize=3000)
    print("ADDED REAL ROWS:", len(add_df), "| TOTAL DAILY:", len(merged), "| TOTAL WB YEARLY:", len(wb_merged))
else:
    print("NO NEW ROWS FETCHED FROM EXTERNAL APIs")
