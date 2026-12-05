from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
from shutil import copyfileobj
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

BASE = {
 "NGC-7318B-UVIS1": ("iacr51nyq","iacr51njq","iacr51ocq"),
 "NGC-7318B-UVIS3": ("iacr03xaq","iacr03x6q","iacr03xhq"),
 "NGC-7318B-UVIS4": ("iacr04ayq","iacr04auq","iacr04bdq"),
}
def dump(path,obj):
    data=(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f"Frozen record changed: {path.name}")
    else:
        with path.open("xb") as f:
            f.write(data)
    return sha256(data).hexdigest()

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def fetch(root, obs):
    uri="mast:HST/product/"+obs+"_flc.fits"
    url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":uri})
    path=root/"source"/(obs+"_flc.fits")
    if not path.exists():
        with urlopen(url,timeout=60) as response:
            size=int(response.headers["Content-Length"])
            if response.status!=200 or not 0<size<=250*1024**2 or size%2880!=0:
                raise ValueError(f"Unexpected response for {obs}")
            preview=response.read(2880)
            if not preview.startswith(b"SIMPLE  =") or len(preview)!=2880:
                raise ValueError(f"Unexpected FITS signature: {obs}")
            staging=path.with_suffix(".part")
            with staging.open("xb") as output:
                output.write(preview)
                copyfileobj(response,output,1024*1024)
        if staging.stat().st_size!=size:
            raise ValueError(f"Incomplete FITS: {obs}")
        staging.rename(path)
    return dict(observation=obs,url=url,bytes=path.stat().st_size,sha256=digest(path))

def main():
    root,predecessor=map(Path,sys.argv[1:])
    raw=(predecessor/"catalogo.json").read_bytes()
    lookup={r["obs_id"]:r for r in json.loads(raw)["data"]}
    for target, ids in BASE.items():
        for obs in ids:
            row=lookup[obs]
            expected=(target,"F606W",450,"11502","PUBLIC")
            if tuple(row[k] for k in ("target_name","filters","t_exptime","proposal_id","dataRights"))!=expected:
                raise ValueError(f"Unexpected catalog entry: {obs}")
    base=json.loads((predecessor/"acquisizione.json").read_bytes())
    pins={r["observation"]:r["entries"][0]["sha256"] for r in base["records"] if r["band"]=="F606W"}
    if set(pins)!={v[0] for v in BASE.values()}:
        raise ValueError("Anchor inventory differs")
    spec=dict(schema="BKL046_WFC3_F606W_REPEATABILITY_V1",program=11502,band="F606W",exposureSeconds=450,
              pairs=BASE,anchorSha256=pins,catalogSha256=sha256(raw).hexdigest(),
              maxRepeatSpanDays=0.13,margins=40,matchRadiusPx=2.0,negativeControlShiftPx=12.0,
              minPeakSignalElectron=200,minRepeatPeakElectron=70,minRepeatPeakFraction=0.35,
              uncertainIfAnyCoreDQ=True,repeatMinimumSNR=5,localSkyAnnulusPx=[16,22],
              requireBothRepeatsForAnAbsenceLabel=True,gaiaForPositiveControl=True,
              originalProtocolSha256=digest(predecessor/"protocollo.json"),
              originalMeasurementSha256=digest(predecessor/"misura.py"))
    pin=dump(root/"protocollo.json",spec)
    (root/"source").mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        downloaded=list(pool.map(lambda obs: fetch(root,obs),sorted(obs for ids in BASE.values() for obs in ids[1:])))
    dump(root/"acquisizione.json",dict(protocolSha256=pin,records=downloaded))
    print(f"{len(downloaded)} repeat exposures verified",flush=True)
if __name__=="__main__":
    main()

