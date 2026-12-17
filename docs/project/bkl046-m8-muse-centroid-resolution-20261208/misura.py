"""Compare the centroid search at two resolutions under identical acceptance rules."""
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

PIN = "c451696eddd0008be6a2573eee966fb8701e1f30f2f43aea9660f1ac11471dde"


def read(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"SOURCE_PIN: {path}")
    return data


def main(runtime, cubes, parent, cohort, earlier, transfer, coarse, output):
    policy = json.loads(read(Path(__file__).with_name("protocollo.json"), PIN))
    coarse_policy = json.loads(read(coarse / "protocollo.json", policy["coarseProtocolSha256"]))
    before = json.loads(read(coarse / "riscontro.json", policy["coarseReportSha256"]))
    code = read(coarse / "misura.py", policy["coarseCodeSha256"]).decode()
    radius = policy["axisLimitArcsec"]
    step = policy["fineStepArcsec"]
    assert coarse_policy["gridStepArcsec"] == policy["coarseStepArcsec"] == 2 * step
    assert coarse_policy["maxCoreCentroidArcsecUnchanged"] == policy["acceptanceRadiusArcsec"]
    n = round(radius / step)
    grid = [round(index * step, 3) for index in range(-n, n + 1)]
    assert grid[::2] == before["gridArcsec"] and grid[-1] == radius
    old = "dict(original, centroidGridArcsec=grid)"
    assert code.count(old) == 1
    code = code.replace(old, "dict(original, centroidGridArcsec=fine_grid)")
    scope = dict(__file__=str(coarse / "misura.py"), __name__="centroid_coarse", fine_grid=grid)
    exec(compile(code, scope["__file__"], "exec"), scope)
    diagnostic = output.with_name(output.stem + ".fine.json")
    scope["main"](runtime, cubes, parent, cohort, earlier, transfer, diagnostic)
    after = json.loads(diagnostic.read_bytes())
    assert before["pointings"].keys() == after["pointings"].keys()
    report = {}
    for key, base in before["pointings"].items():
        fine = after["pointings"][key]
        assert base["fixedOffsetEastNorthArcsec"] == fine["fixedOffsetEastNorthArcsec"]
        assert [x["sourceId"] for x in base["profiles"]] == [x["sourceId"] for x in fine["profiles"]]
        comparisons = []
        for a,b in zip(base["profiles"], fine["profiles"], strict=True):
            assert a["nominal"] == b["nominal"] and a["frozenGridShifted"] == b["frozenGridShifted"]
            comparisons.append(dict(sourceId=a["sourceId"], bands={
                tag:dict(coarse=a["shifted"][tag], fine=fit,
                         coarseRadiusArcsec=hypot(*a["shifted"][tag]["gaiaOffsetArcsec"]),
                         fineRadiusArcsec=hypot(*fit["gaiaOffsetArcsec"]))
                for tag,fit in b["shifted"].items()
            }))
        report[key] = dict(fixedOffsetEastNorthArcsec=fine["fixedOffsetEastNorthArcsec"], comparisons=comparisons,
                           coarseControls=base["controlsBySource"], fineControls=fine["controlsBySource"],
                           coarseStableSources=base["independentStableSources"], fineStableSources=fine["independentStableSources"],
                           coarseEvaluatedControls=base["evaluatedControls"], fineEvaluatedControls=fine["evaluatedControls"],
                           coarseStableControls=base["stableControls"], fineStableControls=fine["stableControls"])
    result = dict(schema="BKL046_M8_MUSE_CENTROID_GRID_RESOLUTION_V1", pointings=report, protocolSha256=PIN,
                  fineGridArcsec=grid, originalAcceptanceRadiusArcsec=policy["acceptanceRadiusArcsec"],
                  correctionApplied=False, scientificClosures=0, nativeExecutions=0)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(value) for value in sys.argv[1:]))