from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

from astropy.io import fits


ENDPOINT="https://dataportal.eso.org/dataPortal/soda/sync"


def read(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError(f"{path.name}: hash mismatch")
    return raw


def acquire(directory,case,band,centre,radius):
    i,product=case
    params=dict(ID=product, BAND=" ".join(format(x,".15g") for x in band),
                CIRCLE=" ".join(format(x,".15g") for x in (*centre,radius)))
    url=ENDPOINT+"?"+urllib.parse.urlencode(params)
    path=directory/f"visita-{i}.fits"
    req=urllib.request.Request(url,headers={"User-Agent":"DigitalStarGate-archive-audit/1.0"})
    size=0
    digest=hashlib.sha256()
    with urllib.request.urlopen(req,timeout=100) as response,path.open("xb") as file:
        while part:=response.read(1024*1024):
            if size==0 and not part.startswith(b"SIMPLE  ="):
                raise ValueError("SODA did not return FITS")
            size+=len(part)
            if size>85_000_000:
                raise ValueError("SODA output exceeds bound")
            digest.update(part)
            file.write(part)
    if size%2880:
        raise ValueError("Incomplete FITS")
    with fits.open(path,memmap=True) as f:
        assert f[0].header["INSTRUME"]=="MUSE"
        shapes={h.name:list(h.shape) for h in f if h.is_image and len(h.shape)>=3}
        if not shapes or len({tuple(s) for s in shapes.values()})!=1:
            raise ValueError("FITS data/variance cube geometry invalid")
        return dict(product=product,name=path.name,mjd=float(f[0].header["MJD-OBS"]),
                    declaredExposure=f[0].header.get("EXPTIME"), shapes=shapes,size=size,
                    retrievalUrl=url,sha256=digest.hexdigest())


def main():
    directory, index, controls, gaia=map(Path,sys.argv[1:])
    plan_bytes=(directory/"piano.json").read_bytes()
    plan=json.loads(plan_bytes)
    archived=list(csv.DictReader(read(index,plan["productIndexSHA256"]).decode().splitlines()))
    ids={row["obs_publisher_did"]:row for row in archived}
    assert len(archived)==len(ids)==20
    hst=json.loads(read(controls,plan["hstControlSHA256"]))
    gaia_rows={row["source_id"]:row for row in csv.DictReader(read(gaia,plan["gaiaCatalogueSHA256"]).decode().splitlines())}
    roster=[plan["source"]]+[row["sourceId"] for row in hst["controls"]
        if any(c["band"]=="F487N" and c["radiusPixel"]==5 and c["status"]=="measured" for c in row["bandContrast"])]
    assert len(set(roster))==10 and all(s in gaia_rows for s in roster)
    assert all(float(ids[p]["em_min"])<=plan["bandMeters"][0]<plan["bandMeters"][1]<=float(ids[p]["em_max"])
               for p in plan["products"])
    arguments=enumerate(plan["products"],1)
    with ThreadPoolExecutor(max_workers=2) as pool:
        received=list(pool.map(lambda p:acquire(directory,p,plan["bandMeters"],plan["centreDeg"],plan["sodaRadiusDeg"]), arguments))
    assert abs(received[1]["mjd"]-received[0]["mjd"])>365
    result=dict(schema="BKL046_NGC1850_HBETA_HST_MUSE_CUTOUTS_V1",frozenPlanSha256=hashlib.sha256(plan_bytes).hexdigest(),
                roster=roster,nominalArchiveEntries=[ids[p] for p in plan["products"]],files=received,
                registrationVerified=False,spectralProfilesMeasured=False,independentSpectrumQualified=False)
    with (directory/"acquisizione.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
