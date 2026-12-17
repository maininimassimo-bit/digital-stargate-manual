"""Attribute UVIS aperture vetoes while replaying the published result byte for byte."""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import sys

root = Path(__file__).resolve().parent
replay = Path(r"O:\BKL046-NGC2808-F814W-UVIS-maschere-v1\verifica-flusso-uvis-maschere.py")
expected = "97b57964ac54acf67cf4f67e202cb66b5866aa84da901845928fe4e9ac254a72"
source_id = "5248758109433843072"
exposure = "ib4605gnq"
short_names = ("ib4605ggq", "ib4605glq")

def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()

def key(row):
    return tuple(tuple(center) for center in row["skyCentres"]), tuple(row["chips"])

def main():
    assert sys.argv[1:] in ([], ["--verify"])
    verify = bool(sys.argv[1:])
    assert digest(replay) == expected
    module = run_path(str(replay))
    runner = module["main"]
    prerequisite = runner.__globals__["baseline"]["prior"]
    compare = prerequisite["compare"]
    assert digest(Path(compare.__code__.co_filename)) == "35f97e9f554c6f0b4911392008cd15b869f379e326070117b71a609038597632"
    cfg = compare.__globals__
    np, core, aperture, cap = (cfg[k] for k in ("np", "core", "aperture", "cap"))
    assert int(aperture.sum()) == 441
    minimum = 428
    source = replay.with_name("riscontro-flusso-uvis-maschere.json")
    report = json.loads(source.read_bytes())
    rows = [r for r in report["records"] if r["status"] == "INSUFFICIENT_COMMON_SUPPORT"]
    by_key = {key(row): row for row in rows}
    assert len(rows) == len(by_key) == 62
    matches = {}

    def audit(long, short, trail):
        result = compare(long, short, trail)
        if result["status"] != "INSUFFICIENT_COMMON_SUPPORT":
            return result
        match = key(result)
        row = by_key[match]
        assert match not in matches
        stamps = [long, *short]
        good = [np.isin(stamp["dq"], [0, 64]) & stamp["numeric"] for stamp in stamps]
        good[0] |= trail & np.isin(long["dq"], [256, 320]) & long["numeric"]
        common = np.logical_and.reduce(good)
        count = int((common & aperture).sum())
        vetoes = dict(pixelCount=count < minimum, core=bool(np.any(core & ~common)),
                       trail=bool(np.any(trail & ~common)))
        assert count == result["included"] == row["included"] and any(vetoes.values())
        record = dict(gaiaDR3=row["gaiaDR3"], long=row["long"], included=count, rejectedBy=vetoes,
                      invalidCorePixels=int((core & ~common).sum()),
                      invalidTrailPixels=int((trail & ~common).sum()))
        if (row["gaiaDR3"],row["long"]) == (source_id,exposure):
            assert count >= minimum
            affected = []
            for y,x in np.argwhere(aperture & ~common):
                relative = [int(x)-cap, int(y)-cap]
                failures = []
                for frame, stamp, valid in zip((exposure, *short_names), stamps, good, strict=True):
                    if not valid[y,x]:
                        cx,cy = stamp["centre"]
                        failures.append(dict(frame=frame, chip=int(stamp["chip"]),
                            detectorXY=[cx+relative[0],cy+relative[1]], dq=int(stamp["dq"][y,x]),
                            numeric=bool(stamp["numeric"][y,x])))
                assert failures
                affected.append(dict(relativeXY=relative, core=bool(core[y,x]),
                    trail=bool(trail[y,x]), failedFrames=failures))
            record["excludedAperturePixels"] = affected
        matches[match] = record
        return result

    previous = sys.argv[:]
    prerequisite["compare"] = audit
    try:
        sys.argv[:] = [str(replay), "--verify"]
        runner()
    finally:
        sys.argv[:] = previous
        prerequisite["compare"] = compare
    assert set(matches) == set(by_key)
    entries = sorted(matches.values(), key=lambda row: (row["gaiaDR3"],row["long"]))
    target, = [row for row in entries if row["included"] >= minimum]
    assert (target["gaiaDR3"],target["long"]) == (source_id,exposure)
    combinations = Counter("+".join(k for k,v in row["rejectedBy"].items() if v) for row in entries)
    result = dict(sourceSha256=digest(source), replaySha256=expected,
        minimumPixels=minimum, aperturePixels=441, replayExact=True,
        rejectionCombinations=combinations, target=target, cases=entries,
        pixInsightStarted=False, scientificClosures=0)
    payload = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n").encode()
    path = root/"riscontro-veto-uvis.json"
    if verify:
        assert path.read_bytes() == payload
    else:
        with path.open("xb") as stream:
            stream.write(payload)
    print(json.dumps(dict(combinations=combinations, target=target)))

if __name__ == "__main__":
    main()

