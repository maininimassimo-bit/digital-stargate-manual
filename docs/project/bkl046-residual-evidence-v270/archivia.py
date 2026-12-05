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
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        assert r["matchedPairs"] == len(r["records"]) == 17 and r["instancesWithinTwoRows"]==34
        assert r["pairsPassingGeometric12"]==0 and r["nativeRuns"]==r["scientificClosures"]==0
        candidate=r["qualifiedShortPair"]
        assert candidate["adcPair"]==[7,7] and candidate["hasQualifiedShortReference"]
        assert all(x["fullWell"]["touchesReadoutBoundary"] for x in candidate["longTrails"].values())
        coverage=[old[0]["fraction"] for old in candidate["apertureGeometry"].values()]
        assert [round(v*100,2) for v in coverage]==[64.29,46.79]
        assert all(row["perChip"]["1"]==0 for trials in candidate["apertureGeometry"].values() for row in trials)
        return dict(matchedPairs=17,edgeComponents=34,passingLongPairs=0,scientificClosures=0)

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
