from datetime import datetime, timezone 
import json 
from pathlib import Path 
 
BRONZE = Path("03_Bronze_Raw_Data") 
BRONZE.mkdir(parents=True, exist_ok=True) 
sca_path = BRONZE / "sca_transits_revenues_template.json" 
cbe_path = BRONZE / "cbe_bop_transport_template.json" 
 
if not sca_path.exists(): 
    sca_bundle = {"metadata": {"source": "Suez Canal Authority (SCA) Official Series", "cutoff": "2026-12-04", "status": "Template_Ready", "updated_at": datetime.now(timezone.utc).isoformat()}, "records": []} 
    sca_path.write_text(json.dumps(sca_bundle, indent=2), encoding="utf-8") 
 
if not cbe_path.exists(): 
    cbe_bundle = {"metadata": {"source": "Central Bank of Egypt (CBE) BoP Transport", "cutoff": "2026-12-04", "status": "Template_Ready", "updated_at": datetime.now(timezone.utc).isoformat()}, "records": []} 
    cbe_path.write_text(json.dumps(cbe_bundle, indent=2), encoding="utf-8") 
 
print("Prepared Bronze templates:", sca_path, cbe_path) 
