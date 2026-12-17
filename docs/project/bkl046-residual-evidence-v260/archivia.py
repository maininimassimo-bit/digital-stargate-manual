from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

root = Path(__file__).resolve().parent
mirror = Path("U:/coordinatore-r4-bkl046")
archive = root.name + ".zip"
leaves = ("README.md","archivia.py","misura.py","protocollo.json","riscontro.json","riscontro-nearest-precedente.json")

def replay(raw):
    with ZipFile(BytesIO(raw)) as z:
        assert sorted(z.namelist()) == sorted(leaves) and z.testzip() is None
        assert all(z.read(name) == (root / name).read_bytes() for name in leaves)
        r = json.loads(z.read("riscontro.json"))
        previous = z.read("riscontro-nearest-precedente.json")
        assert sha256(previous).hexdigest() == "09d9c836f0e57161ebd3c16facef30e9e4aa2b9fb4ceca1e5a010a0ce88c2157"
        assert r["programSha256"] == sha256(z.read("misura.py")).hexdigest()
        assert r["protocolSha256"] == sha256(z.read("protocollo.json")).hexdigest()
        nearest = [row for row in r["groups"] if row["model"] == "affineConsensus"]
        baseline = [row for row in json.loads(previous)["groups"] if row["model"] == "affineConsensus" and row["radius"] == 1]
        assert nearest == baseline
        pairs = [row for row in r["matchedGroups"] if row["parity"] == "all"]
        assert [row["commonEvents"] for row in pairs] == [13459,7379]
        assert all(row["bilinearMedianAbs"] > row["nearestMedianAbs"] for row in pairs)
        assert r["nativeExecutions"] == r["scientificClosures"] == 0
        return dict(baselineRowsIdentical=len(nearest), pairedEvents=sum(row["commonEvents"] for row in pairs), scientificClosures=0)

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
