"""Screen the frozen pair stamps using the inherited mask and saturation rules."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
COHORT = "216ad6fd995d7a315a8c1f1bd44c840bf2c9f66b9fccbcf916d92f7bbd07ecc9"
BASE = "a31025ad17dbc4c3b1f9b35d752edc9d384bac758f08447dd66d1d0d4af8b7cc"


def verify(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Evidence differs: {path.name}")
    return raw


def main(runtime, acquisitions):
    sys.path.insert(0,str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    cohort = json.loads(verify(ROOT / "coorte-r4.json",COHORT))
    first = json.loads(verify(ROOT / "prodotti-cumulativi-3.json",BASE))
    manifests = [first]
    if acquisitions:
        manifests.append(json.loads((ROOT / acquisitions).read_bytes()))
    by_visit = {r["filefracday"]:{} for r in cohort["selected"]["visits"]}
    for m in manifests:
        if m["cohortSha256"] != COHORT:
            raise ValueError("Acquisition scope differs")
        for record in m["products"]:
            for entry in record["attempts"]:
                if entry.get("file"):
                    kind, leaf = record["product"],entry["file"]
                    if Path(leaf).name != leaf or not leaf.startswith("ztf_" + record["visit"]):
                        raise ValueError("Product basename differs")
                    known = by_visit[record["visit"]]
                    if kind in known and known[kind] != entry:
                        raise ValueError("Competing product for same visit")
                    known[kind] = entry
    report = []
    pos = np.array([p["positions"] for p in cohort["candidates"]])
    for visit, available in by_visit.items():
        out = dict(visit=visit, checked=[], missing=sorted({"sciimg","mskimg","sciimgdaopsfcent"}-available.keys()))
        if {"sciimg","mskimg"}.issubset(available):
            arrays, wcs = {}, {}
            for kind in ("sciimg","mskimg"):
                entry = available[kind]
                path = ROOT / entry["file"]
                verify(path,entry["sha256"])
                with fits.open(path,memmap=False) as handle:
                    handle.verify("exception")
                    array, header = handle[0].data, handle[0].header
                    if int(header["FIELDID"]) != 807 or int(header["CCD_ID"]) != 5 or header["FILTER"] != "ZTF_r":
                        raise ValueError("Exposure detector differs")
                    arrays[kind], wcs[kind] = array, WCS(header).celestial
                    if kind == "sciimg":
                        sat = float(header["SATURATE"])
                        if not np.isfinite(sat) or sat <= 0:
                            raise ValueError("Invalid archive saturation limit")
                out["checked"].append(kind)
            x,y = wcs["sciimg"].world_to_pixel_values(pos[...,0],pos[...,1])
            mx,my = wcs["mskimg"].world_to_pixel_values(pos[...,0],pos[...,1])
            coords = np.array([x,y,mx,my])
            if not np.isfinite(coords).all():
                raise ValueError("Nonfinite target coordinates")
            centers = np.rint(coords).astype(int)
            if np.max(abs((coords[:2]-centers[:2])-(coords[2:]-centers[2:])))>0.02:
                raise ValueError("Fractional science and mask grids disagree")
            axis = np.arange(-4,5)
            reasons = []
            for pair, (px,py,mx,my) in zip(cohort["candidates"],centers.transpose(1,0,2),strict=True):
                reason = "PASS"
                frames = ((arrays["sciimg"],px,py),(arrays["mskimg"],mx,my))
                if any(min(cx)<4 or min(cy)<4 or max(cx)+4>=a.shape[1] or max(cy)+4>=a.shape[0]
                       for a,cx,cy in frames):
                    reason = "OUTSIDE"
                else:
                    masks = [arrays["mskimg"][np.ix_(cy+axis,cx+axis)].astype(np.uint32)
                             for cx,cy in zip(mx,my,strict=True)]
                    if any(np.any(a & (0xFFFFFFFF ^ 2050)) for a in masks):
                        reason = "MASKED_PIXEL"
                    else:
                        patches = [arrays["sciimg"][np.ix_(cy+axis,cx+axis)] for cx,cy in zip(px,py,strict=True)]
                        if any(not np.isfinite(a).all() or a.max()>=.8*sat for a in patches):
                            reason = "NONFINITE_OR_SATURATION"
                reasons.append(dict(faint=pair["faint"],separation=pair["separation"],result=reason))
            out.update(statusCounts=dict(Counter(r["result"] for r in reasons)), stampChecks=reasons,
                       successfulByStratum=[sum(r["result"]=="PASS" and
                                                (lo<=r["separation"]<hi or hi==6 and r["separation"]==hi)
                                                for r in reasons) for lo,hi in ((2,3),(3,4.5),(4.5,6))])
        report.append(out)
    print(json.dumps(dict(schema="BKL046_ZTF_NGC663_TUPLE_SUPPORT_V1",cohortSha256=COHORT,
                          visits=report, photometryMeasured=False, nativeExecutions=0),
                     sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else None)
