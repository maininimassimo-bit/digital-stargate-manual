"""Measure the archived FLC-versus-FLT change on shared short-exposure apertures."""
from collections import Counter
from contextlib import ExitStack
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

ROOTS = {
    "j9l9abyoq": "89ded8c2d03302f4a34b6639276be18e3748aa39373ce9e27d4a49678a867665",
    "j9l9ada9q": "305d5060affb3735a0beab498ba3f7df84d7e3dac57a310a659412bd3e43ebf3",
}
PROTOCOL = "aeafee080cb431a4525f454aef2e82baeddc07eb541c51b06a7c0b856f5befe6"
METHOD = "fc99b889279efa1a69a08f5c91e9af6a97109522e121d34467c6e5c82f210718"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pinned(path, expected):
    with path.open("rb") as stream:
        need(file_digest(stream, "sha256").hexdigest() == expected, f"Unexpected bytes in {path.name}")


def stamp(hdus, area, xy, radius, clear, np):
    x, y = xy
    s, e, dq = hdus
    sl = np.s_[y-radius:y+radius+1, x-radius:x+radius+1]
    need(0 <= x-radius < x+radius < s.shape[1] and 0 <= y-radius < y+radius < s.shape[0],
         "Unexpected incomplete stamp")
    sci, err, flags = (h.section[sl] for h in (s, e, dq))
    flags = np.asarray(flags, dtype=np.uint16)
    valid = np.isin(flags & np.uint16(0xefff) if clear else flags, (0, 64))
    valid &= np.isfinite(sci) & np.isfinite(err) & (err > 0) & np.isfinite(area[sl]) & (area[sl] > 0)
    return {"v": sci.astype(float)*area[sl]/10, "valid": valid}


def main():
    public_flt, public_flc, runtime, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    protocol = (public_flt / "protocollo.json").read_bytes()
    need(sha256(protocol).hexdigest() == PROTOCOL, "Protocol differs")
    config = json.loads(protocol)
    for name in ("posizioni.json", "wfc1_newpam.fits", "wfc2_newpam.fits"):
        pinned(public_flt / name, config["files"][name])
    method = public_flt / "verifica.py"
    source = method.read_bytes()
    need(sha256(source).hexdigest() == METHOD, "Reference method differs")
    scope = {"__file__": str(method), "__name__": "frozen_photometry"}
    exec(compile(source, str(method), "exec"), scope)
    positions = json.loads((public_flt / "posizioni.json").read_bytes())["samples"]
    counts = Counter(row["gaiaDR3"] for row in positions)
    need(len(counts) == 12 and set(counts.values()) == {2}, "Unexpected science roster")
    pams = {chip: fits.getdata(public_flt / f"wfc{chip}_newpam.fits") for chip in (1, 2)}
    cap = max(high for _, high in config["skyAnnuli"])
    rr = np.hypot(*np.mgrid[-cap:cap+1, -cap:cap+1])
    results = []
    with ExitStack() as stack:
        inputs = {}
        for root, digest in ROOTS.items():
            flt = public_flt / "inputs" / f"{root}-mast.fits"
            flc = public_flc / f"{root}_flc.fits"
            pinned(flt, config["files"][f"inputs/{root}-mast.fits"])
            pinned(flc, digest)
            inputs[root] = tuple(scope["detectors"](stack.enter_context(fits.open(path, memmap=True)), root, mode)
                                 for path, mode in ((flt, "PERFORM"), (flc, "COMPLETE")))
        for row in positions:
            root, chip, xy = row["root"], row["chip"], row["flcXY"]
            for clear in (False, True):
                pair = [stamp(fields[chip], pams[chip], xy, cap, clear, np) for fields in inputs[root]]
                results.append({"source": row["gaiaDR3"], "exposure": root, "chip": chip, "clear4096": clear,
                                "comparisons": scope["photometry"](pair, rr, config)})
    summary = []
    for clear in (False, True):
        for radius in config["apertures"]:
            cohort = []
            for row in results:
                selected = [c for c in row["comparisons"] if c["radius"] == radius]
                if row["clear4096"] is clear and all(c["status"] == "MEASURED" for c in selected):
                    cohort.append([c["symmetricDifferencePct"] for c in selected])
            summary.append({"clear4096": clear, "radius": radius, "measuredExposureSourcePairs": len(cohort),
                            "withinFivePercentBothBackgrounds": sum(all(abs(x) <= 5 for x in c) for c in cohort),
                            "largestAbsPct": max((abs(x) for c in cohort for x in c), default=None),
                            "medianPct": float(np.median(cohort)) if cohort else None})
    payload = {"schema": "BKL046_NGC288_FLC_FLT_ARCHIVE_SHORT_MATCH_V1", "protocolSha256": PROTOCOL,
               "referenceMethodSha256": METHOD, "flcSha256": ROOTS, "sourceExposurePairs": len(positions),
               "comparisons": results, "summary": summary, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(payload, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
