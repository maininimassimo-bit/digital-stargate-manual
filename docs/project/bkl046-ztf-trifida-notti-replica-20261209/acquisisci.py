"""Retrieve only products from the frozen IRSA selection and verify their FITS identities."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from astropy.coordinates import SkyCoord
from astropy.io.fits import getheader
from astropy.wcs import WCS


PLAN = "39bd699fef3aaedff5aa07545df3f2b411ff1f3f1d3d26936b1fa7072273fd1b"
LIMIT = 16*1024*1024


def fetch(plan, target, stamp, role):
    stem = f"ztf_{stamp}_{plan['field']:06d}_zr_c{plan['ccd']:02d}_o"
    leaf = f"{stem}_q{plan['quadrant']}_{role}.fits"
    base = f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{stamp[:4]}/{stamp[4:8]}/{stamp[8:]}/{leaf}"
    centre = ",".join(map(str,plan["centreDegrees"]))
    failures = []
    for width in plan["cutoutWidthsArcsec"]:
        url = f"{base}?center={centre}&size={width}arcsec&gzip=false"
        received = subprocess.run(["curl.exe","--fail","--silent","--show-error","--max-time","18",
                                   "--max-filesize",str(LIMIT),url],capture_output=True,check=False)
        if received.returncode:
            failures.append(dict(width=width,code=received.returncode,error=received.stderr.decode("utf-8","replace").strip()))
            continue
        raw = received.stdout
        hdr = getheader(BytesIO(raw))
        if (hdr["FILENAME"] != f"{stem}.fits" or int(hdr["FIELDID"]) != plan["field"]
                or int(hdr["CCD_ID"]) != plan["ccd"] or hdr["FILTER"] != "ZTF_r" or hdr["EXPTIME"] != plan["exposureSeconds"]
                or str(hdr["OBSJD"]) == "" or len(raw)>LIMIT or not all(.9*width < hdr[key]<1.1*width for key in ("NAXIS1","NAXIS2"))):
            raise ValueError(f"Unexpected FITS identity: {leaf}")
        if role=="sciimg" and (hdr["QID"] != plan["quadrant"] or hdr["INFOBITS"] != plan["infobits"] or hdr["BITPIX"] != -32):
            raise ValueError(f"Unexpected science qualification: {leaf}")
        if role=="mskimg" and hdr["BITPIX"] != 16:
            raise ValueError(f"Unexpected mask representation: {leaf}")
        x,y = WCS(hdr).celestial.world_to_pixel(SkyCoord(*plan["centreDegrees"],unit="deg"))
        if not 0<=x<hdr["NAXIS1"]-1 or not 0<=y<hdr["NAXIS2"]-1:
            raise ValueError(f"Unexpected FITS footprint: {leaf}")
        with (target/leaf).open("xb") as file:
            file.write(raw)
        return dict(stamp=stamp,role=role,file=leaf,url=url,sha256=sha256(raw).hexdigest(),
                    bytes=len(raw),obsjd=hdr["OBSJD"],shape=[hdr["NAXIS2"],hdr["NAXIS1"]],previousAttempts=failures)
    return dict(stamp=stamp,role=role,failed=failures)


def main(plan_path,target):
    raw = plan_path.read_bytes()
    if sha256(raw).hexdigest()!=PLAN:
        raise ValueError("Frozen plan differs")
    plan = json.loads(raw)
    target.mkdir()
    attempted = []
    selected = None
    with ThreadPoolExecutor(max_workers=4) as pool:
        for pair in plan["nominatedPairs"]:
            jobs = [pool.submit(fetch,plan,target,stamp,role) for stamp in pair for role in ("sciimg","mskimg")]
            result = [p.result() for p in jobs]
            attempted.append(dict(pair=pair,products=result))
            if all("sha256" in row for row in result):
                for a,b in (result[:2],result[2:]):
                    if a["stamp"]!=b["stamp"] or a["obsjd"]!=b["obsjd"]:
                        raise ValueError("Science image and mask are from different visits")
                selected=pair
                break
    return dict(schema="BKL046_ZTF_TRIFID_NIGHT_REPLICA_ACQUISITION_V1",planSha256=PLAN,
                attempted=attempted, selected=selected, readPixelsForSelection=False)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,allow_nan=False))
