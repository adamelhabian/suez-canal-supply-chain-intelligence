from datetime import datetime, timezone 
import json, time, requests 
from pathlib import Path 
 
BRONZE = Path("03_Bronze_Raw_Data") 
BRONZE.mkdir(parents=True, exist_ok=True) 
ts = datetime.now(timezone.utc).strftime("%%Y%%m%%d_%%H%%M%%S") 
url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=GASREGW" 
rows = [] 
for attempt in range(3): 
    try: 
        resp = requests.get(url, timeout=60) 
        if resp.ok: 
            lines = resp.text.strip().splitlines() 
            for line in lines[1:]: 
                parts = line.split(",") 
                if len(parts) == 2 and parts[0].startswith(("2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026")): 
                    rows.append({"date": parts[0], "year": int(parts[0][:4]), "value": parts[1], "indicator_code": "GASREGW", "indicator_name": "US_Global_Transport_Fuel_Proxy_USD", "source": "FRED_Transport_Fuel"}) 
        break 
    except requests.exceptions.RequestException as e: 
        print(f"Attempt {attempt+1} failed: {e}") 
        time.sleep(3) 
 
bundle = {"metadata": {"source": "FRED Global Transport Fuel Proxy", "extracted_at": datetime.now(timezone.utc).isoformat(), "status": "Actual" if rows else "Pending_Retry"}, "data": rows} 
out_path = BRONZE / f"freight_fuel_raw_{ts}.json" 
out_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8") 
print("Saved Freight Fuel Bronze file:", out_path, "rows:", len(rows)) 
