"""Bind all sky recipe inputs to the frozen graph, checking each completed IFU."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import re
import sys

root,graph,products,serial,runtime,output=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io.fits import open as open_fits

raw=graph.read_bytes()
pin="6e3847226f5bb89b5351bb99f482f379910c647ac28c22a27ae4c7841afe9255"
if sha256(raw).hexdigest()!=pin:
    raise ValueError("Unexpected historical graph")
g=json.loads(raw)
stage=g["orderedStages"][1]
if (stage["recipe"],stage["args"],len(stage["sof"]))!=("muse_create_sky",[],29):
    raise ValueError("Unexpected historical sky configuration")
lines=serial.read_text(encoding="utf-8").splitlines()
receipts={}
for line in lines:
    match=re.fullmatch(r"DSG_IFU_READY (\d{2}) (\d+) ([0-9a-f]{64}) (\d+)",line)
    if match:
        channel,size,digest,rss=match.groups()
        if channel in receipts:
            raise ValueError(f"Duplicate channel receipt: {channel}")
        receipts[channel]=(int(size),digest,int(rss))

def checked(path,pin,size=None):
    if size is not None and path.stat().st_size!=size:
        raise ValueError(f"Different size: {path}")
    with path.open("rb") as f:
        hasher=file_digest(f,"sha256")
        size=f.tell()
    if hasher.hexdigest()!=pin:
        raise ValueError(f"Different input digest: {path}")
    return size

inputs,missing,rows, bytes_maps=[],[],0,0
settled=set()
sof=[]
for index, edge in enumerate(stage["sof"],1):
    tag=edge["role"]
    if tag=="PIXTABLE_SKY":
        leaf=edge["product"]
        match=re.fullmatch(r"PIXTABLE_SKY_0001-(\d{2})\.fits",leaf)
        if not match or edge["producer"]!=g["orderedStages"][0]["id"]:
            raise ValueError("Invalid generated product edge")
        channel=match[1]
        if channel in settled:
            raise ValueError(f"Duplicate IFU in sky SOF: {channel}")
        settled.add(channel)
        folder=products/f"IFU-{channel}"
        if not folder.exists():
            missing.append(channel)
            continue
        if channel not in receipts:
            raise ValueError(f"Archive without a matching serial receipt: {channel}")
        proof=json.loads((folder/"riscontro.json").read_bytes())
        matching=(proof["tarBytes"],proof["tarSha256"],proof["peakSampledRssKiB"])
        if matching!=receipts[channel] or proof["rows"]<=0:
            raise ValueError(f"IFU receipt differs: {channel}")
        path=folder/leaf
        digest=proof["products"][leaf]
        size=checked(path,digest)
        rows+=proof["rows"]
        bytes_maps+=size
        state="RECIPE_PRODUCT"
    else:
        static=g["archiveInputs"][edge["asset"]]
        path=root/static["path"]
        digest=static["sha256"]
        size=checked(path,digest,static["bytes"])
        leaf=edge["asset"]
        state=static["status"]
        if tag=="LSF_PROFILE":
            with open_fits(path,memmap=True) as hdus:
                labels=[f"CHAN{i:02d}.SLICE_PARAM" for i in range(1,25)]
                if [h.name for h in hdus[1:]]!=labels or any(
                    len(h.data)!=48 for h in hdus[1:]
                ):
                    raise ValueError("Legacy LSF candidate is missing slice records")
    inputs.append(dict(index=index,role=tag,name=leaf,status=state,sha256=digest,bytes=size,
                       archivePath=path.relative_to(root).as_posix()))
    sof.append(f"/mnt/dsg-sky/input/{leaf} {tag}\n")
if settled!={f"{i:02d}" for i in range(1,25)}:
    raise ValueError("Incomplete historical IFU list")
terminal=lines.count("DSG_SCIBASIC_ALL_OK")==1 and not any(
    l.startswith(("DSG_IFU_ABORT ","DSG_SCIBASIC_ALL_ABORT ","DSG_SCIBASIC_PAIR_FAILED")) for l in lines)
complete=not missing and terminal and len(receipts)==24
report=dict(schema="BKL046_A826_SKY_SOF_READINESS_V1",graphSha256=pin,stage=stage["id"],
            recipe=stage["recipe"],recipeArgs=stage["args"],expectedProducts=stage["outputs"],
            verifiedIfus=24-len(missing),missingIfus=missing,allScibasicStagesCompleted=terminal,
            allInputsVerified=complete,lsfIdentityHistorical=False,recipeExecuted=False,
            verifiedPixelTableBytes=bytes_maps,verifiedPixelRows=rows,inputOrder=inputs)
with output.open("x",encoding="utf-8") as file:
    json.dump(report,file,indent=2,sort_keys=True)
if complete:
    with output.with_suffix(".sof").open("x",encoding="utf-8",newline="\n") as file:
        file.writelines(sof)
print(json.dumps({key:report[key] for key in ("verifiedIfus","missingIfus","verifiedPixelTableBytes","allInputsVerified")}))
