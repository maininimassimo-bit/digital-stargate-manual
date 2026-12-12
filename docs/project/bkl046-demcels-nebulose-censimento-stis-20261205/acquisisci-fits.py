"""Acquire exact public FITS for three independent nebulae with paired DeMCELS maps."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import urlopen

from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS


CENSUS = "35667e77aa68fc200b9d67d7e5bf875bf70385c39f1d48d0b9a8d6bfc70a44a2"
TARGETS = {"LMC-SMP-18", "LMC-SMP-19", "LMC-SMP-30"}


def get(path, url):
    if not path.exists():
        with urlopen(url, timeout=60) as response:
            assert urlsplit(response.geturl()).hostname in ("mast.stsci.edu","datalab.noirlab.edu","archive.stsci.edu")
            raw=response.read(25*1024**2+1)
        assert 0<len(raw)<=25*1024**2 and raw.startswith(b"SIMPLE  =")
        with path.open("xb") as file:
            file.write(raw)
    return dict(file=path.name,url=url,bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())


def spectrum(root, name, opt_elem, target):
    url="https://mast.stsci.edu/api/v0.1/Download/file?"+urlencode({"uri":"mast:HST/product/"+name})
    pin=get(root/name,url)
    with fits.open(root/name,memmap=False) as ff:
        ff.verify("exception")
        assert ff[0].header["OPT_ELEM"]==opt_elem
        assert ff[0].header["TARGNAME"] == target
        assert {h.name for h in ff} >= {"SCI","ERR","DQ"}
        return pin|dict(opticalElement=opt_elem,secondsBySci=[h.header["EXPTIME"] for h in ff if h.name=="SCI"],
                        aperture=ff[0].header["APERTURE"],tile=None)


def demcels(root,product, position,tile):
    name=f"{root.name}-{product}"
    q=urlencode(dict(col="demcels_dr1",siaRef=product,extn=0,
                     POS=f"{position.ra.deg:.9f},{position.dec.deg:.9f}",SIZE="0.017,0.017"),safe=",/")
    url="https://datalab.noirlab.edu/svc/cutout?"+q
    pin=get(root/name,url)
    with fits.open(root/name,memmap=False) as ff:
        ff.verify("exception")
        x,y=WCS(ff[0].header).celestial.world_to_pixel(position)
        ny,nx=ff[0].shape
        return pin|dict(tile=tile,positionXY=[float(x),float(y)],
                        centerHasMargin=bool(8<=x<nx-8 and 8<=y<ny-8),seconds=ff[0].header["EXPTIME"])


def acquire(root,row):
    target=row["target"]
    target_root=root/target
    target_root.mkdir(exist_ok=True)
    observed=sorted((o for o in row["observations"] if o["element"]=="G750M"),
                    key=lambda o:o["seconds"],reverse=True)
    direct=max((o for o in row["observations"] if o["element"]=="MIRVIS"),key=lambda o:o["seconds"])
    inputs=[(direct["id"]+"_crj.fits","MIRVIS"),
            (observed[0]["id"]+"_crj.fits","G750M"),(observed[1]["id"]+"_flt.fits","G750M")]
    references=[spectrum(target_root,name,elem,target) for name,elem in inputs]
    pos=SkyCoord(*row["positionJ2000"],unit=("hourangle","deg"))
    tiles={tile:[demcels(target_root,product,pos,tile) for _,product in sorted(selected.items())]
           for tile,selected in row["sameTileMatchedCandidates"].items()}
    assert all(f["centerHasMargin"] for ff in tiles.values() for f in ff)
    return dict(target=target,hstTargetJ2000=row["positionJ2000"],hst=references,demcelsTiles=tiles)


def main(root,output):
    raw=(root/"riscontro.json").read_bytes()
    assert sha256(raw).hexdigest()==CENSUS
    targets=[row for row in json.loads(raw)["rows"] if row["target"] in TARGETS]
    assert len(targets)==3
    fits_root=root/"fits"
    fits_root.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        report=list(pool.map(lambda row:acquire(fits_root,row),targets))
    data=dict(schema="BKL046_DEMCELS_STIS_PN_FITS_JOIN_V1",censusSha256=CENSUS,report=report,
              spatialResponseMeasured=False)
    with output.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
