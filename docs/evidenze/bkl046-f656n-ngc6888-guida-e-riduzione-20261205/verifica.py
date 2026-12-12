import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.path.insert(0, sys.argv[2])
from astropy.io import fits


EXPOSURES = {
    "ifiv01leq": "ifiv01040",
    "ifiv01lmq": "ifiv01040",
    "ifiv01lqq": "ifiv01040",
    "ifiv02ifq": "ifiv02020",
    "ifiv02iiq": "ifiv02020",
}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def extension(hdus, exposure):
    candidates = [hdu for hdu in hdus[1:]
                  if hdu.header.get("EXPNAME", "").lower() == exposure[:-1] + "j"]
    (selected,) = candidates
    return selected


def finite_rms(value):
    return float(value) if math.isfinite(value) and value >= 0 else None


def main():
    directory = Path(sys.argv[1])
    raw = (directory / "ingressi.json").read_bytes()
    assert digest(raw) == "d43b2c801b0ab4ca8521eba22e32eaa816d1a59347054c00d04283f13ac2e55a"
    manifest = json.loads(raw)["files"]
    records = {row["filename"]: row for row in manifest}
    assert len(records) == len(manifest) == 9
    for name, row in records.items():
        data = (directory / name).read_bytes()
        assert len(data) == row["size"] and digest(data) == row["sha256"]
    report = {}
    for exposure, visit in EXPOSURES.items():
        with fits.open(directory / f"{visit}_jif.fits", memmap=False) as hdus:
            primary = hdus[0].header
            assert primary["ROOTNAME"].lower() == visit
            header = extension(hdus, exposure).header
            guiding = {
                "commandedAtVisitLevel": primary["GUIDECMD"],
                "visitAcquisitionFailure": primary["T_GSFAIL"],
                "actual": header["GUIDEACT"],
                "lockLossCount": header["NLOSSES"],
                "v2RmsMas": finite_rms(header["V2_RMS"]),
                "v3RmsMas": finite_rms(header["V3_RMS"]),
            }
        with fits.open(directory / f"{visit}_jit.fits", memmap=False) as hdus:
            assert hdus[0].header["ROOTNAME"].lower() == visit
            table = extension(hdus, exposure).data
            guiding["jitterRows"] = len(table)
            guiding["validRmsRows"] = {
                axis: sum(finite_rms(value) is not None for value in table[f"SI_{axis}_RMS"])
                for axis in ("V2", "V3")
            }
        with fits.open(directory / f"{exposure}_trl.fits", memmap=False) as hdus:
            hdus.verify("exception")
            rows = [str(value).strip() for value in hdus[1].data["TEXT_FILE"]]
            assert sum(line.lower().endswith(f"generic conversion started: {exposure} ------------")
                       for line in rows) == 1
            errors = [{"row": index + 1, "message": line,
                       "nextMessage": rows[index + 1]}
                      for index, line in enumerate(rows) if line.startswith("ERROR:")]
        reduction = {
            "rows": len(rows),
            "calwf3VersionMarkers": sorted(set(match.group(1) for line in rows
                                           if (match := re.search(r"CALWF3 -- Version ([0-9.]+)", line)))),
            "errorRows": errors,
            "wf32dCompleted": rows[-1] == "*** WF32D complete ***",
            "cosmicRayMaskAttributionMarkers": sum(
                bool(re.search(r"astrodrizzle|driz_cr|wf3rej", row, re.IGNORECASE)) for row in rows
            ),
        }
        report[exposure] = {"visit": visit, "guiding": guiding, "reduction": reduction}
    result = {
        "inputManifestSha256": digest(raw),
        "exposures": report,
        "sizeDifferences": [row for row in manifest if row["size"] != row["catalogueSize"]],
        "scope": "Per-exposure pointing and calibration trailer; no calibration replay or DQ cause assigned.",
    }
    with Path(sys.argv[3]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(result, indent=2, sort_keys=True), file=out)


if __name__ == "__main__":
    main()
