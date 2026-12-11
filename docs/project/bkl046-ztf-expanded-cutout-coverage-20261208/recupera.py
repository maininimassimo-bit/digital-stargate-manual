"""Fallback requests for cutouts not served on the first attempt."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy

root=Path(__file__).parent
manifest=(root/"acquisizione.json").read_bytes()
assert sha256(manifest).hexdigest()=="3c29cf59eba00ddde229d4ae5c381052259414ca7b79e13c87f538beb14072f3"
prior=json.loads(manifest)
base=runpy.run_path(str(root/"acquisisci.py"))
download=base["download"]
globals_=download.__globals__
recovery=root/"recuperati"
recovery.mkdir()
(recovery/"cutouts").mkdir()
globals_["ROOT"]=recovery
globals_["SIZES"]=(6,5)
with ThreadPoolExecutor(max_workers=6) as pool:
    rows=list(pool.map(download,[row["ref"] for row in prior["cutouts"] if not row["products"]]))
data={"originalAcquisitionSha256":sha256(manifest).hexdigest(),"retryPriorityArcmin":[6,5],"cutouts":rows}
with (root/"recupero.json").open("x",encoding="utf-8",newline="\n") as out:
    json.dump(data,out,indent=2,sort_keys=True)
    out.write("\n")
print("RECOVERED",sum(bool(row["products"]) for row in rows))