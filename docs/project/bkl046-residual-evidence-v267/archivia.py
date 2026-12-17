from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        from collections import Counter
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        assert r["baselineReproduced"] and r["baselineTrials"] == 892
        assert r["nativeRuns"] == r["scientificClosures"] == 0
        assert [x["radius"] for x in r["experiments"]] == [12,15,18]
        assert [x["measured"] for x in r["summary"]] == [3,1,0]
        assert [x["passes"] for x in r["summary"]] == [1,0,0]
        assert all(len(x["trials"])==892 for x in r["experiments"])
        keys=lambda row:(row["gaiaDR3"],row["long"])
        early={keys(x) for x in r["experiments"][0]["trials"] if x["status"]=="TRAIL_NOT_CONTAINED"}
        later=Counter(x["status"] for x in r["experiments"][2]["trials"] if keys(x) in early)
        assert len(early)==602 and later=={"TRAIL_NOT_CONTAINED":356,"OTHER_FULL_WELL_IN_APERTURE":139,
            "INSUFFICIENT_COMMON_SUPPORT":63,"SHORT_CENTRE_NOT_VERIFIED":29,"NO_COMPARABLE_SHORT_FOOTPRINT":15}
        return dict(trials=892, newlyMeasuredAt18=0, exclusionsAt18=dict(later), scientificClosures=0)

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
