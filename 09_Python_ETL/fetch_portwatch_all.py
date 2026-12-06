import datetime, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

url = "https://services9.arcgis.com/weJ1QsnbMYJ1CHdG/arcgis/rest/services/PortWatch_chokepoints_database/FeatureServer/0/query"
all_rows = []
offset = 0
page = 1000

while True:
    r = requests.get(url, params={"where": "1=1", "outFields": "*", "resultOffset": offset, "resultRecordCount": page, "f": "json"}, timeout=30)
    feats = r.json().get("features", []) if r.ok else []
    if not feats:
        break
    all_rows.extend([f.get("attributes", f) for f in feats])
    offset += len(feats)
    if len(feats) < page:
        break

df = pd.DataFrame(all_rows)
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
df["fetched_at"] = now

date_cols = [c for c in df.columns if any(k in c.lower() for k in ["date", "time", "dt", "year"])]
dt = pd.Series(pd.NaT, index=df.index)
for c in date_cols:
    if pd.api.types.is_numeric_dtype(df[c]):
        cand = pd.to_datetime(df[c], unit="ms", errors="coerce")
        if cand.notna().sum() > 0:
            dt = cand
            break
    else:
        cand = pd.to_datetime(df[c], errors="coerce")
        if cand.notna().sum() > 0:
            dt = cand
            break

df["obs_date"] = dt.dt.strftime("%Y-%m-%d")
df["year"] = dt.dt.year
df["month"] = dt.dt.month
df["week"] = dt.dt.isocalendar().week.astype("Int64")
df["day"] = dt.dt.day

g = pathlib.Path("D:/Suez_Canal_Intelligence/12_Dashboard_Design")
b = pathlib.Path("D:/Suez_Canal_Intelligence/03_Bronze_Raw_Data")
g.mkdir(parents=True, exist_ok=True)
b.mkdir(parents=True, exist_ok=True)

df.to_csv(b / "portwatch_live_all.csv", index=False)
df.to_csv(g / "portwatch_daily_all.csv", index=False)

num_cols = [c for c in df.select_dtypes(include="number").columns if c not in ["year", "month", "week", "day"]]
grp_cols = [c for c in ["portname", "chokepoint", "country", "name"] if c in df.columns]
agg_cols = num_cols[:4] if num_cols else []

if agg_cols:
    w = df.groupby(["year", "week"] + grp_cols, dropna=False, as_index=False)[agg_cols].sum()
    m = df.groupby(["year", "month"] + grp_cols, dropna=False, as_index=False)[agg_cols].sum()
    y = df.groupby(["year"] + grp_cols, dropna=False, as_index=False)[agg_cols].sum()
else:
    w = df[["year", "week"]].drop_duplicates()
    m = df[["year", "month"]].drop_duplicates()
    y = df[["year"]].drop_duplicates()

w.to_csv(g / "portwatch_weekly_all.csv", index=False)
m.to_csv(g / "portwatch_monthly_all.csv", index=False)
y.to_csv(g / "portwatch_yearly_all.csv", index=False)

eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
with eng.begin() as conn:
    df.to_sql("portwatch_daily_all", conn, if_exists="replace", index=False, chunksize=2000)
    w.to_sql("portwatch_weekly_all", conn, if_exists="replace", index=False, chunksize=2000)
    m.to_sql("portwatch_monthly_all", conn, if_exists="replace", index=False, chunksize=2000)
    y.to_sql("portwatch_yearly_all", conn, if_exists="replace", index=False, chunksize=2000)

print("DONE ALL REAL -> daily:", len(df), "| weekly:", len(w), "| monthly:", len(m), "| yearly:", len(y))
