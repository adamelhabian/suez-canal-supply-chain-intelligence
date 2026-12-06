from datetime import datetime, timezone 
import json, time, requests 
from pathlib import Path 
 
BRONZE = Path("03_Bronze_Raw_Data") 
BRONZE.mkdir(parents=True, exist_ok=True) 
ts = datetime.now(timezone.utc).strftime("%%Y%%m%%d_%%H%%M%%S") 
indicators = {"PA.NUS.FCTR": "Official_Exchange_Rate_EGP_per_USD", "FI.RES.TOTL.CD": "Total_Reserves_USD"} 
records = [] 
for code, label in indicators.items(): 
    url = f"https://api.worldbank.org/v2/country/EGY/indicator/{code}" 
    for attempt in range(3): 
        try: 
            resp = requests.get(url, params={"format": "json", "date": "2016:2026", "per_page": 100}, timeout=90) 
            if resp.ok: 
                payload = resp.json() 
                if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list): 
                    for row in payload[1]: 
                        records.append({"indicator_code": code, "indicator_name": label, "year": row.get("date"), "value": row.get("value"), "source": "WorldBank_CBE_FX"}) 
            break 
        except requests.exceptions.RequestException as e: 
            print(f"Attempt {attempt+1} failed for {code}: {e}") 
            time.sleep(3) 
 
bundle = {"metadata": {"source": "World Bank FX and Reserves EGY", "extracted_at": datetime.now(timezone.utc).isoformat(), "status": "Actual" if records else "TimedOut_Pending_Retry"}, "data": records} 
out_path = BRONZE / f"egypt_fx_reserves_raw_{ts}.json" 
out_path.write_text(json.dumps(bundle, indent=2), encoding="utf-8") 
print("Saved FX Bronze file:", out_path, "rows:", len(records)) 
