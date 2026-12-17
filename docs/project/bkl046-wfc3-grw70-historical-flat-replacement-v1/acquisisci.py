import json,sys,os
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

FILES=("zcv2053si_pfl.fits","zcv20548i_pfl.fits","zcv2054mi_pfl.fits",
       "v8816167i_pfl.fits","v8816169i_pfl.fits","v881616bi_pfl.fits")
URL="https://hst-crds.stsci.edu/unchecked_get/references/hst/"

def main():
    root,dep=map(Path,sys.argv[1:3])
    sys.path.insert(0,str(dep))
    from astropy.io import fits
    offline="offline" in sys.argv[3:]
    def fetch(leaf):
        p=root/"source"/leaf
        new=not p.exists()
        temp=p.with_suffix("."+uuid4().hex+".partial") if new else p
        if new and offline:
            raise FileNotFoundError(p)
        try:
            if new:
                with urlopen(URL+leaf,timeout=55) as r,temp.open("xb") as stream:
                    size=int(r.headers["Content-Length"])
                    if r.status!=200 or not 1000<size<256*1024**2:
                        raise ValueError("Unexpected CRDS response")
                    for block in iter(lambda:r.read(1024**2),b""):
                        stream.write(block)
                        if stream.tell()>size:
                            raise ValueError("CRDS response exceeded Content-Length")
                if temp.stat().st_size!=size:
                    raise ValueError("CRDS response incomplete")
            with fits.open(temp,lazy_load_hdus=False,memmap=False) as g:
                h=g[0].header
                if h["INSTRUME"]!="WFC3" or h["DETECTOR"]!="UVIS":
                    raise ValueError(f"Wrong reference identity: {leaf}")
                chips=[dict(chip=hdu.header["CCDCHIP"],shape=list(hdu.shape)) for hdu in g if hdu.name=="SCI"]
                if {c["chip"] for c in chips}!={1,2}:
                    raise ValueError(f"Incomplete reference chips: {leaf}")
                checksums=[e for e in g if "CHECKSUM" in e.header]
                if any(e.verify_checksum()!=1 for e in checksums):
                    raise ValueError(f"FITS checksum differs: {leaf}")
                meta={k:h.get(k) for k in ("FILTER","INSTRUME","DETECTOR","FILETYPE","USEAFTER","PEDIGREE",
                                           "CCDAMP","BINAXIS1","BINAXIS2")}
            with temp.open("rb") as f:
                digest=file_digest(f,"sha256").hexdigest()
            if new:
                os.rename(temp,p)
            print(leaf,p.stat().st_size,digest,flush=True)
            return dict(filename=leaf,url=URL+leaf,bytes=p.stat().st_size,sha256=digest,metadata=meta,chips=chips,
                        checksums=len(checksums))
        finally:
            if new and temp.exists():
                temp.unlink()
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(fetch,FILES))
    data=(json.dumps(dict(schema="BKL046_WFC3_HISTORICAL_FLATS_ACQUISITION_V1",files=rows),sort_keys=True,indent=2)+"\n").encode()
    path=root/"acquisizione.json"
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("Existing reference receipt differs")
    else:
        with path.open("xb") as f:
            f.write(data)
if __name__=="__main__":
    main()
