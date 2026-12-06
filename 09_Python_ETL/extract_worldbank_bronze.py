from datetime import datetime, timezone
import json
from pathlib import Path
import requests

BRONZE_DIR = Path("03_Bronze_Raw_Data")
INDICATORS = {
    "NY.GDP.MKTP.CD": "GDP_Current_USD",
    "NY.GDP.MKTP.KD.ZG": "GDP_Growth_Annual_Pct",
    "FP.CPI.TOTL.ZG": "Inflation_CPI_Annual_Pct",
    "NE.EXP.GNFS.CD": "Exports_Goods_Services_USD",
    "NE.IMP.GNFS.CD": "Imports_Goods_Services_USD",
    "BX.GSR.NFSV.CD": "Service_Exports_Receipts_USD",
    "BX.KLT.DINV.CD.WD": "FDI_Net_Inflows_USD",
    "GC.DOD.TOTL.GD.ZS": "Central_Gov_Debt_Pct_GDP"
}
COUNTRIES = ["EGY", "WLD"]

def extract_worldbank():
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    records = []
    for c in COUNTRIES:
        for code, label in INDICATORS.items():
            url = f"https://api.worldbank.org/v2/country/{c}/indicator/{code}"
            resp = requests.get(url, params={"format": "json", "date": "2016:2026", "per_page": 100}, timeout=30)
            resp.raise_for_status()
            payload = resp.json()
            if isinstance(payload, list) and len(payload) > 1 and isinstance(payload[1], list):
                for row in payload[1]:
                    records.append({
                        "country_code": c,
                        "indicator_code": code,
                        "indicator_name": label,
                        "year": row.get("date"),
                        "value": row.get("value"),
                        "source_url": url
                    })
    bundle = {
        "metadata": {
            "source_name": "World Bank WDI API v2",
            "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
            "period_requested": "2016-2026",
            "note_2026": "2026 may be incomplete or unpublished as of 2026-12-04",
            "total_rows": len(records)
        },
        "data": records
    }
    out_file = BRONZE_DIR / f"worldbank_macro_raw_{ts}.json"
    out_file.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved World Bank Bronze file: {out_file}")
    print(f"Total rows fetched: {len(records)}")

if __name__ == "__main__":
    extract_worldbank()
