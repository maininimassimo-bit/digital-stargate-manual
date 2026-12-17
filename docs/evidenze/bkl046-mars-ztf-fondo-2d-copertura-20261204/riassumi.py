from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT, REPLICA = map(Path, sys.argv[1:])
report=ROOT/"riscontro.json"
raw=report.read_bytes()
if raw!=(REPLICA/"riscontro.json").read_bytes() or (ROOT/"protocollo.json").read_bytes()!=(REPLICA/"protocollo.json").read_bytes():
    raise ValueError("Replica differs")
data=json.loads(raw)
result={}
for field,value in data["fields"].items():
    waves={}
    for period in (64,128,512):
        cases=[row for row in value["cases"] if row["kind"]=="diagonalWave" and row["parameters"]["periodPx"]==period]
        if len(cases)!=4:
            raise ValueError("Unexercised orientation or phase")
        weights={}
        for box in ("17","33","65"):
            weights[box]={}
            for phase in ("onePhase","fourXPhases","sixteenXYPhases"):
                rows=[case["boxes"][box][phase] for case in cases]
                weights[box][phase]=dict(worstWindowSpanFraction=min(row["measurementSpanFraction"] for row in rows),
                    worstPointSamplingFraction=min(row["centerSampleSpanFraction"] for row in rows),
                    minimumCoveredSectors=min(row["eligibleSectors"] for row in rows))
        waves[str(period)]=weights
    local_cases={}
    for case in value["cases"]:
        if case["kind"]!="localizedPositive":
            continue
        row=case["boxes"]["33"]["sixteenXYPhases"]
        selected=[(key,v) for key,v in row["sectors"].items() if v["truthAbsoluteP99Dn"]>=1]
        peak=max(selected,key=lambda item:item[1]["truthAbsoluteP99Dn"])
        observed=peak[1]
        local_cases[str(case["parameters"]["sigmaPx"])]=dict(globalSpanDn=row["measurementSpanDn"],
           sector=peak[0],localMeasuredP99Dn=observed["measuredAbsoluteP99Dn"],
           localTrueP99Dn=observed["truthAbsoluteP99Dn"],localFraction=observed["ratio"])
    result[field]=dict(supportedPixels=value["eligiblePixels"],diagonalWave=waves,localized=local_cases)
out=dict(protocolSha256=data["protocolSha256"],fullReportSha256=sha256(raw).hexdigest(),
         byteIdenticalReplica=True,fields=result,nativeExecutions=0,admissionRequested=False,scientificClosures=0)
with (ROOT/"sintesi.json").open("x", encoding="utf-8",newline="\n") as stream:
    json.dump(out,stream,indent=2,sort_keys=True,allow_nan=False)
    stream.write("\n")
