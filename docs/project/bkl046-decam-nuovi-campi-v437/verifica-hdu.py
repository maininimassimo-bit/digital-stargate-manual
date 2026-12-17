from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import sys


HERE = Path(__file__).parent
DISCOVERY = "d1bea14b9612ca85d070cc58a3956d5f4356d7d85732a962e57dcc7b2b1c0fef"
PARSER = "ff150e55365866c63fe3c3bccaa87616d07bdb442dfa30a8e8c8e5cfe0bb1b86"
CCDS = ("N4", "N12", "S4", "S12")


def main():
    assert Path(sys.argv[1]).resolve() == HERE and sys.argv[2] in ("capture", "replay")
    raw = (HERE / "riscontro.json").read_bytes()
    assert sha256(raw).hexdigest() == DISCOVERY
    report = json.loads(raw)
    assert report["pixelsRead"] is False
    source = HERE.parent / "BKL046-DECam-controlli-indipendenti-v1/scegli-hdu.py"
    parser = source.read_bytes()
    assert sha256(parser).hexdigest() == PARSER
    preamble, _ = parser.decode().split("raw=(OUT/'riscontro.json').read_bytes()")
    lib = {"__file__": str(source), "__name__": "pinned_hdu_parser"}
    exec(compile(preamble, str(source), "exec"), lib)
    results = []
    for pair in report["selected"]:
        def fetch(job):
            band, kind = job
            entry = pair[band]
            columns = lib["FIELDS"] + (lib["WCS"] if kind == "sci" else [])
            return lib["hdu"](entry["visit"], entry[kind], columns)

        jobs = [(band, kind) for band in ("g", "r") for kind in ("sci", "dq")]
        with ThreadPoolExecutor(max_workers=2) as pool:
            readings = dict(zip(jobs, pool.map(fetch, jobs), strict=True))
        good = {}
        for ccd in CCDS:
            if not all(ccd in entry for entry, _ in readings.values()):
                continue
            records = {band: {kind: readings[band, kind][0][ccd] for kind in ("sci", "dq")}
                       for band in ("g", "r")}
            shapes = {tuple(image[key] for key in ("CCDNUM", "NAXIS1", "NAXIS2"))
                      for items in records.values() for image in items.values()}
            wcs = [row["sci"][name.removeprefix("hdu:")] for row in records.values() for name in lib["WCS"]]
            if len(shapes) == 1 and all(isinstance(value, (int, float)) and isfinite(value) for value in wcs):
                good[ccd] = records
        results.append({"pair": pair, "indexed": good, "criterionMet": set(good) == set(CCDS),
                        "sources": {f"{band}-{kind}": readings[band, kind][1] for band, kind in jobs}})
    result = {"schema": "BKL046_DECAM_PROSPECTIVE_HDU_RESULT_V1", "selectedResultSha256": DISCOVERY,
              "metadata": results, "pixelsRead": False, "scientificClosures": 0}
    lib["save"](sys.argv[3], lib["jsonbytes"](result))


if __name__ == "__main__":
    main()

