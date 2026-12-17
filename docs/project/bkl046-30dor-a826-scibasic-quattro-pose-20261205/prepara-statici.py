"""Pack the static inputs of all four scientific scibasic branches exactly once."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import tarfile

root,graph,out=map(Path,sys.argv[1:])
root=root.resolve()
raw=graph.read_bytes()
pin="6e3847226f5bb89b5351bb99f482f379910c647ac28c22a27ae4c7841afe9255"
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Unexpected graph")
doc=json.loads(raw)
stages=[s for s in doc["orderedStages"] if s["recipe"]=="muse_scibasic"
        and any(e["role"]=="OBJECT" for e in s["sof"])]
if len(stages)!=4 or any(s["args"]!=["--nifu=-1"] or len(s["sof"])!=16 for s in stages):
    raise ValueError("Unexpected scientific recipe inputs")

asset_records={}
branch_plans=[]
for stage_index,s in enumerate(stages,1):
    sof=[]
    missing=[]
    for edge in s["sof"]:
        tag=edge["role"]
        if "asset" not in edge:
            if tag not in ("SKY_LINES","SKY_CONTINUUM") or not edge["producer"].endswith("_sky"):
                raise ValueError("Unknown generated dependency")
            missing.append(dict(role=tag,producer=edge["producer"],product=edge["product"]))
            sof.append(dict(role=tag,generated=edge["product"]))
            continue
        key=edge["asset"]
        if key not in asset_records:
            rec=doc["archiveInputs"][key]
            path=(root/rec["path"]).resolve(strict=True)
            if not path.is_relative_to(root) or path.stat().st_size!=rec["bytes"] or rec["status"]!="ARCHIVED":
                raise ValueError(f"Unverified static input: {key}")
            suffix=".fits.fz" if path.suffix==".fz" else ".fits"
            leaf=f"asset-{len(asset_records)+1:02d}{suffix}"
            asset_records[key]=dict(name=leaf,source=rec)
        sof.append(dict(role=tag,asset=asset_records[key]["name"]))
    branch_plans.append(dict(index=stage_index,identifier=s["id"],recipe=s["recipe"],
                             historicalArgs=s["args"],orderedSof=sof,awaitedGeneratedInputs=missing))
common=[[e["asset"] for e in s["sof"] if "asset" in e and e["role"]!="OBJECT"] for s in stages]
if len(asset_records)!=17 or len(common[0])!=13 or any(c!=common[0] for c in common):
    raise ValueError("Static calibration reuse is not the expected one")

class HashedStream:
    def __init__(self,file):
        self.file=file
        self.sha=sha256()
    def read(self,size):
        data=self.file.read(size)
        self.sha.update(data)
        return data
    def write(self,data):
        n=self.file.write(data)
        if n!=len(data):
            raise OSError("Short write")
        self.sha.update(data)
        return n

with (out/"ingressi-statici.tar").open("xb") as file:
    writer=HashedStream(file)
    with tarfile.open(fileobj=writer,mode="w|",format=tarfile.USTAR_FORMAT,
                      bufsize=4*1024*1024,copybufsize=4*1024*1024) as archive:
        for record in asset_records.values():
            meta=record["source"]
            info=tarfile.TarInfo(record["name"])
            info.size=meta["bytes"]
            with (root/meta["path"]).open("rb") as source:
                reader=HashedStream(source)
                archive.addfile(info,reader)
                if source.read(1) or reader.sha.hexdigest()!=meta["sha256"]:
                    raise ValueError(f"Static input differs: {meta['path']}")
            print(f"{record['name']} {meta['bytes']}",flush=True)
    total=file.tell()

report=dict(
    schema="BKL046_A826_SCIENCE_SCIBASIC_STATIC_INPUTS_V1",
    graphSha256=pin,fullScientificRunsStarted=False,
    independentOfSkyModelProved=False,tarBytes=total,tarSha256=writer.sha.hexdigest(),
    staticCount=len(asset_records),sharedCalibrationCount=len(common[0]),
    assets=asset_records,orderedBranches=branch_plans,
)
with (out/"ingressi-statici.json").open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
print(json.dumps({key:report[key] for key in ("staticCount","sharedCalibrationCount","tarBytes","tarSha256")}),flush=True)
