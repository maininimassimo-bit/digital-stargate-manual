"""Retrieve the three direct ancillary EMMI images and verify independent rereads."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

from astropy.io import fits
from unlzw3 import unlzw


CASES = (
    "ONTT.1993-01-04T02:29:02.000",
    "ONTT.1993-01-04T02:32:54.000",
    "ONTT.1993-01-04T02:41:34.000",
)
TIME_CARD = re.compile(rb"(COMMENT processed by hotfly version 2\.[01] on )\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}(?= UT)")


def retrieve(url):
    with urlopen(url, timeout=16) as response:
        wire = response.read(12*1024*1024+1)
        n = response.headers.get("Content-Length")
        if response.status != 200 or not wire.startswith(b"\x1f\x9d") or len(wire) > 12*1024*1024:
            raise ValueError(f"{url}: unexpected archive response")
        if n is not None and len(wire) != int(n):
            raise ValueError(f"{url}: incomplete HTTP entity")
    return wire


def parse(wire, ident):
    payload=unlzw(wire)
    with fits.open(BytesIO(payload),checksum=True,memmap=False) as image:
        image.verify("exception")
        if len(image)!=1 or image[0].header["ARCFILE"]!=ident+".fits" or image[0].data.ndim!=2:
            raise ValueError(f"{ident}: invalid FITS identity or layout")
        h=image[0].header
        info=image[0].fileinfo()
        if info["datLoc"]+info["datSpan"] != len(payload):
            raise ValueError(f"{ident}: FITS size inconsistent")
        header, raster = payload[:info["datLoc"]], payload[info["datLoc"]:]
        normalized,n=TIME_CARD.subn(rb"\g<1>0000-00-00T00:00:00.000",header)
        if n!=1:
            raise ValueError(f"{ident}: unexplained Hotfly metadata")
        keys=("OBJECT","EXPTIME","ESO INS FILT1 ID","ESO INS OPTI-3 NO","ESO INS OPTI-9 NO",
              "ESO INS OPTI-9 TYPE","ESO DET FRAM CDELT1","ESO DET FRAM CDELT2")
        metadata={key:h[key] for key in keys if key in h}
        optics={key:h[key] for key in h if key.startswith("ESO INS OPTI-") and key.endswith((" TYPE"," ID"," NAME"))}
        return raster, normalized, metadata, optics


def acquire(job):
    directory, ident=job
    url="https://dataportal.eso.org/dataPortal/file/"+ident
    first,second=retrieve(url),retrieve(url)
    a,ha,meta,opts=parse(first,ident)
    b,hb,_,_=parse(second,ident)
    if a!=b or ha!=hb:
        raise ValueError(f"{ident}: data or non-volatile metadata differ")
    basename=ident.replace(":","-")
    for suffix,data in ((".fits.Z",first),(".replica.fits.Z",second)):
        path=directory/(basename+suffix)
        with path.open("xb") as file:
            file.write(data)
    return dict(id=ident,source=url,wireSha256=sha256(first).hexdigest(),
                replicaWireSha256=sha256(second).hexdigest(),rasterSha256=sha256(a).hexdigest(),
                normalizedHeaderSha256=sha256(ha).hexdigest(),metadata=meta,optics=opts)


def main():
    directory=Path(sys.argv[1])
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(acquire,[(directory,i) for i in CASES]))
    report=dict(schema="BKL046_NGC1850_EMMI_DIRECT_BANDS_CUSTODY_V1",frames=rows,
                photometryQualified=False,spectrumExtracted=False)
    with (directory/"riscontro-bande-dirette.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2)
        f.write("\n")


if __name__=="__main__":
    main()
