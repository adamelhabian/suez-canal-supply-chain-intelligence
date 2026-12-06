from datetime import datetime, timezone 
import json 
from pathlib import Path 
 
BRONZE = Path("03_Bronze_Raw_Data") 
BRONZE.mkdir(parents=True, exist_ok=True) 
ais_path = BRONZE / "ais_live_stream_template.json" 
 
if not ais_path.exists(): 
    ais_bundle = {"metadata": {"source": "Live AIS Vessel Telemetry Stream", "cutoff": "2026-12-04", "status": "Template_Ready", "updated_at": datetime.now(timezone.utc).isoformat()}, "vessels": []} 
    ais_path.write_text(json.dumps(ais_bundle, indent=2), encoding="utf-8") 
 
print("Prepared AIS Bronze template:", ais_path) 
