"""Measure whether the original centroid boundary censored coherent offsets."""
from hashlib import sha256
import json
from pathlib import Path
import sys

PIN = "19d36a838f8eff1eae67e718d4daa77c5d15340ef6d8dcfd99b53f6d47aa9aee"


def read(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime, cubes, parent, cohort, earlier, transfer, output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"), PIN))
    before = json.loads(read(transfer / "riscontro.json", policy["transferReportSha256"]))
    read(transfer / "protocollo.json", policy["transferProtocolSha256"])
    code = read(transfer / "misura.py", policy["transferCodeSha256"]).decode()
    step = policy["gridStepArcsec"]
    start, stop = policy["gridIndexRange"]
    grid = [round(index * step, 2) for index in range(start, stop + 1)]

    def wrap(measure):
        def expanded(np, image, valid, pixel, scale, original):
            assert original["maxCoreCentroidArcsec"] == policy["maxCoreCentroidArcsecUnchanged"]
            assert original["centroidGridArcsec"] == grid[5:-5]
            return measure(np, image, valid, pixel, scale, dict(original, centroidGridArcsec=grid))
        return expanded

    assert code.count("    draft = output.with_suffix") == 1
    code = code.replace("    draft = output.with_suffix",
                        '    scope["measure"] = wrap(scope["measure"])\n    draft = output.with_suffix')
    scope = dict(__file__=str(transfer / "misura.py"), __name__="fixed_transfer", wrap=wrap)
    exec(compile(code, scope["__file__"], "exec"), scope)
    diagnostic = output.with_name(output.stem + ".diagnostic.json")
    scope["main"](runtime, cubes, parent, cohort, earlier, diagnostic)
    after = json.loads(diagnostic.read_bytes())
    all_profiles = json.loads(diagnostic.with_suffix(".raw.json").read_bytes())
    assert before["pointings"].keys() == after["pointings"].keys() == all_profiles["pointings"].keys()
    results = {}
    for key, base in before["pointings"].items():
        measured = after["pointings"][key]
        raw = all_profiles["pointings"][key]
        assert base["fixedOffsetEastNorthArcsec"] == measured["fixedOffsetEastNorthArcsec"]
        assert [x["sourceId"] for x in base["profiles"]] == [x["sourceId"] for x in measured["profiles"]]
        for old, new in zip(base["profiles"], measured["profiles"], strict=True):
            assert old["nominal"] == new["nominal"]
            new["frozenGridShifted"] = old["shifted"]
        results[key] = dict(measured, controlsBySource={row["sourceId"]: row["controls"] for row in raw["rows"]})
    evidence = dict(schema="BKL046_M8_MUSE_CENTROID_BOUND_DIAGNOSTIC_V1", protocolSha256=PIN, pointings=results,
                    gridArcsec=grid, qualificationChanged=False, correctionAppliedFromTest=False,
                    scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(evidence, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))