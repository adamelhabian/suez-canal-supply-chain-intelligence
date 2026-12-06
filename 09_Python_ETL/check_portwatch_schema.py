import json
import requests

BASE_URL = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/PortWatch_chokepoints_database/FeatureServer/0"

meta = requests.get(BASE_URL, params={"f": "json"}, timeout=30).json()
fields = [f.get("name") for f in meta.get("fields", [])]
print("Fields:", fields)

sample = requests.get(
    f"{BASE_URL}/query",
    params={"where": "1=1", "outFields": "*", "f": "json", "resultRecordCount": 2},
    timeout=30
).json()

features = sample.get("features", [])
print("Sample count:", len(features))
if features:
    print(json.dumps(features[0].get("attributes", {}), indent=2, ensure_ascii=False))