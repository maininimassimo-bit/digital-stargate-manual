"""Check the digital high-count population of the explicitly named raw IFUs."""
from hashlib import file_digest,sha256
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

output,root,runtime=map(Path,sys.argv[1:])
sys.path.insert(0,str(runtime))
import numpy as np
from astropy.io import fits

work=Path(__file__).parent
manifest_pin="3c2f34e1c4465b6d75f3b1ebde34932946fffc910320ba882c8488ee72b19406"
warning_pin="1ad1c9f83516c40831c067310ba06b50cadc6e2049c4617c1862ef5d0f0fe113"

def checked(path,pin):
    content=path.read_bytes()
    if sha256(content).hexdigest()!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content

manifest=json.loads(checked(work/"acquisizione.json",manifest_pin))
warnings=json.loads(checked(root/"BKL046-30Dor-A826-origine-e-archivio-20261204"/"riscontro.json",warning_pin))
alerts={row["raw"]:row["pixels"] for row in warnings["records"]["A826"]["warnings"]}
rows=[]
for item in manifest["detectorFiles"]:
    path=work/item["name"]
    with path.open("rb") as stream:
        if path.stat().st_size!=item["bytes"] or file_digest(stream,"sha256").hexdigest()!=item["sha256"]:
            raise ValueError("Detector exposure bytes differ")
    stats={}
    with fits.open(path,memmap=True) as f:
        for name in ("CHAN24","CHAN23"):
            if sum(h.name==name for h in f)!=1:
                raise ValueError("IFU extension not unique")
            image=f[name].data
            if image.shape!=(4240,4224) or image.dtype.kind not in "ui":
                raise ValueError("Raw IFU geometry or scaling differs")
            expected=alerts.get(item["id"]) if name=="CHAN24" else None
            if expected:
                flat=image.ravel()
                split=len(flat)-expected
                partition=np.partition(flat,(split-1,split))
                exact_counts_only_if_above=[int(partition[split-1]),int(partition[split])]
            else:
                exact_counts_only_if_above=None
            stats[name]=dict(shape=list(image.shape),dtype=str(image.dtype),min=int(image.min()),max=int(image.max()),
                             countsAtLeast={n:int(np.count_nonzero(image>=n)) for n in (60000,64000,65000,65500,65535)},
                             separatingLevelsForQcCount=exact_counts_only_if_above)
    rows.append(dict(id=item["id"],warningPixels=alerts.get(item["id"]),ifuStats=stats))
associations=[]
for row in manifest["calibrationTables"]:
    doc=ElementTree.fromstring(checked(work/row["name"],row["sha256"]))
    count=len(doc.findall(".//{*}TR"))
    if count!=row["rows"] or count==0:
        raise ValueError("Empty or changed CalSelector result")
    associations.append(dict(id=row["id"],rows=count,sha256=row["sha256"]))
result=dict(schema="BKL046_30DOR_RAW_IFU_LEVELS_V1",manifestSha256=manifest_pin,warningReportSha256=warning_pin,
            detectorStatistics=rows,calibrationAssociations=associations,
            fixedSkyMappingEstablished=False,saturationCauseEstablished=False,nativeExecutions=0,scientificClosures=0)
with output.open("x",encoding="utf-8",newline="\n") as f:
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False),file=f)
