from datetime import datetime, timezone
import json
from pathlib import Path
import requests

FEATURE_SERVER_URL = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/PortWatch_chokepoints_database/FeatureServer/0"
QUERY_URL = f"{FEATURE_SERVER_URL}/query"
BRONZE_DIR = Path("03_Bronze_Raw_Data")

def extract_portwatch_chokepoints():
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    extracted_at = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    meta_resp = requests.get(FEATURE_SERVER_URL, params={"f": "json"}, timeout=30)
    meta_resp.raise_for_status()
    meta_json = meta_resp.json()

    all_features = []
    offset = 0
    page_size = 1000

    while True:
        params = {
            "where": "1=1",
            "outFields": "*",
            "f": "json",
            "resultOffset": offset,
            "resultRecordCount": page_size,
        }
        resp = requests.get(QUERY_URL, params=params, timeout=30)
        resp.raise_for_status()
        payload = resp.json()

        if "error" in payload:
            raise RuntimeError(f"ArcGIS API error: {payload['error']}")

        features = payload.get("features", [])
        if not features:
            break

        all_features.extend(features)
        if len(features) < page_size:
            break
        offset += page_size

    bronze_bundle = {
        "metadata": {
            "source_name": "IMF PortWatch Chokepoints Database",
            "source_url": FEATURE_SERVER_URL,
            "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
            "research_cutoff_date": "2026-12-04",
            "total_features": len(all_features),
        },
        "service_definition": meta_json,
        "features": all_features,
    }

    out_path = BRONZE_DIR / f"portwatch_chokepoints_raw_{extracted_at}.json"
    out_path.write_text(json.dumps(bronze_bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved Bronze file: {out_path}")
    print(f"Total records saved: {len(all_records if 'all_records' in locals() else all_features)}")

if __name__ == "__main__":
    extract_portwatch_chokepoints()
