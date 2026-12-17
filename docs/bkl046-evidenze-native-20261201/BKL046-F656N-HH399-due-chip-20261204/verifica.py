from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import sys
import warnings

HERE = Path(__file__).parent
ROOT = HERE.parent
OLD = ROOT / "BKL046-F656N-censimento-pose-dirette-20261204/HH399-tutte-le-date"
HELPER = ROOT / "BKL046-F656N-coppie-inedite-censimento-20261204/chip1.py"
HELPER_SHA = "67ff78b2fe8dbe7040df423082e2922c2aac320b4d5da31d7bf0da858ba616ce"
PRIOR_SHA = "2a0b57835327910debD506b6560edd55af8e2247d9ee116759f43f9c26f739c5".lower()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def main():
    require(sha256(HELPER.read_bytes()).hexdigest() == HELPER_SHA, "CHIP_ONE_HELPER")
    prior = (OLD / "riscontro.json").read_bytes()
    require(sha256(prior).hexdigest() == PRIOR_SHA, "PRIOR_CENSUS")
    source = json.loads(prior)
    helper = runpy.run_path(str(HELPER))
    sys.path[:0] = [str(helper["ASTRO"]), str(helper["SCIPY"])]
    import numpy as np
    from astropy.io.fits import Header
    from astropy.wcs import FITSFixedWarning, WCS

    args = sys.argv
    try:
        sys.argv = [args[0], str(ROOT), str(helper["ASTRO"])]
        load = helper["module"]
        geo = load("BKL046-F656N-geometria-trasferimento-v711/geometria.py", helper["GEO"])
        selector = load("BKL046-F656N-NGC6440-intervalli-profilo-v710/verifica.py", helper["SELECTOR"])
        split = load("BKL046-F656N-30Dor-profilo-stellare-v707/profili.py", helper["PROFILES"])["split"]
    finally:
        sys.argv = args

    request = helper["request"]
    request.__globals__["HERE"] = HERE
    (HERE / "chip1-headers").mkdir(exist_ok=True)
    frames = {}
    ranges = {}
    for key, row in source["exposures"].items():
        header_path = OLD / f"{key}-flc.header"
        raw = helper["pinned"](header_path, row["sha256"])
        second = geo["header"](OLD, key, row["program"])
        require(row["shape"][0] == 4096 and row["exptime"] >= 300, "FRAME_SCOPE")
        with io.BytesIO(raw) as stream:
            primary, _ = helper["header"](stream, Header)
            science, end = helper["header"](stream, Header)
        require(primary["NAXIS"] == 0 and science["CCDCHIP"] == 2, "FITS_IDENTITY")
        start = end + helper["data_size"](science)
        receipts = []
        for ext, version in (("ERR", 1), ("DQ", 1), ("SCI", 2)):
            body = request(row, key, start)
            with io.BytesIO(body) as stream:
                h, length = helper["header"](stream, Header)
            require((h["EXTNAME"], h["EXTVER"]) == (ext, version), "EXTENSION")
            receipts.append({"offset": start, "length": len(body), "sha256": sha256(body).hexdigest()})
            start += length + helper["data_size"](h)
        require(h["CCDCHIP"] == 1 and h["NAXIS1"] == 4096, "CHIP_ONE_IDENTITY")
        shape = (h["NAXIS1"], h["NAXIS2"])
        for field in list(h):
            if field.startswith(("D2IM", "CPDIS", "DP1", "DP2")):
                del h[field]
        with warnings.catch_warnings():
            warnings.filterwarnings("ignore", category=FITSFixedWarning)
            wcs = WCS(h, naxis=2)
        require(wcs.has_celestial, "CHIP_ONE_WCS")
        frames[key] = {1: (wcs, shape, row), 2: second}
        ranges[key] = receipts

    rows = []
    for group in source["pointings"]:
        require(group["sharedGaiaWith30Dor"] == 0, "TRAINING_OVERLAP")
        _, stars, _ = selector["catalogue"](
            OLD / f"{group['datasets'][0].lower()}-gaia.json", group["gaiaSha256"]
        )
        for pair in group["pairs"]:
            a, b = pair["exposures"]
            counts = {}
            covered = []
            for chip in (1, 2):
                xy, inside = geo["project"](stars, frames[b][chip])
                shared = inside & geo["project"](stars, frames[a][chip])[1]
                tally = Counter(split(point) for point in xy[shared])
                counts[chip] = [tally[i] for i in range(3)]
                covered.append(shared)
            require(counts[2] == pair["groups"], "CHIP_TWO_REPLAY")
            require(not np.any(covered[0] & covered[1]), "DUPLICATE_SOURCE")
            pooled = [a + b for a, b in zip(counts[1], counts[2], strict=True)]
            rows.append({"pair": pair["exposures"], "byChip": counts, "pooled": pooled, "minimum": min(pooled)})
    require(len(frames) == 6 and len(rows) == 11, "COHORT")
    rows.sort(key=lambda row: (-row["minimum"], -sum(row["pooled"]), row["pair"]))
    report = {
        "sourceSha256": PRIOR_SHA,
        "helperSha256": HELPER_SHA,
        "thresholdPerGroup": 20,
        "pairsAtThreshold": sum(row["minimum"] >= 20 for row in rows),
        "headerRanges": ranges,
        "rows": rows,
        "photometryQualified": False,
        "crossChipCalibrationQualified": False,
    }
    encoded = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    with Path(sys.argv[1]).open("xb") as file:
        file.write(encoded)
    print(json.dumps({"best": rows[0], "pairsAtThreshold": report["pairsAtThreshold"], "sha256": sha256(encoded).hexdigest()}))


if __name__ == "__main__":
    main()