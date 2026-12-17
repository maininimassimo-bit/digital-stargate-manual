import json,sys,time
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError
from urllib.request import urlopen

POS="960836f0a8db3902bccfce9ff167b1fb0ab406a886555c3c69816ac951afdb44"

def save(p,b):
    if p.exists():
        if p.read_bytes()!=b:
            raise ValueError(f"Captured bytes differ: {p}")
    else:
        with p.open("xb") as f: f.write(b)

def main():
    root,source,dep=map(Path,sys.argv[1:4])
    offline="offline" in sys.argv[4:]
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=POS:
        raise ValueError("Exposure selection differs")
    anchors=json.loads(raw)["exposures"]
    if len(anchors)!=24 or len({a["file"] for a in anchors})!=24:
        raise ValueError("Expected unique cohort")
    folder=root/"source"
    folder.mkdir(exist_ok=True)
    def fetch(row):
        obs=row["file"].removesuffix("_flc.fits")
        leaf=obs+"_flt.fits"
        name=folder/leaf
        no=folder/(obs+"-unavailable.json")
        url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":f"mast:HST/product/{leaf}"})
        missing=dict(flc=row["file"],flt=leaf,status=404,url=url)
        if name.exists():
            data=name.read_bytes()
        elif no.exists():
            if json.loads(no.read_bytes())!=missing:
                raise ValueError("Unavailable receipt differs")
            return missing
        elif offline:
            raise FileNotFoundError(name)
        else:
            for retry in range(3):
                try:
                    with urlopen(url,timeout=25) as response:
                        if response.status!=200:
                            raise ValueError(f"Unexpected response: {obs}")
                        data=response.read(12*1024**2+1)
                    break
                except HTTPError as exc:
                    if exc.code==404:
                        save(no,(json.dumps(missing,sort_keys=True)+"\n").encode())
                        return missing
                    if retry==2 or exc.code not in (408,429,500,502,503,504): raise
                    time.sleep(retry+1)
                except (URLError,TimeoutError):
                    if retry==2: raise
                    time.sleep(retry+1)
        if not 1000<len(data)<=12*1024**2:
            raise ValueError("Unexpected FITS length")
        with fits.open(BytesIO(data),checksum=True,memmap=False) as image:
            h=image[0].header
            f,=[x for x in image if x.name=="SCI" and x.header["CCDCHIP"]==row["chip"]]
            err,dq=[image[k,f.header["EXTVER"]] for k in ("ERR","DQ")]
            if (h["ROOTNAME"].lower(),h["PROPOSID"],h["TARGNAME"],h["DETECTOR"],h["EXPTIME"],h["EXPSTART"])!=(
                    obs,11907,"GRW+70D5824","UVIS",row["exptime"],row["mjd"]):
                raise ValueError("FIT product identity differs")
            if list(f.shape[::-1])!=row["shape"] or err.shape!=f.shape or dq.shape!=f.shape:
                raise ValueError("Plane geometry differs")
            checks=[e for e in image if "CHECKSUM" in e.header]
            if any(e.verify_checksum()!=1 for e in checks):
                raise ValueError("FITS checksum differs")
            metadata={k:h.get(k) for k in ("PCTECORR","FILTER","PFLTFILE","DFLTFILE","LFLTFILE","DARKFILE","DRKCFILE",
                                          "PCTETAB","FLUXCORR","CAL_VER")}
        if not name.exists():
            save(name,data)
        return dict(flc=row["file"],flt=leaf,status=200,url=url,bytes=len(data),sha256=sha256(data).hexdigest(),
                    checksumsVerified=len(checks),metadata=metadata)
    with ThreadPoolExecutor(max_workers=8) as pool:
        products=list(pool.map(fetch,anchors))
    rec=dict(schema="BKL046_WFC3_GRW70_FLT_PARTNER_ACQUISITION_V1",exposureRosterSha256=POS,products=products)
    data=(json.dumps(rec,indent=2,sort_keys=True)+"\n").encode()
    save(root/"acquisizione.json",data)
    print(sha256(data).hexdigest(),sum(x["status"]==200 for x in products),len(products),flush=True)
if __name__=="__main__":
    main()
