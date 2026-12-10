"""Verify the archival product list and screen chip coverage and saturation."""

from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
COORDINATES = "71dcc13d20d71b5549c7a3a57b925e48865b03cb107c4f7faf7d11c67f7e7054"
PROGRAMMES = {"j8c002o6q": 9018, "j8c002o7q": 9018, "j8c012pnq": 9018,
              "j8c012poq": 9018, "j9dw06xoq": 10569}


def main(raw_dir, runtime, output):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    raw = (ROOT.parent / "BKL046-GO9433-Scie-MAST-20261210/coordinate-0.json").read_bytes()
    if sha256(raw).hexdigest() != COORDINATES:
        raise ValueError("Frozen search regions differ")
    regions = json.loads(raw)
    products_raw = (ROOT / "products-response.json").read_bytes()
    products = json.loads(products_raw)
    sky = json.loads((ROOT / "sky-center-response.json").read_bytes())
    if any(reply["status"] != "COMPLETE" or reply["paging"]["rowsFiltered"] != len(reply["data"])
           for reply in (products, sky)):
        raise ValueError("Unverified metadata completeness")
    flts = {row["obs_id"]: row for row in products["data"] if row["productFilename"].endswith("_flt.fits")}
    if set(flts) != set(PROGRAMMES) or any(row["dataRights"] != "PUBLIC" for row in flts.values()):
        raise ValueError("MAST FLT product list differs")
    pins = json.loads((ROOT / "impronte.json").read_bytes())
    results = []
    for exposure, programme in PROGRAMMES.items():
        product = flts[exposure]
        path = raw_dir / product["productFilename"]
        if path.stat().st_size != product["size"]:
            raise ValueError("MAST FLT length differs")
        with path.open("rb") as file:
            if file_digest(file,"sha256").hexdigest() != pins[path.name]:
                raise ValueError("MAST FLT digest differs")
        with fits.open(path,memmap=False) as hdus:
            h = hdus[0].header
            if (h["ROOTNAME"], h["PROPOSID"], h["INSTRUME"], h["DETECTOR"], h["FILTER1"], h["FILTER2"]) != (
                    exposure, programme, "ACS","WFC","F606W","CLEAR2L"):
                raise ValueError(f"Unexpected FITS identity: {exposure}")
            seconds = float(h["EXPTIME"])
            if not 0 <= seconds <= 15:
                raise ValueError("Unexpected FITS exposure duration")
            identity = {"exposure":exposure,"seconds":seconds,"programme":programme,"sha256":pins[path.name],
                        "ccdGain":h["CCDGAIN"],"dateObs":h["DATE-OBS"],"exposureType":h.get("EXPTYPE")}
            if seconds == 0:
                results.append({**identity, "regions":[], "status":"zero-second-exposure"})
                continue
            points_by_region = [{"ordinal": region["ordinal"], "chips": []} for region in regions]
            for ext in (1,2):
                science = hdus["SCI",ext]
                flags = hdus["DQ",ext].data
                wcs = WCS(science.header,hdus)
                ny,nx = flags.shape
                for region, result in zip(regions,points_by_region):
                    projected = wcs.all_world2pix(region["positionsDegrees"],0,quiet=True,maxiter=40,tolerance=1e-6)
                    if not np.isfinite(projected).all():
                        raise ValueError("Nonfinite projection")
                    x,y = np.rint(projected).astype(int).T
                    inside = (x>=0)&(x<nx)&(y>=0)&(y<ny)
                    full = (x>=3)&(x<nx-3)&(y>=3)&(y<ny-3)
                    result["chips"].append({"chip":science.header["CCDCHIP"],"covered":int(inside.sum()),
                        "directFlags":flags[y[inside],x[inside]].tolist(),
                        "saturationIn7x7":[int(np.count_nonzero(flags[yy-3:yy+4,xx-3:xx+4]&256))
                                           for xx,yy in zip(x[full],y[full])]})
            results.append({**identity,"regions":points_by_region,"status":"screened"})
    report = {"schema":"BKL046_GO9433_INDEPENDENT_SHORT_PRODUCT_SCREEN_V1",
              "coordinatesSha256":COORDINATES,"productsSha256":sha256(products_raw).hexdigest(),
              "centerQueryRows":len(sky["data"]),"rows":results,"astrometricallyRegistered":False,
              "photometryVerified":False,"scientificClosures":0}
    with output.open("x",encoding="utf-8",newline="\n") as file:
        json.dump(report,file,indent=2,sort_keys=True,allow_nan=False)
        file.write("\n")
    for row in results:
        print(row["exposure"],row["seconds"],[(r["ordinal"],sum(c["covered"] for c in r["chips"]),
              sum(n > 0 for c in r["chips"] for n in c["saturationIn7x7"])) for r in row["regions"]])


if __name__ == "__main__":
    main(*map(Path,sys.argv[1:]))
