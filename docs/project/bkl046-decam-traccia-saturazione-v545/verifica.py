import hashlib
import json
from pathlib import Path

here = Path(__file__).parent
root = here.parent
plan = (here / "protocollo.json").read_bytes()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, pin):
    content = path.read_bytes()
    if sha(content) != pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content


loader = root/"BKL046-DECam-S12-raw-instcal-v523/verifica.py"
raw_code = read(loader,"f54563ccf731e16d0279ef46b1df2c4a88c46b21a3fb32078e2f53b4e41c19e2")
scope = {"__file__":str(loader)}
exec(compile(raw_code.decode().split("plan_bytes = ",1)[0],"pinned-same-exposure-loader","exec"),scope)
np,fits=(scope[k] for k in ("np","fits"))
obs=root/"BKL046-DECam-bordi-holdout-FITS-v519"
visits=json.loads(read(obs/"acquisizione.json",
    "95be935b891b20aaa8f2c5ed5d400be6490ab5590ea91d4e60620ef389efeafe"))["visits"]
sources=[
    ("BKL046-DECam-S12-raw-instcal-v523","282fc5d677de9573f72e138ee031c707f6cc58cfa12e951213adfb9820238772",
     "BKL046-DECam-S12-bordo-geometria-v524/riscontro-denso.json","5638051802d333dba71792e574caf87567d28a145c8c9a09ba0e18a17c0a0af1"),
    ("BKL046-DECam-S12-bordo-bersagli-v525","0b6e458418324b60f82adde32ccd98b24cd9a6851b21321bd895718f0713524d",
     "BKL046-DECam-S12-bordo-bersagli-v525/riscontro.json","361728d358d261c01336d8c95ad5a994b68f21f01b899e66507cd7c565db5b35")
]
height,width=4094,2046
y,x=np.indices((height,width),sparse=True)
dx=np.minimum(x,width-1-x)
dy=np.minimum(y,height-1-y)
dist=np.minimum(dx,dy)
regions={"center":dist>=256,"edge16-64":(dist>=16)&(dist<64)&~((dx<96)&(dy<96))}


def confusion(area, saturated, threshold):
    return {"both":int((area&saturated&threshold).sum()),
            "dqOnly":int((area&saturated&~threshold).sum()),
            "thresholdOnly":int((area&~saturated&threshold).sum())}


rows=[]
for name,acq_pin,geom,geom_pin in sources:
    folder=root/name
    receipt=json.loads(read(folder/"acquisizione.json",acq_pin))
    alignment=json.loads(read(root/geom,geom_pin))
    by_visit={cell["visit"]:cell for cell in alignment["results"]}
    for raw in receipt["records"]:
        key=raw["visit"]
        cells=[c for c in by_visit[key]["quadrants"] if c["band"]==[16,64]]
        if len(cells)!=4 or not all(c["passes"] for c in cells):
            raise ValueError("Geometry outside reviewed domain")
        path=folder/raw["file"]
        scope["verify"](path,raw["sha256"])
        head,h,corrected=scope["raw_active"](path)
        with fits.open(path,memmap=False) as image:
            original=image["S12"].data[scope["section"](h["DATASEC"])]
        raw_before=original[1:-1,1:-1]
        raw_after=corrected[1:-1,1:-1]
        parts=[]
        for role in ("sci","dq"):
            meta=visits[key][role]
            path=obs/meta["file"]
            scope["verify"](path,meta["sha256"])
            parts.append(path)
        with fits.open(parts[0],memmap=False) as scene, fits.open(parts[1],memmap=False) as mask:
            sh, dh=scene[0].header,mask[0].header
            identity=("DATE-OBS","EXPNUM","EXPTIME","OBSID","FILTER")
            if any(sh[k]!=head[k] or sh[k]!=dh[k] for k in identity) or sh["PLVER"] not in {"V5.1","V5.2.1","V5.2.3"}:
                raise ValueError("Exposure or mask version differs")
            sci=scene["S12"].data
            dq=mask["S12"].data
            if (sci.shape!=dq.shape or sci.shape!=(height,width) or raw_before.shape!=sci.shape
                    or mask["S12"].header["CCDNUM"]!=23 or scene["S12"].header["CCDNUM"]!=23):
                raise ValueError("S12 domain differs")
            thresholds={amp:float(scene["S12"].header["SATURAT"+amp]) for amp in "AB"}
        saturated=dq==3
        records={}
        for name,region in regions.items():
            for amp,half in (("B",x+1<1024),("A",x+1>=1024)):
                area=region&half
                sample=area&saturated
                cutoff=float(h["SATURAT"+amp])
                known=area&np.isfinite(sci)
                mask_below=sample & np.isfinite(sci)&(sci<thresholds[amp])
                records[name+"/"+amp]={
                    "pixels":int(area.sum()),"dq3":int(sample.sum()),
                    "finiteDq3BelowProcessedHeader":int(mask_below.sum()),
                    "finiteDq3StoredZero":int((sample & (sci==0)).sum()),
                    "finiteDq3ProcessedMax":float(sci[sample & np.isfinite(sci)].max()) if (sample & np.isfinite(sci)).any() else None,
                    "processedThresholdOtherDqCounts":{str(int(k)):int(n) for k,n in
                        zip(*np.unique(dq[known & ~saturated & (sci>=thresholds[amp])],return_counts=True),strict=True)},
                    "rawLiteralThreshold":cutoff,"processedLiteralThreshold":thresholds[amp],
                    "rawBeforeOverscan":confusion(area,saturated,raw_before>=cutoff),
                    "rawAfterOverscan":confusion(area,saturated,raw_after>=cutoff),
                    "processed":confusion(known,saturated,sci>=thresholds[amp])}
        rows.append({"visit":key,"program":raw["proposal"],"pipeline":sh["PLVER"],"strata":records})
print(json.dumps({"schema":json.loads(plan)["schema"],"protocolSha256":sha(plan),
                  "results":rows,"nativeStarted":False,"scientificClosure":False},
                 indent=2,sort_keys=True))
