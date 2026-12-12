"""Measure short-exposure repeatability on the common support of two FLTs and two FLCs."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys

CODE_SHA = "ba5244080e8a3fbb4b84e337c02829fb309b9e47f22a9c0cbddb3ba962efcfce"


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def predecessor(path):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest() == CODE_SHA, "Previous comparison differs")
    namespace = {"__file__": str(path), "__name__": "pinned_flt_flc"}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def paired(stamps, r, cfg, np):
    common = np.logical_and.reduce([stamp["valid"] for stamp in stamps])
    core = bool(common[r <= cfg["coreRadius"]].all())
    measurements = []
    for lo, hi in cfg["skyAnnuli"]:
        sky = common & (r >= lo) & (r <= hi)
        for radius in cfg["apertures"]:
            aperture = r <= radius
            support = common & aperture
            fraction = np.count_nonzero(support) / np.count_nonzero(aperture)
            row = {"radius": radius, "sky": [lo, hi], "commonSupport": fraction,
                   "coreComplete": core, "skyPixels": int(np.count_nonzero(sky))}
            if not core or fraction < cfg["minimumSupport"] or row["skyPixels"] < cfg["minimumSky"]:
                measurements.append(dict(row, status="INSUFFICIENT_SUPPORT"))
                continue
            flux = [float((t["v"][support] - np.median(t["v"][sky])).sum()) for t in stamps]
            if min(flux) <= 0:
                measurements.append(dict(row, status="NONPOSITIVE_SIGNAL"))
                continue
            by_product = [200*(flux[second] - flux[first])/(flux[second] + flux[first])
                          for first, second in ((0, 2), (1, 3))]
            measurements.append(dict(row, status="MEASURED", fluxElectronsPerSecond=flux,
                                     betweenExposurePct=by_product,
                                     changeAbsDisagreementPp=abs(by_product[1])-abs(by_product[0])))
    return measurements


def main():
    previous, flt, flc, runtime, output = map(Path, sys.argv[1:])
    sys.path.insert(0, str(runtime))
    import numpy as np
    from astropy.io import fits

    tool = predecessor(previous)
    config_path = flt / "protocollo.json"
    tool["pinned"](config_path, tool["PROTOCOL"])
    cfg = json.loads(config_path.read_bytes())
    for name in ("posizioni.json", "wfc1_newpam.fits", "wfc2_newpam.fits"):
        tool["pinned"](flt / name, cfg["files"][name])
    original_method = flt / "verifica.py"
    tool["pinned"](original_method, tool["METHOD"])
    scope = {"__file__": str(original_method), "__name__": "frozen_photometry"}
    exec(compile(original_method.read_bytes(), str(original_method), "exec"), scope)
    positions = {}
    for row in json.loads((flt / "posizioni.json").read_bytes())["samples"]:
        entries = positions.setdefault(row["gaiaDR3"], {})
        need(row["root"] not in entries, "Duplicate exposure for source")
        entries[row["root"]] = row
    roots = list(tool["ROOTS"])
    need(len(positions) == 12 and all(list(sorted(x)) == sorted(roots) for x in positions.values()),
         "Unexpected cohort")
    pam = {chip: fits.getdata(flt / f"wfc{chip}_newpam.fits") for chip in (1, 2)}
    cap = max(hi for _, hi in cfg["skyAnnuli"])
    rr = np.hypot(*np.mgrid[-cap:cap+1, -cap:cap+1])
    results = []
    with ExitStack() as stack:
        inputs = {}
        for root, pin in tool["ROOTS"].items():
            reference = flt / "inputs" / f"{root}-mast.fits"
            correction = flc / f"{root}_flc.fits"
            tool["pinned"](reference, cfg["files"][f"inputs/{root}-mast.fits"])
            tool["pinned"](correction, pin)
            inputs[root] = [scope["detectors"](stack.enter_context(fits.open(path, memmap=True)), root, mode)
                            for path, mode in ((reference, "PERFORM"), (correction, "COMPLETE"))]
        for star, rows in sorted(positions.items()):
            for clear in (False, True):
                stamps = []
                for root in roots:
                    row = rows[root]
                    chip, xy = row["chip"], row["flcXY"]
                    stamps.extend(tool["stamp"](data[chip], pam[chip], xy, cap, clear, np) for data in inputs[root])
                results.append({"source": star, "clear4096": clear, "measurements": paired(stamps, rr, cfg, np)})
    summary = []
    for clear in (False, True):
        for radius in cfg["apertures"]:
            groups = [[x for x in row["measurements"] if x["radius"] == radius] for row in results
                      if row["clear4096"] is clear]
            measured = [group for group in groups if group and all(x["status"] == "MEASURED" for x in group)]
            changes = [x["changeAbsDisagreementPp"] for group in measured for x in group]
            values = [x["betweenExposurePct"] for group in measured for x in group]
            summary.append({"clear4096": clear, "radius": radius, "starsWithBothBackgrounds": len(measured),
                            "bothBackgroundsImproveWithFLC": sum(all(x["changeAbsDisagreementPp"] < 0 for x in g)
                                                                for g in measured),
                            "bothBackgroundsWorsenWithFLC": sum(all(x["changeAbsDisagreementPp"] > 0 for x in g)
                                                               for g in measured),
                            "medianChangeInAbsoluteDisagreementPp": float(np.median(changes)) if changes else None,
                            "largestAbsDisagreementPct": [max(abs(v[i]) for v in values) if values else None
                                                          for i in (0, 1)]})
    report = {"schema": "BKL046_NGC288_FLC_FLT_REPEATABILITY_FOUR_WAY_SUPPORT_V1",
              "previousMethodSha256": CODE_SHA, "protocolSha256": tool["PROTOCOL"],
              "referenceMethodSha256": tool["METHOD"], "flcSha256": tool["ROOTS"],
              "fluxOrder": [f"{root}/{kind}" for root in roots for kind in ("FLT", "FLC")],
              "summary": summary, "stars": results, "scientificClosure": False}
    with output.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main()
