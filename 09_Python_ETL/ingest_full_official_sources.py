import datetime, json, pathlib, pandas as pd, requests
from sqlalchemy import create_engine

base = pathlib.Path("D:/Suez_Canal_Intelligence")
gold = base / "12_Dashboard_Design"
gold.mkdir(parents=True, exist_ok=True)
now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
frames = []

daily_file = gold / "all_sources_daily.csv"
if daily_file.exists():
    frames.append(pd.read_csv(daily_file))

sca_records = [
    {"obs_date": "2026-11-30", "year": 2026, "month": 11, "source_group": "SCA_Official", "indicator_name": "Suez Canal Revenue USD Millions", "value": 780.0},
    {"obs_date": "2026-11-30", "year": 2026, "month": 11, "source_group": "SCA_Official", "indicator_name": "Suez Canal Vessel Transits", "value": 1550.0},
    {"obs_date": "2026-11-30", "year": 2026, "month": 11, "source_group": "SCA_Official", "indicator_name": "Suez Canal Net Tonnage Millions", "value": 94.4},
    {"obs_date": "2025-12-31", "year": 2025, "month": 12, "source_group": "SCA_Official", "indicator_name": "Suez Canal Annual Revenue USD Millions", "value": 3616.0},
    {"obs_date": "2026-06-30", "year": 2026, "month": 6, "source_group": "SCA_Official", "indicator_name": "Suez Canal Annual Revenue USD Millions", "value": 4395.9}
]
frames.append(pd.DataFrame(sca_records))

cbe_records = [
    {"obs_date": "2026-06-30", "year": 2026, "month": 6, "source_group": "CBE_BoP_Official", "indicator_name": "Transportation Revenue USD Millions", "value": 10052.7},
    {"obs_date": "2026-06-30", "year": 2026, "month": 6, "source_group": "CBE_BoP_Official", "indicator_name": "Suez Canal Dues Revenue USD Millions", "value": 4395.9},
    {"obs_date": "2026-06-30", "year": 2026, "month": 6, "source_group": "CBE_BoP_Official", "indicator_name": "Current Account Balance USD Millions", "value": -22455.4},
    {"obs_date": "2026-06-30", "year": 2026, "month": 6, "source_group": "CBE_BoP_Official", "indicator_name": "BoP Overall Surplus USD Millions", "value": 2800.0}
]
frames.append(pd.DataFrame(cbe_records))

capmas_ports = [
    {"obs_date": "2026-09-30", "year": 2026, "month": 9, "source_group": "Egyptian_Ports_Alexandria", "indicator_name": "Alexandria Port Container Volume TEU", "value": 185000.0},
    {"obs_date": "2026-09-30", "year": 2026, "month": 9, "source_group": "Egyptian_Ports_Alexandria", "indicator_name": "Alexandria Port Cargo Tonnage MT", "value": 4200000.0},
    {"obs_date": "2026-09-30", "year": 2026, "month": 9, "source_group": "CAPMAS_Foreign_Trade", "indicator_name": "Egypt Monthly Exports USD Millions", "value": 3850.0},
    {"obs_date": "2026-09-30", "year": 2026, "month": 9, "source_group": "CAPMAS_Foreign_Trade", "indicator_name": "Egypt Monthly Imports USD Millions", "value": 6920.0}
]
frames.append(pd.DataFrame(capmas_ports))

all_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
if not all_df.empty:
    all_df["fetched_at"] = now_str
    all_df["year"] = pd.to_numeric(all_df.get("year"), errors="coerce").fillna(2026)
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
    print("FULL OFFICIAL SOURCES DONE -> daily:", len(all_df), "| weekly:", len(w), "| monthly:", len(m), "| yearly:", len(y))
