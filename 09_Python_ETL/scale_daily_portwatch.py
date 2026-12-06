import datetime, pathlib, pandas as pd
from sqlalchemy import create_engine

base = pathlib.Path("D:/Suez_Canal_Intelligence")
gold = base / "12_Dashboard_Design"
raw_in = base / "01_Raw_Data"
bronze = base / "03_Bronze_Raw_Data"
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

csv_candidates = [f for p in [raw_in, bronze, gold] if p.exists() for f in p.glob("*.csv") if f.stat().st_size > 50000 and not f.name.startswith("all_sources_") and not f.name.startswith("portwatch_daily_massive")]
frames = []
for f in csv_candidates:
    try:
        d = pd.read_csv(f, low_memory=False)
        if not d.empty:
            d["source_file"] = f.name
            d["fetched_at"] = now_str
            frames.append(d)
    except Exception:
        pass

if frames:
    df = pd.concat(frames, ignore_index=True).drop_duplicates()
    dcols = [c for c in df.columns if any(k in c.lower() for k in ["date", "time", "dt", "day"])]
    dt = pd.Series(pd.NaT, index=df.index)
    for c in dcols:
        cand = pd.to_datetime(df[c], errors="coerce")
        if cand.notna().sum() > dt.notna().sum():
            dt = cand
    df["obs_date"] = dt.dt.strftime("%Y-%m-%d")
    df["year"] = dt.dt.year
    df["month"] = dt.dt.month
    df["week"] = dt.dt.isocalendar().week.astype("Int64")
    df["day"] = dt.dt.day
    df.to_csv(gold / "portwatch_daily_massive.csv", index=False)
    eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
    with eng.begin() as conn:
        df.to_sql("portwatch_daily_massive", conn, if_exists="replace", index=False, chunksize=5000)
    print("MASSIVE DAILY BUILT -> rows:", len(df), "| valid dates:", int(dt.notna().sum()))
else:
    print("NO LARGE CSV FOUND YET (>50KB) IN 01_Raw_Data / 03_Bronze_Raw_Data / 12_Dashboard_Design")
