"""Compare the original and standalone-CALACS FLT arrays over each ACS chip."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import sys


def digest(data):
    return sha256(data).hexdigest()


def open_checked(path, pin, size, fits):
    data = path.read_bytes()
    if digest(data) != pin or (size is not None and len(data) != size):
        raise ValueError(f"FLT identity mismatch: {path}")
    return fits.open(BytesIO(data), memmap=False, do_not_scale_image_data=True)


def layers(hdus, root, fresh):
    config = hdus[0].header
    keys = ("ROOTNAME", "EXPTIME", "CCDGAIN", "CAL_VER")
    expected = (root, 130, 2, "10.4.1 (08-Aug-2025)")
    if tuple(config[k] for k in keys) != expected or (
        fresh and config["PCTECORR"] != "OMIT"
    ):
        raise ValueError(f"Unexpected primary header: {root}")
    result = {}
    grid_keys = ("LTV1", "LTV2", "LTM1_1", "LTM2_2")
    for science in (hdu for hdu in hdus if hdu.name == "SCI"):
        chip = science.header["CCDCHIP"]
        if chip in result or tuple(science.header[k] for k in grid_keys) != (0, 0, 1, 1):
            raise ValueError(f"Unexpected science grid: {root}/{chip}")
        triplet = (science, hdus["ERR", science.ver], hdus["DQ", science.ver])
        for hdu, dtype in zip(triplet, (">f4", ">f4", ">i2"), strict=True):
            if (hdu.shape != (2048, 4096) or hdu.data.dtype.str != dtype
                    or "BZERO" in hdu.header or "BSCALE" in hdu.header):
                raise ValueError(f"Unsupported array layout: {root}/{chip}/{hdu.name}")
        result[chip] = tuple(hdu.data for hdu in triplet)
    if set(result) != {1, 2}:
        raise ValueError(f"Unexpected chips: {root}")
    return result


def compare(original, standalone, np):
    before_sci, before_err, before_dq = original
    after_sci, after_err, after_dq = standalone
    flagged = (before_dq & 4096) != 0
    flagged_after = (after_dq & 4096) != 0
    other_dq = ((before_dq ^ after_dq) & -4097) != 0
    sci = before_sci.view(">u4") != after_sci.view(">u4")
    err = before_err.view(">u4") != after_err.view(">u4")
    other = sci | err | other_dq
    bins = {
        "pixels": flagged.size,
        "dq4096Original": flagged,
        "dq4096Standalone": flagged_after,
        "dq4096Removed": flagged & ~flagged_after,
        "dq4096Added": flagged_after & ~flagged,
        "dq4096OnlyOriginal": before_dq == 4096,
        "dq4096WithOtherBitsOriginal": flagged & (before_dq != 4096),
        "otherDQChanged": other_dq,
        "sciBitPatternChanged": sci,
        "errBitPatternChanged": err,
        "otherChangesOnOriginal4096": other & flagged,
        "otherChangesOutsideOriginal4096": other & ~flagged,
    }
    return {key: int(count if isinstance(count, int) else np.count_nonzero(count))
            for key, count in bins.items()}


def run(original, standalone, dependencies):
    sys.path.insert(0, str(dependencies))
    from astropy.io import fits
    import numpy as np

    manifest_raw = (original / "manifest.json").read_bytes()
    report_raw = (standalone / "riscontro.json").read_bytes()
    manifest = json.loads(manifest_raw)["exposures"]
    report = json.loads(report_raw)
    if (len(manifest) != 8 or len(report["exposures"]) != 8
            or any(row["code"] != 0 for row in report["exposures"])
            or {row["root"] for row in report["exposures"]} != set(manifest)):
        raise ValueError("Incomplete paired exposure roster")
    rows = []
    for rid, exposure in sorted(manifest.items()):
        leaf = f"{rid}_flt.fits"
        path = f"result/{rid}/{leaf}"
        fresh = report["files"][path]
        with (open_checked(original / leaf, exposure["calibratedSha256"], None, fits) as old,
              open_checked(standalone / "export" / path, fresh["sha256"], fresh["bytes"], fits) as new):
            original_chips = layers(old, rid, False)
            standalone_chips = layers(new, rid, True)
            for chip in sorted(original_chips):
                counts = compare(original_chips[chip], standalone_chips[chip], np)
                rows.append(dict(exposure=rid, chip=chip, **counts))

    keys = rows[0].keys() - {"exposure", "chip"}
    totals = {key: sum(row[key] for row in rows) for key in sorted(keys)}
    if totals["pixels"] != 8 * 2 * 2048 * 4096:
        raise ValueError("Unexpected coverage")
    return {"schema": "BKL046_NGC288_FULL_CHIP_DIFFERENCE_V1",
            "sourceManifestSha256": digest(manifest_raw),
            "standaloneReportSha256": digest(report_raw),
            "matchingRule": "Same exposure, chip, detector coordinate; SCI/ERR bitwise",
            "totals": totals, "chips": rows,
            "nativePixInsightRuns": 0, "scientificClosures": 0}


if __name__ == "__main__":
    report = run(*(Path(value) for value in sys.argv[1:4]))
    with Path(sys.argv[4]).open("x", encoding="utf-8", newline="\n") as out:
        print(json.dumps(report, indent=2, sort_keys=True), file=out)
    print(json.dumps(report["totals"], sort_keys=True))
