import requests

HUB_SEARCH_URL = "https://hub.arcgis.com/api/v3/datasets"
params = {
    "q": "PortWatch Chokepoints",
    "page[size]": 10
}

try:
    resp = requests.get(HUB_SEARCH_URL, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    
    print("Found Datasets:")
    print("=" * 60)
    for item in data.get("data", []):
        attrs = item.get("attributes", {})
        print("Title:", attrs.get("name"))
        print("URL:", attrs.get("url"))
        print("-" * 60)
except Exception as e:
    print("Hub Search Error:", e)