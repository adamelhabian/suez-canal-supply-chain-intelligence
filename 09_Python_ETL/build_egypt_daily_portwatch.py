import datetime, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

gold = pathlib.Path("D:/Suez_Canal_Intelligence/12_Dashboard_Design")
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

services = [
    "https://services9.arcgis.com/weJ1QsnbMYJ1CHdG/arcgis/rest/services/PortWatch_chokepoints_database/FeatureServer/0/query",
    "https://services9.arcgis.com/weJ1QsnbMYJ1CHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query",
    "https://services9.arcgis.com/weJ1QsnbMYJ1CHdG/arcgis/rest/services/Daily_Ports_Data/FeatureServer/0/query",
    "https://services6.arcgis.com/KqlagVP5Rs5GgFBB/arcgis/rest/services/ChokePoints/FeatureServer/0/query"
]

rows = []
for u in services:
    offset, page = 0, 1000
    while True:
        try:
            r = requests.get(u, params={"where": "1=1", "outFields": "*", "resultOffset": offset, "resultRecordCount": page, "f": "json"}, timeout=25)
            if not r.ok: break
            feats = r.json().get("features", [])
            if not feats: break
            for f in feats:
                attr = f.get("attributes", f)
                attr["_service_url"] = u
                attr["fetched_at"] = now_str
                rows.append(attr)
            offset += len(feats)
            if len(feats) < page: break
        except Exception:
            break

df = pd.DataFrame(rows)
if not df.empty:
    keywords = ["egypt", "suez", "sokhna", "alexandria", "port said", "damietta", "red sea", "chokepoint", "eg "]
    mask = pd.Series(False, index=df.index)
    for col in df.select_dtypes(include="object").columns:
        s_col = df[col].astype(str).str.lower()
        for kw in keywords:
            mask = mask | s_col.str.contains(kw, na=False)
    eg_df = df[mask].copy() if mask.any() else df.copy()
    dcols = [c for c in eg_df.columns if any(k in c.lower() for k in ["date", "time", "dt", "year", "period"])]
    dt = pd.Series(pd.NaT, index=eg_df.index)
    for c in dcols:
        cand = pd.to_datetime(eg_df[c], unit="ms", errors="coerce") if pd.api.types.is_numeric_dtype(eg_df[c]) else pd.to_datetime(eg_df[c], errors="coerce")
        if cand.notna().sum() > dt.notna().sum():
            dt = cand
    eg_df["obs_date"] = dt.dt.strftime("%Y-%m-%d")
    eg_df["year"] = dt.dt.year
    eg_df["month"] = dt.dt.month
    eg_df["week"] = dt.dt.isocalendar().week.astype("Int64")
    eg_df["day"] = dt.dt.day
    eg_df.to_csv(gold / "egypt_maritime_daily.csv", index=False)
    eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
    with eng.begin() as conn:
        eg_df.to_sql("egypt_maritime_daily", conn, if_exists="replace", index=False, chunksize=2000)
    print("EGYPT/CHOKEPOINT ROWS:", len(eg_df), "| non-null dates:", int(dt.notna().sum()))
else:
    print("NO ROWS RETURNED FROM ARCGIS ENDPOINTS")
