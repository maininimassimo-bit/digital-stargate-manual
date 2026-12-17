from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","replay.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        assert z.read("replay.json") == z.read("riscontro.json")
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        measured = [x for x in r["cases"] if x["status"] == "MEASURED"]
        assert r["statusCounts"] == {"MEASURED":13,"INSUFFICIENT_PAIRED_SUPPORT":28,"PRIOR_EXCLUDED":23}
        assert len({x["source"] for x in measured}) == 4 and len(measured) == 13
        edge = sum(any(o["edge"] for o in x["offsets"]) for x in measured)
        assert edge == 5 and r["nativeRuns"] == r["scientificClosures"] == 0
        passes = {}
        for label in ("integer","subpixel"):
            values = []
            for row in r["summary"]:
                by_case = [[v for v in case["tests"] if v["mode"] == label and v["annulus"] == row["annulus"]] for case in measured]
                assert len(by_case) == row["pairedCases"] == row["recordedPassing"] == 13
                assert all(len(trial) == 4 for trial in by_case)
                assert all(abs(v["recordedErrorPct"]) <= 5 for trial in by_case for v in trial)
                count = sum(all(abs(v["transferErrorPct"]) <= 5 for v in trial) for trial in by_case)
                assert count == row[label+"Passing"]
                values.append(count)
            passes[label] = values
        assert passes == {"integer":[1,0,3],"subpixel":[4,2,3]}
        return dict(measuredCases=13, gridEdgeCases=edge, passes=passes, scientificClosures=0)

if __name__ == "__main__":
    with ZipFile(root / archive, "x") as z:
        for name in sorted(leaves):
            z.writestr(ZipInfo(name), (root / name).read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    raw = (root / archive).read_bytes()
    summary = dict(replay(raw), archiveSha256=sha256(raw).hexdigest())
    with (mirror / archive).open("xb") as out:
        out.write(raw)
    assert (mirror / archive).read_bytes() == raw
    with (root / "verifica.json").open("x", encoding="utf-8") as out:
        print(json.dumps(summary, indent=2, sort_keys=True), file=out)
    print(json.dumps(summary))
