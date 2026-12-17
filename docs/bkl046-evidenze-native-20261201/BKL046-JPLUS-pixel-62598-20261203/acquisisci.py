from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import urlopen


INPUT_SHA256="d3e04807403d4250f604606d35cc25de29acaaa81459e42b036e8640a9484ad6"
BASE="https://archive.cefca.es/catalogues/vo/siap/jplus-dr2/get_fits_cutout"
BANDS=("J0378","J0395","gSDSS","rSDSS")


def main():
    root, upstream, packages=map(Path,sys.argv[1:])
    sys.path.insert(0,str(packages))
    from astropy.io import fits
    from io import BytesIO

    source=upstream.read_bytes()
    if sha256(source).hexdigest()!=INPUT_SHA256:raise ValueError("Frozen cohort differs")
    survey=json.loads(source)
    chosen=[(x["nativeRow"],x["candidateRows"][0]) for x in survey["rows"] if x["coneCandidates"]==1]
    if [r[0] for r in chosen]!=[567,626] or {r[1]["tile_id"] for r in chosen}!={"62598"}:
        raise ValueError("Unexpected target pair or tile")
    filters={r["name"]:int(r["filter_id"]) for r in survey["filterIds"]}

    def download(job):
        (row,point),band,weight=job
        args=dict(id=point["tile_id"], ra=point["alpha_j2000"], dec=point["delta_j2000"],
                  width=".012",height=".012",filter=filters[band],weight=int(weight))
        kind="weight" if weight else "science"
        name=f"{row}-{band}-{kind}.fits"
        url=BASE+"?"+urlencode(args)
        path=root/name
        with urlopen(url,timeout=22) as agent: raw=agent.read(600_001)
        with urlopen(url,timeout=22) as agent: repeated=agent.read(600_001)
        if repeated!=raw or (path.exists() and path.read_bytes()!=raw):
            raise ValueError(f"Non-reproducible service response: {name}")
        if len(raw)>600_000 or not raw.startswith(b"SIMPLE  ="):
            raise ValueError(f"Unexpected FITS for {name}")
        with fits.open(BytesIO(raw)) as hdus:
            data=hdus[0].data
            header=hdus[0].header
            if len(hdus)!=1 or data.shape!=(78,78) or header["FILTER"]!=band or header["OBJECT"]!="J-PLUS-00579":
                raise ValueError(f"Incorrect image or band: {name}")
            header_checksum=hdus[0].verify_checksum()
            header_datasum=hdus[0].verify_datasum()
            info={"filename":name,"url":url,"sha256":sha256(raw).hexdigest(),"bytes":len(raw),
                  "band":band,"nativeRow":row,"kind":kind,
                  "shape":list(data.shape),"tile":point["tile_id"],
                  "fitsHeaderChecksum":header_checksum,"fitsHeaderDatasum":header_datasum,"downloadsEqual":True,
                  "identity":header.get("OBJECT"),"epoch":header.get("MJD-OBS"),
                  "scienceFwhmArcsec":header.get("OAJ PRO FWHMSEXT"),"exposure":header.get("EXPTIME")}
        if not path.exists():
            with path.open("xb") as file:file.write(raw)
        return info
    jobs=[(obj,band,weight) for obj in chosen for band in BANDS for weight in (False,True)]
    with ThreadPoolExecutor(4) as pool:
        files=list(pool.map(download,jobs))
    print(json.dumps(dict(schema="BKL046_JPLUS_DR2_62598_CUTOUTS_V1",upstreamSha256=INPUT_SHA256,
                          dataRelease="J-PLUS DR2",files=files,maskCutoutsIncluded=False),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
