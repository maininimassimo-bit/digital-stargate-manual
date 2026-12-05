import hashlib
import json
import re
import sys
from contextlib import ExitStack
from datetime import datetime
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import numpy as np
from astropy.io import fits


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def provenance(header):
    dates = [datetime.strptime(s, "%d/%m/%Y").date()
             for s in header["PEDIGREE"].split()[1:]]
    raws = sorted(set(re.findall(r"\b\w+_raw\.fits\b", str(header["HISTORY"]))))
    if header["DETECTOR"] != "WFC" or len(dates) != 2 or not raws:
        raise ValueError("Invalid provenance")
    return dates, raws


def geometry(hdu):
    return tuple(hdu.header[k] for k in ("LTV1", "LTV2", "LTM1_1", "LTM2_2"))


def rates(selected, darks):
    values = [values[selected] for values, _ in darks]
    flags = [(flags[selected] & 16) != 0 for _, flags in darks]
    if not values[0].size or not all(np.isfinite(v).all() for v in values):
        raise ValueError("Empty or nonfinite selected dark sample")
    return {"pixels": int(values[0].size), "hotBit16Both": int((flags[0] & flags[1]).sum()),
            "darkMedianElectronsPerSecond": [float(np.median(v)) for v in values]}


def main():
    root, prior, reference, output = map(Path, sys.argv[2:])
    pins = json.loads(prior.read_bytes())
    original = "95f1506ej"
    controls = ("94p1750pj", "96b1749bj")
    with (reference / (original + ".header")).open("rb") as f:
        baseline = provenance(fits.Header.fromfile(f))
    evidence, result = {}, {}
    with ExitStack() as stack:
        frames = {name: stack.enter_context(fits.open(root / (name + "_flt.fits")))
                  for name, row in pins["inputs"].items()
                  if digest(root / (name + "_flt.fits")) == row["sha256"]}
        if len(frames) != 6 or any(h[0].header["DARKFILE"] != f"jref${original}_drk.fits"
                                    for h in frames.values()):
            raise ValueError("Input identity mismatch")
        controls_hdus = []
        raw_sets = [set(baseline[1])]
        for i, name in enumerate(controls):
            path = reference / (name + "_drk.fits")
            hdus = stack.enter_context(fits.open(path))
            dates, raws = provenance(hdus[0].header)
            if (i == 0 and dates[1] >= baseline[0][0]) or (i == 1 and dates[0] <= baseline[0][1]):
                raise ValueError("Overlapping dark time window")
            if any(set(raws) & known for known in raw_sets):
                raise ValueError("Overlapping dark raw inputs")
            raw_sets.append(set(raws))
            evidence[path.name] = {"sha256": digest(path), "rawCount": len(raws),
                                   "pedigree": hdus[0].header["PEDIGREE"]}
            controls_hdus.append(hdus)
        for version in (1, 2):
            h = next(iter(frames.values()))["SCI", version]
            chip = h.header["CCDCHIP"]
            plane_shape = h.shape
            shape_signature = geometry(h)
            darks = []
            for hdus in controls_hdus:
                sci, = [e for e in hdus if e.name == "SCI" and e.header["CCDCHIP"] == chip]
                dq = hdus["DQ", sci.ver]
                for ext in (sci, dq):
                    if ext.shape != plane_shape or geometry(ext) != shape_signature:
                        raise ValueError("Dark detector registration mismatch")
                    if "CHECKSUM" in ext.header and ext.verify_checksum() != 1:
                        raise ValueError("Invalid dark checksum")
                if sci.header["BUNIT"] != "ELECTRONS/S":
                    raise ValueError("Dark rate unit mismatch")
                darks.append((sci.data, dq.data))
            all_hit = [np.zeros(plane_shape, bool) for _ in range(2)]
            hits_without_8192 = [np.zeros(plane_shape, bool) for _ in range(2)]
            contaminated = np.zeros(plane_shape, bool)
            for name, hdus in frames.items():
                if geometry(hdus["SCI", version]) != shape_signature:
                    raise ValueError("Science detector registration mismatch")
                dq = hdus["DQ", version].data
                visit = 0 if name.startswith("jfdp01") else 1
                bit4096 = (dq & 4096) != 0
                bit8192 = (dq & 8192) != 0
                all_hit[visit] |= bit4096
                hits_without_8192[visit] |= bit4096 & ~bit8192
                contaminated |= bit4096 & bit8192
            result[chip] = {}
            for scope, a, b in (("all4096", *all_hit),
                                ("neverCombined8192", *(a & ~contaminated for a in hits_without_8192))):
                result[chip][scope] = {label: rates(mask, darks) for label, mask in (
                    ("bothVisits", a & b), ("firstOnly", a & ~b), ("secondOnly", b & ~a))}
                if scope == "all4096":
                    frozen = pins["countsByExtver"][str(version)]["betweenVisits"]
                    if result[chip][scope]["bothVisits"]["pixels"] != frozen:
                        raise ValueError("Frozen recurrence counts differ")
    report = {"darkHeaderPedigree": [str(d) for d in baseline[0]], "rawCountOriginal": len(baseline[1]),
              "darkControls": evidence, "priorSha256": digest(prior), "byChip": result,
              "nativePixInsight": False, "scientificClosures": 0}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
