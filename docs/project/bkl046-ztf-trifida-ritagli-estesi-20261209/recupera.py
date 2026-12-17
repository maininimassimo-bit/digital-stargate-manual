"""Retrieve wider public IRSA products for the already selected nights."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import subprocess
import sys
import warnings

from astropy.coordinates import SkyCoord
from astropy.time import Time
from astropy.io.fits import getheader
from astropy.wcs import FITSFixedWarning, WCS
import numpy as np


PREVIOUS = Path(__file__).resolve().parents[1]/"BKL046-ZTF-Trifida-Notti-Replica-20261209"
CENTER = SkyCoord(270.675,-22.9716666667,unit="deg")
PLAN_PIN = "39bd699fef3aaedff5aa07545df3f2b411ff1f3f1d3d26936b1fa7072273fd1b"
ARCHIVE_PIN = "696d687c6bc7adb9eac97cc5b7568af27e7cd67ab41cc55554dc9a6864ce4da2"
CAP = 64*1024*1024
VARIANTS = (
    "?center=270.675,-22.9716666667&size=29arcmin&gzip=true",
    "?center=270.675,-22.9716666667&size=1800arcsec&gzip=false",
    "?size=20arcmin&center=270.67500%2C-22.971666667&gzip=true",
    "",
)


def pin(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError(f"{path.name} differs")
    return json.loads(raw)


def check(raw,*facts):
    stamp,stem,role = facts
    if len(raw) > CAP:
        raise ValueError("FITS exceeds configured limit")
    hdr = getheader(BytesIO(raw))
    day = f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:8]}"
    approx_jd = Time(day,scale="utc").jd+int(stamp[8:])/1e6
    if (hdr["FILENAME"] != f"{stem}.fits" or hdr["FIELDID"] != 282 or hdr["CCD_ID"] != 11
            or hdr["FILTER"] != "ZTF_r" or hdr["EXPTIME"] != 30 or abs(hdr["OBSJD"]-approx_jd) > 1e-6):
        raise ValueError("FITS observation metadata differ")
    if role=="sciimg" and (hdr["QID"]!=2 or hdr["INFOBITS"]!=0 or hdr["BITPIX"]!=-32):
        raise ValueError("FITS science qualification differs")
    if role=="mskimg" and hdr["BITPIX"]!=16:
        raise ValueError("FITS mask representation differs")
    wcs = WCS(hdr).celestial
    half = 450
    corners = SkyCoord(CENTER.ra.deg+np.array([-1,-1,1,1])*half/(3600*np.cos(CENTER.dec.rad)),
                       CENTER.dec.deg+np.array([-1,1,-1,1])*half/3600,unit="deg")
    x,y = wcs.world_to_pixel(corners)
    guard = float(min(x.min(),y.min(),hdr["NAXIS1"]-1-x.max(),hdr["NAXIS2"]-1-y.max()))
    return dict(observation=hdr["OBSJD"],shape=[hdr["NAXIS2"],hdr["NAXIS1"]],minBorderPixels=guard)


def fetch(output,stamp,role):
    stem=f"ztf_{stamp}_000282_zr_c11_o"
    leaf=f"{stem}_q2_{role}.fits"
    base=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{stamp[:4]}/{stamp[4:8]}/{stamp[8:]}/{leaf}"
    attempts=[]
    for suffix in VARIANTS:
        url=base+suffix
        result=subprocess.run(["curl.exe","--silent","--show-error","--fail","--max-time","18",
                               "--max-filesize",str(CAP),url],capture_output=True,check=False)
        if result.returncode:
            attempts.append(dict(url=url,curl=result.returncode,diagnostic=result.stderr.decode("utf-8","replace").strip()))
            continue
        raw=result.stdout
        if raw.startswith(b"\x1f\x8b"):
            with gzip.GzipFile(fileobj=BytesIO(raw)) as stream:
                raw=stream.read(CAP+1)
        geometry=check(raw,stamp,stem,role)
        if geometry["minBorderPixels"]<14:
            attempts.append(dict(url=url,received=True,geometry=geometry,status="TRUNCATED_CENTRAL_FOOTPRINT"))
            continue
        if len(raw)%2880!=0:
            raise ValueError("Unexpected FITS block length")
        with (output/leaf).open("xb") as file:
            file.write(raw)
        return dict(stamp=stamp,role=role,file=leaf,url=url,sha256=sha256(raw).hexdigest(),bytes=len(raw),
                    geometry=geometry,previousAttempts=attempts)
    return dict(stamp=stamp,role=role,attempts=attempts)


def main(output):
    warnings.filterwarnings("ignore",category=FITSFixedWarning)
    prior=pin(PREVIOUS/"piano.json",PLAN_PIN)
    archived=pin(PREVIOUS/"piano-archivio.json",ARCHIVE_PIN)
    # Try the pair whose smaller cutouts already replay, then the three metadata-nominated pairs.
    pairs = [[row["stamp"] for row in archived["selected"]],*prior["nominatedPairs"]]
    if len({s[:8] for pair in pairs for s in pair})!=8:
        raise ValueError("The fixed set of nights is not disjoint")
    output.mkdir()
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs=[pool.submit(fetch,output,stamp,role) for pair in pairs for stamp in pair for role in ("sciimg","mskimg")]
        rows=[job.result() for job in jobs]
    complete=[]
    for p in pairs:
        subset=[row for row in rows if row["stamp"] in p and "sha256" in row]
        if len(subset)!=4:
            continue
        if any(len({row["geometry"]["observation"] for row in subset if row["stamp"]==stamp})!=1 for stamp in p):
            raise ValueError("Science image and mask observation differs")
        complete.append(p)
    return dict(schema="BKL046_ZTF_TRIFID_WIDER_FOOTPRINT_RECOVERY_V1",inputPlanSha256=PLAN_PIN,
                inputArchivePlanSha256=ARCHIVE_PIN,plannedPairs=pairs,products=rows,
                completePairs=complete,firstComplete=complete[0] if complete else None,usedScienceForSelection=False)


if __name__=="__main__":
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
