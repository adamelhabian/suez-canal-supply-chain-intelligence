import datetime, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

base = pathlib.Path("D:/Suez_Canal_Intelligence")
bronze = base / "03_Bronze_Raw_Data"
gold = base / "12_Dashboard_Design"
bronze.mkdir(parents=True, exist_ok=True)
gold.mkdir(parents=True, exist_ok=True)

now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
frames = []

daily_file = gold / "all_sources_daily.csv"
if daily_file.exists():
    prev = pd.read_csv(daily_file)
    frames.append(prev)

extra_wb = ["NE.TRD.GNFS.ZS", "BX.TRF.PWKR.CD.DT", "DT.DOD.DECT.CD", "EG.IMP.CONS.ZS", "TX.VAL.MRCH.CD.WT", "TM.VAL.MRCH.CD.WT", "IS.AIR.GOOD.MT.K1", "PA.NUS.FCRF"]
wb_rows = []
for ind in extra_wb:
    try:
        r = requests.get(f"https://api.worldbank.org/v2/country/all/indicator/{ind}", params={"format": "json", "per_page": 2000, "date": "2005:2026"}, timeout=25)
        if r.ok and isinstance(r.json(), list) and len(r.json()) > 1:
            for item in r.json()[1]:
                if item.get("value") is not None:
                    wb_rows.append({"source_group": "worldbank_expanded", "indicator_code": ind, "indicator_name": item.get("indicator", {}).get("value"), "country": item.get("country", {}).get("value"), "iso3": item.get("countryiso3code"), "year": pd.to_numeric(item.get("date"), errors="coerce"), "value": item.get("value"), "fetched_at": now_str})
    except Exception:
        pass
if wb_rows:
    frames.append(pd.DataFrame(wb_rows))

all_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
if not all_df.empty:
    if "obs_date" not in all_df.columns:
        all_df["obs_date"] = pd.NA
    all_df["year"] = pd.to_numeric(all_df.get("year"), errors="coerce")
    all_df["month"] = pd.to_numeric(all_df.get("month"), errors="coerce").fillna(1).astype("Int64")
    all_df["week"] = pd.to_numeric(all_df.get("week"), errors="coerce").fillna(1).astype("Int64")
    all_df["day"] = pd.to_numeric(all_df.get("day"), errors="coerce").fillna(1).astype("Int64")
    all_df = all_df.drop_duplicates()
    all_df.to_csv(gold / "all_sources_daily.csv", index=False)
    num_cols = [c for c in all_df.select_dtypes(include="number").columns if c not in ["year", "month", "week", "day"]][:4]
    if num_cols:
        w = all_df.groupby(["source_group", "year", "week"], dropna=False, as_index=False)[num_cols].sum()
        m = all_df.groupby(["source_group", "year", "month"], dropna=False, as_index=False)[num_cols].sum()
        y = all_df.groupby(["source_group", "year"], dropna=False, as_index=False)[num_cols].sum()
        w.to_csv(gold / "all_sources_weekly.csv", index=False)
        m.to_csv(gold / "all_sources_monthly.csv", index=False)
        y.to_csv(gold / "all_sources_yearly.csv", index=False)
    else:
        w = m = y = pd.DataFrame()
    eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
    with eng.begin() as conn:
        all_df.to_sql("all_sources_daily", conn, if_exists="replace", index=False, chunksize=2000)
        if not w.empty: w.to_sql("all_sources_weekly", conn, if_exists="replace", index=False, chunksize=2000)
        if not m.empty: m.to_sql("all_sources_monthly", conn, if_exists="replace", index=False, chunksize=2000)
        if not y.empty: y.to_sql("all_sources_yearly", conn, if_exists="replace", index=False, chunksize=2000)
    print("EXPANDED REAL DONE -> daily:", len(all_df), "| weekly:", len(w), "| monthly:", len(m), "| yearly:", len(y))
