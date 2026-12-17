"""Reopen the registered copies with the exact STWCS wheel used in the Linux replay."""
from hashlib import file_digest
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile

base=Path(__file__).resolve().parent
old=Path(r"O:\BKL046-NGC288-drizzle-replay-v1")
names=("stwcs-1.7.7-py3-none-any.whl","stsci_tools-4.3.1-py3-none-any.whl")
dep=base/"local-wheels"
def digest(path):
    with path.open("rb") as f:return file_digest(f,"sha256").hexdigest()
def setup():
    lock=old/"wheelhouse.json"
    pins={r["file"]:r for r in json.loads(lock.read_bytes())}
    verify=sys.argv[1:]==["--verify"]
    assert verify or not sys.argv[1:]
    if not verify:dep.mkdir()
    for name in names:
        wheel=old/"wheelhouse"/name
        assert digest(wheel)==pins[name]["sha256"]
        with ZipFile(wheel) as z:
            for item in z.infolist():
                if item.is_dir():continue
                leaf=PurePosixPath(item.filename)
                assert not leaf.is_absolute() and ".." not in leaf.parts
                target=dep.joinpath(*leaf.parts)
                raw=z.read(item)
                if verify:
                    assert target.read_bytes()==raw
                else:
                    target.parent.mkdir(exist_ok=True,parents=True)
                    with target.open("xb") as f:f.write(raw)
    sys.path[:0]=[r"O:\BKL046-ACS-WFC-runtime-7.2.0",str(dep)]
    return verify,{n:pins[n]["sha256"] for n in names}
def main():
    verify,wheels=setup()
    from astropy.io import fits
    from astropy.wcs import WCS
    import numpy as np
    from stwcs.wcsutil import HSTWCS
    manifest=base/"riscontro-serializzazione-wcs.json"
    files=json.loads(manifest.read_bytes())["files"]
    results={}
    for root,row in files.items():
        path=base/"registered"/f"{root}_flc.fits"
        assert digest(path)==row["registeredSha256"]
        per_chip={}
        with fits.open(path,memmap=False) as h:
            for i in (1,2):
                reference=WCS(h["SCI",i].header,fobj=h)
                w=HSTWCS(str(path),ext=("SCI",i))
                assert w.wcs.name=="BKL046-FPR-AFFINE-01" and w.has_distortion
                y,x=np.mgrid[32:2000:128,32:4000:128]
                pixels=np.column_stack((x.ravel(),y.ravel()))
                sky=reference.all_pix2world(pixels,0)
                p=w.all_world2pix(sky,0,quiet=True)
                residual=np.linalg.norm(p-pixels,axis=1)
                assert np.isfinite(residual).all() and residual.max()<.001
                per_chip[str(h["SCI",i].header["CCDCHIP"])]=dict(wcsName=w.wcs.name,
                    distortion=True,count=len(residual),maximumRoundTripPx=float(residual.max()))
        results[root]=per_chip
    doc=dict(windowsReadback=True,linuxGuestExecution=False,wheels=wheels,
        fitsReceiptSha256=digest(manifest),results=results,scientificClosures=0)
    raw=(json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    out=base/"riscontro-stwcs.json"
    if verify:assert out.read_bytes()==raw
    else:
        with out.open("xb") as f:f.write(raw)
    print(json.dumps(doc))
if __name__=="__main__":
    main()

