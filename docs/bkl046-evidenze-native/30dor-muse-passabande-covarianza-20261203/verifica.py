"""Use unchanged bandpass folding with each archived MUSE covariance refit."""
from hashlib import sha256
import json
from pathlib import Path
import sys

runtime, archive, decam, muse, hst, refits, output = map(Path, sys.argv[1:])

def read_pinned(path, digest):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == digest
    return raw

src = archive / "verifica.py"
raw = read_pinned(src, "9445f943d93ac81a087a22e800be4c886b98bdb5b41c0a9070f8a64c6943601a")
prior = json.loads(read_pinned(archive / "riscontro.json",
                            "0bd3913e9bb4fd0e9241c1253d5a2c1ed519356c642df726fbd52d3cbb869275"))
scenarios = json.loads(read_pinned(refits,
                            "bf79f40827bb2eab9b04dab0c3c0e52b8a37ebf69d945a87dd28fcfc0800c576"))
text = raw.decode()
head, rows_start, remainder = text.partition("\nrows=[]\n")
body, write_start, _ = remainder.partition('with output.open("x",encoding="utf-8",newline="\\n") as stream:')
assert rows_start and write_start
evaluate = compile(rows_start + body, str(src), "exec")
scope = {"__file__": str(src)}
old = sys.argv
try:
    sys.argv = [str(p) for p in (src, runtime, archive, decam, muse, hst, output)]
    exec(compile(head, str(src), "exec"), scope)
finally:
    sys.argv = old
exec(evaluate, scope)
assert scope["rows"] == prior["rows"]
base = {(tuple(row["musePixel"]), row.get("hstId")):row for row in prior["rows"]}
original = scope["report"]
assert len(original["rows"]) == len(scenarios["rows"]) == 6
results = []
for i in range(2):
    rows = []
    windows = set()
    for baseline, updated in zip(original["rows"], scenarios["rows"], strict=True):
        assert baseline["musePixel"] == updated["pixel"]
        fit = updated["scenarios"][i]
        windows.add(tuple(fit["window"]))
        rows.append(dict(baseline, fits=fit["fits"]))
    assert len(windows) == 1
    scope["report"] = dict(original, rows=rows)
    exec(evaluate, scope)
    measured = []
    for row in scope["rows"]:
        key = (tuple(row["musePixel"]), row.get("hstId"))
        assert row["status"] == base[key]["status"]
        if row["status"] == "MEASURED":
            measured.append(dict(row, changeFromBaseline=
                row["decamToHstExtraAfterHaNormalization"] -
                base[key]["decamToHstExtraAfterHaNormalization"]))
    results.append(dict(measurementWindow=list(windows.pop()), measurements=measured,
                        exclusions=[row for row in scope["rows"] if row["status"] != "MEASURED"]))

with output.open("x", encoding="utf-8", newline="\n") as stream:
    json.dump(dict(schema="BKL046_MUSE_BANDPASS_COVARIANCE_SCENARIOS_V1", results=results,
                   baselineExactlyReplayed=True, statisticalInterval=False, scientificClosures=0,
                   psfAndPhotometricScaleQualified=False, nativeExecutions=0),
              stream, sort_keys=True, indent=2, allow_nan=False)
    stream.write("\n")
