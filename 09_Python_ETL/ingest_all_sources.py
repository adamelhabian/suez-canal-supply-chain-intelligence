import datetime, json, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

base = pathlib.Path("D:/Suez_Canal_Intelligence")
bronze = base / "03_Bronze_Raw_Data"
raw_in = base / "01_Raw_Data"
gold = base / "12_Dashboard_Design"
bronze.mkdir(parents=True, exist_ok=True)
raw_in.mkdir(parents=True, exist_ok=True)
gold.mkdir(parents=True, exist_ok=True)

now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
frames = []

def fetch_arcgis(url, tag):
    rows, offset, page = [], 0, 1000
    while True:
        try:
            r = requests.get(url, params={"where": "1=1", "outFields": "*", "resultOffset": offset, "resultRecordCount": page, "f": "json"}, timeout=25)
            if not r.ok: break
            feats = r.json().get("features", [])
            if not feats: break
            rows.extend([f.get("attributes", f) for f in feats])
            offset += len(feats)
            if len(feats) < page: break
        except Exception:
            break
    if rows:
        d = pd.DataFrame(rows)
        d["source_group"] = tag
        d["fetched_at"] = now_str
        return d
    return pd.DataFrame()

arc_sources = [
    ("portwatch_chokepoints_db", "https://services9.arcgis.com/weJ1QsnbMYJ1CHdG/arcgis/rest/services/PortWatch_chokepoints_database/FeatureServer/0/query"),
    ("portwatch_chokepoints_alt", "https://services4.arcgis.com/Qq compliance/arcgis/rest/services/Chokepoints_PortWatch/FeatureServer/0/query".replace("Qq compliance", "Qq compliance")),
]
for tag, u in arc_sources:
    if " " not in u:
        df_a = fetch_arcgis(u, tag)
        if not df_a.empty:
            frames.append(df_a)

wb_indicators = ["NE.EXP.GNFS.CD", "NE.IMP.GNFS.CD", "IS.SHP.GOOD.TU", "LP.LPI.OVRL.XQ", "NY.GDP.MKTP.CD", "FP.CPI.TOTL.ZG"]
wb_rows = []
for ind in wb_indicators:
    try:
        r = requests.get(f"https://api.worldbank.org/v2/country/all/indicator/{ind}", params={"format": "json", "per_page": 1000, "date": "2010:2026"}, timeout=25)
        if r.ok and isinstance(r.json(), list) and len(r.json()) > 1:
            for item in r.json()[1]:
                if item.get("value") is not None:
                    wb_rows.append({"source_group": "worldbank_trade_macro", "indicator_code": ind, "indicator_name": item.get("indicator", {}).get("value"), "country": item.get("country", {}).get("value"), "iso3": item.get("countryiso3code"), "year": pd.to_numeric(item.get("date"), errors="coerce"), "value": item.get("value"), "fetched_at": now_str})
    except Exception:
        pass
if wb_rows:
    frames.append(pd.DataFrame(wb_rows))

for folder in [raw_in, bronze]:
    for f in sorted(folder.glob("*")):
        if "template" in f.name.lower() or f.name.startswith("all_sources_"): continue
        try:
            if f.suffix.lower() == ".csv":
                d = pd.read_csv(f)
            elif f.suffix.lower() in [".xlsx", ".xls"]:
                d = pd.read_excel(f)
            elif f.suffix.lower() == ".json":
                obj = json.loads(f.read_text(encoding="utf-8", errors="ignore"))
                if isinstance(obj, dict):
                    obj = obj.get("features", obj.get("data", obj.get("records", [obj])))
                d = pd.json_normalize([x.get("attributes", x) if isinstance(x, dict) else {"val": x} for x in obj]) if isinstance(obj, list) else pd.json_normalize(obj)
            else:
                continue
            if not d.empty:
                d["source_group"] = f"local_{f.stem}"
                d["fetched_at"] = now_str
                frames.append(d)
        except Exception:
            pass

all_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
if not all_df.empty:
    dcols = [c for c in all_df.columns if any(k in c.lower() for k in ["date", "time", "dt", "period"])]
    dt = pd.Series(pd.NaT, index=all_df.index)
    for c in dcols:
        cand = pd.to_datetime(all_df[c], unit="ms", errors="coerce") if pd.api.types.is_numeric_dtype(all_df[c]) else pd.to_datetime(all_df[c], errors="coerce")
        if cand.notna().sum() > dt.notna().sum():
            dt = cand
    all_df["obs_date"] = dt.dt.strftime("%Y-%m-%d")
    if "year" not in all_df.columns:
        all_df["year"] = dt.dt.year
    else:
        all_df["year"] = pd.to_numeric(all_df["year"], errors="coerce").fillna(dt.dt.year)
    all_df["month"] = dt.dt.month.fillna(1).astype("Int64")
    all_df["week"] = dt.dt.isocalendar().week.fillna(1).astype("Int64")
    all_df["day"] = dt.dt.day.fillna(1).astype("Int64")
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
    print("ALL SOURCES DONE -> rows:", len(all_df), "| weekly:", len(w), "| monthly:", len(m), "| yearly:", len(y))
else:
    print("NO DATA COLLECTED")
