from hashlib import file_digest, sha256
from io import BytesIO
from itertools import permutations
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from astropy.io import fits


HERE = Path(__file__).parent


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def arrays(plan):
    source = HERE.parent / plan["archive"]
    with source.open("rb") as stream:
        need(file_digest(stream, "sha256").hexdigest() == plan["archiveSha256"], "Archive SHA")
        stream.seek(0)
        with ZipFile(stream) as archive:
            capture = archive.read("acquisizione.json")
            need(sha256(capture).hexdigest() == plan["captureSha256"], "Capture SHA")
            pins = json.loads(capture)
            original = archive.read("riscontro.json")
            need(sha256(original).hexdigest() == plan["priorAuditSha256"], "Historical audit SHA")
            audit = json.loads(original)["flats"]
            payload = {}
            dates = {}
            integrity = {}
            for key in plan["flatKeys"]:
                name = key+"-S12.fits"
                raw = archive.read(name)
                need(sha256(raw).hexdigest() == pins[name], name)
                with fits.open(BytesIO(raw), memmap=False, disable_image_compression=True) as stored:
                    checks = [{"hdu": index, "checksum": hdu.verify_checksum(), "datasum": hdu.verify_datasum()}
                              for index, hdu in enumerate(stored)]
                need(checks == audit[key]["fitsChecksums"] and all(row["datasum"] == 1 for row in checks),
                     "Historical FITS integrity differs")
                if key == "m83":
                    need(archive.read("m83-rilettura.fits") == raw, "Independent M83 read differs")
                integrity[key] = {"checks": checks,
                                  "primaryEligible": all(row["checksum"] == 1 for row in checks)}
                with fits.open(BytesIO(raw), memmap=False) as hdus:
                    need(len(hdus) == 2 and hdus[1].name == "S12", "Unexpected FITS structure")
                    frame = hdus[1]
                    need((frame.header["CCDNUM"], frame.header["DETSEC"]) ==
                         (plan["physicalCcd"], plan["detsec"]), "Detector differs")
                    need(list(frame.data.shape) == plan["shape"], "Footprint differs")
                    date = hdus[0].header["DATE-OBS"]
                    dates[key] = date
                    y0, y1, x0, x1 = plan["cropYX"]
                    payload[key] = np.asarray(frame.data[y0:y1, x0:x1], dtype=np.float64)
    need(len(set(dates.values())) == len(plan["flatKeys"]), "Master flat repeated")
    return payload, dates, integrity


def medians(a, b, side, coverage):
    h, w = a.shape
    ah, aw = h//side, w//side
    def grid(x):
        return x.reshape(ah, side, aw, side).transpose(0, 2, 1, 3).reshape(ah, aw, side*side)

    a, b = grid(a), grid(b)
    supported = np.isfinite(a) & np.isfinite(b) & (a > 0) & (b > 0)
    valid = np.count_nonzero(supported, axis=-1) >= coverage * side*side
    result = []
    for frame in (a, b):
        out = np.full(valid.shape, np.nan, dtype=np.float64)
        out[valid] = np.nanmedian(np.where(supported[valid], frame[valid], np.nan), axis=-1)
        result.append(out)
    return valid, *result


def metrics(residual):
    abs_value = np.abs(residual)
    return {"medianSignedFraction": float(np.median(residual)),
            "medianAbsoluteFraction": float(np.median(abs_value)),
            "p95AbsoluteFraction": float(np.quantile(abs_value, .95)),
            "maxAbsoluteFraction": float(np.max(abs_value))}


def score(reference, target, plan):
    rows = {}
    for side in plan["blockSizes"]:
        valid, a, b = medians(reference, target, side, plan["blockMinimumJointCoverage"])
        y, x = np.indices(a.shape)
        block = plan["macrotileSize"]//side
        parity = (x//block + y//block) % 2
        splits = []
        for fit_half in (0, 1):
            train = valid & (parity == fit_half)
            held = valid & (parity != fit_half)
            row = {"calibrationHalf": fit_half, "training": int(train.sum()), "held": int(held.sum()),
                   "plannedHeld": int((parity != fit_half).sum())}
            if min(train.sum(), held.sum()) == 0:
                splits.append(dict(row, status="INSUFFICIENT_SUPPORT"))
                continue
            scale = np.median(b[train]/a[train])
            constant = np.median(b[train])
            flat = metrics(scale*a[held]/b[held]-1)
            unity = metrics(constant/b[held]-1)
            splits.append(dict(row, status="MEASURED", scale=float(scale), flat=flat, constant=unity))
        rows[str(side)] = splits
    return rows


def main(destination):
    spec = (HERE / "protocollo.json").read_bytes()
    plan = json.loads(spec)
    images, dates, integrity = arrays(plan)
    cases = {}
    for ref, target in permutations(plan["flatKeys"], 2):
        cases[ref+"/"+target] = {"sameCalendarYear": dates[ref][:4] == dates[target][:4],
                                 "primaryEligible": integrity[ref]["primaryEligible"] and integrity[target]["primaryEligible"],
                                 "scales": score(images[ref], images[target], plan)}
    summary = {}
    for side in plan["blockSizes"]:
        groups = {}
        for label, eligible in (("2023Primary", True), ("2014DiagnosticOnly", False)):
            cells = [row for item in cases.values() if item["primaryEligible"] == eligible
                     for row in item["scales"][str(side)]]
            measured = [row for row in cells if row["status"] == "MEASURED"]
            groups[label] = {"planned": len(cells), "measured": len(measured),
                             "flatBetterP95": sum(row["flat"]["p95AbsoluteFraction"] <
                                                  row["constant"]["p95AbsoluteFraction"] for row in measured),
                             "flatWithinDiagnostic": sum(row["flat"]["p95AbsoluteFraction"] <=
                                                         plan["diagnosticP95"] for row in measured),
                             "flatP95Range": [fn(row["flat"]["p95AbsoluteFraction"] for row in measured)
                                              for fn in (min, max)] if measured else []}
        summary[str(side)] = groups
    result = {"schema": plan["schema"], "protocolSha256": sha256(spec).hexdigest(), "dates": dates,
              "cases": cases, "summary": summary, "filesVerifiedByArchiveSha": len(images),
              "integrity": integrity, "primaryValidFits": sum(row["primaryEligible"] for row in integrity.values()),
              "scienceRecalibrated": False, "nativeStarted": False, "scientificClosures": 0}
    with Path(destination).open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    main(sys.argv[1])
