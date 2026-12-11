"""Compare exact ZTF bias maps and screen a substitution before starflat and linearity."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
import warnings

ALIGNMENT = "596acfaebc8a18c52d72fd8eb1d1769cde4bd0bcc76a8c2e599e4716925a59ca"
TILE = 64


def sha(raw):
    return sha256(raw).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def describe(delta, mask, np):
    samples = delta[mask]
    cells = []
    for y in range(0,delta.shape[0]-TILE+1,TILE):
        for x in range(0,delta.shape[1]-TILE+1,TILE):
            roi = slice(y,y+TILE),slice(x,x+TILE)
            selected = mask[roi]
            if selected.sum() >= .8*TILE**2:
                cells.append(np.median(delta[roi][selected]))
    require(len(cells) >= 4, "Insufficient common support")
    return dict(pixels=int(mask.sum()), cells=len(cells), medianSignedDn=float(np.median(samples)),
                absolutePixelDeltaP50P90P99Dn=np.percentile(np.abs(samples),[50,90,99]).tolist(),
                absoluteCellMedianP50P90P99Dn=np.percentile(np.abs(cells),[50,90,99]).tolist())


def fixture(np):
    shape = (128,128)
    old = np.full(shape, 220.)
    new = np.full(shape, 225.)
    flat = np.full(shape, 1.25)
    valid = np.ones(shape,dtype=bool)
    result = describe((old-new)/flat,valid,np)
    assert result["medianSignedDn"] == -4.
    assert result["absoluteCellMedianP50P90P99Dn"] == [4.,4.,4.]


def main(science_root, flat_root, bias_root, bias_receipt, bias_pin, alignment, runtime, output):
    sys.path.insert(0,str(runtime))
    from astropy.io import fits
    from astropy.wcs import FITSFixedWarning, WCS
    import numpy as np
    require(np.__version__ == "2.3.5", "Wrong runtime")
    warnings.filterwarnings("ignore", category=FITSFixedWarning)
    fixture(np)
    require(sha((alignment/"misura.py").read_bytes()) == ALIGNMENT, "Alignment module differs")
    api = runpy.run_path(str(alignment/"misura.py"))
    checked = api["checked"]
    raw = checked(bias_root/bias_receipt, bias_pin)
    plan = json.loads(raw)
    records = {row["referenceId"]:row for row in plan["calibrations"]}
    omissions = sorted(plan.get("failed",{}))
    require(len(records) >= 3 and len(records)+len(omissions) == 8, "Unexpected bias availability")
    bias = {}
    for ref,row in records.items():
        require(row["fitsObservingRosterVerified"], "Unverified bias origin")
        raw = checked(bias_root/row["file"],row["sha256"],row["bytes"])
        bias[ref] = fits.getdata(BytesIO(raw),memmap=False)
        require(list(bias[ref].shape) == row["geometry"], "Bias geometry mismatch")
    common = np.isfinite(np.stack(list(bias.values()))).all(axis=0)
    require(np.count_nonzero(common) >= common.size*.8, "Bias common support too small")
    pairwise = []
    for left,right in combinations(records,2):
        test = describe(bias[left].astype(float)-bias[right],common,np)
        pairwise.append(dict(originalBiasDate=records[left]["date"],alternateBiasDate=records[right]["date"],**test))

    flats = json.loads(checked(flat_root/"acquisizione-flat.json",api["FLATS"]))
    flat_by_ref = {row["referenceId"]:row for row in flats["calibrations"]}
    headers = api["reference_headers"](alignment)
    science = {}
    for item in json.loads(checked(science_root/"acquisizione-v3.json",api["SCIENCE"]))["inputs"]:
        science.setdefault(item["referenceId"],{})[item["role"]] = item
    missing, substitutions = {}, []
    for ref, pair in science.items():
        if ref not in headers or ref not in bias:
            reasons = []
            if ref not in headers:
                reasons.append("fullScienceHeaderUnavailable")
            if ref not in bias:
                reasons.append("appliedBiasUnavailable")
            missing[ref] = reasons
            continue
        full = fits.Header.fromstring(headers[ref].decode("ascii"),sep="")
        data, h = {}, {}
        for role, row in pair.items():
            raw = checked(science_root/"ritagli"/row["path"],row["sha256"],row["bytes"])
            data[role],h[role] = fits.getdata(BytesIO(raw),header=True,memmap=False)
        pixels,dq = data["science"],data["mask"]
        info = records[ref]
        require(pixels.shape == dq.shape and full["CIDBIAS"] == info["calibrationId"], "Image or bias shape differs")
        require(all(full[key] == h["science"][key] for key in ("OBSJD","ORIGNAME","CCDID","QID","CIDBIAS","CIDHIFLT")),
                "Original archive identity differs")
        x,y,wcs = api["offset_from_wcs"](full,h["science"],pixels.shape,WCS,np)
        mx,my,mwcs = api["offset_from_wcs"](full,h["mask"],dq.shape,WCS,np)
        require((mx,my)==(x,y), "Mask origin differs")
        detector = (full["NAXIS2"],full["NAXIS1"])
        flat_row = flat_by_ref[ref]
        require(full["CIDHIFLT"] == flat_row["calibrationId"],"Applied flat identifier differs")
        raw = checked(flat_root/flat_row["file"],flat_row["sha256"],flat_row["bytes"])
        flat = fits.getdata(BytesIO(raw),memmap=False)
        require(flat.shape == bias[ref].shape == detector, "Full detector dimensions differ")
        cut = slice(y,y+pixels.shape[0]),slice(x,x+pixels.shape[1])
        valid = (dq==0)&np.isfinite(pixels)&np.isfinite(flat[cut])&(flat[cut]>0)&common[cut]
        level = float(np.median(pixels[valid]))
        require(level>0, "Invalid science sky")
        alternatives = []
        for other, mapping in bias.items():
            if other == ref or records[other]["field"] != info["field"]:
                continue
            delta = np.zeros(pixels.shape,dtype=float)
            delta[valid] = (bias[ref][cut][valid].astype(float)-mapping[cut][valid])/flat[cut][valid]
            report = describe(delta,valid,np)
            report["cellP90RelativeToMedianSciencePct"] = report["absoluteCellMedianP50P90P99Dn"][1]/level*100
            alternatives.append(dict(alternateBiasDate=records[other]["date"],**report))
        substitutions.append(dict(field=info["field"],observation=ref,appliedBiasDate=info["date"],
                                  unmodifiedMedianScienceDn=level,wcsMaxDifferenceArcsec=max(wcs,mwcs),alternatives=alternatives))
    result=dict(schema="BKL046_ZTF_BIAS_SUBSTITUTION_SCREEN_V1",biasAcquisitionSha256=bias_pin,
                flatAcquisitionSha256=api["FLATS"],scienceAcquisitionSha256=api["SCIENCE"],
                originalBiasCount=len(records),omittedBiasDates=omissions,globalCommonPixels=int(common.sum()),
                fullDetectorComparisons=pairwise,unavailableCutoutReasons=missing,cutoutSubstitutions=substitutions,
                excludesStarflatAndLinearity=True,scientificClosures=0,nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as writer:
        json.dump(result,writer,sort_keys=True,indent=2)
        writer.write("\n")


if __name__ == "__main__":
    main(*(Path(value) if index not in (3,4) else value for index,value in enumerate(sys.argv[1:])))
