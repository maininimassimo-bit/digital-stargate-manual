import json, sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

PIN="722e7f4765033bb5a9c1fa437f405cdcda9c2f8e4af38123736c89a924ff66df"

def main():
    root,dep,out=map(Path,sys.argv[1:4])
    offline="offline" in sys.argv[4:]
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    header=(root/"intestazioni.json").read_bytes()
    if sha256(header).hexdigest()!=PIN:
        raise ValueError("Pinned header report differs")
    audit=json.loads(header)
    chosen=min(audit["qualifiedHeaderGroups"],key=lambda k:(audit["groups"][k]["program"],k))
    group=audit["groups"][chosen]
    selected=group["selected"]
    folder=root/"m15"
    folder.mkdir(exist_ok=True)
    def get(row):
        obs=row["obs_id"]
        evidence=audit["records"][obs]
        path=folder/(obs+"_flc.fits")
        if path.exists():
            raw=path.read_bytes()
        else:
            if offline:
                raise FileNotFoundError(path)
            with urlopen(evidence["url"],timeout=45) as resp:
                if resp.status!=200:
                    raise ValueError(f"Unexpected full response: {obs}")
                raw=resp.read(48*1024**2+1)
        if len(raw)>48*1024**2 or sha256(raw[:57600]).hexdigest()!=evidence["sha256"]:
            raise ValueError(f"FLC prefix differs from capture: {obs}")
        from io import BytesIO
        with fits.open(BytesIO(raw),checksum=True) as image:
            chips=[]
            for layer in (item for item in image if item.name=="SCI"):
                number=layer.header["EXTVER"]
                err=image["ERR",number]
                dq=image["DQ",number]
                if layer.shape!=err.shape or layer.shape!=dq.shape or layer.header["BUNIT"]!="ELECTRONS":
                    raise ValueError(f"Invalid SCI/ERR/DQ representation: {obs}")
                chips.append(dict(chip=layer.header["CCDCHIP"],shape=list(layer.shape)))
            if not chips:
                raise ValueError(f"Missing science planes: {obs}")
            supplied=[item for item in image if "CHECKSUM" in item.header]
            if any(item.verify_checksum()!=1 for item in supplied):
                raise ValueError(f"FITS checksum differs: {obs}")
            digests=len(supplied)
        if not path.exists():
            with path.open("xb") as f:
                f.write(raw)
        return dict(file=path.name,bytes=len(raw),sha256=sha256(raw).hexdigest(),band=row["filters"],chips=chips,
                    headerCaptureSha256=evidence["sha256"],fitsChecksumsVerified=digests,exposureSeconds=row["t_exptime"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        receipts=list(pool.map(get,selected))
    output=dict(schema="BKL046_WFC3_ASSOCIATION_FLC_CAPTURE_V1",visit=chosen,headerReportSha256=PIN,
                selection="First qualifying program numerically",records=receipts)
    encoded=(json.dumps(output,indent=2,sort_keys=True)+"\n").encode()
    if out.exists():
        if out.read_bytes()!=encoded:
            raise ValueError(f"Capture replay differs: {out}")
    else:
        with out.open("xb") as f:
            f.write(encoded)
    print(json.dumps(dict(visit=chosen,files=len(receipts),captureSha256=sha256(encoded).hexdigest(),
                          bytes=sum(item["bytes"] for item in receipts))),flush=True)
if __name__=="__main__":
    main()
