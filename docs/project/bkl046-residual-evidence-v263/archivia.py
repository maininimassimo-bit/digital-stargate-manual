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
        assert r["statusCounts"] == {"MEASURED":41,"PRIOR_EXCLUDED":23}
        assert len({x["source"] for x in r["cases"] if x["status"] == "MEASURED"}) == 8
        assert r["nativeRuns"] == r["scientificClosures"] == 0
        wing_pass = []
        for summary in r["summary"]:
            items = [[v for v in x["tests"] if v["annulus"] == summary["annulus"]]
                     for x in r["cases"] if x["status"] == "MEASURED"]
            assert len(items) == summary["measuredCases"] == 41 and all(len(v)==4 for v in items)
            assert all(abs(t["recordedErrorPct"])<=5 for v in items for t in v)
            n = sum(all(t["transferErrorPct"] is not None and abs(t["transferErrorPct"])<=5 for t in v) for v in items)
            assert n == summary["withinFiveInBothGuidesAndBackgrounds"]
            wing_pass.append(n)
        assert wing_pass == [4,5,11]
        return dict(measuredCases=41, distinctSources=8, passingWingCases=wing_pass, scientificClosures=0)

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
