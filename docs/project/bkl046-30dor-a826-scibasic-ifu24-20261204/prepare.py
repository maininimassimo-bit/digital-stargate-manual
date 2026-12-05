"""Extract byte-identical FITS HDUs for one real IFU, with the original SOF order."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import shutil
import sys

root, graph, runtime, work=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
from astropy.io.fits import open as open_fits

raw=graph.read_bytes()
if sha256(raw).hexdigest()!="6e3847226f5bb89b5351bb99f482f379910c647ac28c22a27ae4c7841afe9255":
    raise ValueError("Unexpected graph")
g=json.loads(raw)
row=g["orderedStages"][0]
if (row["id"],row["recipe"],row["args"])!=("MUSE.2014-08-19T08:39:12.569","muse_scibasic",["--nifu=-1"]):
    raise ValueError("Unexpected observing stage")
selectors={
    "SKY":("CHAN24",), "ILLUM":("CHAN24",),
    "MASTER_BIAS":("CHAN24.DATA","CHAN24.DQ","CHAN24.STAT"),
    "MASTER_FLAT":("CHAN24.DATA","CHAN24.DQ","CHAN24.STAT"),
    "TRACE_TABLE":("CHAN24",), "WAVECAL_TABLE":("CHAN24",),
    "LSF_PROFILE":("CHAN24.SLICE_PARAM",),
}
reports, sof, checks=[], [], []
for index, e in enumerate(row["sof"],1):
    tag=e["role"]
    record=g["archiveInputs"][e["asset"]]
    path=root/record["path"]
    if path.stat().st_size!=record["bytes"]:
        raise ValueError(f"Source size mismatch: {path}")
    name=f"{index:02d}-{tag.lower()}.fits"+(".fz" if path.suffix==".fz" else "")
    target=work/name
    included=selectors.get(tag)
    ranges=[]
    with open_fits(path,memmap=True) as hdus, target.open("xb") as out, path.open("rb") as source:
        wanted=("PRIMARY",*included) if included else None
        if wanted and any(sum(h.name==key for h in hdus)!=1 for key in wanted):
            raise ValueError(f"Ambiguous input extensions: {tag}")
        for i,hdu in enumerate(hdus):
            if wanted and hdu.name not in wanted:
                continue
            info=hdus.fileinfo(i)
            first=info["hdrLoc"]
            size=info["datLoc"]+info["datSpan"]-first
            ranges.append(dict(hdu=hdu.name,offset=first,length=size))
            source.seek(first)
            left=size
            while left:
                chunk=source.read(min(4*1024*1024,left))
                if not chunk:
                    raise EOFError(tag)
                out.write(chunk)
                left-=len(chunk)
    with target.open("rb") as f:
        digest=file_digest(f,"sha256").hexdigest()
    if included is None and digest!=record["sha256"]:
        raise ValueError(f"Unchanged input digest mismatch: {tag}")
    with open_fits(target,memmap=True) as hdus:
        hdus.verify("exception")
        if [h.name for h in hdus]!=[r["hdu"] for r in ranges]:
            raise ValueError(f"Output HDU order differs: {tag}")
    reports.append(dict(tag=tag,name=name,ranges=ranges,source=record,transferredSha256=digest,bytes=target.stat().st_size))
    sof.append(f"/mnt/dsg-a826/{name} {tag}\n")
    checks.append(f"{digest}  {name}\n")
    print(f"{tag}: {target.stat().st_size}",flush=True)
(work/"stage.sof").write_bytes("".join(sof).encode())
(work/"SHA256SUMS").write_bytes("".join(checks).encode())
(work/"inputs.json").write_text(json.dumps(dict(stage=row["id"],nifu=24,inputs=reports),
                              indent=2,sort_keys=True)+"\n",encoding="utf-8")