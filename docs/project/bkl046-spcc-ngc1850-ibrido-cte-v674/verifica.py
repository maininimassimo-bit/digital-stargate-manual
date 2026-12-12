"""Validate the RAW placement for a future, independently calibrated CTE replay."""
import hashlib
import json
from pathlib import Path
import sys

SCI = {"ibch01ttq": "F656N", "ibch01tvq": "F502N", "ibch01u9q": "F673N"}
BIASES = ("ib91jak3q", "ib91j8d2q")


def verify_pin(path, pin):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != pin:
            raise ValueError(f"Hash mismatch: {path.name}")


def chip2(image):
    hdu, = (h for h in image if h.name == "SCI" and h.header.get("CCDCHIP") == 2)
    if (hdu.header["LTM1_1"], hdu.header["LTM2_2"], hdu.header["BUNIT"]) != (1., 1., "COUNTS"):
        raise ValueError("Unexpected RAW coordinate transform or units")
    return hdu


def translation(src, dst):
    origin = [dst.header[f"LTV{i}"] - src.header[f"LTV{i}"] for i in (1, 2)]
    if not all(float(v).is_integer() for v in origin):
        raise ValueError("Placement requires resampling")
    return tuple(map(int, origin))


def main(path):
    manifest = json.loads((path / "ingressi.json").read_text(encoding="utf-8"))
    for name, pin in manifest["sha256"].items():
        verify_pin(path / name, pin)
    response = json.loads((path / "bias-response.json").read_text(encoding="utf-8"))
    selected = []
    first = "2010-07-14T13:14:27.283"
    if response["totalResults"] != len(response["results"]):
        raise ValueError("Incomplete MAST response")
    for row in response["results"]:
        name = row["sci_data_set_name"].lower()
        if (name.endswith("q") and row["sci_start_time"] < first
                and row["sci_targname"].startswith(("BIAS", "DARK"))
                and row["sci_aper_1234"].strip() == "UVIS"):
            selected.append((row["sci_start_time"], name))
    selected.sort(reverse=True)
    if tuple(x[1] for x in selected[:2]) != BIASES:
        raise ValueError("Archive selection changed")

    sci_ranges = []
    with fits.open(path/"q911321oi_osc.fits") as osc, fits.open(path/"1681903ii_bia.fits") as ref:
        row, = [r for r in osc[1].data if r["CCDAMP"].strip() == "ABCD"
                and (r["CCDCHIP"], r["BINX"], r["BINY"], r["NX"], r["NY"]) == (2,1,1,4206,2070)]
        usable = [int(row[k]) for k in ("VX1","VX2","VY1","VY2")]
        reference = chip2(ref)
        for bias_root in BIASES:
            with fits.open(path/f"{bias_root}-raw.fits", checksum=True) as bias:
                h = bias[0].header
                if (h["CCDAMP"], h["CCDGAIN"], h["IMAGETYP"], h["EXPTIME"], h["SUBARRAY"]) != (
                        "ABCD",1.5,"BIAS",0.,False) or h["OSCNTAB"].split("$")[-1] != "q911321oi_osc.fits":
                    raise ValueError("Incompatible bias observation")
                target = chip2(bias)
                if translation(reference, target) != (0,0) or target.shape != (2070,4206):
                    raise ValueError("Bias/reference coordinate mismatch")
                original = target.data
                for root, band in SCI.items():
                    with fits.open(path/f"{root}-raw.fits", checksum=True) as src:
                        h1 = src[0].header
                        if (h1["CCDAMP"],h1["CCDGAIN"],h1["FILTER"],h1["SUBARRAY"]) != ("C",1.5,band,True):
                            raise ValueError("Unexpected science input")
                        if [h1[k].split("$")[-1] for k in ("BIASFILE","OSCNTAB")] != [
                                "1681903ii_bia.fits","q911321oi_osc.fits"]:
                            raise ValueError("Science calibration references changed")
                        image = chip2(src)
                        x,y = translation(image, target)
                        dy,dx = image.shape
                        rectangle = [x+1,x+dx,y+1,y+dy]
                        if not (usable[0] <= rectangle[0] <= rectangle[1] <= usable[1]
                                and 1 <= rectangle[2] <= rectangle[3] < usable[2]):
                            raise ValueError("Placement intersects overscan or another amplifier")
                        hybrid = original.copy()
                        area = np.s_[y:y+dy,x:x+dx]
                        hybrid[area] = image.data
                        if not np.array_equal(hybrid[area], image.data):
                            raise ValueError("Embedded sample mismatch")
                        outside = (np.s_[:y,:],np.s_[y+dy:,:],np.s_[y:y+dy,:x],np.s_[y:y+dy,x+dx:])
                        if not all(np.array_equal(hybrid[region],original[region]) for region in outside):
                            raise ValueError("Bias changed outside the science placement")
                        sci_ranges.append(dict(exposure=root, filter=band, bias=bias_root,
                                               biasLagHours=(h1["EXPSTART"]-h["EXPSTART"])*24,
                                               rawXYBoundsFits=rectangle, chip=2, overscanUntouched=True,
                                               pastedAndRecoveredPixels=int(dx*dy)))
    print(json.dumps(dict(schema="BKL046-NGC1850-raw-hybrid-geometry-v674",
                          biasSearchRows=len(response["results"]), biasCandidates=selected[:2],
                          chip2AmplifierCVirtualOverscanFits=usable, cases=sci_ranges,
                          hybridWritten=False, cteExecuted=False, scientificClosures=0),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    sys.path.insert(0,sys.argv[2])
    import numpy as np
    from astropy.io import fits

    main(Path(sys.argv[1]))
