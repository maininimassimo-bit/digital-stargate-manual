"""Test the archived WCS variants and tabular distortions for the third NGC 288 short exposure."""
from hashlib import file_digest
import json
from pathlib import Path
import runpy
import sys
import warnings

FITS_PIN = "81127d413d2d7a31a71eb85fe3857734f8b28a73cebd188304707b1b31c4bfa0"
REGISTER_PIN = "034f45197aca7daf90d5848633cdf501d9dd957b94feb2c834c0e5d0a62fed0e"


def pin(path, expected):
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"Unexpected fingerprint: {path.name}")


def main():
    directory, output = map(Path, sys.argv[1:])
    register = directory / "registra.py"
    pin(register, REGISTER_PIN)
    tool = runpy.run_path(str(register))
    old, np, fits, WCS, Time = (tool[key] for key in ("old", "np", "fits", "WCS", "Time"))
    warnings.filterwarnings("ignore", category=old["FITSFixedWarning"])
    image = directory / "j9l929dwq_flc.fits"
    pin(image, FITS_PIN)
    cfg = json.loads(old["verified"]("astrometria.json"))
    excluded = {item["gaiaDR3"] for item in json.loads(old["verified"]("posizioni.json"))}
    scope = {name:old[name] for name in ("ET", "votable", "np", "math", "io")}
    astro = old["functions"]("astrometria.py", {"gaia_sky", "design", "centroid", "fit_anchors"}, scope)
    variants = (("primaryFull", " ", True), ("alternateAFull", "A", True),
                ("alternateBFull", "B", True), ("primarySipNoTables", " ", False))
    result = []
    with fits.open(image, memmap=False) as dat:
        header = dat[0].header
        epoch = float(Time(header["EXPSTART"],format="mjd",scale="utc").tcb.jyear)
        ra,dec,ids,g,ruwe = astro["gaia_sky"](old["verified"]("gaia.xml"),epoch,cfg)
        refs = {key: header[key] for key in ("IDCTAB","NPOLFILE","D2IMFILE")}
        for sci in (h for h in dat if h.name == "SCI"):
            quality = tool["AstrometricQuality"](dat["DQ",sci.ver])
            projections = {}
            rows = []
            for label, key, tables in variants:
                wcs = WCS(sci.header,dat,key=key).celestial
                named = wcs.wcs.name
                if any(getattr(wcs,x) is None for x in ("sip","cpdis1","cpdis2","det2im1","det2im2")):
                    raise ValueError("Archived distortion inventory differs")
                if not tables:
                    wcs.cpdis1 = wcs.cpdis2 = wcs.det2im1 = wcs.det2im2 = None
                coords = np.asarray(wcs.all_world2pix(ra,dec,0,quiet=True)).T
                projections[label] = coords
                finite = np.isfinite(coords).all(axis=1) & np.isfinite(projections["primaryFull"]).all(axis=1)
                shift = coords[finite]-projections["primaryFull"][finite]
                lengths = np.linalg.norm(shift,axis=1)
                support = (coords[:,0]>=0) & (coords[:,0]<sci.shape[1]) & (coords[:,1]>=0) & (coords[:,1]<sci.shape[0])
                kept = finite & support
                _, measured = tool["register"](sci,dat["ERR",sci.ver],quality,coords,ids,g,ruwe,excluded,astro,cfg)
                rows.append({"variant":label,"wcsname":named,"tablesEnabled":tables,
                             "projectionRawMedianOffsetPx":float(np.median(lengths)),
                             "projectionRawMedianOffsetXY":[float(v) for v in np.median(shift,axis=0)],
                             "projectionP90OffsetOnChipPx":float(np.quantile(np.linalg.norm(
                                  coords[kept]-projections["primaryFull"][kept],axis=1),.9)),
                             "registration":measured})
            result.append({"chip":sci.header["CCDCHIP"],"variants":rows})
    pin(image, FITS_PIN)
    report = {"schema":"BKL046_NGC288_THIRD_SHORT_WCS_DISTORTION_ABLATION_V1","fitsSha256":FITS_PIN,
              "registerSha256":REGISTER_PIN,"nativeDistortionReferences":refs,
              "heldOutHistoricalP90LimitPx":cfg["maximumHoldoutP90Px"],"targetsExcluded":len(excluded),
              "chips":result,"photometryMeasured":False,"scientificClosure":False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report,out,sort_keys=True,indent=2,allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
