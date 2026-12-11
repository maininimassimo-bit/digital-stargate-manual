"""Validate recovered FITS integrity, exposure identity, and all frozen positions."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).parent
COHORT = "216ad6fd995d7a315a8c1f1bd44c840bf2c9f66b9fccbcf916d92f7bbd07ecc9"
KINDS = {"sciimg", "mskimg", "sciimgdaopsfcent"}


def verified(path, digest, size=None):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest or size is not None and len(raw) != size:
        raise ValueError(f"Hash or length mismatch: {path.name}")
    return raw


def main(runtime):
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits
    from astropy.wcs import WCS

    cohort = json.loads(verified(ROOT / "coorte-r4.json", COHORT))
    products = json.loads((ROOT / sys.argv[2]).read_bytes())
    if products["cohortSha256"] != COHORT:
        raise ValueError("Unexpected product scope")
    exposures = {r["filefracday"]: r for r in cohort["selected"]["visits"]}
    paths = defaultdict(dict)
    for result in products["products"]:
        ref, kind = result["visit"], result["product"]
        if ref not in exposures or kind not in KINDS or kind in paths[ref]:
            raise ValueError("Unexpected product identity")
        matches = [a for a in result["attempts"] if a.get("file")]
        if len(matches) > 1:
            raise ValueError("Multiple products not expected")
        if not matches:
            paths[ref][kind] = None
            continue
        row = matches[0]
        if Path(row["file"]).name != row["file"] or not row["file"].startswith("ztf_" + ref):
            raise ValueError("Unexpected basename")
        path = ROOT / row["file"]
        verified(path, row["sha256"], row["bytes"])
        paths[ref][kind] = path

    summary = []
    geometry = defaultdict(set)
    coords = np.array([pair["positions"] for pair in cohort["candidates"]])
    for ref, row in sorted(exposures.items()):
        if paths[ref].keys() != KINDS:
            raise ValueError("Product roster differs")
        headers, shapes = {}, {}
        missing = [k for k,p in paths[ref].items() if p is None]
        for kind, path in paths[ref].items():
            if path is None:
                continue
            with fits.open(path, memmap=False) as image:
                image.verify("exception")
                hdu = image[0]
                header = hdu.header.copy()
                shape = hdu.data.shape
                if kind == "sciimgdaopsfcent":
                    if shape != (23,23) or not np.isfinite(hdu.data).all() or abs(float(hdu.data.sum())-1)>1e-5:
                        raise ValueError("PSF integrity differs")
                else:
                    if (int(header["FIELDID"]), int(header["CCD_ID"]), header["FILTER"]) != (
                        int(row["field"]), int(row["ccdid"]), "ZTF_r"
                    ) or abs(header["OBSJD"]-float(row["obsjd"]))>2e-7:
                        raise ValueError(f"Science/mask exposure identity differs: {path.name}")
                    if kind == "sciimg" and (int(header["QID"]) != int(row["qid"])
                                             or not np.isfinite(header["MAGZP"])):
                        raise ValueError("Science photometric identity differs")
            headers[kind], shapes[kind] = header, shape
        grid = None
        if {"sciimg", "mskimg"}.issubset(headers):
            iw = WCS(headers["sciimg"]).celestial
            mw = WCS(headers["mskimg"]).celestial
            x, y = iw.world_to_pixel_values(coords[...,0],coords[...,1])
            mx, my = mw.world_to_pixel_values(coords[...,0],coords[...,1])
            dx, dy = np.rint(np.median(x-mx)), np.rint(np.median(y-my))
            residual = float(max(np.max(abs(x-mx-dx)),np.max(abs(y-my-dy))))
            if not np.isfinite(residual) or residual>1e-4:
                raise ValueError("Science/mask grids are not aligned by integer translation")
            good = np.ones_like(x, dtype=bool)
            for kind, a, b in (("sciimg",x,y),("mskimg",mx,my)):
                height,width = shapes[kind]
                good &= np.isfinite(a) & np.isfinite(b) & (a>=6) & (a<width-6) & (b>=6) & (b<height-6)
            grid = dict(scienceMinusMaskXY=[int(dx),int(dy)], maximumResidualPix=residual,
                        bothFramesCovered=int(np.count_nonzero(good.all(axis=1))))
            if not missing:
                for pair, keep in zip(cohort["candidates"], good.all(axis=1),strict=True):
                    if keep:
                        geometry[pair["faint"]].add(ref)
        summary.append(dict(visit=ref, checked=sorted(headers), missing=sorted(missing), dimensions=shapes,
                            translatedGrid=grid))
    report = dict(schema="BKL046_ZTF_NGC663_FITS_PREFLIGHT_V1", cohortSha256=COHORT, reviews=summary,
                  completeVisits=sum(not x["missing"] for x in summary),
                  geometryCompletePairs=sum(len(x)==len(exposures) for x in geometry.values()),
                  photometryExecuted=False,nativeExecutions=0)
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
