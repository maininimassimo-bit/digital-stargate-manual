import hashlib
import itertools
import json
from pathlib import Path

here=Path(__file__).parent
root=here.parent
plan=(here/"protocollo.json").read_bytes()
sha=lambda data:hashlib.sha256(data).hexdigest()


def read(path,pin):
    content=path.read_bytes()
    if sha(content)!=pin:
        raise ValueError(f"Pin differs: {path.name}")
    return content


loader=root/"BKL046-DECam-S12-raw-instcal-v523/verifica.py"
raw_code=read(loader,"f54563ccf731e16d0279ef46b1df2c4a88c46b21a3fb32078e2f53b4e41c19e2")
scope={"__file__":str(loader)}
exec(compile(raw_code.decode().split("plan_bytes = ",1)[0],"pinned-s12-overscan-loader","exec"),scope)
np=scope["np"]

source=root/"BKL046-DECam-S12-geometria-bias-media10-v536"
receipt=json.loads(read(source/"acquisizione.json",
    "f76f1d9f1308985c4d560593e5a21bbf61e97fde1872cd9e23c31c1e0886fb83"))
groups={}
for row in receipt["records"]:
    groups.setdefault(row["window"],[]).append(row)
if len(groups)!=3 or any(len(rows)!=10 for rows in groups.values()):
    raise ValueError("Pinned night coverage differs")
if len({r["archiveMd5"] for rows in groups.values() for r in rows})!=30:
    raise ValueError("Acquisition reused")


def load(row):
    if any(v!={"checksum":1,"datasum":1} for v in row["checksums"]):
        raise ValueError("FITS checksum differs")
    path=source/row["file"]
    scope["verify"](path,row["sha256"])
    head,h,image=scope["raw_active"](path)
    if h["DETSEC"]!="[10241:12288,18433:22528]" or head["OBSTYPE"]!="zero" or head["EXPTIME"]!=0:
        raise ValueError("Wrong detector or exposure")
    return image


def variance(s):
    v=float(np.var(s,dtype=np.float64,ddof=1))
    if not np.isfinite(v) or v<=0:
        raise ValueError("Invalid measured variance")
    return v


def correlate(a,b):
    return float(np.corrcoef(a.ravel(),b.ravel())[0,1])


def summarize(s,seed):
    pool=np.random.Generator(np.random.PCG64(seed)).permutation(s.reshape(-1)).reshape(s.shape)
    marginal=variance(s)
    cells={}
    for side in (4,8,16):
        def sums(a):
            h,w=a.shape
            return a.reshape(h//side,side,w//side,side).sum(axis=(1,3),dtype=np.float64)
        real,control=sums(s),sums(pool)
        expected=marginal*side*side
        cells[str(side)]={"apertureCount":int(real.size),"independentAduVariance":expected,
                          "observedAduVariance":variance(real),
                          "varianceRatio":variance(real)/expected,
                          "shuffledVarianceRatio":variance(control)/expected}
    return {"marginalAduVariance":marginal,"adjacentXCorrelation":correlate(s[:,:-1],s[:,1:]),
            "adjacentYCorrelation":correlate(s[:-1,:],s[1:,:]),"squareApertures":cells}


results=[]
for night,rows in sorted(groups.items()):
    for idx,(a,b) in enumerate(itertools.batched(rows,2)):
        delta=(load(a).astype(np.float64)-load(b))/np.sqrt(2)
        halves={}
        for amp,lo in (("B",256),("A",1280)):
            region=delta[512:3584,lo:lo+512]
            seed=int(sha((a["archiveMd5"]+b["archiveMd5"]+amp).encode())[:16],16)
            halves[amp]=summarize(region,seed)
        results.append({"nightId":night,"pairIndex":idx,"archiveInputs":[a["archiveMd5"],b["archiveMd5"]],
                        "amplifiers":halves})
print(json.dumps({"schema":"BKL046_DECAM_S12_RAW_BIAS_APERTURE_NOISE_V1",
                  "protocolSha256":sha(plan),"results":results,
                  "nativeStarted":False,"scientificClosure":False},indent=2,sort_keys=True))
