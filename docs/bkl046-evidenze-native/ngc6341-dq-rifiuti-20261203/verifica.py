"""Replay the frozen ACS cohort and separate the compound QUALITY refusals."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


SOURCE = "686b0660a1dd78b5a2f35c56e232ee14d748c34be6f0026bd2a325f4aaa24b66"
EXPECTED = "0228dc00e6b0d1fe80a6fa9dd34b9ac32ad4098e7891020a49f2f6496e50df7a"


def pinned(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError(f"Unverified input: {path.name}")
    return raw


def diagnostic(np, sci, dq, xy):
    x, y = np.rint(xy).astype(int)
    if not (6 <= x < sci.shape[1]-6 and 6 <= y < sci.shape[0]-6):
        raise ValueError("QUALITY outside the measurement stamp")
    dy, dx = np.mgrid[-6:7, -6:7]
    r2 = dx*dx + dy*dy
    flags = dq[y-6:y+7, x-6:x+7].astype(np.uint16)
    pixels = sci[y-6:y+7, x-6:x+7]
    core = r2 <= 9
    annulus = (r2 >= 25) & (r2 <= 36)
    clean = annulus & (flags == 0)
    result = {
        "coreBitUnion": int(np.bitwise_or.reduce(flags[core])),
        "annulusBitUnion": int(np.bitwise_or.reduce(flags[annulus])),
        "centerPixelFlags": int(flags[6, 6]),
        "flaggedCorePixels": int(np.count_nonzero(flags[core])),
        "annulusCleanPixels": int(np.count_nonzero(clean)),
        "insufficientAnnulus": int(np.count_nonzero(clean)) < 20,
        "nonfiniteCoreOrCleanAnnulus": bool(np.any(~np.isfinite(pixels[core | clean]))),
    }
    if not (result["coreBitUnion"] or result["insufficientAnnulus"] or result["nonfiniteCoreOrCleanAnnulus"]):
        raise ValueError("QUALITY not reproduced by diagnostic")
    return result


def instrument(path):
    code = pinned(path, SOURCE).decode()
    needle = '                    outcomes[int(index)] = status or "MEASURED"'
    hook = '''
                    if status == "QUALITY" and not states:
                        DIAGNOSTICS[int(index), extension] = diagnostic(np, sci.data, dq, xy)
'''
    scope = {
        "__name__": "pinned_cohort",
        "__file__": str(path),
        "DIAGNOSTICS": {},
        "STATES": [],
        "diagnostic": diagnostic,
    }
    anchor = "            states.append(by_index)"
    anchors = {needle: needle + "\n" + hook,
               anchor: "            STATES.append(by_index)\n" + anchor}
    for before, after in anchors.items():
        if code.count(before) != 1:
            raise ValueError("Historical control flow differs")
        code = code.replace(before, after)
    exec(compile(code, str(path), "exec"), scope)
    return scope


def summarize(rows):
    return {
        "count": len(rows),
        "coreFlagged": sum(row["coreBitUnion"] != 0 for row in rows),
        "centerFlagged": sum(row["centerPixelFlags"] != 0 for row in rows),
        "coreHasAnySaturationBit": sum(bool(row["coreBitUnion"] & (256 | 2048)) for row in rows),
        "insufficientAnnulus": sum(row["insufficientAnnulus"] for row in rows),
        "nonfiniteCoreOrCleanAnnulus": sum(row["nonfiniteCoreOrCleanAnnulus"] for row in rows),
        "coreUnions": dict(Counter(row["coreBitUnion"] for row in rows)),
        "coreBitCounts": {
            bit: sum(bool(row["coreBitUnion"] & bit) for row in rows)
            for bit in (1 << shift for shift in range(16))
            if any(row["coreBitUnion"] & bit for row in rows)
        },
        "flaggedCorePixels": dict(Counter(row["flaggedCorePixels"] for row in rows)),
    }


def main(source, expected, *args):
    *inputs, output = args
    baseline = json.loads(pinned(expected, EXPECTED))
    scope = instrument(source)
    if json.loads(json.dumps(scope["run"](*inputs), allow_nan=False)) != baseline:
        raise ValueError("Frozen cohort replay differs")
    states = scope["STATES"]
    diagnostics = scope["DIAGNOSTICS"]
    refused = {}
    for (index, extension), data in diagnostics.items():
        if states[0][index] == "QUALITY":
            if index in refused:
                raise ValueError(f"Duplicate unique footprint at extension {extension}")
            refused[index] = data
    if len(refused) != states[0].count("QUALITY"):
        raise ValueError("Missing matched diagnostics")
    both = [data for index, data in refused.items() if states[1][index] == states[2][index] == "MEASURED"]
    if len(both) != 44:
        raise ValueError("Target cohort did not reproduce")
    report = {
        "schema": "BKL046_NGC6341_QUALITY_REFUSAL_DIAGNOSTIC_V1",
        "sourceSha256": SOURCE,
        "baselineSha256": EXPECTED,
        "baselineReproduced": True,
        "allLongQuality": summarize(list(refused.values())),
        "longQualityWithTwo2006Centroids": summarize(both),
        "dqReference": "https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions",
        "photometricRecoveryTested": False,
        "absoluteCrossEpochIdentityVerified": False,
        "nativeExecutions": 0,
        "scientificClosures": 0,
    }
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main(*(Path(item) for item in sys.argv[1:]))
