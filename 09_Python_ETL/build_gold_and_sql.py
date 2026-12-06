import pathlib, pandas as pd
from sqlalchemy import create_engine
p = pathlib.Path("D:/Suez_Canal_Intelligence")
s = p / "10_Data_Quality" / "silver_portwatch_real.csv"
g = p / "12_Dashboard_Design"
g.mkdir(parents=True, exist_ok=True)
if s.exists():
    df = pd.read_csv(s)
    df.to_csv(g / "gold_portwatch_real.csv", index=False)
    eng = create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/shipping_db")
    with eng.begin() as conn:
        df.to_sql("gold_portwatch_real", conn, if_exists="replace", index=False)
print("GOLD REAL OK")
