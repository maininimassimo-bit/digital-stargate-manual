from hashlib import sha256
import json
from pathlib import Path
import sys
from math import isfinite

directory=Path(sys.argv[1])
pinned={"spettri.json":"3ce976a5ab7190b451fb0022bdeac9018d8301cfcb4b0a6a967a04120802e5c4",
        "spettri-correlati.json":"515f1c06a173b00c0d9072f5e133384e5c17b6a373652395b3eb82c1af30fd8e"}
inputs=[]
for name,expected in pinned.items():
    raw=(directory/name).read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"Pin differs for {name}")
    inputs.append(json.loads(raw))
before,after=inputs
if len(before["records"])!=len(after["records"]) or not after["coefficientCorrelationsRetrieved"]:
    raise ValueError("Spectral record count or scope differs")
counts={"bp":0,"rp":0}
for prior,record in zip(before["records"],after["records"],strict=True):
    if prior!={k:v for k,v in record.items() if not k.endswith("_coefficient_correlations")}:
        raise ValueError("Existing coefficient records differ")
    for band in counts:
        p=record[f"{band}_n_parameters"]
        corr=record[f"{band}_coefficient_correlations"]
        if len(corr)!=p*(p-1)//2 or any(not isfinite(x) or abs(x)>1 for x in corr):
            raise ValueError("Invalid correlation terms")
        counts[band]+=len(corr)
result={"sources":len(after["records"]),"downloadSha256":pinned["spettri-correlati.json"],
        "previousProjectionReproduced":True,"correlationTerms":counts,"selectedDataBytes":after["selectedDataBytes"],
        "sampledFluxesComputed":False}
with (directory/"riscontro-correlazioni.json").open("x",encoding="utf-8",newline="\n") as out:
    print(json.dumps(result,indent=2,sort_keys=True),file=out)
print(json.dumps(result))