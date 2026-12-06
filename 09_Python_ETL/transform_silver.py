import json, pathlib, pandas as pd
p = pathlib.Path("D:/Suez_Canal_Intelligence")
b = p / "03_Bronze_Raw_Data"
s = p / "10_Data_Quality"
s.mkdir(parents=True, exist_ok=True)
pw = sorted(b.glob("portwatch_chokepoints_raw_*.json"))
recs = []
if pw:
    data = json.loads(pw[-1].read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("features", data.get("records", []))
    for r in data:
        recs.append(r.get("attributes", r) if isinstance(r, dict) else {"raw": r})
df = pd.DataFrame(recs)
df.to_csv(s / "silver_portwatch_real.csv", index=False)
print("SILVER REAL OK:", len(df))
