import json,sys,os
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest,sha256
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

PIN="722e7f4765033bb5a9c1fa437f405cdcda9c2f8e4af38123736c89a924ff66df"
GROUP="15355/SDSSJ134305.302+270623.97/ido202"

def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def main():
    root,source,dep,out=map(Path,sys.argv[1:5])
    offline="offline" in sys.argv[5:]
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    raw=(source/"intestazioni.json").read_bytes()
    if sha256(raw).hexdigest()!=PIN:
        raise ValueError("Header evidence differs")
    d=json.loads(raw)
    if GROUP not in d["qualifiedHeaderGroups"]:
        raise ValueError("Visit lacks header eligibility")
    selected=d["groups"][GROUP]["selected"]
    folder=root/"source"
    folder.mkdir(exist_ok=True)
    def get(row):
        obs=row["obs_id"]
        evidence=d["records"][obs]
        filename=obs+"_flc.fits"
        path=folder/filename
        new=not path.exists()
        candidate=path
        if new:
            if offline:
                raise FileNotFoundError(path)
            candidate=folder/(filename+"."+uuid4().hex+".partial")
        try:
            if new:
                with urlopen(evidence["url"],timeout=50) as response, candidate.open("xb") as f:
                    size=int(response.headers["Content-Length"])
                    if response.status!=200 or not 57600<size<=256*1024**2:
                        raise ValueError(f"Unexpected full response: {obs}")
                    for piece in iter(lambda:response.read(1024**2),b""):
                        f.write(piece)
                        if f.tell()>size:
                            raise ValueError(f"Transfer exceeded response size: {obs}")
                if candidate.stat().st_size!=size:
                    raise ValueError(f"Transfer shorter than response size: {obs}")
            with candidate.open("rb") as f:
                if sha256(f.read(57600)).hexdigest()!=evidence["sha256"]:
                    raise ValueError(f"Prefix differs from header capture: {obs}")
            with fits.open(candidate,memmap=False) as hdus:
                h=hdus[0].header
                if (h["ROOTNAME"].lower(),h["TARGNAME"],h["PROPOSID"],h["FILTER"],h["EXPTIME"])!=(
                        obs,"SDSSJ134305.302+270623.97",15355,row["filters"],row["t_exptime"]):
                    raise ValueError(f"FITS acquisition identity differs: {obs}")
                chips=[]
                for sci in [x for x in hdus if x.name=="SCI"]:
                    err,dq=[hdus[n,sci.header["EXTVER"]] for n in ("ERR","DQ")]
                    if sci.shape!=err.shape or sci.shape!=dq.shape or sci.header["BUNIT"]!="ELECTRONS":
                        raise ValueError(f"FITS plane metadata differs: {obs}")
                    chips.append(dict(chip=sci.header["CCDCHIP"],shape=list(sci.shape)))
                expected={1,2} if row["filters"]=="F606W" else {2}
                if {x["chip"] for x in chips}!=expected:
                    raise ValueError(f"Unexpected UVIS chip inventory: {obs}")
                supplied=[h for h in hdus if "CHECKSUM" in h.header]
                if any(h.verify_checksum()!=1 for h in supplied):
                    raise ValueError(f"FITS checksum differs: {obs}")
            verified=digest(candidate)
            size=candidate.stat().st_size
            if new:
                os.rename(candidate,path)
            print(f"Verified {filename} ({size} bytes)",flush=True)
            return dict(file=filename,sha256=verified,bytes=size,exposureSeconds=row["t_exptime"],band=row["filters"],
                        chips=chips,fitsChecksumsVerified=len(supplied),headerCaptureSha256=evidence["sha256"])
        finally:
            if new and candidate.exists():
                candidate.unlink()
    with ThreadPoolExecutor(max_workers=5) as pool:
        files=list(pool.map(get,selected))
    payload=dict(schema="BKL046_WFC3_SDSS134305_FLC_CAPTURE_V1",visit=GROUP,headerReportSha256=PIN,records=files)
    value=(json.dumps(payload,sort_keys=True,indent=2)+"\n").encode()
    if out.exists():
        if out.read_bytes()!=value:
            raise ValueError("Capture replay differs")
    else:
        with out.open("xb") as f:
            f.write(value)
    print(json.dumps(dict(count=len(files),bytes=sum(f["bytes"] for f in files),sha256=sha256(value).hexdigest())),flush=True)
if __name__=="__main__":
    main()
