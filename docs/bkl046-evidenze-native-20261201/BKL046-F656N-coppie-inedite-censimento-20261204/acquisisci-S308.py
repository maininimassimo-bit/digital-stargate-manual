from hashlib import sha256
import json
from pathlib import Path
import sys
import urllib.request

PAIR=("ic2b01alq","ic2b02frq")
GEOM="1ecaabaa27dbee7c16ad6e91ea25a7c28db3fae2c01857027355b65da7c95ffd"
SECOND="a9edae6fe874f3265c75357e1b21bfb0abd2bfed78525a8b2439685b2218886b"
HERE=Path(__file__).parent

def read(name,pin):
    raw=(HERE/name).read_bytes()
    if sha256(raw).hexdigest()!=pin:
        raise ValueError(f"Geometry changed: {name}")
    return json.loads(raw)

def write(name,data):
    with (HERE/name).open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")

def main():
    first=read("misura.json",GEOM)
    second=read("riscontro-chip1.json",SECOND)
    group="IC2B010C0/IC2B020A0"
    def only(rows):
        return next(row for row in rows if tuple(row["exposures"])==PAIR)
    a=only(next(p["pairs"] for p in first["pointings"] if "/".join(p["datasets"])==group))
    b=only(second["pointings"][group])
    count=[x+y for x,y in zip(a["groups"],b["groups"],strict=True)]
    if count!=[24,20,22]:
        raise ValueError("Frozen screening counts changed")
    write("protocollo-S308-DQ.json",dict(schema="BKL046_F656N_S308_JOINT_DQ_V1",
        pair=PAIR,firstGeometrySha256=GEOM,secondGeometrySha256=SECOND,
        geometricCountsByChip={"1":b["groups"],"2":a["groups"]},pooledCountsOnlyDiagnostic=count,
        requiredPerGroup=20,supportRadiiPixel=[1.85,3,5.6],
        originalCalibrationDetector=2,crossChipCalibrationQualified=False))
    result=[]
    for key in PAIR:
        row=first["exposures"][key]
        path=HERE/(key+"-flc.fits")
        req=urllib.request.Request(row["url"]+"?dsg-f656n-s308-full=1",headers={"Accept-Encoding":"identity"})
        body=sha256()
        with urllib.request.urlopen(req,timeout=60) as response,(path.with_suffix(".part")).open("xb") as f:
            if response.status!=200 or int(response.headers["Content-Length"])!=row["size"]:
                raise ValueError("Full product differs")
            prefix=response.read(57600)
            if sha256(prefix).hexdigest()!=row["sha256"]:
                raise ValueError("Full product no longer matches prefix")
            f.write(prefix)
            body.update(prefix)
            while chunk:=response.read(1<<20):
                f.write(chunk)
                body.update(chunk)
        part=path.with_suffix(".part")
        if part.stat().st_size!=row["size"]:
            raise ValueError("Truncated product")
        part.rename(path)
        result.append(dict(file=path.name,root=key,bytes=row["size"],sha256=body.hexdigest(),
                           headerSha256=row["sha256"],url=row["url"]))
        print(key,body.hexdigest(),flush=True)
    write("ingressi-S308.json",dict(files=result))
if __name__=="__main__":
    main()

